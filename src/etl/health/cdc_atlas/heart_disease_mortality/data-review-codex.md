# Data Review: heart_disease_mortality

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 23,040 bronze observations reconcile exactly to current gold, including all 11,241 suppressed rates; no transformation accuracy defect was found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 14 profiled CSV/JSON checksums match, with no additional source files; current transform and shared reader predate the manifest, and passing validation postdates it.
- Independently parsed every CSV with Python's CSV reader, constructed expected natural keys and rates without importing transformation mappings, and compared every observation with all 14 Parquet files. Missing rows: 0; extra rows: 0; metric mismatches: 0; duplicate gold keys: 0.
- Separately replayed `_atlas.read_topic()` and `_atlas.to_gold()` entirely in memory: 23,040 input rows -> 23,040 output rows, identical to disk after sorting by natural key. No export, manifest write, contract emission, or full transform execution occurred.

## Files Reviewed

- Transform: `src/etl/health/cdc_atlas/heart_disease_mortality/transform.py`, including its schema emission and final validation call.
- Shared implementation: `src/etl/health/cdc_atlas/_atlas.py`; downloader window pins in `src/etl/health/cdc_atlas/download.py`.
- Contract: `contracts/health/heart_disease_mortality.odcs.yaml`.
- Bronze directory: `data/bronze/health/cdc_atlas/heart_disease_mortality/`; every CSV listed in the ledger below and all seven corresponding `heart_disease_{start}_{end}_metadata_{id}.json` files. Metadata JSONs supply dataset identity, window descriptions, ICD-10 codes, and release dates, rather than additional observations.
- Gold files: `data/gold/health/heart_disease_mortality/year={2017,2018,2019,2020,2021,2023,2024}/{counties,states}.parquet` — all 14 inspected.
- Manifest: `data/gold/health/heart_disease_mortality/_transform_manifest.json`.
- Validation report: `data/gold/health/heart_disease_mortality/_validation.json`.
- Dimensions: actual counties and demographics Parquet tables; `contracts/_dimensions/{counties,demographics,tracts}.odcs.yaml`.
- Supporting docs: topic bronze structure report; `docs/contract-creation.md`; `docs/codex-review-contract.md`; `docs/health-data-sources.md` A3; root `CLAUDE.md`/`AGENTS.md`; `src/etl/CLAUDE.md`; `src/etl/health/CLAUDE.md`; cleaning standards and checklist; bronze profiling, transform, Claude review, fix-from-reviews, and full-pipeline skill instructions. No prior review report was read.
- Supporting implementation: relevant reader, manifest, harmonization, deduplication, geography nulling, metadata, contract emitter/reader, demographic alias, and generic validator code.
- Source interpretation context only: `data/bronze/health/cdc_atlas/heart_stroke_trends/heart_stroke_trends_2000_2019_metadata_7b9s-s8ck.json`. That separate product is not an input to this topic.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year`, `county_fips`, `tract_geoid`, `demographic`, `sex`, `age_adjusted_death_rate_per_100k`, in that order. Types are Int32, String, String, String, String, Float64, matching both contract-derived types and the authored declaration.
- Column roles and grain: PASS — year, county FK, tract FK, demographic FK, sex categorical, and rate metric. Natural grain is `(year, county_fips, tract_geoid, demographic, sex)`; state geography is NULL and tract geography is always NULL. Year, demographic, and sex are required and populated.
- Metric units and derived quality checks: PASS — exactly one key metric, `unit: rate_per_population`; source values remain deaths per 100,000, without percentage rescaling. Non-negative guard is present. Counts, population denominators, and confidence intervals are not published, so no metric components or pooled-rate formula are fabricated.
- Categorical enums: PASS — nine demographic keys and three sex values equal actual gold distinct values and manifest output sets. Authored enums agree with emitted properties. Recomputed non-null value-coverage counts and first/last years match every coverage entry for demographic and sex.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition `year`, local and S3 paths, path template, `sub_topic: cdc_atlas`, year range 2017–2024, explicit available years and 2022 gap all match disk. `year_meaning` enumerates each source window and its gold end-year label.
- Foreign-key descriptors: PASS — county, tract, and demographic relationships target the corresponding global dimension string primary keys; no school/composite-school relationship applies.
- Schema hash/version consistency: PASS — version 1.0.0. Recomputing the hash from the contract properties and independently from current `_atlas.column_declarations()` gives `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e` in both cases, identical to the emitted hash. Authored names, logical/physical types, required flags, and enums match the contract.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; timestamp `2026-10-28T13:24:26.096103+00:00`, later than manifest `generated_at: 2026-10-28T13:23:23.587498+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — stored report has 22 passes, 0 failures, 0 warnings, including every named check. Independently executed all 12 literal contract SQL queries against current Parquet in an in-memory DuckDB connection: all assertions pass; non-empty count is 23,040 and every violation count is 0.
- Validator warnings explained: N/A — none. Null-rate increase at the race-era transition reflects additional mostly suppressed groups, verified cell by cell against bronze, rather than a renamed-column error.
- §15b quality-check coverage (cross-column invariants authored): PASS — eight authored checks enforce place coverage, always-NULL tracts, allowed window years, race-era composition, overall publication, nested publication by race and sex, and decimal precision. Four emitted checks cover non-empty output, categorical membership, and non-negative rates. No component-sum invariant applies: independently standardized/smoothed rates are not additive, and state totals are published source observations.

## Manifest Verification

- Files processed coverage: PASS — all seven CSVs match manifest filename, year, era, row count, and complete header. All seven metadata JSONs are checked by the shared reader and represented by the manifest's `windows` notes. Provenance/profiling Markdown is documentation, not additional source rows.
- Categorical and recode coverage: PASS — actual bronze distinct values equal `bronze_values_seen`; all ten observed race labels and all three sex labels are mapped explicitly and correctly. Both `unmapped_count` values are 0; no fallback value appears.
- Row-count reconciliation: PASS — actual bronze = manifest bronze = manifest gold = actual gold = 23,040. Every year's expansion factor is exactly 1.0; no filtering or deduplication loss. No `read_loss` events are present, and the in-memory shared reader records no read loss either.
- Metric stats sanity: PASS — each year's non-null count, null count, minimum, maximum, and mean agree with Parquet (means within the manifest's four-decimal rounding). Overall range is 3.3–1,813.6, with 11,799 published rates and 11,241 NULL rates; no NaN, infinity, negative rate, or published zero was found.

### Complete bronze-to-gold ledger

CSV filenames below are relative to `data/bronze/health/cdc_atlas/heart_disease_mortality/`. State/county counts are identical before and after transformation; NULL counts combine both levels.

| CSV | CDC center year | Gold end year | Bronze/read rows | State rows | County rows | NULL rates | Gold rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `heart_disease_2015_2017_mfvi-hkb9.csv` | 2016 | 2017 | 2,880 | 18 | 2,862 | 1,243 | 2,880 |
| `heart_disease_2016_2018_6x7h-usvx.csv` | 2017 | 2018 | 2,880 | 18 | 2,862 | 1,233 | 2,880 |
| `heart_disease_2017_2019_s6p7-fvbw.csv` | 2018 | 2019 | 2,880 | 18 | 2,862 | 1,225 | 2,880 |
| `heart_disease_2018_2020_jiwm-ppbh.csv` | 2019 | 2020 | 2,880 | 18 | 2,862 | 1,211 | 2,880 |
| `heart_disease_2019_2021_55yu-xksw.csv` | 2020 | 2021 | 3,840 | 24 | 3,816 | 2,134 | 3,840 |
| `heart_disease_2021_2023_th8y-thx5.csv` | 2022 | 2023 | 3,840 | 24 | 3,816 | 2,100 | 3,840 |
| `heart_disease_2022_2024_mri7-5jtw.csv` | 2023 | 2024 | 3,840 | 24 | 3,816 | 2,095 | 3,840 |
| **Total** | | | **23,040** | **144** | **22,896** | **11,241** | **23,040** |

For each of the first four windows, six race values × three sexes give 18 cells, each with one state and 159 counties. For each later window, eight race values × three sexes give 24 such cells. Independently grouped source and gold both contain exactly 160 places per year/race/sex cell. Every source natural key is unique.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all seven windows supply one distinct gold year; metadata titles, descriptions, ICD-10 pins, and center-year values pass the current reader. The extra `geocoded_column` in 2015–2017 and `georeference` in 2019–2021 are centroids, correctly excluded. No source year is collapsed into another window.
- Filter accounting: PASS — `_atlas.read_window()` filters `locationabbr == 'GA'`; independently checked all 23,040 rows, with 0 outside Georgia and 0 NULL abbreviations. Thus 23,040 -> 23,040. There is no actual excluded row to trace; suppressed rows remain observations. The separate trends product is intentionally outside this topic, as the domain catalog and transform explain.
- Join accounting: PASS — the only implementation join checks FIPS/name consistency; it does not enrich, filter, or multiply the fact frame. Its left side has 160 distinct source FIPS/name pairs. Right side has 159 dimension counties plus Georgia, 160 unique keys. Left join returns 160 rows, with 0 unmatched keys, 0 name mismatches, and 0 unused right-side keys. All 159 fact county FKs and nine demographic FKs resolve; corresponding dimension keys are unique. No populated tract FK exists.
- Deduplication accounting: PASS — 0 duplicate source keys, 0 duplicate normalized keys, and 0 duplicate final keys. The collision guard precedes deduplication. The documented rate-descending tie-break never fires. Separating state and county keys preserves all 144 state and 22,896 county observations; geography nulling changes keys on state rows without collapsing observations.
- Aggregation/unpivot accounting: N/A — source is already long; there is no aggregation, unpivot, derived state rate, or collapsed-row formula to recompute. Concatenation contributes 4 × 2,880 + 3 × 3,840 = 23,040, with no cross-file key overlap. The independent full-table comparison and in-memory implementation replay both confirm unchanged values.

### Exhaustive categorical review

| Bronze race/ethnicity label | Gold demographic | Disposition |
| --- | --- | --- |
| Overall | `all` | Preserved total |
| White | `white` | Preserved group |
| Black | `black` | Preserved group |
| Hispanic | `hispanic` | Preserved group |
| American Indian and Alaskan Native | `native_american` | Earlier-era wording |
| American Indian or Alaska Native | `native_american` | Later-era wording |
| Asian and Pacific Islander | `asian_pacific_islander` | Combined group, years 2017–2020 only |
| Asian | `asian` | Split group, years 2021/2023/2024 only |
| Native Hawaiian or Other Pacific Islander | `pacific_islander` | Split group, years 2021/2023/2024 only |
| More than one race | `multiracial` | Later-era group |

Sex maps exactly as `Overall -> all`, `Male -> male`, `Female -> female`, remaining crossed with race. The two AIAN wordings occur in different years, creating no within-key collision. Race keys are obtained through the shared `DEMOGRAPHIC_ALIASES`, with source-specific wording pinned in `_atlas.RACE_LABELS`; strict replacements provide no permissive default.

### Field-level lineage and exclusions

| Gold column / excluded source fields | Lineage or reason |
| --- | --- |
| `year` | Pinned filename/metadata window end, checked against source center year; independently reproduced as `int(bronze.year) + 1` for every row. |
| `county_fips` | `locationid` preserved as a string for counties; source state code `13` becomes NULL under shared health geography rules. |
| `tract_geoid` | Documented typed NULL: no tract observations exist. |
| `demographic` | `stratification2`, exact era-specific alias map above. |
| `sex` | `stratification1`, exact three-value map above. |
| `age_adjusted_death_rate_per_100k` | `data_value` cast to Float64 without rescaling; empty source cells remain NULL. |
| `locationdesc` | Checked against counties dimension, then excluded as a dimension attribute. |
| `geographiclevel` | Selects state/county output file, then omitted. |
| `data_value_type` | Checked per level: unsmoothed state vs spatially smoothed county; preserved in contract meaning rather than a redundant fact column. |
| `data_value_footnote_symbol`, `data_value_footnote` | Exactly `~` / `Insufficient Data` on all empty rates and absent on published rates; NULL meaning carries their interpretation. |
| `locationabbr`, `datasource`, `class`, `topic`, `topicid`, `data_value_unit`, `stratificationcategory1`, `stratificationcategory2` | Verified source constants/geographic scope; no additional metric or breakdown omitted. |
| `y_lat`, `x_lon`, `geocoded_column`, `georeference` | Centroid/point attributes, appropriately absent from fact tables. |

## Reconciliation Checks

- Artifact freshness: PASS — topic transform mtime `13:22:32.871541Z`, shared reader mtime `13:23:20.122238Z`, manifest `13:23:23.587498Z`, contract mtime `13:23:23.670215Z`, validation `13:24:26.096103Z`, all on 2026-10-28. All bronze checksum comparisons pass; no unexplained or stale Parquet partition exists.
- Contract freshness: PASS — current authored schema, emitted contract, and actual Parquet agree; no legacy metadata dependency. Both implementation replay and schema-hash recomputation match current artifacts.
- Year coverage: PASS — exactly 2017, 2018, 2019, 2020, 2021, 2023, 2024. The missing 2022 label corresponds to the absent 2020–2022 source window, explicitly documented rather than synthesized.
- Row preservation: PASS — every source key and rate reconciles, including 11,241 withheld cells; no fabricated default or silent dropped category.
- Column coverage: PASS — every classified fact key/metric survives under the documented name and role; all other fields have explicit dispositions above.
- Recode accuracy: PASS — complete race/sex and geography-level inventories checked, with no unmatched/default mapping. No source categorical NULL requires preservation in this input.
- Asian-family demographic recodes (§5b): PASS — earlier combined label maps to the combined key; later Asian and NHPI labels map separately. No count-sum test applies to age-adjusted rates.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — no year/geography/sex contains combined and split Asian-family groups together; no synthetic race rollup is created. Sex remains its own crossed axis. CDC's current heart-disease map labels explicitly identify Black and White as non-Hispanic; the same publisher's trends metadata also identifies non-Hispanic AIAN/API groups, supporting the documented race/ethnicity interpretation. See source context below.
- Demographic collision aggregation before dedup (§5): N/A — no colliding observations after mapping; wording variants occur in separate windows. Rates are not combined to manufacture a shared race series.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual six-column order matches every contract property.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only prescribed health keys, demographic, sex, and rate are stored. County FIPS is the intended geography FK, not an excluded dimension attribute.
- Canonical column vocabulary (§16): PASS — rate name matches the health age-adjusted rate convention and includes its per-100k scale; no forbidden alias or percentage suffix.
- Shared categorical utilities applied (§10a — grade/subject normalizers): N/A — neither column exists. Demographic values use shared aliases through the strict, reviewed atlas map.
- Tidy long format (§9): PASS — race and sex are row axes; no category/year appears as a metric column.
- FK keys present in dimension tables (§13): PASS — 159/159 counties and 9/9 demographics resolve, with unique dimension keys; tract is entirely NULL. Education keys do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — FK roles, independent sex filter, totals on both axes, non-null value coverage, and key-metric pointer match the physical table. Window/year and smoothing caveats are explicit.
- Standards compliance (remaining §1–§16): PASS for current data accuracy — correctly typed natural keys, no names, no additional disclosure masking beyond publisher suppression, no impossible preserved rates, no percentage rescaling, and no unrecorded read loss. `validate_output` and null-spike checking precede export, and generic validation follows contract emission.

## Spot Checks

CSV line numbers below include the header as line 1. All records are preserved observations with keys recoded as described. The shared implementation paths start at `_atlas.py:644` (`read_window`), `_atlas.py:771` (`_map_categoricals`), and `_atlas.py:788` (`to_gold`), invoked by `transform.py:240–241`; state nulling occurs in `to_gold()`.

### Check 1

- Bronze: `heart_disease_2015_2017_mfvi-hkb9.csv:1213`, Fulton County `13121`, center year 2016, sex `Overall`, race `Asian and Pacific Islander`, `data_value = 120`.
- Transform path: pin 2015–2017 to gold 2017; combined-race mapping; preserve county code and numeric rate.
- Gold: `year=2017/counties.parquet`, `(2017, 13121, NULL, asian_pacific_islander, all)`, rate 120.0.
- Result: MATCH — combined group retained rather than mislabeled Asian-only.

### Check 2

- Bronze: `heart_disease_2022_2024_mri7-5jtw.csv:3691`, Cobb County `13067`, center year 2023, `Female`, `More than one race`, rate `3.3`.
- Transform path: end year 2024; `Female -> female`, `More than one race -> multiracial`; preserve the finite, non-negative source extreme.
- Gold: `year=2024/counties.parquet`, `(2024, 13067, NULL, multiracial, female)`, rate 3.3, the global minimum.
- Result: MATCH — no unjustified masking, scaling, or row removal.

### Check 3

- Bronze: `heart_disease_2019_2021_55yu-xksw.csv:1146`, Clinch County `13065`, center year 2020, `Male`, `Black`, rate `1813.6`.
- Transform path: end year 2021; male/black maps; preserve the published rate per 100,000.
- Gold: `year=2021/counties.parquet`, `(2021, 13065, NULL, black, male)`, rate 1813.6, the global maximum.
- Result: MATCH — natural rate scale and extreme-but-possible value preserved.

### Check 4

- Bronze: `heart_disease_2022_2024_mri7-5jtw.csv:3300`, Rabun County `13241`, center year 2023, `Female`, `Native Hawaiian or Other Pacific Islander`, empty rate, `~` / `Insufficient Data`.
- Transform path: `_parse_rate()` verifies the suppression/value pattern; split NHPI mapping; no missing-value fill.
- Gold: `year=2024/counties.parquet`, `(2024, 13241, NULL, pacific_islander, female)`, rate NULL.
- Result: MATCH — the suppressed cell survives as a row, not a zero or omitted group.

### Check 5

- Bronze: `heart_disease_2022_2024_mri7-5jtw.csv:3818`, Georgia state `13`, center year 2023, `Overall` / `Overall`, unsmoothed rate `346.4`.
- Transform path: end year 2024; map both totals to `all`; shared geography nulling clears the state county code; export selects `states.parquet`.
- Gold: `year=2024/states.parquet`, `(2024, NULL, NULL, all, all)`, rate 346.4.
- Result: MATCH — the source state statistic is preserved directly, without a county rollup.

### Check 6

- Bronze: Georgia `Overall` / `Overall` rows in all seven CSVs: lines 1540, 2864, 2864, 2864, 3818, 3818, 3818 respectively in chronological window order; rates 344.7, 341.7, 339.6, 345.0, 357.2, 358.8, 346.4.
- Transform path: source window pins produce end years 2017, 2018, 2019, 2020, 2021, 2023, 2024; totals map to `all`; state geography becomes NULL.
- Gold: all seven `states.parquet` files contain the corresponding `(year, NULL, NULL, all, all)` observation with the exact rate above.
- Result: MATCH — every release and both race eras traced, including the extra-point-column eras and the intentional year gap.

## Needs Follow-up

- Before serving this unapproved topic, complete the existing pooled-health-window handling prerequisite in `src/etl/health/CLAUDE.md` (Year semantics). `transform.py:32–44` explicitly acknowledges it. This is a serving-layer prerequisite, not a bronze-to-gold transformation defect; the contract already explains each three-year window and its dependence on adjacent windows.

## Notes

- Only this report was written. Bronze, gold, transform/helper code, contracts, and stored validation were left untouched. Existing uncommitted work was present before the audit.
- The independent comparison proves preservation of CDC's published estimates, not reconstruction of CDC's underlying deaths, age standardization, or spatial model; the files publish neither denominators nor intervals. No collapsed-row formula exists in this transform.
- Source interpretation was checked against [CDC's statistical methods](https://www.cdc.gov/heart-disease-stroke-atlas/statistical-methods/index.html), which identifies the 2000 population standard and Local Empirical Bayes county smoothing. State/county smoothing differences are also explicit in every actual CSV's `data_value_type` and metadata description.
- [CDC's heart disease map descriptions](https://www.cdc.gov/heart-disease-and-stroke-data/quick-maps/heart-disease-and-stroke-maps-text.html) independently support the current Black/White non-Hispanic interpretation; the earlier same-publisher trends metadata supplies additional race/ethnicity context. That separate annual model and its 2010 age standard are not mixed into this topic.
- The profiling Markdown's statement that AIAN/NHPI are always suppressed is too broad: actual bronze and gold include published AIAN values and three state NHPI values. The transform derives and describes this coverage from actual rows; the stale profiling generalization was not treated as grounds to remove valid source observations.
- No review early-stop condition was triggered. All source files, all output files, both demographic eras, all recodes, all current natural keys, all rates, and all contract SQL checks were examined.
