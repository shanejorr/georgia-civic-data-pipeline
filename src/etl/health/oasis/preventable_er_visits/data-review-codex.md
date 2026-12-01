# Data Review: preventable_er_visits

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction from the saved OASIS responses matches all 1,462,080 gold rows and all three metrics; no missing keys, extra keys, duplicate keys, incorrect recodes, or unexplained losses were found.

## Summary

- Review date: 2026-10-30.
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the shared helpers actually implementing the transformation.
- Artifact freshness: FRESH — both shared bronze inventories match their profiles' checksums, current code predates the successful run, and the contract, manifest, validation report and current Parquet agree.
- Method: read the raw gzip JSON and request sidecars, index the first row-major value block independently, select the documented race/ethnicity cells and payer/sex groups, apply the documented exclusions and masks, and compare the reconstructed frame with every gold row using a full, NULL-aware natural-key join. The page's saved row-dimension rules were reused; the transform's build, percent, residual and masking functions were not used to construct expected values. Condition and payer dictionaries were checked semantically and against observed source labels before use.
- Checks ran in memory. Only this report was written; the transform, contracts, bronze, gold and validation artifacts were not changed. Prior review reports were not read.

## Files Reviewed

- Transform: `src/etl/health/oasis/preventable_er_visits/transform.py`.
- Shared implementation: `src/etl/health/oasis/_acsc.py`, `_dtt.py`, `_rate_topic.py`, `_hospital.py`, and `_payer.py`.
- Contract: `contracts/health/preventable_er_visits.odcs.yaml`.
- Bronze files: all 182 response files and matching requests in `data/bronze/health/oasis/dtt_acsc/2000/` through `2025/`; the relevant All Causes responses and requests in `data/bronze/health/oasis/dtt_er/2002/` through `2025/`; saved page configuration in both directories. Both complete inventories were checked, including the ER directory's 792 responses.
- Bronze profiles: `data/bronze/health/oasis/dtt_acsc/bronze-data-structure.md` and `data/bronze/health/oasis/dtt_er/bronze-data-structure.md`.
- Gold files: all 48 files, `data/gold/health/preventable_er_visits/year=2002/` through `year=2025/`, each containing `states.parquet` and `counties.parquet`.
- Manifest: `data/gold/health/preventable_er_visits/_transform_manifest.json`.
- Validation report: `data/gold/health/preventable_er_visits/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet` and `demographics.parquet`; county, tract and demographic FK descriptors in the contract.
- Supporting docs: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the OASIS/ACSC entry in `docs/health-data-sources.md`, and the cleaning standards, checklist, bronze profiling, transform, review and pipeline skill instructions.

## Contract Verification

- Schema/parquet column match: PASS — every file has the same nine properties, in contract order: `year`, `county_fips`, `tract_geoid`, `demographic`, `payer`, `condition`, `pct_of_all_er_visits`, `num_er_visits`, `num_er_visits_all_causes`.
- Column roles and grain: PASS — natural key is year + both geography FKs + demographic + payer + condition. Year is Int32, geography and categorical values are strings, counts Int64, and the proportion Float64. Geography keys are nullable for statewide rows; tract GEOID is always NULL. No duplicate natural keys exist.
- Metric units and derived quality checks: PASS — proportion headline and count numerator/denominator match the source formula and the emitted component declarations. There is one measure family: preventable ER visits and the all-visit denominator of their share. Inpatient stays and person-level deduplicated visits are correctly excluded.
- Categorical enums: PASS — actual gold and manifest agree with all 11 demographic, eight payer and 30 condition enum values. Every categorical has `unmapped_count: 0`.
- Detail levels and layout metadata: PASS — counties/states, county default, calendar years 2002–2025, year partitions, path template and local layout match all current files. No unexpected partitions or empty files were found.
- Foreign-key descriptors: PASS — county, tract and demographic targets are appropriate. The 159 populated county FKs and 11 demographic FKs resolve; tract has no populated values. Education composite school keys are not applicable.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the hash from contract properties and grain gives `89d00bce697b4d2d514cbc2645ed81e93934f58cdefb37ea11ba6b7b4ab9a8e9`, exactly the recorded hash.
- Served prose: PASS — descriptions distinguish ER visits not ending in admission from inpatient stays, explain the denominator and overlapping condition hierarchy, give the 2016 race boundary and ICD coding breaks, and document suppression, zero denominators and the race mask. `zero_is_real: true` correctly describes the source counts; withheld percents remain NULL.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-30T04:04:13.279405+00:00` follows manifest `2026-10-30T04:04:12.831752+00:00`; `passed: true`, 22 passes, zero failures and zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass in the stored report. Independently reran all 32 contract SQL checks in an in-memory DuckDB connection over the current Parquet: non-empty count is 1,462,080 and every zero-violation query returns zero.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover the ratio, withholding exactly on 1–4 events, zero-denominator mask, count bounds, repeated denominator, condition hierarchy, sex/race/payer partitions, county/state reconciliation, one-way breakdowns, era-specific grids and exclusions, race mask in both directions, and always-NULL tract keys. No missing obvious cross-column invariant was identified.

## Manifest Verification

- Files processed coverage: PASS — the independently identified set of 246 processed responses equals `files_processed`, with zero missing or extra filenames: 140 ACSC responses and 106 ER All Causes denominator responses. Auxiliary pre-2016 race proof reads are explained separately below.
- Categorical and recode coverage: PASS — reviewed all 32 condition-map entries, eight payer entries and the demographic mappings against actual headers and selected race/ethnicity cells. The two never-recordable ER conditions are absent from the gold enum; the other era-specific exclusions have the documented year coverage. There are no fallback-produced categories or unacknowledged read-loss events.
- Row-count reconciliation: PASS — 5,943,798 recorded ACSC input rows minus 4,532,918 explicitly filtered rows plus 51,200 documented derived race-unknown rows equals 1,462,080 gold rows. The manifest's net filtered count, 4,481,718, is therefore also correct; it differs from explicit filtering by the derived rows, not unexplained loss.
- Metric stats sanity: PASS — independently recomputed each metric's non-NULL count, NULL count, NULL proportion, minimum, maximum and mean for every year; zero differences at the manifest's recorded precision. Gold proportion range is [0, 1]; counts are nonnegative. Final NULL counts are 338,707 for the percent and 28,861 for each count.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every current source response has a code-backed disposition. ACSC 2000–2001 contributes 14 responses, all checked to contain zero ER counts and percents and then excluded as not collected. In 2002–2015, none/sex/payer/SES responses are processed; 42 race/ethnicity responses are excluded from gold because ethnicity is unrecorded. The c01 race response of each of those 14 years is an auxiliary proof input: independently verified Hispanic and Not Hispanic counts are zero, and Unknown equals All Ethnicities, for all 2,240 place-years. From 2016 all seven ACSC responses per year are processed. Of the ER directory's 792 responses, 106 supply the required All Causes cells; the remaining 686 are other cause batches/groupings or inapplicable early race breakdowns. Requests and configuration are provenance/layout inputs, not additional observations.
- Filter accounting: PASS — independently counted 1,363,262 summary rows, 737,280 SES rows, and the excluded breakdown totals/race cells. All 737,280 non-summary SES rows had their own-group denominator checked and stay in bronze under the documented pending-SES-dimension decision. Every removed condition or payer row checked had zero ER count and zero percent. The 730,296 early-year rows are not served as real zeros.
- Join accounting: PASS — independently reconstructed denominator lookups have zero duplicate keys and zero unmatched retained ACSC keys. Expected-to-gold full joins have no missing/extra keys and preserve exactly the expected row counts. Race cell selection uses distinct race/ethnicity pairs; omitted race-only and ethnicity-only cells are overlapping source summaries, not missing platform groups. The county name lookup has 159 distinct FIPS, zero mismatched names against the county dimension, and zero unmatched retained places. Dimension tables have no duplicate lookup keys. Rechecking sibling denominators agrees on 24,320 cause-topic rows and 30,080 payer-topic rows. Summary-validation and residual attachment joins do not introduce additional served observations.
- Deduplication accounting: PASS — zero duplicate source keys after deliberate breakdown-total removal, zero duplicate denominator keys and zero duplicate final keys. The transform's collision guard and deduplication therefore remove no legitimate observations; the stated largest-count tie-break is not exercised.
- Aggregation/unpivot accounting: PASS — source headers already encode long-form conditions and breakdowns. The second ACSC value block is a display copy, not another observation. There is no event aggregation or wide-column unpivot. The only added observation lane is race-unknown: 5,120 rows per year from 2016 before exclusions, or 44,960 retained rows in total. Every retained numerator residual equals the independently read All Races × Unknown ethnicity source cell. A concrete numerator and denominator recomputation appears in Check 7.

The file signatures below apply to each year individually. ACSC c01 none/sex/payer/SES files contain 5,313 / 21,252 / 47,817 / 37,191 decoded rows respectively; the three race files together contain 253,575. ER denominator files contribute 3,381 selected All Causes rows per early year or 10,626 per modern year, including their summary rows. Those denominator lookups are not additional fact rows.

| Year | Recorded ACSC rows | Explicit filters | Derived rows | Gold rows | States / counties | Race-masked places |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000 | 365,148 | 365,148 | 0 | 0 | 0 / 0 | 0 |
| 2001 | 365,148 | 365,148 | 0 | 0 | 0 / 0 | 0 |
| 2002 | 111,573 | 68,373 | 0 | 43,200 | 270 / 42,930 | 0 |
| 2003 | 111,573 | 68,373 | 0 | 43,200 | 270 / 42,930 | 0 |
| 2004 | 111,573 | 68,373 | 0 | 43,200 | 270 / 42,930 | 0 |
| 2005 | 111,573 | 68,373 | 0 | 43,200 | 270 / 42,930 | 0 |
| 2006 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2007 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2008 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2009 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2010 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2011 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2012 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2013 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2014 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2015 | 111,573 | 63,573 | 0 | 48,000 | 300 / 47,700 | 0 |
| 2016 | 365,148 | 286,748 | 5,120 | 83,520 | 522 / 82,998 | 35 |
| 2017 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 24 |
| 2018 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 20 |
| 2019 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 15 |
| 2020 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 13 |
| 2021 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 12 |
| 2022 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 10 |
| 2023 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 7 |
| 2024 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 4 |
| 2025 | 365,148 | 289,628 | 5,120 | 80,640 | 504 / 80,136 | 6 |

Gold grids are 160 places × 30 conditions × nine distinct breakdown lanes in 2002–2005; 160 × 30 × ten lanes in 2006–2015; 160 × 29 × 18 lanes in 2016; and 160 × 28 × 18 lanes thereafter. A lane is the all row, a sex/race group, or a non-all payer, never crossed breakdowns. Separate demographic categories and the payer breakdown describe overlapping populations and must not be summed together; geography and condition totals are also deliberate aggregation lanes.

## Reconciliation Checks

- Artifact freshness: PASS — all 375 profiled ACSC files and 1,595 profiled ER files match SHA-256; zero missing or extra data/config files. Core helper modification times precede the manifest; `_hospital.py`, the latest inspected helper, was modified at `04:00:47Z`, before the `04:04:12Z` manifest.
- Contract freshness: PASS — all Parquet schemas, enums, year range and recomputed hash agree with the current transform declaration and contract. No legacy metadata dependency was used.
- Year coverage: PASS — every year 2002–2025 is present; 2000–2001 have no gold, as required by the not-collected proof. The PeachCare, cervical-cancer and pulmonary-TB boundaries match their documented exclusions.
- Row preservation: PASS — all 1,462,080 independently reconstructed rows match all three metrics, using exact count/NULL comparison and absolute tolerance 1e-12 for the proportion. Zero missing, extra or mismatched rows.
- Column coverage: PASS — field-level lineage is listed below. Different-event families and redundant source summaries are explicitly excluded.
- Recode accuracy: PASS — every observed retained condition, payer, sex and race/ethnicity combination has the correct semantic mapping; no default fills invent observations or categories.
- Asian-family demographic recodes (§5b): PASS — bronze separately publishes Asian and Native Hawaiian or Other Pacific Islander; gold retains the two non-Hispanic groups separately. No combined Asian/Pacific Islander rollup is emitted.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic groups and race-unknown form the race partition. Male/female form the separate gender partition; published all is the explicit total.
- Demographic collision aggregation before dedup (§5): N/A — selection creates one row per platform demographic and natural-key group; no aliases collide. Race-unknown is explicitly derived and checked rather than resolved by deduplication.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in every Parquet schema.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the nine contract columns are stored.
- Canonical column vocabulary (§16): PASS — `num_*` counts and `pct_of_*` share naming agree with the registry conventions; education-only terms are not applicable.
- Shared categorical utilities applied (§10a): PASS — demographic normalization uses the shared aliases; grade/subject utilities are not applicable.
- Tidy long format (§9): PASS — conditions, payers and demographics are row values, not metric column names.
- FK keys present in dimension tables (§13): PASS — all 159 county and 11 demographic values resolve; zero duplicate dimension keys or unmatched values. Tract is always NULL; school and district keys are not applicable.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — complete natural grain, enums and FK descriptors match actual data. The condition `non_additive` declaration explains nested conditions and repeated all-causes denominators; usage pins the published totals.
- Standards compliance (catch-all for §1–§16): PASS — correct types, NULL geography at state level, real source zeros, withholding preserved, source-year meaning, per-year nonempty output, final-frame manifest statistics and validation order. No correctness-affecting deviation was found.

| Gold field | Source and transform lineage | Disposition |
| --- | --- | --- |
| `year` | Request `Times`, verified against directory/filename; assigned Int32 | Preserved calendar year; 2000–2001 excluded as not collected |
| `county_fips` | Source Geography → saved county/FIPS configuration, checked against counties dimension | String FK; NULL for Georgia |
| `tract_geoid` | Documented state/county-only schema constant | Typed NULL throughout |
| `demographic` | Sex; Hispanic of any race; non-Hispanic race pairs; all; checked residual for unknown | Canonical exclusive groups; race groups from 2016 |
| `payer` | Payor label → strict eight-entry payer map | One-way breakdown; PeachCare excluded before 2006 |
| `condition` | ACSC Cause → strict 32-entry map | Two never-recordable conditions removed; two dated exclusions |
| `pct_of_all_er_visits` | ACSC Percent ER Ambulatory Care Sensitive Conditions ÷ 100 | Published value preserved; -5, undefined denominators and race mask → NULL |
| `num_er_visits` | ACSC Emergency Room Visits; JSON null means zero | Int64, with checked race-unknown residual and documented race mask |
| `num_er_visits_all_causes` | ER module Emergency Room Visits where Cause = All Causes, same place/year/group | Unique many-to-one lookup repeated across conditions; race mask applied |
| Excluded source fields | ACSC inpatient count/percent; other ER causes/rates/significance/person measures; SES and summary rows | Other families/topics, excluded breakdown, or redundant summaries; not silently dropped in-scope metrics |

## Spot Checks

Source indexes below are zero-based `rowHeaders` indexes. Source filenames are relative to the shared bronze directory and year; gold keys always include `tract_geoid=NULL`.

### Check 1: Earliest collected year and percent scale

- Bronze: `data/bronze/health/oasis/dtt_acsc/2002/acsc_2002_ambulatoryca_c01_none.json.gz`, row 0, Georgia Total ACSC: 524,013 visits and 19.67355474293609 percent. ER denominator: `data/bronze/health/oasis/dtt_er/2002/er_2002_detailed_c01_none.json.gz`, row 0, 2,663,540 visits.
- Transform path: topic `build_gold` delegates to `_acsc.build_year`, `check_percent`, geography attachment and `finish_year`.
- Gold: `year=2002/states.parquet`, demographic/payer/condition `all/all/all`: 524,013 / 2,663,540 and proportion 0.19673554742936092. The source percent divided by 100 equals the ratio.
- Result: MATCH — preserved and scaled correctly.

### Check 2: First recorded PeachCare year

- Bronze: `data/bronze/health/oasis/dtt_acsc/2006/acsc_2006_ambulatoryca_c01_payer.json.gz`, row 5, Georgia Total ACSC, Peachcare payors: 6,515 visits, 27.018620661054204 percent. Matching ER payer row 5: 24,113 visits.
- Transform path: `_acsc._platform_rows` strict payer mapping, dated drop rules and same-payer denominator join.
- Gold: `year=2006/states.parquet`, `all/peachcare/all`: count 6,515, denominator 24,113, proportion 0.27018620661054205. The zero PeachCare rows of 2002–2005 are absent.
- Result: MATCH — correct era boundary and own-payer denominator.

### Check 3: Last year before race/ethnicity coverage

- Bronze: `data/bronze/health/oasis/dtt_acsc/2015/acsc_2015_ambulatoryca_c01_sex.json.gz`, row 2, Georgia female Total ACSC: 418,987 visits, 18.64981810299203 percent. Corresponding ER sex row 2: 2,246,601 visits.
- Transform path: `_rate_topic.sex_rows`, `_acsc._drop_breakdown_total` and `check_percent`; pre-2016 ethnicity proof excludes the race lane.
- Gold: `year=2015/states.parquet`, `female/all/all`: 418,987 / 2,246,601, proportion 0.1864981810299203; no race rows in that year.
- Result: MATCH — sex values preserved and unavailable race detail not fabricated.

### Check 4: Asian-only demographic and 2016 condition boundary

- Bronze: `data/bronze/health/oasis/dtt_acsc/2016/acsc_2016_ambulatoryca_c01_race-eth.json.gz`, row 182, Asian × Not Hispanic, Georgia Total ACSC: 3,167 visits, 13.42859565807327 percent. Matching ER race row 77: 23,584 visits. Native Hawaiian or Other Pacific Islander is a distinct source label.
- Transform path: `_rate_topic.race_eth_rows`, shared demographic normalization, `_acsc.build_year` and percent conversion. Cervical-cancer zero rows are excluded from this year onward.
- Gold: `year=2016/states.parquet`, `asian/all/all`: count 3,167, denominator 23,584, proportion 0.1342859565807327; separate Pacific Islander rows exist and cervical-cancer rows do not.
- Result: MATCH — split race convention and 29-condition grid are correct.

### Check 5: 2017 grid and latest-year coverage

- Bronze: `data/bronze/health/oasis/dtt_acsc/2017/acsc_2017_ambulatoryca_c01_none.json.gz`, row 0: Georgia Total ACSC 718,782 visits, 17.89363179370725 percent; corresponding ER row 0: 4,016,971. In 2025 the same source key has 648,418 visits, 15.944170396254748 percent and ER denominator 4,066,803.
- Transform path: dated pulmonary-TB exclusion from 2017, same-year denominator join, percent scaling and year partition export.
- Gold: 2017 total is 718,782 / 4,016,971 = 0.17893631793707251; 2025 total is 648,418 / 4,066,803 = 0.15944170396254748. Both years have the expected 28-condition grid and 80,640 rows.
- Result: MATCH — correct second condition boundary and latest-year data.

### Check 6: Recent Medicaid numerator and denominator

- Bronze: `data/bronze/health/oasis/dtt_acsc/2024/acsc_2024_ambulatoryca_c01_payer.json.gz`, row 1, Georgia Total ACSC Medicaid: 205,288 visits, 22.268311414451276 percent. ER payer row 1: 921,884 visits.
- Transform path: topic `build_gold` → `_acsc` payer selection, many-to-one denominator join and `check_percent`.
- Gold: `year=2024/states.parquet`, `all/medicaid/all`: 205,288 / 921,884 = 0.22268311414451275. It is a proportion of Medicaid visits, not a proportion of all-payer visits or a population rate.
- Result: MATCH.

### Check 7: Concrete race-unknown residual recomputation

- Bronze: Georgia 2025 Total ACSC known groups, read from `data/bronze/health/oasis/dtt_acsc/2025/acsc_2025_ambulatoryca_c01_race-eth.json.gz`: Asian 4,278; Black 277,180; Hispanic 35,084; multiracial 17,380; Native American 1,160; Pacific Islander 263; White 248,562. Sum = 583,907. All = 648,418, hence residual = **64,511**, exactly the All Races × Unknown ethnicity source cell at row 3. The analogous ER known-group denominators sum to 3,795,090; all visits 4,066,803 minus that sum = **271,713**, again exactly the Unknown source cell. Its source percent is 23.742331062554975.
- Transform path: `_acsc._residual` and `_add_race_unknown` derive the counts, compare both to the published cells, and attach that cell's published percent.
- Gold: `year=2025/states.parquet`, `race_unknown/all/all`: numerator 64,511, denominator 271,713, proportion 0.23742331062554975.
- Result: MATCH — real residual arithmetic, published unknown-cell equality and percent lineage all agree. No suppressed count is reconstructed.

### Check 8: Suppressed percent remains suppressed

- Bronze: `data/bronze/health/oasis/dtt_acsc/2002/acsc_2002_ambulatoryca_c01_none.json.gz`, row 38, Appling vaccine-preventable conditions: count 2, percent code -5. ER denominator is 8,400.
- Transform path: source decoding preserves the code as NULL plus code provenance; `_acsc.check_percent` requires -5 exactly on 1–4 visits and does not replace it with the calculable ratio.
- Gold: `year=2002/counties.parquet`, county `13001`, `all/all/vaccine_preventable_conditions`: count 2, denominator 8,400, percent NULL.
- Result: MATCH — published count retained; hidden percent not recomputed.

### Check 9: Explicit negative disposition

- Bronze: `data/bronze/health/oasis/dtt_acsc/2002/acsc_2002_ambulatoryca_c01_none.json.gz`, row 19, Georgia Skin grafts with cellulitis: JSON-null ER count (source zero), percent 0.
- Transform path: topic decision 9 and `_acsc.ER_VISITS` drop rules exclude this inpatient-DRG condition after proving every affected ER count is zero. The independent reconstruction checked every dropped row, including the newborn-only congenital-syphilis rows and dated exclusions.
- Gold: no `skin_grafts_with_cellulitis` row or enum value, in any year. All unrelated rows remain represented.
- Result: MATCH — documented out-of-scope zero, not unexplained row loss.

### Check 10: Race mask and zero-denominator handling

- Bronze: Atkinson 2016, Total ACSC, all = 719 visits and unknown ethnicity = 562, at rows 1080/1083 of the c01 race response. ER All Causes all = 4,622 and unknown = 3,752, rows 450/453 of its matching response. The unknown share is 3,752 / 4,622, above 20%. Asian × Not Hispanic has source zero ACSC visits and one all-cause visit.
- Transform path: topic `main` applies `_acsc.mask_unknown_race` after building the rows, using the all-cause denominator's unknown share. Separately, `check_percent` NULLs the percent when its denominator is zero.
- Gold: `year=2016/counties.parquet`, county `13003`: all retains 719/4,622 and race-unknown retains 562/3,752; every known race group's three metrics are NULL. Sex and payer rows remain. Across the topic, 146 county-years in 49 counties mask 28,861 count cells per count column and add 20,525 percent NULLs. A zero-denominator example is Dade 2002 (`13083`), payer `unknown`, condition `acute_conditions`: both counts 0 and percent NULL.
- Result: MATCH — mask uses all visits, preserves the rows and unaffected groups, and zero-denominator shares are not served as zero.

## Notes

- Before the race mask, 227,689 retained source percents carry -5 and 90,493 have zero denominators. The mask adds 20,525 previously populated percent NULLs: 227,689 + 90,493 + 20,525 = 338,707 final percent NULLs. This explains the complete NULL inventory without an era-specific cast or join failure.
- The recorded source input count intentionally excludes most pre-2016 race proof-only files and all unselected ER causes; these are shared-bronze inputs with explicit scope, not skipped in-scope data.
- The report assesses fidelity to the saved publisher responses and documented project decisions. Publisher reporting/coding breaks are preserved and caveated; they are not corrected by inventing replacement values. No live-source refresh or code changes were needed for this audit.
