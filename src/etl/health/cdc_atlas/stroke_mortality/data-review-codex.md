# Data Review: stroke_mortality

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 23,040 source observations reconcile exactly to gold, including all keys, rates, seven published zeros, and 12,057 suppressed values. No transformation accuracy fixes are required.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 14 CSV/metadata checksums match the bronze profile; source inventory, manifest, contract, and all 14 Parquet files agree.
- Method: independently read every CSV with Python's CSV reader, derive expected keys using explicit source-label mappings and filename window ends, and compare every expected observation with actual Parquet rows. This comparison did not call the transform or reuse its mapping dictionaries.
- Outcome: 23,040 expected keys, 23,040 actual keys, zero missing keys, zero unexpected keys, zero metric mismatches, and zero duplicate keys. All 14 contract quality SQL checks were independently executed in memory and passed.

## Files Reviewed

- Transform: `src/etl/health/cdc_atlas/stroke_mortality/transform.py`
- Shared implementation: `src/etl/health/cdc_atlas/_atlas.py`; window identifiers also checked against `src/etl/health/cdc_atlas/download.py` and bronze metadata.
- Contract: `contracts/health/stroke_mortality.odcs.yaml`
- Bronze files: all seven CSVs listed in the ledger below, their seven corresponding `stroke_<start>_<end>_metadata_<id>.json` files, `data/bronze/health/cdc_atlas/stroke_mortality/bronze-data-structure.md`, and `_provenance.md`.
- Gold files: `data/gold/health/stroke_mortality/year={2017,2018,2019,2020,2021,2023,2024}/{counties,states}.parquet` — all 14 files inspected directly; no additional Parquet outputs found.
- Manifest: `data/gold/health/stroke_mortality/_transform_manifest.json`
- Validation report: `data/gold/health/stroke_mortality/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet`, `data/gold/_dimensions/demographics.parquet`, and corresponding global dimension contract descriptors; the tract FK has no populated values.
- Supporting source context: `data/bronze/health/cdc_atlas/heart_stroke_trends/heart_stroke_trends_2000_2019_metadata_7b9s-s8ck.json` for its explicitly non-Hispanic race labels; this different modeled series is not an input to the reviewed fact table.
- Supporting workflow/standards: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md` A3, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the cleaning standards/checklist, bronze profiling, transform, Claude review, fix-from-reviews, and full-pipeline skills. Relevant reader, transformer, metadata, contract-emitter, and validator implementation was inspected.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year`, `county_fips`, `tract_geoid`, `demographic`, `sex`, `age_adjusted_death_rate_per_100k`, in contract order. Physical types are Int32, String, String, String, String, Float64.
- Column roles and grain: PASS — roles are `year`, `fk_county`, `fk_tract`, `fk_demographic`, `categorical`, `metric`. Natural grain is `(year, county_fips, tract_geoid, demographic, sex)`; nullable geography keys correctly distinguish state from county rows. Year, demographic, and sex are populated throughout.
- Metric units and derived quality checks: PASS — exactly one key metric, `age_adjusted_death_rate_per_100k`, has `unit: rate_per_population` and the nonnegative SQL check. Source rates retain their per-100,000 scale. No fabricated event counts, population, metric components, or pooled-rate formula are declared.
- Categorical enums: PASS — demographic enum exactly matches all nine observed canonical values across the two eras; sex enum exactly matches `all`, `male`, `female`. Independently recomputed `value_coverage` matches both contract declarations, including exclusion of wholly suppressed groups from non-null metric coverage.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning, local gold server, `health/stroke_mortality/year={year}/{detail}.parquet`, available years and gap 2022 all agree with actual files. Topic/domain/subtopic identity is `health.stroke_mortality` / `health` / `cdc_atlas`.
- Foreign-key descriptors: PASS — county, tract, and demographic roles target the global counties, tracts, and demographics dimensions. County and demographic joins resolve completely; tract values are all NULL.
- Schema hash/version consistency: PASS — version `1.0.0`; independently reconstructed schema hash is `062c7ddac7ac4ea43dc3bd32cb435f4fc128677f7985bf436a1e35224ae72d9e`, identical to the contract. The authored column declarations and current Parquet shape agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T13:28:36.349194+00:00`; validation timestamp `2026-10-28T13:30:22.608585+00:00`; `passed: true`; 22 passes, zero failures, zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all recorded checks pass. Independently executing all 14 authored/derived SQL checks returned 23,040 for the positive nonempty assertion and zero violations for each remaining assertion; every check declares `type: sql`.
- Validator warnings explained: N/A — no warnings. The source's suppression increase at the first eight-group release is real: new Pacific Islander and mostly suppressed multiracial rows are present rather than lost.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover state/county grid cardinality, always-NULL tracts, pinned years, race-era exclusivity and sex coverage, overall publication, nested publication within place/sex/race, one-decimal precision, wholly withheld Native American/Pacific Islander rates, and the seven documented zero cells. No rate partition-sum or count-component formula applies to separately standardized, smoothed rates.

## Manifest Verification

- Files processed coverage: PASS — all seven CSV names, row counts, source column lists, end years, and race eras match `files_processed`. The seven JSON files provide checked metadata, not additional observations; their window facts appear in `notes.windows`.
- Categorical and recode coverage: PASS — all 10 distinct raw race labels and all three sex labels match `bronze_values_seen`; all produced values match actual gold and contract enums; both `unmapped_count` values are zero.
- Row-count reconciliation: PASS — manifest bronze = independently counted bronze = manifest gold = actual gold = 23,040; every year's expansion factor is 1.0 and filtered count is zero. Physical CSV data-line counts also equal parsed record counts; no read-loss events are present.
- Metric stats sanity: PASS — independently recomputed non-null/null counts, minima, maxima, and rounded means equal every per-year manifest statistic. Rates range from 0.0 to 406.8; all are finite, nonnegative source values. There are 10,983 published rates and 12,057 NULL rates, seven zeros, and 14 additional rates strictly between zero and five.

## Row and Join Accounting

CSV filenames below are relative to `data/bronze/health/cdc_atlas/stroke_mortality/`. State/county counts are identical in bronze and gold; NULL counts are unchanged.

| Bronze CSV | CDC center year | Gold end year | Read / final rows | State rows | County rows | NULL rates | Zero rates |
|---|---:|---:|---:|---:|---:|---:|---:|
| `stroke_2015_2017_v246-z5tb.csv` | 2016 | 2017 | 2,880 | 18 | 2,862 | 1,336 | 2 |
| `stroke_2016_2018_tqwu-4a7k.csv` | 2017 | 2018 | 2,880 | 18 | 2,862 | 1,332 | 1 |
| `stroke_2017_2019_ua33-yiiu.csv` | 2018 | 2019 | 2,880 | 18 | 2,862 | 1,324 | 0 |
| `stroke_2018_2020_g5fg-bgtw.csv` | 2019 | 2020 | 2,880 | 18 | 2,862 | 1,311 | 1 |
| `stroke_2019_2021_vutr-sfkh.csv` | 2020 | 2021 | 3,840 | 24 | 3,816 | 2,258 | 0 |
| `stroke_2021_2023_cpdh-8cna.csv` | 2022 | 2023 | 3,840 | 24 | 3,816 | 2,255 | 0 |
| `stroke_2022_2024_y5ii-knwc.csv` | 2023 | 2024 | 3,840 | 24 | 3,816 | 2,241 | 3 |
| **Total** | | | **23,040** | **144** | **22,896** | **12,057** | **7** |

- Bronze file/year disposition: PASS — every CSV supplies one distinct pooled-period end year. Metadata titles and descriptions confirm all seven windows, adults 35+, and ICD-10 I60-I69. Optional point columns occur only as documented and are excluded as geography attributes.
- Filter accounting: PASS — `_atlas.read_window` filters `locationabbr == 'GA'`; all 23,040 rows already have GA, so zero rows are removed. All source constants have their pinned values. There is no filtered-out source observation to trace; non-gold fields are accounted for below.
- Join accounting: PASS — `_atlas._check_geography` compares 160 unique source location/name pairs with 159 unique county dimension keys plus Georgia `13`. Independently repeated left join: 160 left rows, 160 unique right keys, 160 result rows, zero unmatched keys, zero name mismatches. This validates geography without changing fact rows. The `check_documented_extremes` county-name lookup uses that same unique county dimension.
- Join accounting for derived prose: PASS — `county_where_state_withheld` groups county cells into 144 `(year, demographic, sex)` groups and joins 144 unique state cells: 144 results, zero unmatched groups, no multiplication. Its seven county-published/state-withheld multiracial combinations agree with the manifest. This join derives explanatory metadata and never alters the fact table.
- Deduplication accounting: PASS — zero duplicate source natural keys before or after recoding, zero divergent collisions, and zero duplicate final keys. Each label map is injective within its era. `deduplicate_by_levels(..., sort_col=KEY_METRIC)` removes zero rows; its maximum-rate tie-break is unused.
- Aggregation/unpivot accounting: N/A — the fact path is one source observation to one gold observation; no rate is summed, averaged, interpolated, unpivoted, or rolled up. No collapsed-row formula trace exists. Concatenation, categorical recoding, harmonization, deduplication, and geography nulling each preserve the ledger counts. Export partitions the 23,040 rows into the 14 nonempty files above.
- Category accounting: PASS — every race label contributes 480 rows per window (160 places × three sexes). Each sex contributes 960 rows in a six-group window and 1,280 in an eight-group window. Every year/race/sex cell retains Georgia plus all 159 counties, including suppressed observations.

## Field Lineage

| Source field(s) | Disposition and verification |
|---|---|
| `year`, filename window, metadata title/description | Gold `year` is the pinned window end, one greater than the source center year; every row checked. Both descriptions and `year_meaning` disclose the conversion. |
| `locationid`, `geographiclevel` | County ID preserved as String `county_fips`; Georgia `13` becomes NULL by shared health geography rules. `tract_geoid` is a documented always-NULL domain key. Geographic level selects the state/county output file and is excluded from its columns. |
| `stratification2` | Gold demographic via exact era-specific labels through shared demographic aliases; all source distinct values accounted for in the mapping table below. |
| `stratification1` | Gold `sex`: `Overall -> all`, `Male -> male`, `Female -> female`; all crossed observations preserved. |
| `data_value` | Gold Float64 `age_adjusted_death_rate_per_100k`; every nonempty value is preserved numerically without division by 100. Empty values remain NULL. |
| `data_value_footnote_symbol`, `data_value_footnote` | Empty rate corresponds exactly to `~` / `Insufficient Data` in all 12,057 cases. The NULL metric and its contract `null_meaning` preserve suppression; no suppressed value is reconstructed. |
| `data_value_unit`, `data_value_type` | Units and distinct state-unsmoothed/county-smoothed method labels are pinned and represented in metric metadata; not independent fact measures. |
| `locationdesc`, `y_lat`, `x_lon`, optional `geocoded_column` / `georeference` | County names checked against dimensions; names and centroids deliberately excluded as dimension/reference attributes. |
| `locationabbr`, `datasource`, `class`, `topic`, `topicid`, `stratificationcategory1`, `stratificationcategory2` | Checked constants GA / NVSS / Cardiovascular Diseases / Stroke Mortality / T6 / Sex / Race/Ethnicity; no additional fact category or measure lost. |

All explicit race recodes were checked against actual distinct source values, manifest mappings, and gold:

| Raw race label | Gold demographic | Gold years |
|---|---|---|
| Overall | `all` | All seven |
| White | `white` | All seven |
| Black | `black` | All seven |
| Hispanic | `hispanic` | All seven |
| American Indian and Alaskan Native | `native_american` | 2017–2020 |
| Asian and Pacific Islander | `asian_pacific_islander` | 2017–2020 |
| American Indian or Alaska Native | `native_american` | 2021, 2023, 2024 |
| Asian | `asian` | 2021, 2023, 2024 |
| Native Hawaiian or Other Pacific Islander | `pacific_islander` | 2021, 2023, 2024 |
| More than one race | `multiracial` | 2021, 2023, 2024 |

## Reconciliation Checks

- Artifact freshness: PASS — topic transform mtime `2026-10-28T13:28:20.163322+00:00` and shared helper mtime `13:23:20.122238+00:00` precede the manifest; validation follows it. All seven CSV and seven metadata SHA-256 values match profiling, with no extra data files.
- Contract freshness: PASS — emitted contract mtime `13:28:36.444218+00:00` follows the manifest and precedes validation; schema/hash/layout/current source declarations match. No `_metadata.json` dependency.
- Year coverage: PASS — 2017, 2018, 2019, 2020, 2021, 2023, 2024 correctly represent the seven source windows. Missing 2022 reflects the absent 2020–2022 window, with no synthetic observation created.
- Row preservation: PASS — exact bidirectional key-set and null-safe value comparison across all 23,040 observations; ledger counts also reconcile by year, geography level, race, and sex.
- Column coverage: PASS — every bronze fact key and the sole metric survive; every remaining source column has the explicit disposition above.
- Recode accuracy: PASS — every observed race/sex label maps exactly; no fallback, unknown, or other category is introduced.
- Asian-family demographic recodes (§5b): PASS — combined Asian/Pacific Islander is retained through 2020; separate Asian and Pacific Islander source rows are retained from 2021. The eras do not coexist within a year.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — no synthesized combined-race row accompanies split rows. Non-Hispanic semantics are supported by the related publisher metadata and CDC's Atlas-based study; the window files themselves use abbreviated labels, as the contract acknowledges. CDC explicitly identifies its Black/White Atlas study groups as non-Hispanic. [CDC study, Data and Methods](https://www.cdc.gov/pcd/issues/2024/23_0339.htm).
- Demographic collision aggregation before dedup (§5): N/A — no within-era alias collisions or overlapping window-end keys; there is nothing to aggregate.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — confirmed in every actual Parquet file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the six contracted fact columns are present; `tract_geoid` is the permitted geography FK.
- Canonical column vocabulary (§16): PASS — shared health mortality rate name, canonical geography/demographic keys, and `sex`; no redundant percentage suffix or education-specific fields.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject. Demographic mappings resolve through shared `DEMOGRAPHIC_ALIASES` and are strictly applied and recorded.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one rate observation per period/place/race/sex, no encoded category columns.
- FK keys present in dimension tables (§13): PASS — all 159 distinct county keys resolve against 159 unique county dimension keys; all nine demographic keys resolve against 57 unique demographic dimension keys; no populated tract keys. No school/district keys apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — total markers `all`, sex filtering, demographic FK, year meaning, and nullable geography agree with the actual observations. Published rate scale and lack of valid pooling components are explicit.
- Standards compliance (catch-all for §1–§16): PASS — health key shape, dtypes, shared geography nulling, source suppression, one measure family, final-frame manifest statistics, pre-export validation/null-spike check, and generic final validation all conform. The seven source zeros and the maximum are preserved, not incorrectly NULLed or filtered.

## Spot Checks

CSV line numbers below include the header. All gold keys list `(year, county_fips, tract_geoid, demographic, sex)`; every trace was included in the exhaustive comparison.

### Check 1: Earliest state observation and year attribution

- Bronze: `data/bronze/health/cdc_atlas/stroke_mortality/stroke_2015_2017_v246-z5tb.csv:3`: `year=2016`, `locationid=13`, Overall/Overall, `data_value=86`.
- Transform path: `transform.py:641-643` calls `_atlas.read_topic` / `to_gold`; `_atlas.py:644-709` assigns window end 2017; `_atlas.py:788-825` applies shared geography nulling.
- Gold: `data/gold/health/stroke_mortality/year=2017/states.parquet`, key `(2017, NULL, NULL, all, all)`, rate 86.0. Preserved source state observation, relabeled period and nulled state geography.
- Result: MATCH

### Check 2: Combined Asian/Pacific Islander convention

- Bronze: `data/bronze/health/cdc_atlas/stroke_mortality/stroke_2015_2017_v246-z5tb.csv:25`: Chatham `13051`, Male, Asian and Pacific Islander, 41.7.
- Transform path: `transform.py:643`, `_atlas.py:771-785` applies the bridged-era strict race mapping.
- Gold: `data/gold/health/stroke_mortality/year=2017/counties.parquet`, key `(2017, 13051, NULL, asian_pacific_islander, male)`, rate 41.7. Preserved with the correct combined category.
- Result: MATCH

### Check 3: Latest split-Asian convention

- Bronze: `data/bronze/health/cdc_atlas/stroke_mortality/stroke_2022_2024_y5ii-knwc.csv:2430`: `year=2023`, DeKalb `13089`, Overall, Asian, 58.2.
- Transform path: `transform.py:641-643`, `_atlas.py:644-709` and `771-785` assign end year 2024 and the single-race mapping.
- Gold: `data/gold/health/stroke_mortality/year=2024/counties.parquet`, key `(2024, 13089, NULL, asian, all)`, rate 58.2. Preserved, with no combined Asian/Pacific Islander row synthesized.
- Result: MATCH

### Check 4: Suppression and separate Pacific Islander row

- Bronze: `data/bronze/health/cdc_atlas/stroke_mortality/stroke_2022_2024_y5ii-knwc.csv:3300`: Rabun `13241`, Female, Native Hawaiian or Other Pacific Islander, empty rate, `~` / Insufficient Data.
- Transform path: `transform.py:641-643`, `_atlas.py:605-641` validates suppression and leaves the Float64 rate NULL; strict era map retains `pacific_islander`.
- Gold: `data/gold/health/stroke_mortality/year=2024/counties.parquet`, key `(2024, 13241, NULL, pacific_islander, female)`, NULL rate. Suppressed observation retained as a row.
- Result: MATCH

### Check 5: Published zero retained distinctly from suppression

- Bronze: `data/bronze/health/cdc_atlas/stroke_mortality/stroke_2022_2024_y5ii-knwc.csv:3365`: Chatham `13051`, Overall, More than one race, `data_value=0`, no suppression footnote.
- Transform path: `transform.py:643,653-654`; strict source parse preserves 0.0 and `check_documented_extremes` confirms this pinned zero cell.
- Gold: `data/gold/health/stroke_mortality/year=2024/counties.parquet`, key `(2024, 13051, NULL, multiracial, all)`, rate 0.0. Published estimate preserved; contract warns this is not proof of absent risk.
- Result: MATCH

### Check 6: Maximum rate and later release

- Bronze: `data/bronze/health/cdc_atlas/stroke_mortality/stroke_2021_2023_cpdh-8cna.csv:1256`: Turner `13287`, Black men, rate 406.8, no suppression footnote.
- Transform path: `transform.py:641-654`, shared numeric parse and `check_documented_extremes`; no divide-by-100 or impossible-value mask is applied to this valid population rate.
- Gold: `data/gold/health/stroke_mortality/year=2023/counties.parquet`, key `(2023, 13287, NULL, black, male)`, rate 406.8. Preserved and documented.
- Result: MATCH

### Check 7: Non-gold field disposition and filter accounting

- Bronze: the DeKalb row in Check 3 also has `locationdesc=DeKalb County`, centroid `y_lat=33.772053945`, `x_lon=-84.22067829`, and `locationabbr=GA`.
- Transform path: `transform.py:209-225,641-643`, `_atlas.py:644-709,712-736`; the Georgia predicate retains the row, FIPS/name validation resolves its location, and the selected fact schema excludes names and coordinates.
- Gold: the same six-column fact row exists with FIPS `13089` and rate 58.2; no name, centroid, or state-abbreviation columns survive. These fields are explicitly excluded attributes/constants, not lost measures. Across all files, the Georgia filter removes zero rows.
- Result: MATCH

## Notes

- The live [CDC statistical methods page](https://www.cdc.gov/heart-disease-stroke-atlas/statistical-methods/index.html) confirms the 2000 U.S. standard population, Local Empirical Bayes county smoothing, and the detailed reliability thresholds stated by this transform. Tavily extracted the page's prose but omitted its list contents; a read-only HTML fetch recovered those lists and confirmed the thresholds. These methods explain why county publication can coexist with a withheld state rate; no suppression was reversed.
- This audit proves faithful reproduction of the publisher's rates, not the correctness of CDC's underlying mortality model. No death-count, population, interval, or independent rate-calculation inputs are present in these files; no such values were fabricated.
- The health domain already requires Data Talk's pooled-window handling to be fixed before these topics are served. This is a serving prerequisite recorded in `src/etl/health/CLAUDE.md`, outside the requested transformation-fix scope; the current topic remains unapproved.
- Earlier review reports were not read. Only this report was written; source code, contracts, bronze, gold, and validation outputs were not changed. Runtime audit checks ran in memory without rerunning the transform or validator.
