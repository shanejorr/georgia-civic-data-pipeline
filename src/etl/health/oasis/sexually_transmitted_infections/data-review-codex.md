# Data Review: sexually_transmitted_infections

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 386,240 gold rows and their four metrics match an independent reconstruction from actual bronze, including suppression, population lookups, derived race_unknown, category drops, and the race mask. No transform.py accuracy fixes are required.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 155 STI and 271 population bronze checksums match their structure reports; transform and shared helpers precede the manifest; the contract and passing validation follow it.
- Independent accounting covered every year, 2000-2023, every retained infection and demographic, Georgia and all 159 counties. Both directions of the expected-key/gold-key comparison were empty, every metric compared NULL-aware and exactly, and duplicate natural-key counts were zero.
- Independently determined the >20% unknown-race mask for all 3,840 place-years: 1,113 directly from published component counts and 2,727 with an independently constructed 32-cell integer program. All mask decisions and masked-cell totals agree.
- Read only, except this report. Prior review reports were not read. Gold was scanned lazily with column projection and year/row filters. Bronze consists of gzipped JSON objects with flat value arrays, not scan-ready tables; responses were decoded one file at a time, retaining only relevant headers and measures. No whole-domain bronze or gold frame was loaded.

## Files Reviewed

- Transform: `src/etl/health/oasis/sexually_transmitted_infections/transform.py`.
- Shared implementation: `src/etl/health/oasis/_std.py`, `_rate_topic.py`, and `_dtt.py`; relevant shared transformer, demographic, contract-emitter, registry, and MCP aggregation logic.
- Contract: `contracts/health/sexually_transmitted_infections.odcs.yaml`.
- Bronze files: all 72 `data/bronze/health/oasis/dtt_std/{2000..2023}/std_*_{none,race-eth,sex}.json.gz` responses and their request metadata; all 72 matching-year `data/bronze/health/oasis/dtt_population/{2000..2023}/population_{year}_{none,race-eth,sex}.json.gz` responses and requests; STI geography configuration.
- Gold files: all 48 `data/gold/health/sexually_transmitted_infections/year={2000..2023}/{states,counties}.parquet` files.
- Manifest: `data/gold/health/sexually_transmitted_infections/_transform_manifest.json`.
- Validation report: `data/gold/health/sexually_transmitted_infections/_validation.json`.
- Supporting docs: both shared bronze structure reports; `docs/codex-review-contract.md`; `docs/contract-creation.md`; `docs/health-data-sources.md` B6; root and ETL instructions; `src/etl/health/CLAUDE.md`, particularly its STI decisions and serving prerequisite; data-cleaning standards and checklist; bronze profiling, transform, review, fix, and pipeline workflow skills.
- Dimension evidence: `data/gold/_dimensions/{counties,demographics}.parquet`; contract FK descriptors and the validator's tract-FK result.

## Contract Verification

- Schema/parquet column match: PASS — all 48 physical schemas have the same nine columns, in contract order: `year`, `county_fips`, `tract_geoid`, `demographic`, `infection`, `age_adjusted_sti_case_rate_per_100k`, `sti_case_rate_per_100k`, `num_sti_cases`, `num_population`.
- Column roles and grain: PASS — year; county, tract, and demographic FKs; infection categorical; four metrics. Natural key is year + county_fips + tract_geoid + demographic + infection. Tract is always NULL; county is NULL only on state rows. No duplicate key exists.
- Metric units and derived quality checks: PASS — both rates are `rate_per_population`, retaining their per-100,000 scale; both counts are `count`. Nonnegative checks are present. Exactly one key metric, the age-adjusted rate; no misleading component pair is attached to an age-adjusted calculation, as the health-domain instructions require.
- Categorical enums: PASS — actual gold, manifest, and contract agree on all 11 demographic and 11 infection codes. The source explicitly distinguishes Asian and Native Hawaiian or Other Pacific Islander.
- Detail levels and layout metadata: PASS — counties/states; counties default; year partitions; correct path template, local/S3 layouts, 2000-2023 year range, and all 24 available years. No unexpected parquet files or empty partitions.
- Foreign-key descriptors: PASS — county -> counties, tract -> tracts, demographic -> demographics, all global. Independently found zero unmatched county or demographic keys; no populated tract keys exist.
- Schema hash/version consistency: PASS — version 1.0.0; recomputed hash `015285f5689b4df822de0c440e3959600370ffb4c6a826e58de31fae5f17d425` matches the contract. Calling the current read-only `column_specs()` and prose builders with manifest facts reproduces all nine column descriptions, metric units, null meanings, purpose, limitations, and usage.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T05:32:31.224007+00:00`; validation timestamp `2026-10-30T05:32:31.524690+00:00`, with `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 recorded check results pass, with zero failures and zero warnings. Independently executed all 34 contract SQL checks against a read-only in-memory DuckDB view over current parquet; all pass.
- Validator warnings explained: N/A — none recorded. Large race-metric NULL shares arise from source codes and the explicit race mask, fully reconciled below.
- §15b quality-check coverage (cross-column invariants authored): PASS — 27 authored checks, plus seven emitter checks, cover rate/count/population consistency, withholding, zero population, race_unknown, race masking, retirement/unrecorded years, group/infection/geography sums, repeated population, the yearly grid, NULL tract, and minimum year. Conditional checks preserve legitimate suppression and unassigned-county differences.

## Manifest Verification

- Files processed coverage: PASS — the 72 STI responses, years and three request shapes match the manifest exactly. The helper reads three population responses per matching year, separately recording 8,050 auxiliary decoded rows/year in `notes.derived_rows`; independent inspection verified all 72 population inputs. Population age-cross files and 2024-2025 files are outside this topic's all-age 2000-2023 scope.
- Categorical and recode coverage: PASS — both mappings have `unmapped_count: 0`. All source causes are either mapped to the 11 STI codes or excluded as congenital syphilis/the selected-causes summary. Race/ethnicity pairs, the derived residual, and sex labels have explicit, semantically correct dispositions. No fallback category was fabricated.
- Row-count reconciliation: PASS — 2,561,832 decoded STI rows - 2,217,832 explicitly filtered rows + 42,240 derived residual rows = 386,240 gold rows. The manifest's net filtered count, 2,175,592, differs from explicit filtering by exactly the derived rows; this is explained expansion, not missing data.
- Metric stats sanity: PASS — all 96 per-year metric NULL counts agree with parquet. Independent value reconciliation also verifies every non-NULL metric. Final ranges and totals:

| Metric | Minimum | Maximum | NULL rows |
|---|---:|---:|---:|
| num_sti_cases | 0 | 111,394 | 219,835 |
| num_population | 0 | 11,063,669 | 37,760 |
| sti_case_rate_per_100k | 0 | 6,021.194605009634 | 243,770 |
| age_adjusted_sti_case_rate_per_100k | 0 | 9,140.59941 | 260,222 |

The largest adjusted rate is a published small-group rate, documented rather than clipped. No percentage rescaling applies.

## Row and Join Accounting

- Bronze file/year disposition: PASS — 24 years × three STI responses. Each file's request year and values/header cardinality were verified. Population files supply denominators, not additional STI observations. Requests/configuration are metadata; congenital syphilis belongs to its sibling topic.
- Filter accounting: PASS — every reduction is explained in the ledgers below. Zero retained-source rows have an unexplained disposition. Every retired or unrecorded row has count zero, except a derived race_unknown may already be NULL under its suppression rule.
- Join accounting: PASS — independently constructed population lookups have exactly 1,600 unique place/demographic keys/year (160 places × 10 groups); no duplicate keys and zero unmatched denominator-bearing left keys. The intentionally unmatched race_unknown rows have no population. Population lookups are many-to-one and preserve row count. The race/ethnicity selector has eight unique source-pair keys, retaining the total plus seven groups; no selector multiplication. All 159 county-name/FIPS mappings agree with the county dimension. Mask lookups represent unique place-years and change cells without changing rows. Summary/identity comparison joins operate on unique source grids and do not create output observations.
- Deduplication accounting: PASS — each retained direct-source natural key was asserted unique before residual creation; residuals occupy their own demographic key; expected and gold keys remain unique after filtering and joins. Duplicate all-group observations from race and sex requests equal the none-request values and are explicitly excluded. Final deduplication is a no-op, rather than a choice among conflicting measurements.
- Aggregation/unpivot accounting: PASS — no weighted average, synthesized state total, or rate rollup produces gold. One race_unknown count per place/infection is derived as total minus seven mutually exclusive groups, only when all eight input counts are published. Rates and population on residual rows remain NULL. Concrete recomputation appears in Check 4.

Per-year file accounting is identical in every year:

| Request shape | Decoded rows/file | Summary rows removed | Non-summary rows before topic selection |
|---|---:|---:|---:|
| none | 2,093 | 173 | 1,920 |
| race-eth | 94,185 | 32,745 | 61,440 |
| sex | 10,465 | 2,785 | 7,680 |
| Total/year | 106,743 | 35,703 | 71,040 |

Across all years the explicitly filtered rows are:

| Disposition | Rows |
|---|---:|
| OASIS summary rows, used for cross-checks | 856,872 |
| Race/ethnicity cells outside platform groups | 1,013,760 |
| Duplicate all rows from race and sex requests | 84,480 |
| Unknown sex, represented in all only | 42,240 |
| Congenital-syphilis rows assigned to sibling topic | 142,080 |
| Unrecorded Pacific Islander group-years | 13,760 |
| Unrecorded multiracial group-years | 15,360 |
| Retired neurosyphilis rows | 31,680 |
| Retired unknown-latency syphilis rows | 17,600 |
| Total explicit filtering | 2,217,832 |

After topic/category selection there are 17,600 direct observations/year (160 places × 10 direct demographic groups × 11 infections), plus 1,760 derived race_unknown observations/year. The following drops apply to that 19,360-row candidate grid. County and state counts were independently reconciled by file.

| Year | Candidate rows | Dropped rows | State gold | County gold | Total gold | Masked place-years |
|---|---:|---:|---:|---:|---:|---:|
| 2000 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 141 |
| 2001 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 154 |
| 2002 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 143 |
| 2003 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 141 |
| 2004 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 145 |
| 2005 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 154 |
| 2006 | 19,360 | 4,960 | 90 | 14,310 | 14,400 | 150 |
| 2007 | 19,360 | 4,960 | 90 | 14,310 | 14,400 | 144 |
| 2008 | 19,360 | 1,760 | 110 | 17,490 | 17,600 | 144 |
| 2009 | 19,360 | 3,360 | 100 | 15,900 | 16,000 | 129 |
| 2010 | 19,360 | 1,760 | 110 | 17,490 | 17,600 | 151 |
| 2011 | 19,360 | 1,760 | 110 | 17,490 | 17,600 | 157 |
| 2012 | 19,360 | 1,760 | 110 | 17,490 | 17,600 | 141 |
| 2013 | 19,360 | 1,760 | 110 | 17,490 | 17,600 | 147 |
| 2014 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 128 |
| 2015 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 141 |
| 2016 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 151 |
| 2017 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 155 |
| 2018 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 157 |
| 2019 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 73 |
| 2020 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 91 |
| 2021 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 30 |
| 2022 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 26 |
| 2023 | 19,360 | 3,520 | 99 | 15,741 | 15,840 | 31 |
| Total | 464,640 | 78,400 | 2,414 | 383,826 | 386,240 | 3,024 |

Race-mask accounting: independent integer constraints used all eight race rows × four ethnicity columns, each row/column identity, published exact counts, -7 bounds [1,4], and -6 bounds [1,infinity). Minimizing `5 * unknown - total` establishes a mask only when every feasible integer table exceeds 20%. This independently reproduces all decisions, including hidden totals; the count, crude-rate, and adjusted-rate cells newly NULLed are respectively 168,283, 166,098, and 116,400, exactly matching the manifest. Twenty-one masked state-years plus 3,003 county-years account for the 3,024 total.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate passes both shared directories, with no unanalyzed files. Current transform/helper mtimes precede manifest generation.
- Contract freshness: PASS — emitted after the manifest; schema, authored prose, units, and null meanings reproduce from current code and manifest facts. No legacy metadata dependency.
- Year coverage: PASS — exactly 2000-2023; all request years checked. The 58 unused population responses are 48 age-cross files in 2000-2023 and ten responses for 2024-2025; they are not STI omissions.
- Row preservation: PASS — exhaustive full-key comparisons, zero missing/extra gold keys, zero metric mismatches, and exact file/year/category dispositions.
- Column coverage: PASS — source request Times -> year; Geography -> county FIPS/state NULL; Race/Ethnicity/Sex -> demographic; Cause -> infection; all three STI measures retained; population-module Population -> num_population; documented constant NULL -> tract_geoid. Source summaries and population-only percentages/age crosses are deliberately excluded.
- Recode accuracy: PASS — all infection entries and demographic pair/sex selections agree with actual source values and preserve their meanings. No unknown/other fallback is used.
- Asian-family demographic recodes (§5b): PASS — actual bronze explicitly contains both Asian and Native Hawaiian or Other Pacific Islander. Gold uses asian and pacific_islander, with only the instructed unrecorded group-years removed; no combined rollup.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race, six non-Hispanic known-race groups, and unknown residual; sex is a separate demographic category. No same-category overlapping rollup.
- Demographic collision aggregation before dedup (§5): N/A — no collision exists in the independently selected source keys. Duplicate all-request rows are verified and excluded explicitly.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — all nine columns in the exact order listed above.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none in any physical schema.
- Canonical column vocabulary (§16): PASS — descriptive snake_case metrics with num_ counts and per_100k population-scaled rates; no education-only vocabulary applies.
- Shared categorical utilities applied (§10a): N/A — no grade_level or academic subject. Shared demographic normalization is used by the implementation.
- Tidy long format (§9): PASS — infection and demographic are row keys; no year/demographic/category measures spread into columns.
- FK keys present in dimension tables (§13): PASS — 159 county codes and 11 demographics resolve; dimension key uniqueness independently verified. Tract FK has no populated values. School/district composite keys do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS for the direct fact/schema surface — grain, enums, joins, and units match actual data. The pre-existing pooled-rate serving prerequisite is explicitly recorded below.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — Int32 year, string IDs/categoricals, Int64 counts, Float64 rates; source suppression becomes NULL, genuine zeros remain zero, geography is correctly nulled, masks preserve rows, files are nonempty/year-partitioned, and manifest stats are post-filter/post-mask. Shared health geography rules, pre-export validation, NULL-spike checks, and final contract-driven validation are present.

## Spot Checks

Response row numbers below are one-based indexes into the actual JSON rowHeaders array. Raw STI values are ordered count, crude rate, age-adjusted rate. Unless otherwise stated, gold is the matching state/county parquet under `data/gold/health/sexually_transmitted_infections/year={year}/`.

### Check 1: Earliest year and state geography

- Bronze: `data/bronze/health/oasis/dtt_std/2000/std_2000_sexuallytran_c01_none.json.gz`, row 1, Georgia / All STD Except Congenital Syphilis: [52621, 639.5899117851865, 594.9344051]. Population none response: 8,227,303.
- Transform path: main(), transform.py:1393; `_std.build_gold`, platform_rows, population lookup, finish_year.
- Gold: year 2000, both geography keys NULL, demographic all, infection all; the same three measures and population 8,227,303. `52621 / 8227303 * 100000 = 639.5899117851865`.
- Result: MATCH — preserved source state row; rate scale and denominator verified.

### Check 2: Latest year and county FIPS

- Bronze: `data/bronze/health/oasis/dtt_std/2023/std_2023_sexuallytran_c01_none.json.gz`, Fulton / All STD Except Congenital Syphilis: [18714, 1727.942738005322, 1620.8190040999998]. Population none response: 1,083,022.
- Transform path: transform.py:1393 -> `_std.build_gold`; `_rate_topic.attach_geography` and county configuration lookup.
- Gold: county_fips 13121, tract_geoid NULL, demographic all, infection all; exactly those measures and population 1,083,022. Georgia's own row is 109,777 cases, crude 992.2296120753432, adjusted 1004.6136727999999.
- Result: MATCH — preserved county observation and source state total, no recomputed state aggregate.

### Check 3: Sex request shape

- Bronze: `data/bronze/health/oasis/dtt_std/2023/std_2023_sexuallytran_c01_sex.json.gz`, row 2, Georgia / all STIs / Male: [49732, 929.7374461982597, 929.9737372999999]. Population sex response: 5,349,037.
- Transform path: `_std.platform_rows` -> `_rate_topic.sex_rows`; transform.py:1393.
- Gold: demographic male, infection all; count 49,732, population 5,349,037, and both rates unchanged.
- Result: MATCH — normalized label and many-to-one denominator lookup.

### Check 4: Derived residual and aggregate recomputation

- Bronze: `data/bronze/health/oasis/dtt_std/2023/std_2023_sexuallytran_c01_race-eth.json.gz`, Georgia / all STIs: total 109,777; Hispanic 7,166; non-Hispanic White 16,184, Black 65,696, Asian 758, American Indian/Alaska Native 63, Pacific Islander 34, multiracial 66.
- Transform path: `_std.race_unknown_rows` called by platform_rows; transform.py:1393.
- Gold: race_unknown count 19,810, because `109777 - (7166 + 16184 + 65696 + 758 + 63 + 34 + 66) = 19810`; population and both rates NULL. Share 18.045% is below the mask threshold, so known-race rows remain available in 2023.
- Result: MATCH — correctly aggregated residual, without filling a suppressed input. Exhaustive reconstruction tested the same rule for every place/infection/year.

### Check 5: County suppression and separate rate codes

- Bronze: `data/bronze/health/oasis/dtt_std/2023/std_2023_sexuallytran_c01_none.json.gz`, row 19, Appling / primary syphilis: [-7, -5, -5].
- Transform path: shared `_dtt.decode` / `_rate_topic.decode_file`, through `_std.build_gold` at transform.py:1393.
- Gold: county 13001, all, primary_syphilis; count and both rates NULL; population retained at 18,532.
- Result: MATCH — source withholding preserved, no zero/default fabrication.

### Check 6: Under-100 and zero-denominator codes

- Bronze: `data/bronze/health/oasis/dtt_std/2023/std_2023_sexuallytran_c01_race-eth.json.gz`, row 848, Appling / American Indian or Alaska Native / all STIs / Not Hispanic: [0, 0, -6]. Row 8973, Bryan / Asian / all STIs / Not Hispanic: [-7, -5, -2].
- Transform path: decoder preserves each metric's code independently; population join and source-code tally in `_std.build_gold` / finish_year, called at transform.py:1393.
- Gold: Appling native_american count 0, crude 0, adjusted NULL, population 39; Bryan asian count and both rates NULL, population 1,277.
- Result: MATCH — a coded age-adjusted rate does not incorrectly erase a valid zero count or crude rate.

### Check 7: No-population quality mask

- Bronze: `data/bronze/health/oasis/dtt_std/2000/std_2000_sexuallytran_c01_race-eth.json.gz`, row 36468, Glascock / Asian / all STIs / Not Hispanic: [0, 0, 0]. Matching population is 0.
- Transform path: `_std.mask_no_denominator` -> `_rate_topic.mask_no_population_rates`; checked by transform.py:1400.
- Gold: county 13125, asian, infection all; count 0, population 0, both rates NULL.
- Result: MATCH — undefined rates nulled while the genuine zero count and row survive.

### Check 8: Race mask preserves population and rows

- Bronze: `data/bronze/health/oasis/dtt_std/2000/std_2000_sexuallytran_c01_race-eth.json.gz`, row 68, Georgia / White / all STIs / Not Hispanic: [3465, 67.1296838937774, 70.281268]. Georgia's all-STI unknown share is approximately 40.84%.
- Transform path: transform.py:352-414, mask_unknown_race, called at 1405, after source decoding and denominator checks.
- Gold: state / white / all row retained, all three case metrics NULL, population 5,161,651 retained.
- Result: MATCH — explicit quality mask, not data lost through failed lookup.

### Check 9: Retired-stage negative disposition

- Bronze: `data/bronze/health/oasis/dtt_std/2006/std_2006_sexuallytran_c01_none.json.gz`, row 11, Georgia / Syphilis, neuro-: [0, 0, null]. The 2014 none response, row 10, Georgia / Syphilis, unknown latency: [0, 0, null]. Raw null here is OASIS's zero display.
- Transform path: RETIRED/RETIRED_DROPS, transform.py:223-242; main's drop hook, 1389-1391 -> `_std.apply_drops`.
- Gold: no neurosyphilis row from 2006; no unknown_latency_syphilis row from 2014. Exhaustive inspection confirms zero source counts on every dropped candidate, with the documented residual-NULL exception.
- Result: MATCH — valid category-retirement filtering under the explicit project decision.

### Check 10: Unrecorded group-year versus a real observation

- Bronze: `data/bronze/health/oasis/dtt_std/2008/std_2008_sexuallytran_c01_race-eth.json.gz`, row 393, Georgia / Multiracial / all STIs / Not Hispanic: [3, -5, -5]. The same header in 2009 is [0, 0, null].
- Transform path: shared UNRECORDED drops in transform.py:242 and drop hook; later race mask at 1405.
- Gold: 2008 multiracial row exists, population 128,344, case metrics NULL because Georgia's 2008 unknown share exceeds 20%; 2009 multiracial row does not exist under the explicitly recorded unrecorded-year decision.
- Result: MATCH — a real 2008 row is retained despite withheld metrics; the 2009 structural zero is deliberately excluded.

### Check 11: Infection-total reconciliation

- Bronze: 2023 none response, Georgia: chlamydia 71,291; gonorrhea 30,306; early non-primary non-secondary syphilis 2,026; late latent 3,943; primary 769; secondary 1,442; chancroid and LGV 0.
- Transform path: explicit infection mapping, transform.py:202-218; published all row retained independently.
- Gold: the eight detailed counts sum to `71291 + 30306 + 2026 + 3943 + 769 + 1442 = 109777`, equal to the source/gold all row. Retired categories are absent, rather than zero observations added to the active list.
- Result: MATCH — no duplicated infection row, loss, or fabricated total.

## Needs Follow-up

- Existing serving prerequisite, outside this transform audit: `src/etl/health/CLAUDE.md:369` says no OASIS rate topic is served until `fix-weighted-rate-scale` reaches this branch. Current `src/mcp/tools.py:1803-1816` still computes a declared pooled rate as SUM(count)/SUM(population), while these gold crude rates are per 100,000. Keep that existing serving restriction in force and verify the scale fix before exposing pooled STI rates. The transform's gold values and documented SUM(count) × 100,000 / SUM(population) usage are correct; changing those gold values would be incorrect. This PASS certifies the transformation, not the pending serving implementation.

## Notes

- Review written within the requested first ten minutes. No transform, contract, validator, bronze, gold, utility, or instruction files were changed; no audit scripts or temporary artifacts were created.
- All response shapes and every substantive boundary year were covered in the exhaustive comparison; the written traces illustrate decoding, source codes, populations, race masks, residuals, and structural exclusions.
- State totals are source Georgia rows, which can include cases assigned to no county. County sums are not used to replace them. Infection and demographic total lanes must be pinned when querying totals; populations repeat across infections and that non-additivity is declared.
- Findings are independent of previous reviewers. No early-stop condition was triggered.
