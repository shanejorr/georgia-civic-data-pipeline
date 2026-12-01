# Data Review: preventable_hospitalizations

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,626,560 gold rows reconcile to independently reconstructed bronze keys and metrics across 2000–2025; no required transformation fixes found.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the shared helpers actually executing the transformation.
- Artifact freshness: FRESH — both shared bronze inventories pass checksums with no unanalyzed files; transform/helpers predate the manifest; contract and passing validation follow it.
- Method: read raw gzipped JSON responses and request sidecars; independently select and map source rows, attach all-cause denominators, apply documented exclusions and masks, and compare every resulting key and metric with every gold partition. The comparison did not call the transform's build, filtering, residual, percent, or masking functions. It used the saved page rules to identify header dimensions and separately reviewed the explicit recode maps. Integer/string/null comparisons were exact; proportion comparisons used absolute tolerance 1e-12.

## Files Reviewed

- Transform: `src/etl/health/oasis/preventable_hospitalizations/transform.py`.
- Contract: `contracts/health/preventable_hospitalizations.odcs.yaml`.
- Bronze: shared `data/bronze/health/oasis/dtt_acsc/` and `data/bronze/health/oasis/dtt_discharge/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`. Inventories contain 182 and 1,092 responses respectively, their request sidecars, and saved configuration. Direct reconstruction inspected every ACSC response, the denominator responses relevant to served rows, and all 26 SES denominator responses.
- Gold: all 52 `data/gold/health/preventable_hospitalizations/year=YYYY/{states,counties}.parquet` files, YYYY = 2000–2025. No empty or unexpected Parquet files.
- Manifest: `data/gold/health/preventable_hospitalizations/_transform_manifest.json`.
- Validation report: `data/gold/health/preventable_hospitalizations/_validation.json`.
- Shared execution code: `src/etl/health/oasis/{_acsc,_rate_topic,_payer,_hospital,_dtt}.py`; pertinent manifest, schema-hash, and validator code in `src/utils/{transformers,contract_emitter,validators}.py`.
- Dimensions: `data/gold/_dimensions/{counties,demographics}.parquet`; contract FK descriptors also identify tracts, whose key is unpopulated here.
- Supporting context: both shared `bronze-data-structure.md` reports; `CLAUDE.md` / its `AGENTS.md` symlink; `src/etl/{CLAUDE.md,health/CLAUDE.md}`; `docs/{contract-creation,codex-review-contract}.md`; the data-cleaning standards/checklist and bronze, transform, Claude-review, fix-from-reviews, and full-pipeline skill instructions. No prior topic review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files and the current authored column specifications have the same nine columns in the same order: `year`, `county_fips`, `tract_geoid`, `demographic`, `payer`, `condition`, `pct_of_all_discharges`, `num_discharges`, `num_discharges_all_causes`.
- Column roles and grain: PASS — natural grain is the first six columns. Required year/demographic/categoricals are populated; geography FKs can be NULL. Actual types are Int32, String geography/demographic/categoricals, Float64 proportion, and Int64 counts. Zero duplicate gold grain tuples.
- Metric units and derived quality checks: PASS — the key metric is a bounded `proportion`; the two `count` metrics are its numerator and denominator components. These are the same event family. The proportion stays on [0,1], counts are nonnegative whole numbers, and component/suppression rules are explicit.
- Categorical enums: PASS — actual values, manifest outputs, and contract enums agree exactly: 32 conditions, 8 payer values, 11 demographics. Every condition and payer map entry was reviewed against the actual labels; no fallback category appears.
- Detail levels and layout metadata: PASS — `counties` and `states`, year partitioning, default detail, local/S3 locations, example queries, and `health/preventable_hospitalizations/year={year}/{detail}.parquet` agree with the output. All tract keys are NULL. Nested conditions have an explicit `non_additive` declaration covering the repeated all-cause denominator too.
- Foreign-key descriptors: PASS — county, tract, and demographic links identify the correct global dimensions; no education/school composite FK applies.
- Schema hash/version consistency: PASS — version 1.0.0; independently recomputed schema hash is `75bcee460dfb141a9f401589fd1c74bdb9288c693e823e027a5e1245119a8425`, matching the contract. Current authored column names/types/units match the contract and physical gold layout; year range and available years are 2000–2025 with no gaps.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T04:24:57.687687+00:00`; validation timestamp `2026-10-30T04:24:58.181981+00:00`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 reported checks pass, including all 32 contract quality checks. No failures or warnings.
- Validator warnings explained: N/A — none reported. Source suppression and the two deliberate masks account for the nulls independently.
- §15b quality-check coverage (cross-column invariants authored): PASS — 25 authored checks plus 7 derived checks cover percentage/component equality, 1–4 suppression, positive-denominator publication, zero-denominator nulling, numerator bounds, repeated denominators, condition/group sums, race/sex/payer partitions, county/state sums, one breakdown per row, the full year grid, excluded values/years, the race mask in both directions, always-NULL tracts, and minimum year. Masked rows are deliberately excluded from additive count comparisons.

## Manifest Verification

- Files processed coverage: PASS — 248 response records: 134 ACSC inputs and 114 all-cause denominator inputs, including 26 SES response pairs used for verification. Every recorded file exists and its year/breakdown matches its request. Denominator `bronze_rows` intentionally counts the selected All Causes subset, not every other cause returned in that response.
- Categorical and recode coverage: PASS — `unmapped_count` is 0 for all three mappings. Actual source condition/payer distincts agree with the maps. Actual race/ethnicity distincts explain the selected platform groups and the intentionally excluded crossed/marginal cells. The demographic manifest records effective labels: `Race Unknown` is a derived label, rather than a literal raw header.
- Row-count reconciliation: PASS — 5,436,648 decoded ACSC rows − 3,861,288 explicitly filtered rows + 51,200 derived unknown-race rows = 1,626,560 gold rows. The manifest's net `total_filtered` is 3,810,088; its difference from explicit filters is exactly those derived rows, not unexplained loss.
- Metric stats sanity: PASS — independently recomputed per-year non-null counts, null counts, minima, maxima, and rounded means match every manifest statistic. Overall proportion range is 0–0.875; count ranges are 0–226,635 and 0–1,143,661. Gold has 475,384 NULL proportions and 34,398 NULLs in each count column. No `read_loss` events are present.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every ACSC response has a disposition. Of 182, 134 contribute to the accounted build; the 48 race/ethnicity responses before 2016 are intentionally outside gold and documented in the manifest. Direct inspection confirms pre-2016 ACSC totals have zero recorded Hispanic and non-Hispanic counts. Of 1,092 discharge responses, 114 supply the checked All Causes subsets; the remaining 978 are other source lists/batches or breakdown-years outside this topic. Requests and configuration establish the meaning of the selected data.
- Filter accounting: PASS — 1,402,088 summary rows; 317,440 repeated breakdown totals; 798,720 non-summary SES rows; 1,228,800 race/ethnicity cells outside the directly selected platform groups; 30,720 PeachCare rows before 2006; 28,800 cervical-cancer rows from 2016; 28,800 congenital-syphilis rows from 2016; and 25,920 pulmonary-tuberculosis rows from 2017. Their total is 3,861,288. Source counts of every condition/payer row removed by the dated drop rules are zero. SES exclusion and the dated exclusions are explicit project decisions in `src/etl/health/CLAUDE.md`, not inferred from low counts.
- Join accounting: PASS — the platform race selector has eight distinct `(Race, Ethnicity)` keys (all plus seven known groups); the inner join intentionally selects these from the crossed source. The denominator lookup has one row per `(place, demographic, payer)`: 1,600 keys per early year and 2,880 from 2016, before dated exclusions. Independent reconstruction found no missing required denominator, conflicting duplicate, or unexplained multiplication. Direct unknown-ethnicity lookups have one row per place/condition, and their residual identities hold for all 51,200 derived rows. Geography mapping is one-to-one for 159 counties; all source places resolve to a county or Georgia. Mask lookups have one flag per county-year; all 168 flagged county-years match the direct all-cause unknown-share test. Auxiliary summary-equality and SES joins are verification-only; their checked row counts are recorded under `summary_row_checks`.
- Deduplication accounting: PASS — repeated all-sex/all-race/all-payer totals are checked against the independent `none` request before removal; the 317,440 count matches the direct raw-row reconciliation. The independent retained source key construction has no additional duplicate group, and every final gold key is unique. `finish_year`'s final collision guard/dedup therefore removes no additional observation; its largest-count tie-break never determines a current result.
- Aggregation/unpivot accounting: PASS — bronze is already long by condition and breakdown. No wide-to-long expansion or condition aggregation creates the served totals. The only added rows are 160 places × 32 conditions × 10 years = 51,200 `race_unknown` rows before dated exclusions. Both residual counts were independently recomputed for every such row; each equals the raw All Races × Unknown ethnicity cell. The percentage comes from that published cell, including its suppression code; a suppressed percentage is never synthesized.

Each ledger row below satisfies **decoded ACSC − explicit filters + derived rows = gold**. Denominator input rows (160,356 including summary rows) are lookup/verification records and are not added to the ACSC row denominator. The state/county split and masks were independently confirmed against the Parquet files.

| Year | Decoded ACSC | Explicit filters | Derived rows | State gold | County gold | Total gold | Masked county-years |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2000 | 111,573 | 65,493 | 0 | 288 | 45,792 | 46,080 | 0 |
| 2001 | 111,573 | 65,493 | 0 | 288 | 45,792 | 46,080 | 0 |
| 2002 | 111,573 | 65,493 | 0 | 288 | 45,792 | 46,080 | 0 |
| 2003 | 111,573 | 65,493 | 0 | 288 | 45,792 | 46,080 | 0 |
| 2004 | 111,573 | 65,493 | 0 | 288 | 45,792 | 46,080 | 0 |
| 2005 | 111,573 | 65,493 | 0 | 288 | 45,792 | 46,080 | 0 |
| 2006 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2007 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2008 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2009 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2010 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2011 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2012 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2013 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2014 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2015 | 111,573 | 60,373 | 0 | 320 | 50,880 | 51,200 | 0 |
| 2016 | 365,148 | 283,868 | 5,120 | 540 | 85,860 | 86,400 | 42 |
| 2017 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 39 |
| 2018 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 21 |
| 2019 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 17 |
| 2020 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 13 |
| 2021 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 10 |
| 2022 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 8 |
| 2023 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 6 |
| 2024 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 3 |
| 2025 | 365,148 | 286,748 | 5,120 | 522 | 82,998 | 83,520 | 9 |

The per-year shape is also independently explained by 160 places × available conditions × one-way breakdown rows: 32 × 9 in 2000–2005, 32 × 10 in 2006–2015, 30 × 18 in 2016, and 29 × 18 in 2017–2025. A row is never a payer-by-race or payer-by-sex cross.

## Reconciliation Checks

- Artifact freshness: PASS — `scripts/check_bronze_freshness.py health oasis preventable_hospitalizations` reports all 375 ACSC and 2,195 discharge input checksums match, with no unanalyzed files. Current transform and relevant helper mtimes precede the manifest.
- Contract freshness: PASS — contract mtime `2026-10-30T04:24:58.090989+00:00` follows the manifest; authored declarations, schema hash, all physical schemas, and all category values agree. No legacy metadata artifact was used.
- Year coverage: PASS — all 26 years, 2000–2025, and exactly the expected 52 state/county files.
- Row preservation: PASS — all 1,626,560 independently reconstructed rows and their three metrics match; no unmatched key or unexplained row-count shift. Coverage is exhaustive by year, place, condition, demographic, and payer.
- Column coverage: PASS — all keys, categoricals, and metrics have source lineage below. ER measures belong to the separate preventable-ER family. Other discharge measures/causes belong to their own topics. SES is checked but excluded under the documented decision.
- Recode accuracy: PASS — 32 explicit condition codes and 8 payer codes preserve source meanings; sex and selected race labels normalize through shared demographic utilities. No lowercase-only or unknown/other fallback consumes real labels: `other` and `unknown` payers are actual distinct published categories.
- Asian-family demographic recodes (§5b): PASS — raw source publishes both `Asian` and `Native Hawaiian or Other Pacific Islander`. Gold preserves `asian` and `pacific_islander` separately; no combined rollup is emitted.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race, six non-Hispanic race groups, and the unknown residual partition the total; male/female are a separate axis. All residual identities hold before the deliberate mask; no split/combined Asian overlap exists.
- Demographic collision aggregation before dedup (§5): N/A — no meaningful aliases collapse distinct subgroup observations. Repeated all rows are independently cross-checked copies, explicitly removed before final dedup.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual nine-column order matches the contract and authored specification.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — facts contain only natural keys, categoricals, and metrics; domain-required county/tract FK columns remain.
- Canonical column vocabulary (§16): PASS — `payer`, `condition`, `pct_of_all_discharges`, and `num_*` counts have correct roles and meanings; education-specific vocabulary does not apply.
- Shared categorical utilities applied (§10a): N/A — no grade or subject column. Shared demographic normalization is used.
- Tidy long format (§9): PASS — conditions, payers, demographics, and years are row values.
- FK keys present in dimension tables (§13): PASS — all 159 county keys and 11 demographic keys resolve; the dimension keys are unique (159 counties, 57 demographic entries). Tract keys are all NULL. No school/district keys apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — category totals, non-additivity of nested conditions, component roles, units, and nullable aggregate geography agree with the served facts. Race rows begin in 2016; the contract's value coverage and prose disclose dated condition/payer exclusions and masking.
- Standards compliance (catch-all for §1–§16): PASS — year Int32, preserved string IDs, Int64 counts, Float64 proportion, correct domain detail names/geography nulling, explicit suppression, documented masks and filters, final-data manifest statistics, pre-export checks, and contract-driven final validation. The custom JSON decoder is justified because the generic tabular reader does not read this source format.

### Field lineage

| Gold field | Bronze / standard source | Disposition |
|---|---|---|
| `year` | Request `Times` | One calendar year per response; filename/year agree. |
| `county_fips` | `Geography` header plus saved geography list/global county dimension | All 159 exact county matches; Georgia becomes NULL. |
| `tract_geoid` | Health domain key shape | Documented NULL constant; no tract source rows. |
| `demographic` | Sex or selected Race × Ethnicity headers | Canonical one-way groups; `all` for totals/payer rows; unknown residual proved against published unknown-ethnicity counts. |
| `payer` | `Payor` header | Eight explicit values; `all` on demographic rows; PeachCare excluded before 2006. |
| `condition` | ACSC `Cause` header | 32 explicit total/group/condition labels; three dated unavailable conditions removed. |
| `pct_of_all_discharges` | ACSC `Percent Ambulatory Care Sensitive Conditions` | Published percentage ÷ 100; -5 -> NULL; zero-denominator and >20%-unknown masks applied. |
| `num_discharges` | ACSC `Hospital Discharges` | Published whole count; source null means real zero; NULL only under the deliberate race mask. |
| `num_discharges_all_causes` | Discharge `Hospital Discharges`, `Cause = All Causes`, same place/year/breakdown | Unique many-to-one lookup; repeated by condition; NULL only under the race mask. |

## Spot Checks

Source row numbers below are one-based positions in `rowHeaders`, with measure offsets taken from the corresponding request. Gold keys also contain `tract_geoid = NULL`; statewide keys have `county_fips = NULL`.

### Check 1 — earliest year, published percentage

- Bronze: `data/bronze/health/oasis/dtt_acsc/2000/acsc_2000_ambulatoryca_c01_none.json.gz`, row 1: Georgia, Total ACSC, 184,301 discharges, 19.50295770325612 percent. `data/bronze/health/oasis/dtt_discharge/2000/discharge_2000_detailed_c01_none.json.gz` supplies 944,990 All Causes discharges.
- Transform path: `transform.py:284` delegates to `_acsc.py:1299` (`build_year`), then `_acsc.py:1006` (`check_percent`).
- Gold: `year=2000/states.parquet`, demographic/payer/condition all: `(num_discharges, num_discharges_all_causes, pct_of_all_discharges) = (184301, 944990, 0.19502957703256119)`. Disposition: preserved and scaled.
- Result: MATCH — 184301 / 944990 reproduces the published fraction.

### Check 2 — start of recorded ethnicity era

- Bronze: `data/bronze/health/oasis/dtt_acsc/2016/acsc_2016_ambulatoryca_c01_none.json.gz`, row 1: 205,883, 20.414430297159093 percent; matching All Causes count from the 2016 discharge none response is 1,008,517.
- Transform path: `transform.py:284`; `_acsc.py:955`, `:1299`, and `:1006` implement the dated race handling and percentage proof.
- Gold: `year=2016/states.parquet`, all/all/all: `(205883, 1008517, 0.20414430297159092)`; the year has 86,400 rows, including the new race groups and excluding the two unavailable conditions. Disposition: preserved/scaled with documented era coverage.
- Result: MATCH.

### Check 3 — latest year

- Bronze: `data/bronze/health/oasis/dtt_acsc/2025/acsc_2025_ambulatoryca_c01_none.json.gz`, row 1: 226,635, 19.816623982106584 percent. Matching discharge All Causes count: 1,143,661.
- Transform path: `transform.py:284`; `_acsc.py:853`, `:1299`, `:1006`.
- Gold: `year=2025/states.parquet`, all/all/all: `(226635, 1143661, 0.19816623982106585)`. Disposition: preserved and scaled.
- Result: MATCH.

### Check 4 — payer denominator uses that payer's own stays

- Bronze: `data/bronze/health/oasis/dtt_acsc/2024/acsc_2024_ambulatoryca_c01_payer.json.gz`, row 3: Georgia, Total ACSC, Medicare payors: 111,331 and 24.660213529437826 percent. The matching `discharge_2024_detailed_c01_payer.json.gz` All Causes/Medicare row has 451,460 stays.
- Transform path: `transform.py:284`; `_acsc.py:909`, `:853`, `:1299`, `:1006`.
- Gold: `year=2024/states.parquet`, demographic all, payer medicare, condition all: `(111331, 451460, 0.24660213529437824)`. Disposition: recoded and enriched by a unique denominator lookup.
- Result: MATCH — the denominator is Medicare's 451,460 stays, not Georgia's 1,105,975 all-payer stays.

### Check 5 — residual formula and published unknown percentage

- Bronze: `data/bronze/health/oasis/dtt_acsc/2024/acsc_2024_ambulatoryca_c01_race-eth.json.gz`, row 4: All Races × Unknown ethnicity, Georgia Total ACSC: 10,050 and 28.807292114541234 percent. Matching discharge unknown-ethnicity All Causes count is 34,887. The seven known platform groups sum to 195,447 ACSC stays and 1,071,088 all-cause stays.
- Transform path: `transform.py:284`; `_acsc.py:1095` and `:1249` compute/check residuals and attach the original unknown-cell percentage.
- Gold: `year=2024/states.parquet`, demographic race_unknown, payer/condition all: `(10050, 34887, 0.28807292114541233)`.
- Result: MATCH — 205,497 − 195,447 = 10,050; 1,105,975 − 1,071,088 = 34,887. This aggregated case is source-backed, and its percentage is published rather than invented. The same identities were checked for all 51,200 added rows. Georgia's 2024 condition groups also reconcile: 31,519 + 118,887 + 55,091 = 205,497.

### Check 6 — suppressed percentage preserves the count and row

- Bronze: `data/bronze/health/oasis/dtt_acsc/2025/acsc_2025_ambulatoryca_c01_none.json.gz`, row 38: Appling, Dental conditions, 2 discharges, percent -5. Appling's all-cause denominator is 2,067.
- Transform path: `transform.py:284`; `_dtt.py:531` interprets -5; `_acsc.py:1006` preserves the withheld percentage.
- Gold: `year=2025/counties.parquet`, county 13001, all/all/dental_conditions: count 2, denominator 2067, percentage NULL. Disposition: preserved with source suppression.
- Result: MATCH — the transform does not fill the hidden percentage from the public counts.

### Check 7 — documented unknown-race mask

- Bronze: `data/bronze/health/oasis/dtt_acsc/2024/acsc_2024_ambulatoryca_c01_race-eth.json.gz`, row 1143: Atkinson, non-Hispanic White, Total ACSC: count 34, percentage 16.19047619047619. The matching all-cause group count is 210. Atkinson has 501 unknown-ethnicity stays out of 897 total stays, exceeding 20%.
- Transform path: `transform.py:670` invokes `_acsc.py:2146`, then `_hospital.mask_unknown_race` / `_rate_topic.mask_unknown_race`.
- Gold: `year=2024/counties.parquet`, county 13003, white/all/all: all three metrics NULL, key/row retained. The all, sex, payer, and race_unknown rows remain. Disposition: intentionally masked.
- Result: MATCH — this is one of 3 masked county-years in 2024 and 168 across the topic. The full reconstruction checks both masked and unmasked cases.

### Check 8 — excluded payer row

- Bronze: `data/bronze/health/oasis/dtt_acsc/2000/acsc_2000_ambulatoryca_c01_payer.json.gz`, row 6: Georgia/Total ACSC/Peachcare payors has count 0 and percentage 0; the matching all-cause denominator is also 0.
- Transform path: `transform.py:284`; `_acsc.AcscSetting.drop_rules`, `_acsc.py:1299`, and `_hospital.drop_rules` apply the documented pre-2006 payer rule.
- Gold: no 2000 PeachCare row. Disposition: deliberately filtered, matching the project decision that these years were not recorded. All 30,720 excluded PeachCare observations were checked as zero-count source rows.
- Result: MATCH.

### Check 9 — SES verification and deliberate exclusion

- Bronze: all 26 `acsc_YYYY_ambulatoryca_c01_ses.json.gz` responses and their matching `discharge_YYYY_detailed_c01_ses.json.gz` All Causes subsets.
- Transform path: `transform.py:284`; `_acsc.py:1065` checks the SES percentages and `_acsc.py:1367` accounts for exclusion.
- Gold: no SES demographic rows, per the explicit domain decision pending an SES category in the demographics dimension. Independent direct arithmetic accounts for all 798,720 non-summary source rows: 450,977 published percentages reproduced, 133,823 percentages withheld on 1–4 stays, and 213,920 zero-denominator rows. Each of the 24,960 non-summary SES denominator keys is unique; none required by ACSC is unmatched.
- Result: MATCH — source validity is demonstrated, and exclusion is documented rather than accidental.

## Notes

- This is a transformation-accuracy verdict for current local artifacts, not topic approval or a certification of the publisher's underlying hospital coding.
- Dated ICD coding discontinuities, failure-to-thrive zeros, and the skin-graft gaps are already pinned/caveated in the transform and contract; they were not converted into speculative required fixes.
- Mask counts refer to different stages: 311,195 source-withheld percentages + 141,264 zero-denominator percentage masks + 22,925 additional race-mask percentage nullifications = 475,384 final NULL percentages. After the race mask also NULLs denominators, 133,772 visible denominator-zero rows remain; 7,492 other previously zero-denominator rows now have NULL denominators. There are 307,214 visible positive counts of 1–4, all with NULL percentages. Thus the differing pre-mask and served counts reconcile.
- No early-stop condition triggered. No transform, helper, bronze, gold, contract, validator output, or other repository file was edited; only this review report was written.
- Report completed at 2026-10-30T05:08:37.423154+00:00; review started at 2026-10-30T05:00:39+00:00, within the requested first ten minutes.
