# Data Review: disability_by_type

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,740,480 gold rows and 10,442,880 metric cells reconcile to bronze under the declared geography, age, sex, aggregation, and margin-of-error rules; no required transform fixes were found.

## Summary

- Review date: 2026-10-27 (America/New_York).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — both shared-bronze inventories pass the checksum gate (480/480 files); the current transform precedes the manifest; validation is later than the manifest and passes all 26 checks with no warnings.
- Independently reconstructed every expected gold key and all six metrics from raw JSON, using Census variable labels to establish cell meanings rather than importing the transform's row mappings or arithmetic. Compared every row at every level and vintage: zero key discrepancies, duplicate natural keys, or metric mismatches (floating-point tolerance 1e-10; count reconciliation exact).
- One source schema era, 2020–2024. Examined every processed file, not only representative years. No prior review reports were read.

## Files Reviewed

- Transform: `src/etl/census/acs/disability_by_type/transform.py` (lines 1–1417).
- Contract: `contracts/census/disability_by_type.odcs.yaml`.
- Bronze files: all 240 `data/bronze/census/acs/disability_by_type/acs5_{2020..2024}_{states,counties,districts,tracts}_b{1..12}.json`; all 180 sibling `data/bronze/census/acs/disability_status/acs5subject_{2020..2024}_{states,counties,districts,tracts}_b{1..9}.json`. Also inspected headers and record widths of the 60 sibling `acs5_*.json` files to confirm their out-of-scope B18101/C18108 content.
- Bronze profiles: `data/bronze/census/acs/disability_by_type/bronze-data-structure.md` and `data/bronze/census/acs/disability_status/bronze-data-structure.md`.
- Gold files: all 20 files at `data/gold/census/disability_by_type/year={2020..2024}/{states,counties,districts,tracts}.parquet`.
- Manifest: `data/gold/census/disability_by_type/_transform_manifest.json` (420 file entries).
- Validation report: `data/gold/census/disability_by_type/_validation.json`.
- Supporting code: topic `download.py`; `src/etl/census/acs/_acs.py`; `src/etl/census/_readers.py`; relevant schema, manifest, deduplication, export, metadata, contract-reader/emitter, and validation code in `src/utils/`.
- Dimensions: actual counties, tracts, demographics, and education districts Parquet files, plus their contracts at `contracts/_dimensions/{counties,tracts,demographics}.odcs.yaml` and `contracts/education/_dimensions/districts.odcs.yaml`.
- Supporting workflow: root and ETL/domain agent instructions; `docs/contract-creation.md`; `docs/codex-review-contract.md`; cleaning standards and checklist; bronze profiling, transformation, review, fix, and pipeline skill instructions.
- External semantic evidence: the Census's [B18102](https://api.census.gov/data/2024/acs/acs5/groups/B18102.html), [B18103](https://api.census.gov/data/2024/acs/acs5/groups/B18103.html), [B18104](https://api.census.gov/data/2024/acs/acs5/groups/B18104.html), [B18105](https://api.census.gov/data/2024/acs/acs5/groups/B18105.html), [B18106](https://api.census.gov/data/2024/acs/acs5/groups/B18106.html), [B18107](https://api.census.gov/data/2024/acs/acs5/groups/B18107.html), and [S1810](https://api.census.gov/data/2024/acs/acs5/subject/groups/S1810.html) variable labels, retrieved read-only with Tavily. All 204 detailed-table estimate labels and the relevant subject-table labels were accounted for.

## Contract Verification

- Schema/parquet column match: PASS — all 20 files have the same 13 columns, in declared order, with exactly the contract-derived physical types. Compared the current `_contract_columns()` declaration to the contract's types, required flags, descriptions, enums, relationships, units, and metric markers; no drift.
- Column roles and grain: PASS — natural grain is `year, county_fips, district_code, tract_geoid, demographic, disability_type, age_bracket`; primary-key positions agree. Geography FKs are nullable for other levels; year and all categorical keys are populated. `demographic` is the shared sex FK; the two other axes are filterable categoricals.
- Metric units and derived quality checks: PASS — `difficulty_rate` and its margin are `proportion`; the four count/count-margin columns use `count`. The headline metric is `difficulty_rate`; `num_with_difficulty` and `num_population` are its numerator and denominator. Integer estimates remain Int64; the derived count margin is deliberately Float64, preserving quadrature precision.
- Categorical enums: PASS — actual gold, manifest output values, and contract enums agree exactly for all 3 sex values, 6 types, and 7 age values. All enum-bearing axes have executable membership checks.
- Detail levels and layout metadata: PASS — vintages 2020–2024, four correctly named files per year, county default, `partition_columns: [year]`, matching local/S3 layout and path template; no empty or unexpected Parquet files.
- Foreign-key descriptors: PASS — target object/column pairs match dimension primary keys. All populated keys resolve, with unique dimension keys: 159 counties, 180 districts, 2,796 tracts, and 3 demographics. The SDU mapping uses the education districts dimension and restricts to standard districts.
- Schema hash/version consistency: PASS — current authored properties and emitted properties independently hash to `3a04454cf59745dac8700f5269ead3b2f94f2938f043c0de9801bf3d67162919`; version is `1.0.0`. Available years are exactly 2020–2024 with no gaps.
- Served semantics: PASS — descriptions identify the civilian noninstitutionalized universe, age floor by type, five-year vintage meaning, overlapping vintages, 90% margins, zero-universe interpretation, published versus derived margins, and district coverage limits. `non_additive` explicitly forbids treating summed disability types as a count of people with any disability. No fabricated `disability_type='all'` row exists.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T02:40:56.831813+00:00`; validation timestamp `2026-10-28T02:41:53.374558+00:00`; `passed: true`. Transform mtime is `2026-10-28T02:40:10.920828+00:00`, before both runtime artifacts. These UTC times fall on October 27 locally.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 26 recorded checks pass, including `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, and `canonical_vocabulary`. All 28 contract SQL checks passed in the successful transform run.
- Validator warnings explained: N/A — zero warnings. Independent metric-by-year completeness checks also found no unexplained nulls or era-local missing columns.
- §15b quality-check coverage (cross-column invariants authored): PASS — 18 authored checks plus 10 generated checks cover component/rate reconciliation, rate completeness and co-null rules, subset bounds, margin positivity/presence/formulas/published precision, sex and age partitions, shared universes, type-specific age floors, six-type total-row coverage, county/state and tract/county additivity, and geography exclusivity. Each quality entry has `type: sql`; the emitted names match the current authored/generated set.

## Manifest Verification

- Files processed coverage: PASS — all 420 expected inputs appear exactly once with the actual filename, vintage, row count, and complete column list. The other 60 sibling detailed files contain B18101/C18108 for `disability_status`, not this topic. No unexplained input omissions.
- Categorical and recode coverage: PASS — every mapping entry is correct against source labels; every `unmapped_count` is zero. The manifest's label axes represent the variable layout decoded by the transform, not literal string columns in the API payload. Independent label-derived reconstruction verified that layout against actual numeric cells.
- Row-count reconciliation: PASS — each vintage has 3,138 geography rows before the SDU filter, 3,136 afterward, and 348,096 gold rows; five vintages total 1,740,480. The recorded expansion factor `110.92925430210325` is `(3138 - 2) * 111 / 3138`. The manifest's derived `total_filtered: 0` is the expansion-aware tracker convention; `total_filtered_explicit: 10` correctly records the actual SDU removals.
- Metric stats sanity: PASS — independently recomputed all 30 metric/vintage summaries from final Parquet; counts, null counts, rounded null fractions/means, minima and maxima agree exactly. No read-loss events. All 433 mask events reconcile by source column and year to the raw sentinels or independently recomputed over-one margins.

Every categorical entry was reviewed:

| Axis | Complete source -> gold mapping | Result |
| --- | --- | --- |
| demographic | Total -> all; Male -> male; Female -> female | PASS; shared aliases, mutually exclusive sex members |
| disability_type | B18102 -> hearing; B18103 -> vision; B18104 -> cognitive; B18105 -> ambulatory; B18106 -> self_care; B18107 -> independent_living | PASS; Census table meanings match |
| age_bracket | Total -> all; Under 5 years -> under_5; 5 to 17 years -> 5_17; 18 to 34 years -> 18_34; 35 to 64 years -> 35_64; 65 to 74 years -> 65_74; 75 years and over -> 75_plus | PASS; table-specific floors enforced |

## Row and Join Accounting

- Bronze file/year disposition: PASS — 240 detailed files + 180 subject files processed; 60 sibling detailed files excluded as another topic's family. Across the five vintages, the processed batches contain 329,490 physical data records: 188,280 detailed and 141,210 subject records. Batch records repeat the same geography across disjoint column slices; they are not separate observations. All record widths are valid, and all per-batch headers are stable across vintages (84 level/batch signatures).
- Filter accounting: PASS — only SDUs `00003` (Fort Stewart School District) and `99999` (Remainder of Georgia) are removed, two source rows per vintage. Both lack a standard-district mapping. All other source geographies remain; zero universes and masked metrics retain their rows.
- Join accounting: PASS — checked uniqueness and exact geography-key equality for all 220 detailed batch joins, 160 subject batch joins, and 20 detailed/subject joins; zero unmatched keys on either side, zero name disagreements, zero multiplication. The SDU lookup has 180 unique keys in each direction; left joining 182 source districts preserves 182 rows before its explicit two-row filter. No unused standard-district mapping keys. Dimension lookups have no duplicate right keys or unmatched fact keys.
- Deduplication accounting: PASS — reconstructed keys are unique before dedup, and gold keys are unique after dedup. Each geography has exactly its expected 111 rows. Zero observations require a tie-break or are removed by dedup; the explicit `sort_col='num_population'` is moot.
- Aggregation/unpivot accounting: PASS — 111 output rows per retained geography: three sexes times each type's age bands plus its total. Both-sex counts sum the two sexes; sex-specific all-age difficulty counts sum the applicable bands; age-total universes are published B-table cells. All collapsed estimates and margins were independently recomputed, including the zero-cell rule. Published S1810 count/universe estimates match the corresponding B-table sums; published rounded percentages agree within 0.1 percentage point.

The following ledger applies separately to each of 2020, 2021, 2022, 2023, and 2024. Every individual input file was checked against its corresponding row in this ledger and its manifest entry.

| Level | B files / rows per file | S1810 files / rows per file | After each batch merge and subject join | SDUs filtered | Retained geographies | Before dedup = final gold rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| states | 12 / 1 | 9 / 1 | 1 | 0 | 1 | 111 |
| counties | 12 / 159 | 9 / 159 | 159 | 0 | 159 | 17,649 |
| districts | 12 / 182 | 9 / 182 | 182 | 2 | 180 | 19,980 |
| tracts | 12 / 2,796 | 9 / 2,796 | 2,796 | 0 | 2,796 | 310,356 |
| Total per vintage | 48 / 37,656 physical rows | 36 / 28,242 physical rows | 3,138 | 2 | 3,136 | 348,096 |

The detailed batch disposition is b1–b2 hearing, b3–b4 vision, b5–b6 cognitive, b7–b8 ambulatory, b9–b10 self-care, b11–b12 independent living. All nine S1810 batches participate in the source merge.

| Type | Non-total age bands | Rows per geography, including age total and all three sexes | Gold rows per vintage |
| --- | ---: | ---: | ---: |
| hearing | 6 | 21 | 65,856 |
| vision | 6 | 21 | 65,856 |
| cognitive | 5 | 18 | 56,448 |
| ambulatory | 5 | 18 | 56,448 |
| self_care | 5 | 18 | 56,448 |
| independent_living | 4 | 15 | 47,040 |
| Total | 31 | 111 | 348,096 |

Each sex value contributes 116,032 rows per vintage. The two excluded SDUs would otherwise produce 222 rows per vintage; their exclusion accounts for all 1,110 rows between the unfiltered expansion and final five-year gold total.

| Vintage | Gold rows | Zero-universe rate NULLs | Additional rate-MOE masks (>1) | Final rate-MOE NULLs | Raw selected S1810 sentinel cells masked |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2020 | 348,096 | 6,163 | 1,888 | 8,051 | 2,532 |
| 2021 | 348,096 | 6,255 | 2,000 | 8,255 | 2,458 |
| 2022 | 348,096 | 5,621 | 2,074 | 7,695 | 2,376 |
| 2023 | 348,096 | 5,080 | 1,996 | 7,076 | 2,138 |
| 2024 | 348,096 | 4,645 | 1,831 | 6,476 | 2,036 |
| Total | 1,740,480 | 27,764 | 9,789 | 37,553 | 11,540 |

Raw S1810 masks occur before the district filter, so their counts include inapplicable cells on subsequently excluded SDUs. They consist of 5,770 `-666666666.0` percent estimates and 5,770 paired `-222222222.0` margins. No B18102–B18107 metric contains a null, nonnumeric value, negative count, or annotation sentinel. All four served count/count-margin columns are populated in all years. Derived sex-specific margins exercise all formula paths: 612,418 subtraction, 979 addition fallback, 524,905 boundary-model, and 22,018 zero-universe rows.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate, file inventory, unchanged artifact timestamps during review, and manifest/validation ordering all agree.
- Contract freshness: PASS — current authored column declaration agrees with contract and all Parquet; schema hash reproduces; no legacy metadata dependency.
- Year coverage: PASS — all 2020–2024 source groups appear at all four gold levels; no extra years or stale partitions.
- Row preservation: PASS — exact key-set and metric reconciliation for every output row; only the documented SDUs are excluded.
- Column coverage: PASS — complete field lineage is recorded below. Proposed profile names `sex`/`age_group` are represented by canonical `demographic`/`age_bracket` without losing detail. All with-difficulty counts, universe counts, and applicable margins survive.
- Recode accuracy: PASS — all 16 explicit mapping entries match source variable semantics; strict mappings have no fallback output.
- Asian-family demographic recodes (§5b): N/A — this topic publishes sex, not race. S1810 race rows belong to the sibling topic and are not imported into this fact table.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — male and female are exclusive; `all` is the permitted aggregate lane. Overlapping disability types are a separate categorical with an explicit non-additivity declaration.
- Demographic collision aggregation before dedup (§5): N/A — each sex label maps one-to-one; no alias collisions or duplicate source groups.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — verified all actual schemas.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — geography identifiers are natural FKs; raw names, SDU codes, source component fields, and helper columns are not served.
- Canonical column vocabulary (§16): PASS — count names use `num_*`, the rate has no redundant `_pct`, and age/sex axes are consistent with the Census conventions. Education-specific vocabulary is inapplicable.
- Shared categorical utilities applied (§10a): N/A for grade and subject; sex keys use the effective slice of shared `DEMOGRAPHIC_ALIASES`, as appropriate for Census variable-derived axes.
- Tidy long format (§9): PASS — disability type, sex, and age are row axes, not metric-column suffixes.
- FK keys present in dimension tables (§13): PASS — all 159 county, 180 district, 2,796 tract, and 3 demographic keys resolve; dimension keys are unique. No school FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — headline rate/components, categorical enums, total-age/sex lanes, geography keys, and non-additive disability types reflect the actual data.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — string identifiers preserve leading zeros; year is Int32; estimates are Int64; rates and derived margins retain floating-point precision; required keys are populated; zeros remain estimates; sentinels and over-one margins become NULL without row loss. Null-spike and pre-export validation calls precede export, and generic contract validation is the final pipeline gate.

Field-level accounting:

| Gold field / excluded source field | Source and transformation | Disposition |
| --- | --- | --- |
| year | Vintage parsed from each source filename; no calendar/school-year offset | Preserved as Int32 vintage end year |
| county_fips | `state + county` on county rows | String FK; NULL at other levels |
| district_code | Source `school district (unified)` -> standard districts' `district_census_id` lookup | String FK; two documented unmatched SDUs filtered |
| tract_geoid | `state + county + tract` on tract rows | String FK; NULL at other levels |
| demographic | B-table sex blocks, with both-sex total | male/female/all, shared dimension |
| disability_type | Six table identities | Six exact type keys, no synthetic total |
| age_bracket | B-table age-cell labels, with applicable-age total | Seven possible keys; only eligible bands per type |
| num_with_difficulty | Published with-difficulty estimates; sum sexes and/or ages for totals | Exact integer counts |
| num_population | Published age, sex, or type universe; both-sex age row sums male + female | Exact integer denominator |
| difficulty_rate | `num_with_difficulty / num_population` | Float64; NULL only at zero universe in current inputs |
| num_with_difficulty_moe | B margin for sex/band leaf; S1810 C02 for both sexes; zero-aware quadrature for sex/all ages | Published or derived Float64 margin |
| num_population_moe | Published B margin; S1810 C01 on both-sex age bands | Published Int64 margin |
| difficulty_rate_moe | S1810 C03 margin / 100 for both sexes; declared ratio/boundary formula for individual sexes | Float64; >1 results masked and recorded |
| B-table no-difficulty cells and their margins | Complement category explicitly excluded by the source profile and transform design | Validly excluded; checked every no-difficulty estimate equals universe minus with-difficulty |
| NAME; raw state/county/tract components; raw SDU | Labels or intermediate keys, superseded by dimension/FK fields | Validly excluded from facts |
| S1810 rows 001–018 | Any-disability/race/sex/age statistics | Sibling topic's family; not served here |
| S1810 type rows' broader under-18 / 18–64 / 65+ aggregates | Overlap the selected detailed age bands | Validly excluded to preserve a non-overlapping age partition |
| S1810 C01 on six type-header rows | Structurally inapplicable, not a denominator | Excluded; published B-table type universe used |

Of the 414 S1810 numeric variables per geography, 210 selected cells provide this topic's published comparisons/margins; 108 belong to rows 001–018, 84 to overlapping broader age rows, and 12 to inapplicable type-header C01 fields. This accounts for the full subject-table schema.

## Spot Checks

Source row numbers below are one-based data rows, excluding the JSON header row. Bronze filenames are relative to their named directory under `data/bronze/census/acs/`; gold filenames are under `data/gold/census/disability_by_type/`.

### Check 1: Earliest vintage, both-sex/all-age hearing aggregate

- Bronze: `disability_by_type/acs5_2020_states_b1.json` and `b2.json`, row 1 (Georgia). Hearing with-difficulty cells 004/007/010/013/016/019/023/026/029/032/035/038 contain `2030, 6125, 11075, 61549, 53515, 58932, 939, 4979, 8544, 41087, 27515, 59002`; sum = `335292`. `B18102_001E/M = 10321846 / 1943`. Sibling `acs5subject_2020_states_b4.json` has `S1810_C02_019E/M = 335292 / 4886`; `b7.json` has C03 estimate/margin `3.2 / 0.1`.
- Transform path: `row_sources()` lines 332–364; `assert_subject_matches()` lines 885–908; `row_frame()` lines 914–962; `derive_rate()` lines 990–1031.
- Gold: `year=2020/states.parquet`, `(all, hearing, all)`: count `335292 ±4886`, universe `10321846 ±1943`, rate `335292 / 10321846 = 0.03248372432605563`, margin `0.1 / 100 = 0.001`; all geography FKs NULL.
- Result: MATCH — counts aggregated exactly, published aggregate uncertainty retained, rate correctly derived rather than copied from a rounded percent.

### Check 2: Latest county, sex-specific leaf and rate formula

- Bronze: `disability_by_type/acs5_2024_counties_b7.json`, row 1, Appling County. `B18105_015E/M = 555 / 57` (male age 75+ universe); `B18105_016E/M = 151 / 81` (with ambulatory difficulty).
- Transform path: B-table layout in `row_sources()` lines 332–364; `row_frame()` lines 914–962; ratio formula in `derive_rate()` lines 990–1031 through `_acs.moe_ratio`.
- Gold: `year=2024/counties.parquet`, `(13001, male, ambulatory, 75_plus)`: population `555 ±57`, difficulty count `151 ±81`, rate `151/555 = 0.27207207207207207`, margin `sqrt(81² - (151/555)² * 57²) / 555 = 0.14324606017862784`.
- Result: MATCH — published leaf cells preserved and ratio formula reconciles.

### Check 3: Age collapse and zero-aware count-margin recomputation

- Bronze: the same `acs5_2024_counties_b7.json`, row 1. Male ambulatory with-difficulty estimates at cells 004/007/010/013/016 are `[0,46,284,56,151]`, with margins `[23,55,99,61,81]`. Published male universe `B18105_002E/M = 8603 / 176`.
- Transform path: sex-total source construction lines 353–354; `row_frame()` lines 933–938 passes both margins and estimates to `_acs.moe_sum`; `derive_rate()` lines 990–1031.
- Gold: `(2024, 13001, male, ambulatory, all)` has count `537`; margin `sqrt(23² + 55² + 99² + 61² + 81²) = 153.74329253661767`; universe `8603 ±176`; rate `537/8603 = 0.06242008601650587`; rate margin `0.017825210133832647`.
- Result: MATCH — an actual collapsed-row formula was recomputed. The single zero-estimate cell enters once; the exhaustive audit additionally checked the largest-zero-margin rule on every aggregate with multiple zero cells.

### Check 4: Cognitive age floor and published S1810 margins

- Bronze: `disability_by_type/acs5_2024_counties_b5.json`, Appling row 1: male/female 5–17 universe cells `B18104_003E = 1849`, `_019E = 1518`; with-difficulty cells `_004E = 42`, `_020E = 20`. Sibling S1810 row 040 (labeled population under 18 within cognitive difficulty) publishes C01 `3367 ±7` in `acs5subject_2024_counties_b2.json`, C02 `62 ±65` in `b5.json`, C03 `1.8 ±1.9` in `b8.json`.
- Transform path: cognitive spec lines 272–280; subject equality checks lines 885–908; `row_frame()` lines 914–962.
- Gold: `(2024, 13001, all, cognitive, 5_17)` has population `1849 + 1518 = 3367 ±7`, with difficulty `42 + 20 = 62 ±65`, rate `62/3367 = 0.018414018414018414`, rate margin `1.9/100 = 0.019`. No cognitive under-5 row exists.
- Result: MATCH — the question's age-5 floor is preserved; the S1810 label does not cause under-5 population to enter the denominator.

### Check 5: SDU-to-standard-district enrichment

- Bronze: `disability_by_type/acs5_2024_districts_b12.json`, row 74, Fulton County School District, SDU `02280`. Female 75+ independent-living universe `B18107_025E/M = 17895 / 693`; with-difficulty cell `_026E/M = 4697 / 539`. The standard districts dimension maps `02280` uniquely to district `660`.
- Transform path: `transform_group()` lines 1060–1062 calls `_acs.assemble_geography` and `_acs.sdu_to_district_code`; female source layout is decoded by `row_sources()`.
- Gold: `year=2024/districts.parquet`, `(660, female, independent_living, 75_plus)`: `4697 ±539` of `17895 ±693`, rate `0.26247555183012017`, margin `0.028353201112639777`; county and tract FKs NULL.
- Result: MATCH — one source geography maps to one standard district, with no charter duplication or failed lookup.

### Check 6: Both annotation sentinels, zero universe, and tract key

- Bronze: `disability_by_type/acs5_2024_tracts_b1.json`, row 163, tract components `13 / 029 / 980000` (Bryan County tract 9800): `B18102_001E/M = 0 / 14`. Sibling `acs5subject_2024_tracts_b4.json` gives S1810 hearing C02 `0 ±14`; `b7.json` gives C03 estimate `-666666666.0` and margin `-222222222.0`.
- Transform path: `load_subject()` lines 834–862 nulls annotation cells; `row_frame()` and `derive_rate()` preserve counts and null the rate where the denominator is zero; geography assembly is called at line 1060.
- Gold: `year=2024/tracts.parquet`, `(13029980000, all, hearing, all)`: both counts remain `0`, both count margins remain `14`, rate and rate margin are NULL. County/district FKs are NULL.
- Result: MATCH — both sentinel forms have a documented disposition; no zero is converted to suppression and no zero-universe row disappears.

### Check 7: Derived impossible margin is masked without losing a valid rate

- Bronze: `disability_by_type/acs5_2024_tracts_b1.json`, row 108, Bibb tract `13021012200`: male under-5 hearing universe `B18102_003E/M = 3 / 30`, with difficulty `_004E/M = 0 / 14`.
- Transform path: `derive_rate()` lines 990–1031 uses the zero-percent model; `transform_group()` line 1073 calls `_acs.null_moe_over_one` and records its mask.
- Gold: `(2024, 13021012200, male, hearing, under_5)` retains population `3 ±30`, count `0 ±14`, and rate `0.0`. With AW=19, `R=min(2.3*19/3,0.5)=0.5`; derived margin `1.645*sqrt(0.5*(1-0.5)*19/3)=2.069912941003397`, so only the rate margin becomes NULL.
- Result: MATCH — valid values and the observation survive; the mask agrees with contract prose, range guards, and manifest counts.

### Check 8: Negative/disposition trace for excluded source districts

- Bronze: `disability_by_type/acs5_2024_districts_b1.json`, rows 2 and 182: SDU `00003`, Fort Stewart School District, hearing universe `6079`; SDU `99999`, Remainder of Georgia, hearing universe `7399`.
- Transform path: `transform_group()` lines 1061–1062 invokes the shared standard-district lookup. Neither code appears in the 180-row standard map; its explicit filter logs and records exactly these two removals. Manifest `filtered_explicit` is two for 2024 and ten across all vintages.
- Gold: `year=2024/districts.parquet` contains 180 mapped standard districts and 19,980 rows, exactly `(182-2)*111`; no unmapped or fabricated district row. The contract documents Census-only district exclusions.
- Result: MATCH — both exclusions follow the domain's explicit geography rule and account for the full district row reduction.

## Notes

- No required fixes or unresolved accuracy risks were identified. This is a completed audit, with no early-stop checks deferred.
- Existing runtime validation was read, not rewritten. The audit did not invoke the transform, change approval state, regenerate any artifact, or modify bronze, gold, contracts, code, or supporting docs. Only this report was created.
- Independent recomputation used raw JSON, current unique dimension mappings, external Census labels, and scalar arithmetic. Schema-projection helpers were used separately only to verify agreement between the authored contract declaration and the emitted artifact.
- Input identity: transform SHA-256 `582ecfe94b6fdee379b4b188b6e25d885d2e8a2d816d4ac38b6f9884cde33ae7`; contract SHA-256 `c7bc79ba7de0b83f07dde6a1f2352ddbaa541fd1c6d6c3de59bbb277aafd3720`; manifest SHA-256 `df31ae0ba151d76c32070524507b2f47cede945187a727b0e78cf5670ced0246`; validation SHA-256 `5deb4444a2c73e0424c75a601d69685c124cf7b8eac6a0fca748324fbb0ec402`.
- Review scope is fidelity to the supplied bronze and the project's declared ACS approximation rules. It does not establish the underlying survey estimates as exact population counts or recompute Census uncertainty from respondent-level replicate weights.
