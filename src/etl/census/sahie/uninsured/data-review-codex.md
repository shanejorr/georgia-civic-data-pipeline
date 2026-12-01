# Data Review: uninsured

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 239,318 retained observations and all 1,914,544 metric cells match an independent reconstruction from bronze; the 6,652 excluded observations, categorical mappings, contract, and runtime provenance reconcile without unexplained loss or duplication.

## Summary

- Review date: 2026-10-28 (UTC)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 38 bronze SHA-256 checksums match the profiling inventory; all 38 manifest file entries match the actual headers, row counts, years, and category-era signatures. The transform predates the manifest and contract, and passing validation follows both.
- Method: Read every bronze JSON file and every gold Parquet file. Independently constructed the expected keys, categories, types, and eight metrics from raw source columns, without invoking the transform's row-conversion functions; compared every column after sorting by the complete natural key. No mismatches.
- Output: 232,140 county observations and 7,178 state observations, 2008–2024. The only exclusions are the explicitly documented 2006–2007 CPS-based series.
- Independence: No prior review report was read. Only this report was written; the transform, contract, validator, bronze, and gold were not changed or regenerated.

## Files Reviewed

- Transform: `src/etl/census/sahie/uninsured/transform.py` (1,525 lines).
- Contract: `contracts/census/uninsured.odcs.yaml` (`census.uninsured`, ODCS v3.2.0, version `1.0.0`).
- Bronze files: Every `data/bronze/census/sahie/uninsured/sahie_{year}_{counties|states}.json`, 2006–2024: 38 files, 93,861,261 bytes, 245,970 data rows. Also read `bronze-data-structure.md` and `_provenance.md` in that directory.
- Gold files: Every `data/gold/census/uninsured/year={year}/{counties|states}.parquet`, 2008–2024: 34 files, with no unexpected Parquet files or partitions.
- Manifest: `data/gold/census/uninsured/_transform_manifest.json`.
- Validation report: `data/gold/census/uninsured/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `data/gold/_dimensions/demographics.parquet`, and the counties, demographics, tracts, and education districts dimension contracts.
- Supporting code: `src/etl/census/sahie/uninsured/download.py`, `src/etl/census/_readers.py`, relevant shared transformer, metadata, contract-emitter, contract-reader, demographic, vocabulary, and generic-validator code.
- Supporting docs: Root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` H1, and the cleaning standards/checklist and bronze/transform/review/fix/pipeline skill instructions.
- External corroboration: The [Census SAHIE FAQ](https://www.census.gov/programs-surveys/sahie/about/faq.html) supports restricting year-to-year comparisons to years after 2007 because of the methodological change. This agrees with the local source catalog and explicit exclusion rule.

## Contract Verification

- Schema/parquet column match: PASS — all 34 Parquet schemas match all 16 contract properties, in order, with identical types. The current in-code declaration independently projects to the same property names, logical/physical types, required flags, descriptions, and enums.
- Column roles and grain: PASS — `year` Int32; three string geography FKs; string `demographic` FK; three string topic categoricals; two Float64 proportions; six Int64 count/MOE metrics. Grain is `year, county_fips, district_code, tract_geoid, demographic, sex, age_bracket, income_to_poverty`; all eight PK positions agree. There are zero duplicate full-grain tuples.
- Metric units and derived quality checks: PASS — `uninsured_rate` and its MOE use `proportion`; the remaining six metrics use `count`. `uninsured_rate` is the sole key metric; `num_uninsured` and `num_population` are its numerator and denominator. Range checks are present for all eight metrics. Every one of the 33 contract quality entries has `type: sql`.
- Categorical enums: PASS — all 24 source code/label pairs across four axes were inspected. Each manifest map matches the source meaning, and the produced values match both actual gold and contract enums. All value-coverage first/last years and row counts were independently checked against gold.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning, local/S3 locations, `census/uninsured/year={year}/{detail}.parquet`, available years 2008–2024, and no year gaps all match disk. State rows have three NULL geography keys; county rows populate only `county_fips`.
- Foreign-key descriptors: PASS — descriptors target the correct natural PKs in counties, demographics, education districts, and tracts. The latter two fact columns are entirely NULL. No school/composite-school FK applies.
- Schema hash/version consistency: PASS — version `1.0.0`; hash recomputed from both the current authored schema and the emitted contract is `1d8825bcb02efb02f19cbff7ac9ac8250d3d1e4e3bd0d06c39aa430899ffeb3f`.
- Served semantics: PASS — the contract identifies the under-65, annual, model-based universe; keeps the published rate authoritative; documents early rate/count discrepancies and controlled population MOEs; and declares overlapping age/income axes `non_additive`. Race and sex remain separate axes. There is no pooled-ACS-period claim.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; timestamp `2026-10-28T04:01:11.871905+00:00`, later than manifest generation `2026-10-28T03:59:59.464887+00:00` and contract emission at approximately `03:59:59` UTC. The transform's mtime is `03:59:47` UTC.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing check results, zero failures, zero warnings. `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql` (33 SQL checks), `foreign_keys`, and `canonical_vocabulary` all pass.
- Validator warnings explained: N/A — no warnings, including no null-rate-spike or tidy-format warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — 20 authored checks cover the rate/count relationship with era-specific tolerances, published precision, insured/uninsured components, subset bounds, controlled/positive margins, non-NULL metrics, sex and race partitions, county/state reconciliation, age/income nesting, the 138–400% difference, structural restrictions, county-cell completeness, and always-NULL district/tract keys. Thirteen emitter-derived checks add non-empty, enum, and metric-range guards.
- The generic validator implementation and transform's final `run_topic_validation(GOLD_DIR)` call were inspected. The saved report was read without rewriting it.

## Manifest Verification

- Files processed coverage: PASS — 38 unique files, matching the entire non-Markdown bronze inventory. There is one consistent column signature per level (34 state columns, 35 county columns). Actual `YEAR`, `time`, filename year, Georgia state code, GEOCAT, GEOID, and all 159 county identities reconcile in every file.
- Categorical and recode coverage: PASS — 8 race, 3 sex, 7 age, and 6 income entries; all `unmapped_count` values are zero. Actual distinct source values and labels match the manifest and downloader pins; there is no default/fallback category.
- Row-count reconciliation: PASS — 245,970 bronze minus 6,652 explicitly filtered = 239,318 gold. Every retained year has expansion factor 1.0. Per-year counts match actual files exactly, including years with no gold by design.
- Metric stats sanity: PASS — recomputed all 136 metric/year summaries from final gold; non-null counts, null counts, null percentages, minima, maxima, and rounded means all match. The rate/count and county/state diagnostic notes also reproduce for all 17 served years.
- Read-loss accounting: PASS — every JSON data row has the expected width; raw and parsed row counts agree for all files. No read-loss event requires acknowledgment. No masking or reclassification event is needed for the current source values.
- Dropped-column proof: PASS — independently checked every retained row: five families' lower/upper bounds equal estimate minus/plus MOE; `PCTIC_PT = 100 - PCTUI_PT`; and `PCTIC_MOE = PCTUI_MOE`. Zero violations.

### Complete categorical audit

Each mapping below agrees across actual bronze labels, transform maps, manifest, contract, and actual gold.

| Source axis/code | Source meaning | Gold value |
| --- | --- | --- |
| RACECAT 0 | All races | `all` |
| RACECAT 1 | White alone, not Hispanic or Latino | `white` |
| RACECAT 2 | Black or African American alone, not Hispanic or Latino | `black` |
| RACECAT 3 | Hispanic or Latino, any race | `hispanic` |
| RACECAT 4 | American Indian and Alaska Native alone, not Hispanic or Latino | `native_american` |
| RACECAT 5 | Asian alone, not Hispanic or Latino | `asian` |
| RACECAT 6 | Native Hawaiian and Other Pacific Islander alone, not Hispanic or Latino | `pacific_islander` |
| RACECAT 7 | Two or more races, not Hispanic or Latino | `multiracial` |
| SEXCAT 0 | Both sexes | `all` |
| SEXCAT 1 | Male only | `male` |
| SEXCAT 2 | Female only | `female` |
| AGECAT 0 | Under 65 years: this topic's universe total | `all` |
| AGECAT 1 | 18–64 years | `18_64` |
| AGECAT 2 | 40–64 years | `40_64` |
| AGECAT 3 | 50–64 years | `50_64` |
| AGECAT 4 | Under 19 years | `under_19` |
| AGECAT 5 | 21–64 years | `21_64` |
| AGECAT 6 | 21–29 years | `21_29` |
| IPRCAT 0 | All incomes | `all` |
| IPRCAT 1 | At or below 200% of poverty | `at_or_below_200_pct` |
| IPRCAT 2 | At or below 250% of poverty | `at_or_below_250_pct` |
| IPRCAT 3 | At or below 138% of poverty | `at_or_below_138_pct` |
| IPRCAT 4 | At or below 400% of poverty | `at_or_below_400_pct` |
| IPRCAT 5 | 138–400% of poverty | `138_to_400_pct` |

### Metric ranges in actual gold

| Metric | Minimum | Maximum | NULLs |
| --- | ---: | ---: | ---: |
| `uninsured_rate` | 0.026 | 0.829 | 0 |
| `uninsured_rate_moe` | 0.003 | 0.165 | 0 |
| `num_uninsured` | 3 | 1,848,505 | 0 |
| `num_uninsured_moe` | 1 | 30,380 | 0 |
| `num_population` | 17 | 9,088,938 | 0 |
| `num_population_moe` | 0 | 30,874 | 0 |
| `num_insured` | 12 | 7,818,538 | 0 |
| `num_insured_moe` | 3 | 33,702 | 0 |

The 41,138 zero population MOEs occur exactly on the 41,138 all-income rows. They remain published zeros; every income-range population MOE is positive. All other metrics are strictly positive. Exhaustive cell comparison includes each metric's minimum and maximum observations.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the following ledger accounts for both files in every source year. Markdown documents are the only non-data bronze files and are intentionally not ingested.
- Filter accounting: PASS — `transform_file()` at lines 1281–1301 removes all 3,326 rows in each of 2006 and 2007, logging and recording `cps_based_series_not_comparable`. No retained-year row is filtered.
- Join accounting: PASS — no join enriches or filters fact output. The diagnostic join in `note_county_sums()` at lines 1346–1373 joins 1,460 unique county-group keys to 7,178 unique state keys: 1:1 on matching keys, 1,460 joined rows, zero unmatched county groups, and no multiplication. The 5,718 state-only keys are expected: 5,688 race-specific cells plus 30 all-race 50–64 cells in 2008–2009, before that county age band exists. Each county group contains exactly 159 rows.
- Dimension join accounting: PASS — county dimension has 159 unique, non-NULL keys; demographics has 57. All 159 populated county keys and all 8 demographic keys match. Separate left joins with `validate='m:1'` retain exactly 239,318 rows each, with zero unmatched populated keys. The 7,178 NULL county FKs are state observations. District and tract FKs are NULL on all 239,318 rows.
- Deduplication accounting: PASS — zero duplicate source natural keys across all files, zero canonical-key collisions, and zero duplicate gold keys. Per-level dedup uses the complete category grain, with `num_population` as its explicit tie-break and a hard error if any row is removed (lines 1482–1491). No winner selection or demographic collision aggregation occurs.
- Aggregation/unpivot accounting: N/A — bronze is already long. No source rows collapse, expand, or synthesize aggregates. State rows are published source observations, not sums generated by the transform. Formula-level checks of published partitions and dropped redundant fields are nevertheless included below.

### File/year ledger

For every year, the bronze columns describe `sahie_{year}_counties.json` and `sahie_{year}_states.json`; the gold columns describe the corresponding year-partitioned Parquet files.

| Year | Bronze county | Bronze state | Explicitly filtered | Gold county | Gold state |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2006 | 3,180 | 146 | 3,326 | 0 | 0 |
| 2007 | 3,180 | 146 | 3,326 | 0 | 0 |
| 2008 | 7,950 | 245 | 0 | 7,950 | 245 |
| 2009 | 7,950 | 245 | 0 | 7,950 | 245 |
| 2010 | 10,335 | 245 | 0 | 10,335 | 245 |
| 2011 | 10,335 | 245 | 0 | 10,335 | 245 |
| 2012 | 12,402 | 294 | 0 | 12,402 | 294 |
| 2013 | 12,402 | 294 | 0 | 12,402 | 294 |
| 2014 | 15,264 | 366 | 0 | 15,264 | 366 |
| 2015 | 15,264 | 366 | 0 | 15,264 | 366 |
| 2016 | 15,264 | 366 | 0 | 15,264 | 366 |
| 2017 | 15,264 | 366 | 0 | 15,264 | 366 |
| 2018 | 15,264 | 366 | 0 | 15,264 | 366 |
| 2019 | 15,264 | 366 | 0 | 15,264 | 366 |
| 2020 | 15,264 | 366 | 0 | 15,264 | 366 |
| 2021 | 15,264 | 726 | 0 | 15,264 | 726 |
| 2022 | 15,264 | 726 | 0 | 15,264 | 726 |
| 2023 | 15,264 | 726 | 0 | 15,264 | 726 |
| 2024 | 18,126 | 870 | 0 | 18,126 | 870 |
| **Total** | **238,500** | **7,470** | **6,652** | **232,140** | **7,178** |

For all 34 retained source files, independently enumerated the expected Cartesian product of observed geography, age, income, sex, and race values, restricting under-19 cells to both sexes/all races. Every expected combination exists exactly once. The county cells per county are 50 in 2008–2009, 65 in 2010–2011, 78 in 2012–2013, 96 in 2014–2023, and 114 in 2024. State cell counts are 245, 294, 366, 726, and 870 at the corresponding category changes. Thus each major category/detail/year slice is reconciled, beyond the file-level totals.

### Transformation-stage ledger

| Stage | Rows out | Change/disposition |
| --- | ---: | --- |
| Read 38 JSON arrays, remove their one header row each | 245,970 | Zero malformed-width rows; no read loss |
| Exclude CPS-based 2006–2007 files | 239,318 | 6,652 explicitly recorded exclusions |
| Strict metric casts and redundant-field checks | 239,318 | No cast failures, new NULLs, or filtering |
| Four exact category maps and typed column selection | 239,318 | No fallback, collision, expansion, or loss |
| Harmonize and concatenate 34 retained file frames | 239,318 | Same ordered schema in every frame |
| Collision guard and per-level dedup | 239,318 | Zero duplicates removed |
| Shared geography nulling | 239,318 | State keys and unused district/tract keys NULL as required |
| Diagnostic notes, validation preparation, manifest stats | 239,318 | No fact mutation |
| Export by 17 years × 2 detail levels | 239,318 | 34 non-empty files; 16 columns each |

## Reconciliation Checks

- Artifact freshness: PASS — checksums, source/manifest inventories, current gold inventory, timestamps, and exhaustive values agree.
- Contract freshness: PASS — current declaration and emitted property shape/hash agree with every current Parquet schema; no legacy metadata artifact is used.
- Year coverage: PASS — actual `YEAR` and `time` match filenames on all rows; 2008–2024 are preserved, 2006–2007 intentionally excluded. State and county files never cross years.
- Row preservation: PASS — every retained source key has exactly one gold row with all expected values, and gold contains no extra keys.
- Column coverage: PASS — every fact key, metric, and categorical has the lineage below; all exclusions have a verified reason.
- Recode accuracy: PASS — all 24 mappings reviewed exhaustively; no source label is collapsed into a different meaning.
- Asian-family demographic recodes (§5b): PASS — RACECAT 5 explicitly names Asian alone and 6 explicitly names NHPI alone. Both exist from 2021; neither exists before 2021. No combined Asian/Pacific Islander row is fabricated.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic is any race; all six other specific groups are explicitly not Hispanic. The seven published race groups sum to the total from 2021, and there is no combined/split collision. Sex is a separate categorical with male/female partition semantics.
- Demographic collision aggregation before dedup (§5): N/A — one-to-one pinned source-code mappings; zero collisions and zero dedup removals.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified on every Parquet file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — NAME, raw GEOID, GEOCAT, API geography echoes, and label columns are absent. The allowed `county_fips` is the county natural FK; `tract_geoid` is the domain's required, NULL FK.
- Canonical column vocabulary (§16): PASS — descriptive snake_case, `num_*` counts and `uninsured_rate` without redundant `_pct`; vocabulary validator passes.
- Shared categorical utilities applied (§10a): N/A — no grade or subject columns. Census-specific pinned race codes are checked against `CANONICAL_DEMOGRAPHICS`, consistent with the domain's code-mapping convention.
- Tidy long format (§9): PASS — sex, race, age, and income levels remain rows, never category-specific metric columns.
- FK keys present in dimension tables (§13): PASS — all 159 counties and 8 demographic keys match unique dimension keys; no populated district, tract, or school keys need resolution.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — four total-bearing breakdown axes, correct headline/components, coherent category coverage and dependency notes, and overlap declarations for age/income. This topic is still unapproved in `topic-status.yaml`; this audit does not change its serving status.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — one health-insurance measure family; correct types/scale and geography nulling; zero suppression markers, impossible metric values, or unexplained NULLs; manifest computed after dedup; shared pre-export checks and final generic validation are present. Strict numeric casts are appropriate for this observed, fully numeric source and do not silently null valid cells.

### Field-level lineage and exclusions

| Bronze field or documented constant | Gold disposition | Verification |
| --- | --- | --- |
| YEAR; matching filename year and `time` | `year` | Int32; all three representations agree on every row |
| County GEOID; matching `state + county` | `county_fips` | String FIPS; equals source GEOID at county level; NULL at state level |
| No district/tract source geography | `district_code`, `tract_geoid` | Explicit string NULL constants, documented in contract |
| RACECAT | `demographic` | All 8 code/label mappings shown above |
| SEXCAT | `sex` | All 3 mappings shown above |
| AGECAT | `age_bracket` | All 7 mappings, including under-65 total, shown above |
| IPRCAT | `income_to_poverty` | All 6 mappings shown above |
| PCTUI_PT, PCTUI_MOE | `uninsured_rate`, `uninsured_rate_moe` | Divide by 100; source has a 0.1-percentage-point grid, so rounding to 3 proportion decimals loses no published precision |
| NUI_PT, NUI_MOE | `num_uninsured`, `num_uninsured_moe` | Exact Int64 copies |
| NIPR_PT, NIPR_MOE | `num_population`, `num_population_moe` | Exact Int64 copies, including controlled zero margins |
| NIC_PT, NIC_MOE | `num_insured`, `num_insured_moe` | Exact Int64 copies; insured margin is not replaced with uninsured margin |
| Five families' LB90/UB90 | Excluded as redundant | Every retained bound equals estimate ∓ MOE |
| PCTIC_PT, PCTIC_MOE | Excluded as redundant | Exactly 100 − PCTUI_PT and the same percent MOE on every retained row |
| NAME | Excluded dimension attribute | No name-based lookup or join changes fact identity |
| Four `*_DESC` fields | Excluded code labels | Every observed code/label pair checked against pinned meanings |
| GEOCAT and file level | Output filename | 040 → states, 050 → counties; no detail-level column in Parquet |
| `time`, `state`, `county`, state GEOID | Excluded redundant geography/year echoes | Verified against retained year/FIPS and documented state geography |

## Spot Checks

Source row numbers below are 1-based data-row positions, excluding the JSON header. Bronze filenames are under `data/bronze/census/sahie/uninsured/`; gold filenames are under `data/gold/census/uninsured/`. All eight metrics for every listed retained row were checked; selected values are quoted for readability.

### Check 1: Earliest retained state total and zero population MOE

- Bronze: `sahie_2008_states.json`, row 1, GEOID `13000`, all four category codes 0. PCTUI `20.1 ± 0.3`; NUI `1,700,333 ± 25,793`; NIPR `8,455,594 ± 0`; NIC `6,755,261 ± 25,793`.
- Transform path: `check_identity()` line 1111; `map_categories()` line 1239; `to_gold()` lines 1257–1278.
- Gold: `year=2008/states.parquet`, all breakdowns `all`, all geography keys NULL; rate `0.201 ± 0.003`, counts and count margins unchanged.
- Result: MATCH — preserved source observation, correct scale and controlled zero margin.

### Check 2: County 50–64 coverage begins in 2010

- Bronze: `sahie_2010_counties.json`, row 53, Appling `13001`, AGECAT 3/IPRCAT 2/SEXCAT 1/RACECAT 0. PCTUI `33.9 ± 8.3`; NUI `265 ± 72`; NIPR `781 ± 72`; NIC `516 ± 75`.
- Transform path: Exact maps at lines 209–240 and `to_gold()` line 1257.
- Gold: `year=2010/counties.parquet`, `13001 / all / male / 50_64 / at_or_below_250_pct`; rate `0.339 ± 0.083`, all six count fields unchanged.
- Result: MATCH — preserved, including the distinct insured MOE of 75.

### Check 3: Published early rate/count discrepancy is preserved

- Bronze: `sahie_2011_counties.json`, row 4,019, Glascock `13125`, AGECAT 3/IPRCAT 3/SEXCAT 1/RACECAT 0. PCTUI `35.9 ± 10.7`; NUI `25 ± 9`; NIPR `68 ± 14`; NIC `44 ± 12`.
- Transform path: Published-percent selection at lines 1267–1271; source values are not recalculated from counts.
- Gold: `year=2011/counties.parquet`, `male / 50_64 / at_or_below_138_pct`; rate `0.359 ± 0.107`, counts `25, 68, 44` and margins `9, 14, 12`.
- Result: MATCH — `25 / 68 = 0.3676470588`, differing from the source rate by `0.0086470588`, and `25 + 44 = 68 + 1`. Both are source properties, explicitly tolerated/documented, rather than transform corrections or losses.

### Check 4: New 138–400% band in 2012

- Bronze: `sahie_2012_states.json`, row 144, AGECAT 1/IPRCAT 5/SEXCAT 2/RACECAT 3. PCTUI `44.7 ± 2.4`; NUI `45,708 ± 2,810`; NIPR `102,180 ± 2,865`; NIC `56,472 ± 2,924`.
- Transform path: IPRCAT 5, sex, age and Hispanic mappings at lines 209–240; `to_gold()` line 1257.
- Gold: `year=2012/states.parquet`, `hispanic / female / 18_64 / 138_to_400_pct`, rate `0.447 ± 0.024`, counts/margins unchanged.
- Result: MATCH — preserved as its own overlapping income band.

### Check 5: The 2013 arithmetic-era boundary

- Bronze: `sahie_2013_counties.json`, row 4,603, Fulton `13121`, all category codes 0. PCTUI `21.1 ± 0.9`; NUI `179,192 ± 7,776`; NIPR `850,683 ± 0`; NIC `671,491 ± 7,776`.
- Transform path: Same direct copying/scaling in `to_gold()` line 1257; the 2013 switch affects reconciliation tolerances, not values.
- Gold: `year=2013/counties.parquet`, `13121`, all breakdowns `all`, rate `0.211 ± 0.009`; counts/margins unchanged.
- Result: MATCH — no era-boundary scale or pairing change.

### Check 6: New 21–64 age band in 2014

- Bronze: `sahie_2014_counties.json`, row 94, Appling `13001`, AGECAT 5/IPRCAT 3/SEXCAT 2/RACECAT 0. PCTUI `42.7 ± 5.8`; NUI `685 ± 109`; NIPR `1,606 ± 125`; NIC `921 ± 115`.
- Transform path: AGECAT 5 and income mappings at lines 222–240; `to_gold()` line 1257.
- Gold: `year=2014/counties.parquet`, `female / 21_64 / at_or_below_138_pct`; rate `0.427 ± 0.058`, counts/margins unchanged.
- Result: MATCH — preserved without collapsing the overlapping 18–64 band.

### Check 7: Separate Asian and NHPI groups begin in 2021

- Bronze: `sahie_2021_states.json`, row 91, RACECAT 5, other codes 0: NIPR `409,220`, NUI `42,596`, PCTUI `10.4 ± 0.9`. Row 109, RACECAT 6, other codes 0: NIPR `6,356`, NUI `1,135`, PCTUI `17.9 ± 3.3`. Source labels explicitly distinguish Asian alone from NHPI alone, both not Hispanic.
- Transform path: `RACE_MAP` lines 209–218; exact mapping in `map_categories()` line 1239.
- Gold: `year=2021/states.parquet`, `asian` has population `409,220`, uninsured `42,596`, rate `0.104 ± 0.009`; `pacific_islander` has `6,356`, `1,135`, and `0.179 ± 0.033`.
- Result: MATCH — two distinct source observations; no combined rollup or demographic collision.

### Check 8: New 21–29 age band in the latest county file

- Bronze: `sahie_2024_counties.json`, row 114, Appling `13001`, AGECAT 6/IPRCAT 5/SEXCAT 2/RACECAT 0. PCTUI `21.4 ± 6.0`; NUI `110 ± 34`; NIPR `515 ± 64`; NIC `405 ± 59`.
- Transform path: AGECAT 6/IPRCAT 5 maps and `to_gold()` lines 1257–1278.
- Gold: `year=2024/counties.parquet`, `female / 21_29 / 138_to_400_pct`; rate `0.214 ± 0.060`; all count estimates and MOEs unchanged.
- Result: MATCH — preserved latest category, not routed into a broader age band.

### Check 9: Latest total and published-partition recomputations

- Bronze: `sahie_2024_states.json`, row 1, all codes 0: NIPR `9,088,938 ± 0`, NUI `1,270,400 ± 28,295`, NIC `7,818,538 ± 28,295`, PCTUI `14.0 ± 0.3`.
- Transform path: `to_gold()` lines 1257–1278 preserves the published state row; `note_county_sums()` line 1346 only diagnoses it.
- Gold: `year=2024/states.parquet`, all breakdowns `all`, rate `0.140 ± 0.003`, all counts and margins unchanged.
- Formula checks: The 159 county total rows sum to population `9,088,938`, uninsured `1,270,400`, and insured `7,818,538`, exactly the published state row. Male/female populations `4,465,686 + 4,623,252 = 9,088,938`; uninsured `670,824 + 599,576 = 1,270,400`. The seven race-specific population rows sum to `9,088,938`, and uninsured rows to `1,270,400`, with Asian and NHPI separate.
- Additional bronze/gold income-band check for this same state/age/sex/race group: population `5,447,871 - 1,712,685 = 3,735,186`, uninsured `1,016,741 - 386,985 = 629,756`, and insured `4,431,130 - 1,325,700 = 3,105,430`; these are exactly the published IPRCAT 5 values retained in gold.
- Result: MATCH — direct source aggregates and all three component formulas reconcile. No transform-derived collapsed-row case exists.

### Check 10: Negative disposition of an excluded CPS-era row

- Bronze: `sahie_2006_counties.json`, row 1, Appling `13001`, all codes 0: PCTUI `21.3 ± 3.2`, NUI `3,369`, NIPR `15,800`, NIC `12,431`.
- Transform path: `transform_file()` lines 1285–1295 reads/identifies the file, then records and logs the whole pre-2008 exclusion.
- Gold: No `year=2006` partition; the manifest records 3,326 excluded 2006 rows, including this observation. The same disposition holds for all 3,326 rows in 2007.
- Result: MATCH — intentionally filtered according to the project scope and documented methodological break.

## Notes

- All retained component discrepancies are source rounding: `num_uninsured + num_insured - num_population` is −1 on 6,385 rows, 0 on 226,540, and +1 on 6,393. All are preserved, and the contract enforces the one-person tolerance.
- Category availability differences are real: state 50–64 exists before county 50–64; the 138–400% band starts in 2012; 21–64 in 2014; four additional race groups in 2021; 21–29 in 2024. Contract coverage and source/gold rows agree.
- The structure document's state GEOID shorthand `13` is inaccurate for these JSON payloads: actual source state GEOID is `13000`, while the API `state` component is `13`. The transform explicitly validates `13000` and correctly emits NULL state geography; no transform fix is needed.
- This verdict covers the current local bronze-to-gold transformation and its contract/runtime artifacts. It does not approve or publish the topic.
