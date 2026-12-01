# Data Review: cancer_mortality

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 336 bronze exports reconcile exactly to 53,760 gold rows and 215,040 metric cells; no incorrect values, recodes, missing observations, duplicates, or unexplained row changes were found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 336 bronze SHA-256 checksums match the structure report; file coverage matches the manifest exactly. Transform and shared reader predate the manifest; validation follows it and passes.
- Method: independently parse every CSV using its actual report title, subtitle, header and data block; derive expected keys and metrics without using the transform's reader or recoding functions; compare every expected row and metric cell with both Parquet files. Separately compare current authored declarations with the contract and execute every contract quality query in memory.
- One source-layout era and one pooled window, 2020–2024, labelled year 2024. Six objective-specific header variants were inspected across the complete inventory.
- Suppression is source-backed: 48,342 rows retain their keys with all four metrics NULL. No source suppression was reversed, and no rates or totals were synthesized.
- Independence: no existing Claude or Codex review was read. Only this report was written.

## Files Reviewed

- Transform: `src/etl/health/cancer/cancer_mortality/transform.py` (including current imported schema and quality declarations, without running `main()`).
- Shared source code: `src/etl/health/cancer/_scp.py` and `src/etl/health/cancer/download.py`.
- Contract: `contracts/health/cancer_mortality.odcs.yaml`.
- Bronze files: all 336 CSVs directly under `data/bronze/health/cancer/cancer_mortality/`, named `death_c{site}_r{race}_s{sex}_a{age}.csv`; plus `bronze-data-structure.md` and `_provenance.md` in that directory.
- Gold files: `data/gold/health/cancer_mortality/year=2024/counties.parquet` (53,424 rows) and `data/gold/health/cancer_mortality/year=2024/states.parquet` (336 rows). No other gold Parquet files exist.
- Manifest: `data/gold/health/cancer_mortality/_transform_manifest.json`.
- Validation report: `data/gold/health/cancer_mortality/_validation.json`.
- Dimensions: `data/gold/_dimensions/{counties,tracts,demographics}.parquet` and corresponding contracts under `contracts/_dimensions/`.
- Supporting docs: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` B2; data-cleaning standards and code-review checklist; bronze-data-structure, transform-topic, data-review-claude, fix-from-reviews and full-pipeline skill instructions.
- Relevant utility implementation: harmonization, collision checks, deduplication, geography nulling, export and manifest read-loss handling in `src/utils/transformers.py`; contract emission/hash, metadata and contract-reader logic; health domain configuration in `src/utils/validators.py`.

## Contract Verification

- Schema/parquet column match: PASS — both files have exactly the same 10 columns, in the authored `COLUMNS`/`STANDARD_COLUMNS` order. Types match the contract-derived type specification: year Int32; geography/demographic/categoricals String; three rate fields Float64; average annual deaths Int64. Required properties have no NULLs.
- Column roles and grain: PASS — natural key is `(year, county_fips, tract_geoid, demographic, sex, cancer_site)`, matching all six primary-key positions and the granularity description. There are 53,760 distinct natural keys; NULL geography keys correctly identify state rows.
- Metric units and derived quality checks: PASS — rate and both CI bounds use `rate_per_population`, preserving deaths per 100,000; `avg_annual_deaths` uses `count`. Exactly one key metric is declared. No `metric_component` or pooled-rate formula is claimed for the age-adjusted rate, consistent with the health-domain decision and absence of a published denominator. All eight derived and 14 authored quality checks are executable SQL.
- Categorical enums: PASS — all 22 cancer sites, six demographic values and three sex values exactly match bronze title-derived recodes, manifest outputs and actual gold distinct values. Contract value-coverage counts also match every categorical's non-NULL headline observations.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition column `year`, and `health/cancer_mortality/year={year}/{detail}.parquet` match disk. Both local and S3 server paths describe that layout. `year_range=2024-2024`, available years `[2024]`, and no gaps agree with the single source window.
- Foreign-key descriptors: PASS — county, tract and demographic relationships resolve to the corresponding global dimensions and their declared primary keys. No education/school composite key applies.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the emitter's schema hash over the current properties and grain gives `cd18ac4b2138346643e370618874963fb03a798bea70b26ad3c538f93452b28c`, identical to the contract. Current authored names, types, units, enums and quality queries match the emitted artifact.
- Consumer semantics: pooled-window `year_meaning`, suppression meanings, childhood age denominators, sex-specific site restrictions, and overlapping cancer sites are explicitly described. `cancer_site` is declared non-additive for the count metric; the sex/site dependency is present.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T06:43:29.294628+00:00`; validation timestamp `2026-10-28T06:47:41.893464+00:00`; `passed=true`, 22 passing checks, zero failures and zero warnings. Transform mtime is `2026-10-28T06:43:26.608956+00:00`; shared reader mtime is `2026-10-28T06:40:27.646691+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — recorded checks all pass. Independently re-executed all 22 contract quality SQL statements against current gold in an in-memory DuckDB connection: `non_empty=53,760`; each of the other 21 queries returned zero violations. These 22 SQL statements are distinct from the validator's 22 reported check results.
- Validator warnings explained: N/A — none. The 89.92% overall metric NULL rate is independently explained cell-for-cell by source suppression, not a parser or join failure.
- §15b quality-check coverage (cross-column invariants authored): PASS — authored checks cover CI containment, metric co-nullness, positive published rates/minimum published count, sex-specific sites, the 336-combination geography grid, complete geography coverage, county/state publication and count consistency, race-group counts within the total, sex counts reconciling within rounding, named sites within all sites, nested childhood counts, the year floor, and always-NULL tract keys. SQL uses conditional aggregation rather than multiplying self-joins.
- The generic validator was not rerun through its writing entry point: that would overwrite `_validation.json`, outside this read-only audit's scope. Its report was read and the relevant data/SQL checks were independently verified without modifying it.

## Manifest Verification

- Files processed coverage: PASS — exactly 336 distinct entries, exactly the current CSV inventory and checksum inventory; every entry records year 2024, era `scp_death_report`, 161 rows and the actual 15-column header. No missing, duplicate or unexpected input.
- Categorical and recode coverage: PASS — every mapping was checked against actual report titles/subtitles. All `unmapped_count` values are zero; no pass-through or fallback category was introduced.
- Row-count reconciliation: PASS — 54,096 bronze rows = 53,760 gold rows + 336 explicitly filtered U.S. rows. The manifest's sole year and expansion factor, 160/161 = 0.9937888198757764, agree exactly with independent accounting.
- Metric stats sanity: PASS — all four metrics' non-NULL/NULL counts, minima, maxima and rounded means match actual final gold. Each has 5,418 numeric values and 48,342 NULLs. No read-loss, masked-value or reclassification events are present; independent CSV physical-line/record counts confirm zero read loss.

Every recode is grounded in the title, not just the filename:

- Demographic: `00` All Races (includes Hispanic) -> `all`; `07` White Non-Hispanic -> `white`; `28` Black Non-Hispanic -> `black`; `38` American Indian/Alaska Native Non-Hispanic -> `native_american`; `48` Asian/Pacific Islander Non-Hispanic -> `asian_pacific_islander`; `05` Hispanic (any race) -> `hispanic`.
- Sex: `0` Both Sexes -> `all`; `1` Male -> `male`; `2` Female -> `female`.
- Sites: `001` -> `all`; `003` -> `oral_cavity_and_pharynx`; `017` -> `esophagus`; `018` -> `stomach`; `020` -> `colon_and_rectum`; `035` -> `liver_and_bile_duct`; `040` -> `pancreas`; `047` -> `lung_and_bronchus`; `053` -> `melanoma_of_the_skin`; `055` -> `breast_female`; `057` -> `cervix`; `058` -> `uterus`; `061` -> `ovary`; `066` -> `prostate`; `071` -> `bladder`; `072` -> `kidney_and_renal_pelvis`; `076` -> `brain_and_other_nervous_system`; `080` -> `thyroid`; `086` -> `non_hodgkin_lymphoma`; `090` -> `leukemia`; `515` -> `childhood_under_20`; `516` -> `childhood_under_15`.
- Age: `001` is all ages; `015` and `016` are retained through the corresponding childhood site rather than an independent redundant age column. All actual subtitles match their site/sex/race codes.
- Header variants: objective 122.7 in 18 files, 8.9 in 18, 25.1 in 18, 15.3 in six, 16.9 in six, and `***` in 270. All share the same positions for the retained metrics.

## Row and Join Accounting

- Bronze file/year disposition: PASS — for **each of the 336 files**, the header is physical line 9 and the data block has 161 records: one Georgia, one United States, and exactly the 159 dimension counties. All titles say 2020–2024. The two Markdown files are documentation, not omitted observations.
- Filter accounting: PASS — `read_file` at `transform.py:1092` excludes exactly one `FIPS=00000` row per file. The 336 removals are recorded as `us_comparator_row_no_georgia_geography`; the national comparator has no Georgia geography key. No county, state, suppressed or low-count row is removed.
- Join accounting: PASS — the only per-file join is `_check_rows` at `transform.py:1015`, a validation-only left lookup of county names. Its right side contains 159 rows and 159 unique county FIPS. All 53,424 county occurrences resolve with matching `<dimension name> County`; zero unmatched rows, duplicate right keys, unused county keys across the inventory, or row multiplication. Neither the name lookup nor its labels enter gold. No join enriches or filters the output facts.
- FK lookup accounting: PASS — counties: 159 unique dimension keys and 159 populated fact keys; demographics: 57 unique dimension keys and six populated fact keys; tracts: 2,796 unique dimension keys and zero populated fact keys. Zero unmatched fact keys in every case. Unused dimension members are expected.
- Deduplication accounting: PASS — there are zero duplicate natural-key groups both before and after mapping/geography nulling and in actual gold. `build_gold` at `transform.py:1178` guards collisions before `deduplicate_by_levels`; its explicit highest-rate tie-break never selects between competing rows in this inventory. No legitimate subgroup is collapsed.
- Aggregation/unpivot accounting: N/A — each source row is already one geography/site/race/sex observation. Concatenation combines 336 disjoint 160-row frames into 53,760 rows; code mapping, harmonization, collision checks, deduplication and geography nulling preserve that number. Export splits those rows into 53,424 county and 336 state records. No row is aggregated, exploded or unpivoted, and no rate is recomputed. State rows are published source rows, not county sums. Consequently no collapsed-row formula trace applies.

The complete per-file ledger is uniformly `161 read -> 1 U.S. row filtered -> 160 retained -> 160 mapped/deduplicated -> 159 county + 1 state written`. The site table enumerates the entire file set, with each ordinary site crossing all six races and three sexes; the five sex-specific sites cross six races and only their published sex.

| Cancer site | Files | Bronze rows | U.S. filtered | County gold | State gold | County numeric | State numeric |
|---|---:|---:|---:|---:|---:|---:|---:|
| all | 18 | 2,898 | 18 | 2,862 | 18 | 1,368 | 18 |
| bladder | 18 | 2,898 | 18 | 2,862 | 18 | 154 | 13 |
| brain_and_other_nervous_system | 18 | 2,898 | 18 | 2,862 | 18 | 170 | 15 |
| breast_female | 6 | 966 | 6 | 954 | 6 | 186 | 5 |
| cervix | 6 | 966 | 6 | 954 | 6 | 14 | 5 |
| childhood_under_15 | 18 | 2,898 | 18 | 2,862 | 18 | 1 | 11 |
| childhood_under_20 | 18 | 2,898 | 18 | 2,862 | 18 | 3 | 13 |
| colon_and_rectum | 18 | 2,898 | 18 | 2,862 | 18 | 521 | 15 |
| esophagus | 18 | 2,898 | 18 | 2,862 | 18 | 144 | 13 |
| kidney_and_renal_pelvis | 18 | 2,898 | 18 | 2,862 | 18 | 131 | 14 |
| leukemia | 18 | 2,898 | 18 | 2,862 | 18 | 211 | 15 |
| liver_and_bile_duct | 18 | 2,898 | 18 | 2,862 | 18 | 283 | 15 |
| lung_and_bronchus | 18 | 2,898 | 18 | 2,862 | 18 | 881 | 15 |
| melanoma_of_the_skin | 18 | 2,898 | 18 | 2,862 | 18 | 47 | 10 |
| non_hodgkin_lymphoma | 18 | 2,898 | 18 | 2,862 | 18 | 167 | 15 |
| oral_cavity_and_pharynx | 18 | 2,898 | 18 | 2,862 | 18 | 102 | 13 |
| ovary | 6 | 966 | 6 | 954 | 6 | 60 | 5 |
| pancreas | 18 | 2,898 | 18 | 2,862 | 18 | 405 | 15 |
| prostate | 6 | 966 | 6 | 954 | 6 | 163 | 5 |
| stomach | 18 | 2,898 | 18 | 2,862 | 18 | 92 | 15 |
| thyroid | 18 | 2,898 | 18 | 2,862 | 18 | 4 | 10 |
| uterus | 6 | 966 | 6 | 954 | 6 | 51 | 5 |
| **Total** | **336** | **54,096** | **336** | **53,424** | **336** | **5,158** | **260** |

Each demographic has 56 files, 9,016 bronze rows, 56 national removals, 8,904 county rows and 56 state rows. Numeric county/state counts respectively are: `all` 2,333/56; `white` 1,886/56; `black` 778/56; `hispanic` 89/48; `asian_pacific_islander` 72/41; `native_american` 0/3. The remaining observations stay as suppressed rows.

| Sex | Files | Bronze rows | U.S. filtered | County gold | State gold | County numeric | State numeric |
|---|---:|---:|---:|---:|---:|---:|---:|
| all | 102 | 16,422 | 102 | 16,218 | 102 | 2,080 | 83 |
| female | 126 | 20,286 | 126 | 20,034 | 126 | 1,432 | 93 |
| male | 108 | 17,388 | 108 | 17,172 | 108 | 1,646 | 84 |

These independently reconstructed keys and values agree with gold at every file/site/race/sex/geography intersection, not only at the displayed marginal totals. Count sums by those same groups also match because every corresponding value matches exactly.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate passed for all files, with no unanalyzed inputs; runtime timestamps and current source/reader mtimes are consistent. No extra partitions or unexplained Parquet files.
- Contract freshness: PASS — current transform declarations agree with emitted schema, units, enums and all authored SQL. No `_metadata.json` dependency.
- Year coverage: PASS — every source covers 2020–2024; every gold row is year 2024. The label is the window end, not a fabricated annual observation.
- Row preservation: PASS — zero missing gold keys, zero extra gold keys, zero duplicate groups and zero mismatched metric cells across all 53,760 retained source observations.
- Column coverage: PASS — all nonoptional fact keys, metrics and categoricals have direct lineage, detailed below. Optional flags/trends are intentionally excluded and documented; no substantive retained field is silently omitted.
- Recode accuracy: PASS — all explicit code entries match the actual title/subtitle vocabulary; no many-to-one collisions or fallback values.
- Asian-family demographic recodes (§5b): PASS — all 56 `r48` exports explicitly say Asian/Pacific Islander Non-Hispanic and map to the combined key. No `asian` or `pacific_islander` split rows exist.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — non-Hispanic groups and Hispanic of any race are separate groups; only `all` overlaps them. Sex is an independent crossed categorical. No residual demographic or combined-plus-split duplicate is synthesized.
- Demographic collision aggregation before dedup (§5): N/A — the six source race codes map one-to-one to six canonical keys, with zero pre-dedup collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — exact physical order is year, county_fips, tract_geoid, demographic, sex, cancer_site, rate, lower bound, upper bound, average annual deaths.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — all ten actual columns are the required health keys, breakdown axes or metrics. The prescribed `tract_geoid` FK is present, always NULL; no extra dimension attributes are stored.
- Canonical column vocabulary (§16): PASS — names are descriptive snake_case, with no forbidden variants; per-population rate names state their per-100,000 factor. `avg_annual_deaths` accurately names a published rounded annual average. Education-specific vocabulary is N/A.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject. The shared `_scp` numeric-code maps are exact, strictly applied and checked against canonical demographic keys rather than a free-form label fallback.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — race, sex and cancer site are values on separate axes; no categories are encoded as metric columns.
- FK keys present in dimension tables (§13): PASS — every populated county and demographic key resolves; no populated tract key. School/district FKs are N/A.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract roles, grain, enums, relationships, dependencies, non-additivity and year semantics describe actual gold. No rates can be validly pooled from this source because no population denominator is published.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — health geography nulling uses the shared domain rules; suppression is inherited, extreme-but-conceivable values are preserved and documented; filters are accounted for; validation precedes export and generic validation follows contract emission. Only nonempty detail files exist. The custom report reader reads all cells as strings, masks only the explicit source markers and then casts strictly, avoiding inference loss or silent coercion.

### Field lineage and exclusions

| Bronze input | Disposition / gold field | Verification |
|---|---|---|
| Title window `2020-2024` | `year=2024` | All 336 title windows match the pinned window and contract `year_meaning`. |
| FIPS | `county_fips` | 159 county codes preserved as five-character strings; `13000` becomes NULL only on state rows; `00000` is excluded. |
| No tract input | `tract_geoid=NULL` | Documented health key-shape constant on all rows, not an invented observation. |
| Filename race code + subtitle | `demographic` | Six exact source-backed mappings above; no null or unknown fallback. |
| Filename sex code + subtitle | `sex` | Three exact mappings; sex-specific sites retain their sex. |
| Filename site code + title/age | `cancer_site` | All 22 mappings verified; childhood age codes remain represented by distinct sites. |
| Age-Adjusted Death Rate, position 5 | `age_adjusted_death_rate_per_100k` | Direct Float64 parsing, unchanged scale; `*` -> NULL. |
| Lower / Upper CI (Rate), positions 6–7 | Two rate CI metrics | Direct Float64 parsing, unchanged scale; `*` -> NULL; no trend-CI column swap. |
| Average Annual Count, position 11 | `avg_annual_deaths` | Direct Int64 parsing; `3 or fewer` -> NULL; published `3` remains 3. No multiplication by five or re-averaging. |
| County name | Excluded dimension attribute | All 53,424 county name/FIPS pairs checked against the dimension. |
| Rural-Urban Continuum Codes | Excluded county attribute | Actual source values Rural/Urban/N/A do not become fact categories. |
| Healthy People flag | Optional, intentionally excluded | Comparison against the objective embedded in the header, documented in transform prose/manifest. Its rounded-rate ties are not treated as reconstructible exact flags. |
| CI*Rank and its bounds | Explicitly excluded | Derived ranks, with a different ranking universe for Georgia versus counties; no positional leakage into retained metrics. |
| Recent Trend, AAPC and trend CI | Optional, intentionally excluded | Documented recent joinpoint statistic, distinct from the pooled rate and independently suppressed; source has 1,495 Georgia rows where the rate is numeric but the trend is withheld. No claim that those fields are served. |

The pooled rate and its two CI bounds each have 5,418 numeric cells, ranging respectively 0.2–886.6, 0.1–327.8 and 0.3–2,406.5. The count has 5,418 numeric cells ranging 3–18,342. Each column's 48,342 NULLs corresponds exactly to its source marker; no empty or valid numeric source cell became an unexplained NULL.

As source-total feasibility checks, all-sites/all-races/both-sexes county averages sum to 18,343 versus the published Georgia 18,342, consistent with independent whole-number rounding. State male 9,586 + female 8,755 = 18,341 versus both sexes 18,342, also within rounding. State race-group averages sum to 12,233 + 5,201 + 401 + 485 + 17 = 18,337, below the all-races 18,342. These are diagnostic reconciliations of published rows: none is used to manufacture gold totals, residual groups or age-adjusted rates.

## Spot Checks

For the metric tuples below, order is `(rate, lower CI, upper CI, avg_annual_deaths)`. All rows have year 2024 and NULL tract_geoid. Bronze line numbers are physical CSV lines. Each trace was checked against actual gold as part of the exhaustive comparison.

### Check 1: Published state aggregate and pooled year

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c047_r00_s0_a001.csv:10`, Georgia FIPS 13000: `(31.1, 30.7, 31.6, 3978)`; title is Lung & Bronchus, 2020–2024.
- Transform path: `read_file` (`transform.py:1092`), `map_codes` (`:1156`), `build_gold` (`:1178`); direct numeric parsing and shared state geography nulling.
- Gold: `data/gold/health/cancer_mortality/year=2024/states.parquet`, county_fips=NULL, demographic=all, sex=all, cancer_site=lung_and_bronchus: identical tuple.
- Result: MATCH — preserved published state observation; year is the pooled window end, not a single-year rate.

### Check 2: Combined Asian/Pacific Islander recode and county lookup

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c001_r48_s0_a001.csv:27`, Fulton County 13121: `(74, 62.9, 86.4, 38)`; subtitle explicitly Asian/Pacific Islander Non-Hispanic, Both Sexes, All Ages.
- Transform path: `_check_rows` (`transform.py:1015`) verifies the county identity; `map_codes` (`:1156`) maps 48 to the combined demographic key.
- Gold: counties.parquet, county_fips=13121, demographic=asian_pacific_islander, sex=all, cancer_site=all: `(74.0, 62.9, 86.4, 38)`.
- Result: MATCH — preserved, with the source's combined race bucket intact.

### Check 3: Female-only site

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c055_r00_s2_a001.csv:47`, Fulton County 13121: `(22.5, 20.8, 24.3, 137)`; title Breast; subtitle Female.
- Transform path: title/header checks (`transform.py:980`), `read_file` (`:1092`) and `map_codes` (`:1156`).
- Gold: counties.parquet, demographic=all, sex=female, cancer_site=breast_female: identical tuple. No synthetic sex=all row exists for this site.
- Result: MATCH — preserved with correct sex and denominator semantics.

### Check 4: Childhood age code and real published count of three

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c516_r00_s0_a016.csv:12`, Gwinnett County 13135: `(1.5, 0.9, 2.5, 3)`; title Childhood (Ages <15, All Sites); ranks N/A.
- Transform path: age/site check (`transform.py:980`); retained metric positions in `read_file` (`:1092`); code mapping (`:1156`).
- Gold: counties.parquet, demographic=all, sex=all, cancer_site=childhood_under_15: identical tuple. Rate is per 100,000 children under 15, documented in the contract.
- Result: MATCH — published 3 remains numeric and N/A ranks do not null the rate or count.

### Check 5: Suppression preserves the observation

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c001_r38_s0_a001.csv:12`, Appling County 13001, AIAN non-Hispanic: `*`, `*`, `*`, `3 or fewer`.
- Transform path: `_check_markers` (`transform.py:1042`) and explicit marker parsing in `read_file` (`:1092`); `parse_number` in `src/etl/health/cancer/_scp.py:326`.
- Gold: counties.parquet, demographic=native_american, sex=all, cancer_site=all: all four metrics NULL, key retained.
- Result: MATCH — suppressed, not zero-filled or row-dropped. This exact treatment was verified for all 48,342 suppressed observations.

### Check 6: Largest rate and upper CI, extreme preserved

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c001_r28_s1_a001.csv:12`, Charlton County 13049, Black non-Hispanic men: `(886.6, 134.2, 2406.5, 4)`.
- Transform path: direct parsing (`transform.py:1092`); `check_documented_extreme` (`:1236`) and contract description retain and identify the source extreme.
- Gold: counties.parquet, demographic=black, sex=male, cancer_site=all: identical tuple.
- Result: MATCH — no percentage scaling, clipping or masking; its large interval is preserved.

### Check 7: Smallest rate and both smallest CI bounds

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c053_r28_s2_a001.csv:10`, Georgia, Black non-Hispanic women, melanoma: `(0.2, 0.1, 0.3, 4)`; trend fields withheld.
- Transform path: `read_file` (`transform.py:1092`) reads the rate-CI positions independently of the omitted trend fields; state geography nulling in `build_gold` (`:1178`).
- Gold: states.parquet, demographic=black, sex=female, cancer_site=melanoma_of_the_skin: identical tuple.
- Result: MATCH — valid low rate survives even though the separate trend is suppressed.

### Check 8: Largest lower CI bound

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c001_r28_s1_a001.csv:13`, Treutlen County 13283, Black non-Hispanic men: `(528.5, 327.8, 804.1, 5)`.
- Transform path: direct rate and CI parsing in `read_file` (`transform.py:1092`).
- Gold: counties.parquet, demographic=black, sex=male, cancer_site=all: identical tuple.
- Result: MATCH — maximum lower bound 327.8 is correctly attributed, not confused with the maximum rate's row.

### Check 9: Count extrema and source totals

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c001_r00_s1_a001.csv:76`, Chattahoochee County 13053: `(209.9, 118, 336.6, 3)`; `death_c001_r00_s0_a001.csv:10`, Georgia: `(148.5, 147.5, 149.5, 18342)`.
- Transform path: direct Int64 count parsing in `read_file` (`transform.py:1092`), with no aggregation or re-averaging.
- Gold: matching county/all/male/all and state/all/all/all rows retain the minimum published count 3 and maximum 18,342 respectively, and all three accompanying rate fields.
- Result: MATCH — average annual counts remain the published rounded averages.

### Check 10: Negative disposition trace, national comparator

- Bronze: `data/bronze/health/cancer/cancer_mortality/death_c001_r00_s0_a001.csv:11`, United States 00000: `(143.2, 143, 143.4, 609828)`.
- Transform path: `read_file` (`transform.py:1116`) filters `fips != US_FIPS`; `main` records the 336 national removals (`:1331`).
- Gold: no FIPS 00000 or national row, and no state row with these national values; the Georgia row retains its own `(148.5, 147.5, 149.5, 18342)`.
- Result: MATCH — intentionally filtered; all other 335 national comparators have the same documented disposition.

## Notes

- No transform change is required by the audited bronze-to-gold evidence. This PASS does not approve the topic; `topic-status.yaml` still marks it unapproved.
- Coverage remains limited by the publisher: 48,266 of 53,424 county rows and 76 of 336 state rows are suppressed. All 8,904 native_american county rows have no numeric metric. NULL means suppressed, never an observed zero or a missing county.
- The existing health-domain prerequisite to address Data Talk's pooled-window handling before serving pooled health topics still applies. This report verifies the transform's explicit window descriptions, not the chatbot's behavior or UI integration.
- Published age-adjusted rates and confidence intervals are not recomputed from unprovided age-specific inputs. The audit proves faithful transfer and source-consistent semantics, not the statistical correctness of NCI's source estimates.
- Current gold SHA-256: counties.parquet `c1584e61ed852dadb6291b59896b9faf299f5e2d0485f2ab30578b70432a610f`; states.parquet `a5b3ccef0bee7eeca407fda22088a7251ec72883f8228922ceda341cd8bd65b6`.
