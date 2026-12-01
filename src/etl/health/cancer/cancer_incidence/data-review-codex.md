# Data Review: cancer_incidence

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 606 bronze files, 96,960 gold observations and 775,680 metric cells reconcile, including suppression, scaling and the under-20 mask. One emitted usage instruction incorrectly treats rounded annual averages as recoverable exact five-year totals.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 606 source SHA-256 checksums match the profiling report; actual inventory and manifest inventory agree exactly. Current transform/reader predate generation; validation follows the manifest and contract.
- Independently parsed every CSV with Python's CSV reader, deriving categories from report titles and the year from the diagnosis window. Compared all expected rows to both actual Parquet files. Keys, rates, rate CIs, counts and NULL positions match exactly; fraction conversions differ by at most 1.11e-16 from independent Python division (comparison tolerance 1e-14).
- Separately ran the reader and pure transformation helpers in memory, reproducing gold exactly without invoking main(), export, contract emission or validator output writes.
- Independence: no prior Claude or Codex review was read. Only this report was written.

## Files Reviewed

- Transform: `src/etl/health/cancer/cancer_incidence/transform.py`
- Shared reader/maps: `src/etl/health/cancer/_scp.py`; inventory/code definitions in `src/etl/health/cancer/download.py`.
- Contract: `contracts/health/cancer_incidence.odcs.yaml`
- Bronze files: all 606 CSVs under `data/bronze/health/cancer/cancer_incidence/`, including both header variants, every data record, actual title/category labels and representative source footnotes; `bronze-data-structure.md` including its complete checksum table.
- Gold files: `data/gold/health/cancer_incidence/year=2023/counties.parquet` (96,354 rows) and `data/gold/health/cancer_incidence/year=2023/states.parquet` (606 rows). No additional gold Parquet files exist.
- Manifest: `data/gold/health/cancer_incidence/_transform_manifest.json`
- Validation report: `data/gold/health/cancer_incidence/_validation.json`
- Dimensions: `data/gold/_dimensions/{counties,tracts,demographics}.parquet` and corresponding `contracts/_dimensions/*.odcs.yaml` contracts.
- Supporting docs: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, health source catalog B2; relevant data-cleaning standards/checklist and bronze profiling, transform, review, fix-from-reviews and full-pipeline instructions.
- Utilities: relevant harmonization, collision guard, deduplication, geography nulling, manifest, metadata, contract emitter/reader, vocabulary and generic validator code. The mortality sibling was consulted only for same-source metric conventions.

## Contract Verification

- Schema/parquet column match: PASS — both Parquet files have the contract's 15 columns in declaration order; current transform COLUMNS agrees.
- Column roles and grain: PASS — natural grain is `(year, county_fips, tract_geoid, demographic, sex, cancer_site, stage)`; 96,960 distinct tuples. Year is Int32, keys/categories are String, annual cases Int64, and seven other metrics Float64. Required year/categories contain no NULLs; nullable geography keys correctly encode state/county rows.
- Metric units and derived quality checks: PASS — rate and both rate CIs use `rate_per_population`, annual cases `count`, and late-stage share `proportion`. Signed fractional AAPC and its CIs intentionally omit unit because the vocabulary has no signed fractional-change unit. There is exactly one key metric. Annual counts are not tagged as components of the age-adjusted rate, as the explicit health-domain rule requires; no unsupported pooling formula is declared.
- Categorical enums: PASS — actual bronze, manifest and gold agree on 23 sites, six demographic values, three sexes and two stages. All 34 map entries were checked semantically; no fallback or unmapped value.
- Detail levels and layout metadata: PASS — counties/states, default counties, year partition, local/S3 paths, `health/cancer_incidence/year={year}/{detail}.parquet`, 2023–2023 range and available year [2023] match disk. `year_meaning` identifies the pooled 2019–2023 diagnosis window. Dependent-filter notes explain sex-specific sites and the 18 staged sites.
- Foreign-key descriptors: PASS — county, tract and demographic FKs target the corresponding unique global natural keys.
- Schema hash/version consistency: PASS — version 1.0.0; independently recomputed hash `a5d6e0dc244871457abfe02453b01f73718cc7b210004273dac77fbb75d22c8c` matches.
- Usage/count interpretation: FAIL — transform lines 792–793 emit “multiply by 5 for the window's total,” although the source annual count is rounded. A published 3 yields 15 under that instruction, contradicting the source's minimum of 16 unsuppressed cases. The count column itself accurately documents the rounding; the conflicting usage guidance is Required Fix 1.
- NULL/additivity semantics: PASS — publisher suppression becomes NULL, no numeric zero counts are fabricated, and descriptions explain suppressed zeros. The under-20 mask is documented on affected metrics. Site and all/late-stage overlap have non-additive declarations. Rates remain published age-adjusted figures.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-28T06:45:57.734721+00:00` follows manifest `2026-10-28T06:44:55.311170+00:00`; passed=true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passes, zero failures and zero warnings; includes all 26 contract SQL checks.
- Validator warnings explained: N/A — none. The high NULL rates have complete source-backed accounting below.
- §15b quality-check coverage (cross-column invariants authored): PASS — 16 authored checks cover place completeness, structural tract NULLs, sex/site and stage/site applicability, co-suppression, rate/CI bounds, minimum published counts, trend co-NULLs/CI/applicability, late-share applicability and count reconciliation, late-stage subset bounds, sex totals, county/state count bounds, the under-20 mask and the health year floor. Ten derived checks cover non-empty output, enums and unit ranges.
- Saved validation was inspected without rewriting it.

## Manifest Verification

- Files processed coverage: PASS — exactly 606 unique files; each entry's actual header, 161 data rows, year and era match independent parsing. All files describe 2019–2023: 342 all-stage reports with 14 columns and 264 late-stage reports with 11.
- Categorical and recode coverage: PASS — actual labels equal `bronze_values_seen` and each map's domain; output values equal actual gold and contract enums; every `unmapped_count` is zero.
- Row-count reconciliation: PASS — 97,566 bronze rows minus 606 recorded U.S. comparator rows equals 96,960 gold rows; expansion factor 160/161. No read-loss events, unexplained filtering or extra Parquet files.
- Metric stats sanity: PASS — independently recomputed non-NULL/NULL counts, minima, maxima, rounded means and NULL fractions match every final metric summary.
- Marker/mask accounting: PASS — 81,753 rate/CI/count suppression cells, 47,255 trend suppression cells and 37,636 late-share suppression cells match the manifest. Omitted rank and rural/urban marker counts also match. Four mask events each account for 110 newly NULL values.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every CSV has 161 distinct FIPS: U.S., Georgia and the same 159 counties. Each feeds year 2023. Only profiling/provenance Markdown files are outside the CSV inventory.
- Filter accounting: PASS — only FIPS 00000 is excluded, once per file: 342 all-stage and 264 late-stage rows. Titles, headers and footnotes are report framing. All suppressed Georgia observations remain.
- Join accounting: PASS — geography validation matches 160 distinct source FIPS/name pairs to 160 unique lookup keys (159 counties plus Georgia), with zero unmatched keys on either side, no multiplication and no name disagreements. This check does not change fact rows. Childhood comparison matches 2,880 under-20 to 2,880 under-15 rows one-to-one on county/race/sex, including NULL state FIPS: no unmatched keys or multiplication.
- Serving FK accounting: PASS — dimensions have unique keys: 159 counties, 2,796 tracts, 57 demographics. Gold uses all 159 counties and six demographics, with zero unmatched keys; no tract key is populated. The 2,796 unused tracts and 51 unused demographics are outside this source's scope.
- Deduplication accounting: PASS — zero duplicate natural-key groups before dedup and after geography nulling/export; 96,960 -> 96,960. County/state handling covers every row; annual-count tie-break is unused.
- Aggregation/unpivot accounting: N/A — no collapsed source rows or wide-to-long expansion. Concatenation introduces only structurally inapplicable NULL columns across the two report schemas. State rows are preserved publisher observations, not computed rollups. Concrete count/share recomputations appear below.

### File, schema and detail-level ledger

Every individual CSV and its manifest entry were checked: 161 source rows -> one excluded U.S. row + 160 gold rows. No ragged/skipped data records.

| Variant, year=2023 | Files | Bronze | U.S. excluded | Gold states | Gold counties | Gold total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All stages | 342 | 55,062 | 342 | 342 | 54,378 | 54,720 |
| Late stage | 264 | 42,504 | 264 | 264 | 41,976 | 42,240 |
| Total | 606 | 97,566 | 606 | 606 | 96,354 | 96,960 |

Parsing, categorical mapping, key/type projection, deduplication, geography nulling and masking each retain all 96,960 Georgia observations. Export only partitions them. Each county has exactly 606 rows.

### Cancer-site ledger

For each site, the file count also equals its excluded U.S. row count. Each file yields one state and 159 county observations.

| cancer_site | Files | Bronze rows | Gold all-stage | Gold late-stage |
| --- | ---: | ---: | ---: | ---: |
| all | 18 | 2,898 | 2,880 | 0 |
| bladder | 36 | 5,796 | 2,880 | 2,880 |
| brain_and_other_nervous_system | 36 | 5,796 | 2,880 | 2,880 |
| breast_female | 12 | 1,932 | 960 | 960 |
| breast_female_in_situ | 6 | 966 | 960 | 0 |
| cervix | 12 | 1,932 | 960 | 960 |
| childhood_under_15 | 18 | 2,898 | 2,880 | 0 |
| childhood_under_20 | 18 | 2,898 | 2,880 | 0 |
| colon_and_rectum | 36 | 5,796 | 2,880 | 2,880 |
| esophagus | 36 | 5,796 | 2,880 | 2,880 |
| kidney_and_renal_pelvis | 36 | 5,796 | 2,880 | 2,880 |
| leukemia | 18 | 2,898 | 2,880 | 0 |
| liver_and_bile_duct | 36 | 5,796 | 2,880 | 2,880 |
| lung_and_bronchus | 36 | 5,796 | 2,880 | 2,880 |
| melanoma_of_the_skin | 36 | 5,796 | 2,880 | 2,880 |
| non_hodgkin_lymphoma | 36 | 5,796 | 2,880 | 2,880 |
| oral_cavity_and_pharynx | 36 | 5,796 | 2,880 | 2,880 |
| ovary | 12 | 1,932 | 960 | 960 |
| pancreas | 36 | 5,796 | 2,880 | 2,880 |
| prostate | 12 | 1,932 | 960 | 960 |
| stomach | 36 | 5,796 | 2,880 | 2,880 |
| thyroid | 36 | 5,796 | 2,880 | 2,880 |
| uterus | 12 | 1,932 | 960 | 960 |
| Total | 606 | 97,566 | 54,720 | 42,240 |

Each of the six demographic values has 9,120 all-stage + 7,040 late-stage = 16,160 rows. By sex, these counts are all 16,320 + 12,480; female 21,120 + 16,320; male 17,280 + 13,440. Differences follow the sex-specific source sites.

Row counts, populated annual-count cells and annual-count sums reconcile exactly by year, stage, demographic, sex, site and all 606 site/stage/race/sex combinations. These comparisons include overlapping total/category lanes and are audit checks, not public aggregate totals.

## Reconciliation Checks

- Artifact freshness: PASS — checksum/inventory checks pass; no source file postdates the manifest. Transform mtime `2026-10-28T06:44:53.618845+00:00` precedes generation; contract emission and validation follow gold generation.
- Contract freshness: PASS — current authored columns, units, required flags, grain, schema hash and actual gold agree; no `_metadata.json` dependency or evidence used.
- Year coverage: PASS — all 606 titles specify 2019–2023; only year=2023 exists, following the health end-year convention. Schemas are concurrent report variants, not different temporal eras.
- Row preservation: PASS — exhaustive source-key accounting, no missing/extra Georgia row or unexplained shift.
- Column coverage: PASS — every key, metric and categorical has lineage below; optional rank statistics, rural/urban and redundant trend label have explicit exclusions.
- Recode accuracy: PASS — every actual title maps semantically correctly, with title/file-code agreement; no fabricated unknown/other fallback.
- Asian-family demographic recodes (§5b): PASS — explicitly combined Asian/Pacific Islander Non-Hispanic -> `asian_pacific_islander`; neither split key occurs.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — four non-Hispanic race groups plus Hispanic of any race are mutually exclusive; only all overlaps. No synthetic rollup; sex stays a separate crossed categorical.
- Demographic collision aggregation before dedup (§5): N/A — six one-to-one race labels and zero collisions/duplicate source grains.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — all 15 positions verified in both Parquet files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only keys, categoricals and eight metrics.
- Canonical column vocabulary (§16): PASS — saved vocabulary check passes; metric names convey annual averages, per-100k rates and fractional shares. Education-specific vocabulary does not apply.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject. Source-specific race labels are checked against shared aliases and canonical keys.
- Tidy long format (§9): PASS — no demographic/year/site/stage categories encoded as metric columns.
- FK keys present in dimension tables (§13): PASS — 159/159 county and 6/6 demographic keys resolve; all tract keys NULL; no school/district keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — structure, filters and FK joins agree with gold, but the contract's usage guidance directs consumers to reconstruct an exact period total from a rounded annual average (Fix 1).
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL for count-interpretation guidance (Fix 1); otherwise data handling passes — IDs remain strings, counts Int64, year Int32, rates/fractions Float64; suppression, detail-level geography and partitions are correct. Mask preserves rows and independent metrics; possible extreme rates are retained. Required pre-export checks, final manifest stats, contract emission and generic validation occur in sequence.

### Field-level lineage

Positions below are one-based source CSV columns.

| Gold field | Source and disposition |
| --- | --- |
| year | Pinned title window 2019–2023 -> end-year Int32 2023. |
| county_fips | Column 2 retained as String; state 13000 -> NULL by shared geography rules; U.S. 00000 excluded. |
| tract_geoid | Typed NULL: source reports state/counties, no tracts. |
| demographic | Verified race code/subtitle -> six canonical race keys. |
| sex | Verified sex code/subtitle -> all/male/female. |
| cancer_site | Verified site code/title -> 23 sites; childhood age restriction implied by site. |
| stage | Verified stage code/title -> all/late. |
| age_adjusted_incidence_rate_per_100k | Column 4, unchanged per-100k scale; * -> NULL; documented under-20 mask. |
| age_adjusted_incidence_rate_per_100k_ci_lower | Column 5, unchanged; same suppression/mask. |
| age_adjusted_incidence_rate_per_100k_ci_upper | Column 6, unchanged; same suppression/mask. |
| avg_annual_cases | Column 10 -> Int64; 3 or fewer -> NULL, actual numeric 3 retained; same under-20 mask. Remains annual average. |
| pct_of_all_stage_cases | Late-stage column 11 / 100; * -> NULL; structurally NULL on all-stage rows. |
| recent_trend_aapc | All-stage column 12 / 100, signed; * -> NULL; structurally NULL on late-stage rows. |
| recent_trend_aapc_ci_lower | All-stage column 13 / 100, distinct from rate CI column 5; same trend NULL rules. |
| recent_trend_aapc_ci_upper | All-stage column 14 / 100, distinct from rate CI column 6; same trend NULL rules. |

Other fields: names and rural/urban are geography attributes, excluded from facts; rural/urban is constant per county (85 rural, 74 urban). CI*Rank and its CIs are optional ordering statistics explicitly excluded. The all-stage column-11 trend label follows the retained AAPC CI exactly on every row, verified by current code. Filename age codes are all ages except the two explicitly age-specific childhood sites.

### Metric/NULL accounting

| Metric | Non-NULL | NULL | Minimum | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Incidence rate per 100k | 15,097 | 81,863 | 0.4 | 1,039.1 |
| Rate CI lower | 15,097 | 81,863 | 0.2 | 817.6 |
| Rate CI upper | 15,097 | 81,863 | 0.5 | 2,411.0 |
| Average annual cases | 15,097 | 81,863 | 3 | 58,637 |
| Late-stage share | 4,604 | 92,356 | 0.051 | 1 |
| AAPC fraction | 7,465 | 89,495 | -0.497 | 0.573 |
| AAPC CI lower | 7,465 | 89,495 | -0.745 | 0.170 |
| AAPC CI upper | 7,465 | 89,495 | -0.202 | 1.116 |

- Rate, both rate CIs and count: 81,753 source suppression cells + 110 newly masked under-20 cells = 81,863 NULLs per column.
- AAPC and both trend CIs: 47,255 source suppression cells + 42,240 inapplicable late-stage rows = 89,495 NULLs per column.
- Late-stage share: 37,636 source suppression cells + 54,720 inapplicable all-stage rows = 92,356 NULLs.

All 2,880 under-20/under-15 source rate/CI/count pairs are identical; 110 pairs contain published numbers. Masking changes exactly those 110 values in each affected column, retaining all rows. All 84 published under-20 trends survive; under-15 has 62. AAPC values differ in 81 paired rows, including missing-versus-present differences.

## Spot Checks

Bronze paths below are relative to `data/bronze/health/cancer/cancer_incidence/`. Gold keys always include year=2023 and tract_geoid=NULL.

### Check 1: Published all-stage state row

- Bronze: `incd_c001_r00_s0_a001_st999.csv:10`, Georgia 13000: rate 473.1, CI 471.4–474.9, cases 58,637; AAPC 0.0%, CI -0.1%–0.1%.
- Transform path: `parse_metrics` lines 1243–1269; `to_gold_frame` 1317–1334; shared geography nulling 1413–1417.
- Gold: states file, demographic=all/sex=all/site=all/stage=all, county_fips=NULL; rate/CI/count unchanged; AAPC 0, CI -0.001–0.001.
- Result: MATCH — state observation preserved, not synthesized.

### Check 2: All-stage county and repeated CI headers

- Bronze: `incd_c047_r00_s0_a001_st999.csv:12`, Heard 13149: rate 102.2, CI 81.1–127.7, cases 17; AAPC 0.0%, CI -1.9%–2.0%.
- Transform path: positional all-stage map; `parse_metrics` 1243–1269 and `map_categoricals` 1295–1314.
- Gold: counties file, 13149/all/all/lung_and_bronchus/all; same rate/CI/count; AAPC 0, CI -0.019–0.020.
- Result: MATCH — rate and trend CI positions remain distinct.

### Check 3: Late-stage schema and formula

- Bronze: `incd_c047_r00_s0_a001_st211.csv:10`, Georgia: rate 36.1, CI 35.6–36.6, cases 4,633, late share 67.0%. All-stage sibling line 10: cases 6,916, rate 54.4.
- Transform path: late-stage map and `parse_metrics` 1243–1269; authored count/share quality check.
- Gold: states file, all/all/lung_and_bronchus/late; rate/CI/count unchanged, share 0.670; trend fields NULL.
- Result: MATCH — 67.0/100 = 0.670. Independent count ratio 4,633/6,916 = 0.6698958936 differs by 0.0001041064, below allowance 1/6,916 + 0.0005 = 0.0006445922. All 4,604 published late shares pass this recomputation. No collapsed-row formula exists.

### Check 4: Combined Asian/Pacific Islander

- Bronze: `incd_c001_r48_s0_a001_st999.csv:40`, subtitle Asian/Pacific Islander Non-Hispanic, Cobb 13067: rate 272.7, CI 249.5–297.4, cases 114; trend -0.2%, CI -0.9%–0.8%.
- Transform path: verified race title/code; `map_categoricals` 1295–1314 and percentage conversion 1267–1269.
- Gold: counties file, 13067/asian_pacific_islander/all/all/all; same rate/CI/count; AAPC -0.002, CI -0.009–0.008.
- Result: MATCH — combined source bucket retained without fabricated split rows.

### Check 5: Suppressed row retained

- Bronze: `incd_c047_r38_s0_a001_st211.csv:71`, Fulton 13121, non-Hispanic AIAN: rate/CIs/share *, count 3 or fewer.
- Transform path: shared marker-aware `parse_number`, called at 1246–1251.
- Gold: counties file, 13121/native_american/all/lung_and_bronchus/late; all eight metrics NULL, exactly one observation present.
- Result: MATCH — no zero/3 fabrication and no suppressed-row loss.

### Check 6: Sex-specific site

- Bronze: `incd_c055_r00_s2_a001_st999.csv:52`, female breast, Fulton 13121: rate 141.7, CI 137.4–146.1, cases 845; trend 0.1%, CI -0.1%–0.3%.
- Transform path: title pins, site/sex maps, `parse_metrics`.
- Gold: counties file, 13121/all/female/breast_female/all; same rate/CI/count; AAPC 0.001, CI -0.001–0.003.
- Result: MATCH — no fabricated both-sex breast row.

### Check 7: Under-20 source-copy mask

- Bronze: `incd_c515_r00_s0_a015_st999.csv:10`, Georgia: rate 15.9, CI 15.1–16.7, count 329; trend -1.3%, CI -3.8%–0.0%. Matching under-15 file repeats rate/CI/count. Their U.S. rows at line 11 differ: under 15 rate 16.4/count 9,945; under 20 rate 18.4/count 15,199.
- Transform path: `check_childhood_copy` 1342–1357 and `null_childhood_under_20` 1360–1379.
- Gold: states file, all/all/childhood_under_20/all; rate/CI/count NULL, AAPC -0.013 with CI -0.038–0 retained. Under-15 figures remain published.
- Result: MATCH — documented defect handling; all 2,880 source pairs checked, 110 newly masked numeric cells per affected column.

### Check 8: Negative disposition — U.S. excluded

- Bronze: `incd_c001_r00_s0_a001_st999.csv:11`, U.S. 00000: rate 453.4, cases 1,872,272.
- Transform path: `drop_us_rows` 1184–1195 validates label/FIPS and records the explicit filter.
- Gold: no national row/FIPS 00000 or replacement Georgia row carrying these figures.
- Result: MATCH — one of exactly 606 legitimate scope exclusions.

### Check 9: Count reconciliation without averaging rates

- Bronze: Georgia all-site/all-race sex files give male annual cases 30,355 and female 28,282; both-sex total 58,637. The 159 county counts sum to 58,634. Five named state race groups sum to 58,241.
- Transform path: count pass-through; no derived state/sex/race rows; authored sex/county reconciliation checks.
- Gold: identical counts and differences.
- Result: MATCH — 30,355 + 28,282 = 58,637; county/state difference -3 is within rounded-average tolerance. Named race groups total 99.3247% of all, consistent with other/unknown races remaining only in all; no residual is fabricated. Rates are not added or averaged.

### Check 10: Rounded average cannot recover the exact period count

- Bronze: `incd_c001_r05_s1_a001_st999.csv:12`, Oconee 13219, Hispanic men, all sites/all stages: numeric annual average 3, published rate 978.5. The same file's footnote at line 203 says counts below 16 records in the area/sex/race category are suppressed.
- Transform path: `parse_metrics` preserves the numeric 3 correctly; USAGE at `src/etl/health/cancer/cancer_incidence/transform.py:792–793` then instructs multiplication by five for the period total.
- Gold: counties file contains that exact key with `avg_annual_cases=3` and rate 978.5. The emitted `contracts/health/cancer_incidence.odcs.yaml` usage at line 22 repeats the instruction, although its count description correctly says a shown 3 means at least 16 cases.
- Result: MISMATCH in interpretation — 3 * 5 = 15 cannot be the actual unsuppressed period count. This affects the served contract guidance, not the accuracy of the stored average.

## Required Fixes

### Fix 1: Describe five times the annual average as an approximation

- **Severity**: MEDIUM
- **Issue**: The emitted usage guidance tells consumers to multiply `avg_annual_cases` by five for the window's total, without stating that the source annual average is rounded and the exact total cannot be recovered. It can produce a demonstrably impossible exact count.
- **Evidence**: Bronze `data/bronze/health/cancer/cancer_incidence/incd_c001_r05_s1_a001_st999.csv:12` publishes Oconee County (13219), Hispanic men, all sites/all stages, with annual average 3 and rate 978.5. Its line-203 footnote suppresses any count below 16 over the period. Gold `data/gold/health/cancer_incidence/year=2023/counties.parquet` preserves the key and numeric average 3 correctly; the transform's USAGE and emitted contract usage (`contracts/health/cancer_incidence.odcs.yaml:22`) instruct multiplication by five, yielding 15 instead of a source-compatible count of at least 16. The transform's own count description at lines 1011–1014 explicitly confirms rounding and that a published 3 means 16 or more cases.
- **Location**: `src/etl/health/cancer/cancer_incidence/transform.py:792–793` (USAGE, passed to `write_data_dictionary` at line 1457).
- **Suggested fix**: Change USAGE to say annual counts are rounded publisher averages; multiplying by five gives only an approximate five-year count, not the exact total. State that the exact period count is unavailable in this table. Preserve the published average and suppression. Re-run the transform to emit consistent contract guidance and fresh validation; no new metric or schema change is needed.

## Notes

- Numeric reconciliation passes for the current 2019–2023 snapshot; the required change concerns emitted interpretation guidance. This audit does not approve serving or remove the documented under-20 mask.
- The source-copy pattern was verified locally; this audit does not establish the corrected upstream under-20 figures. A changed source release must trigger reconsideration of the existing mask. Retained trends are direct source values, not reconstructed from masked rates.
- Scripts ran from standard input with bytecode writes disabled. No intermediate files, code, data, contracts or validation output were written.
- Transform SHA-256: `9f40009a043f51e839efd59175dc246972d8598ca67afcee2145cf63bce195a9`.
- Contract SHA-256: `d426e9b6227609e07bbc13300ea105cb18cd0a6cb717aa225ca253ed2b8b7c47`.
- Counties Parquet SHA-256: `9aa5bba36ee8f207e9e15ad4beedac8bdaf295b26624f5bff7c6704ee82e75e4`.
- States Parquet SHA-256: `4c4c0bcb4c2d409c4c6a7c9a5a8312d351281c8604f6ac5b1b72c49390a3af3b`.
