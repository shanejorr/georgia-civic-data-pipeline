# Data Review: maternal_tobacco_use

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 90,080 gold rows from all 130 bronze responses found no missing keys, extra keys, or metric mismatches; all 32 contract SQL checks pass.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — all 271 profiled input files match their SHA-256 checksums; the current transform and relevant shared helpers predate the manifest; validation follows contract emission and manifest generation.
- Read-only audit: only this report was written. No transform, contract, validator, bronze, or gold file was changed. Prior reviewer reports were not read.
- Method: independently indexed the first response-value block using each saved request's measure order and actual row headers. Reconstructed the one-way rows, race residuals, geographic keys, percent scaling and both quality masks without calling the transform's build or masking functions. Compared all keys and all three metrics to all 52 actual Parquet files, with exact integer/NULL agreement and floating tolerance 1e-12.

## Files Reviewed

- Transform: `src/etl/health/oasis/maternal_tobacco_use/transform.py`.
- Contract: `contracts/health/maternal_tobacco_use.odcs.yaml`.
- Bronze: `data/bronze/health/oasis/dtt_birth/`, the complete shared-bronze list in `topic-status.yaml`: 130 responses and 130 corresponding requests, five breakdowns per year for 2000–2025; 11 saved configuration files. All responses were inspected directly, covering every year, breakdown and payer era.
- Bronze profiling: `data/bronze/health/oasis/dtt_birth/bronze-data-structure.md`; provenance: `data/bronze/health/oasis/dtt_birth/_provenance.md`.
- Gold: `data/gold/health/maternal_tobacco_use/year={2000..2025}/{states,counties}.parquet`, all 52 files: 563 state rows and 89,517 county rows.
- Manifest: `data/gold/health/maternal_tobacco_use/_transform_manifest.json`.
- Validation: `data/gold/health/maternal_tobacco_use/_validation.json`.
- Runtime helpers: `src/etl/health/oasis/_birth_pct.py`, `_births.py`, `_rate_topic.py`, `_payer.py`, `_dtt.py`; relevant contract emission, reading and validation code in `src/utils/`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `demographics.parquet`; contract FK descriptors also declare the entirely unpopulated tract key.
- Supporting rules: `CLAUDE.md` (also exposed by `AGENTS.md`), `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the workflow skills and cleaning checklist required by data-review-codex.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files have exactly the nine contract columns, in declared order.
- Column roles and grain: PASS — natural grain is `year, county_fips, tract_geoid, demographic, mother_age, payer`; no duplicate tuple exists. State geography keys and every tract key are NULL. Required year/breakdown values are populated.
- Metric units and derived quality checks: PASS — `pct_births_tobacco_use` is Float64, `unit: proportion`, and the sole key metric; both counts are Int64 with `unit: count`. Percent bounds and nonnegative count checks are present.
- Categorical enums: PASS — all nine demographics, ten mother's-age values and eight payer values agree between actual gold, contract and manifest. Historical payer coverage is represented in `value_coverage`, including PeachCare's 2015 hole.
- Detail levels and layout metadata: PASS — `counties/states`, default counties, year partitions, path template and local/S3 server paths agree with actual layout. Every file's year column agrees with its partition directory; no unexpected Parquet file exists.
- Foreign-key descriptors: PASS — county, tract and demographic descriptors use the global dimensions and correct natural keys. No education composite key applies.
- Schema hash/version consistency: PASS — recomputed hash `7d500f7223a510d481aff13041c4285c3bf7ccc91664cdafdb7aacd9a293ee78` equals the emitted hash; version is 1.0.0, available years are 2000–2025 without gaps.
- Denominator semantics: PASS — the contract explicitly distinguishes all births from births of known tobacco status. Neither count is tagged as a component and no pooling formula is declared, consistent with this topic's recorded owner/domain decision. Total births must not be treated as OASIS's percent denominator.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `2026-10-30T05:46:57.384304+00:00`, after manifest `2026-10-30T05:46:57.076907+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing checks, zero failures and zero warnings. Independently executed all 32 contract SQL assertions against an in-memory union of actual gold: zero failed assertions. The audit did not call the validator entry point that would rewrite its report.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage: PASS — authored checks cover known-status denominator arithmetic, source suppression on 1–4 events, no-births NULLs, residual percent NULLs, count <= births, one breakdown per row, race/age/payer count partitions, county/state reconciliation where all components are published, payer eras, complete yearly grids, tract NULLs, both masks and allowed count NULLs. No additional accuracy-critical invariant was identified.

## Manifest Verification

- Files processed coverage: PASS — manifest tuples (filename, year, breakdown, decoded row count) exactly match all 130 raw responses. Requests and configuration files are decoding/provenance inputs, not additional fact observations.
- Categorical and recode coverage: PASS — all `unmapped_count` values are zero. Raw race/ethnicity combinations, the nine mother's-age groups and all seven payer labels were exhaustively inspected. The demographic manifest records effective canonical labels, including synthetic `Race Unknown`; the underlying crossed source pairs were verified separately.
- Row-count reconciliation: PASS — 305,578 decoded rows - 219,658 explicitly excluded rows + 4,160 legitimate race residual rows = 90,080 gold rows. Manifest `total_filtered=215,498` is the net bronze-minus-gold quantity; its difference from explicit exclusions is precisely the added residuals.
- Metric stats sanity: PASS — all 26 years' non-NULL counts, NULL counts, minima, maxima and means match final gold to the manifest's four-decimal rounding. Final totals:

| Metric | NULL rows | Minimum | Maximum |
|---|---:|---:|---:|
| num_births | 679 | 0 | 150,804 |
| num_births_tobacco_use | 958 | 0 | 10,861 |
| pct_births_tobacco_use | 42,594 | 0 | 0.5555555555555556 |

- Read loss: PASS — no `read_loss` events. Each response contains two value blocks; the second is a display copy, not additional observations. Selected measures in both copies agree under the source's documented rounding/zero display rules.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every year contains exactly 161 none rows, 7,245 race/ethnicity rows, 1,771 mother's-age rows, 1,449 payer rows and 1,127 SES rows: 11,753 decoded source rows.
- Filter accounting: PASS — exclusions are explicit and independently counted:

| Disposition | Rows across 26 years | Reason |
|---|---:|---|
| County Summary / Selected totals | 68,458 | Publisher summary rows; no independent fact grain |
| Race/ethnicity cells outside the platform partition | 99,840 | Race-only inclusive totals, overlapping ethnicity/crossed cells and unknown cells retained through the residual |
| Duplicate race all row | 4,160 | Equal to the none request's total |
| Duplicate age all row | 4,160 | Equal to the none request's total |
| Duplicate payer all row | 4,160 | Equal to the none request's total |
| SES rows | 24,960 | Deliberately outside this topic's served demographic model |
| Payer rows before 2008 | 8,960 | Recorded owner rule; early partial/absent/transition recording |
| Medicare/PeachCare outside recorded years, from 2008 | 4,960 | All such source cells have zero births and zero events |
| **Explicit exclusions** | **219,658** | |
| Added race_unknown residuals | 4,160 | 160 places per year; counts derived from published totals |

- Join accounting: PASS — every raw header tuple is unique. The race/ethnicity selection has eight distinct mapping pairs, each selecting 160 rows per year before its redundant all row is removed: 1,280 selected rows and 3,840 intentionally unselected nonsummary rows yearly. No selected pair is unmatched or multiplied. Geography lookup matches all 159 unique county names to the matching FIPS in the dimension, with Georgia separately mapped to NULL; zero invalid-geography losses.
- Check-only full joins: PASS — none totals and all-race/all-age/all-payer/all-SES rows each have exactly 160 matching place keys yearly. Counts and percents agree. Mother's-age and payer counts independently sum to the none total for every place/year. All 1,716 county-summary comparisons in none/race/age/payer files match Georgia. These joins do not enter the fact table.
- Mask join accounting: PASS — race shares have one key per 4,160 place-years; 97 exceed the threshold. The 90,080-row left join only marks matching race rows. The known-status lower-bound table has 11,200 unique year/place/breakdown keys. Its totals lookup matches 9,902 keys; 1,298 have no positive published total percent and intentionally get no usable bound. The subsequent fact join matches all subgroup keys; total rows have no breakdown key and intentionally get no bound. The residual-hit table is unique per affected place-year. Independent reconstruction confirms every join preserves final rows.
- Deduplication accounting: PASS — no duplicate header tuple and no duplicate constructed or final natural key. All repeated all rows are reconciled and deliberately excluded before concatenation. The final collision guard and explicit `num_births` tie-break deduplication are no-ops.
- Aggregation/unpivot accounting: PASS — one selected measure pair produces one row per retained source row; no multi-measure expansion. The only new facts are 160 race residuals per year. Concrete residual recomputations appear below.

Each year's none, race and age contributions are 160, 1,120 and 1,440 rows. Add 160 residuals and the payer count in the final column. Masks change cells, never row counts.

| Year | Decoded | Explicit exclusions | Residuals added | Gold | State rows | County rows | Payer detail rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2000 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2001 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2002 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2003 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2004 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2005 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2006 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2007 | 11,753 | 9,033 | 160 | 2,880 | 18 | 2,862 | 0 |
| 2008 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2009 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2010 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2011 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2012 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2013 | 11,753 | 7,913 | 160 | 4,000 | 25 | 3,975 | 1120 |
| 2014 | 11,753 | 7,913 | 160 | 4,000 | 25 | 3,975 | 1120 |
| 2015 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2016 | 11,753 | 8,073 | 160 | 3,840 | 24 | 3,816 | 960 |
| 2017 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2018 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2019 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2020 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2021 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2022 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2023 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2024 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |
| 2025 | 11,753 | 8,233 | 160 | 3,680 | 23 | 3,657 | 800 |

Mask reconciliation, independently recomputed:

- Race-quality mask: 97 county-years across 19 counties, 2000–2012; 679 birth counts, 679 tobacco-use counts and 307 previously populated percents become NULL.
- Missing-status mask: 211 positive-percent rows exceed 20% unknown status; bounds additionally prove 6 zero-percent rows and 19 suppressed-percent rows exceed it. The 236 rows retain their birth counts; their tobacco-use count and percent become NULL.
- Residual protection: 43 `race_unknown` tobacco-use counts become NULL because their total or component was masked. They are not rebuilt from withheld inputs.
- Count NULL accounting: 679 + 236 + 43 = 958. Birth-count NULL accounting: exactly 679.
- Percent NULL accounting: 20,962 source `-5` cells + 16,948 no-births cells + 4,160 residuals + 307 race-mask cells + 211 positive-percent masks + 6 bounded-zero masks = 42,594. The 19 bounded-withheld rows already belong to source `-5`; they add count NULLs, not another percent NULL.

## Reconciliation Checks

- Artifact freshness: PASS — 271/271 checksums match; no unprofiled data file; transform mtime 05:36:21 UTC and shared births-percent helper mtime 05:37:57 UTC precede the 05:46:57 UTC manifest. Validation is newer than the manifest.
- Contract freshness: PASS — contract emitted at 05:46:57 UTC, after the manifest and before validation; all current schema/layout/enum/hash checks agree. No `_metadata.json` dependency.
- Year coverage: PASS — all 26 expected years occur in bronze, manifest, contract and gold.
- Row preservation: PASS — independent expected and actual key sets both contain 90,080 entries; zero missing, extra or duplicate keys; every yearly/detail/breakdown count agrees.
- Column coverage: PASS — all in-scope fact keys, tobacco metrics and categoricals are handled; other birth measure families remain outside this topic.
- Recode accuracy: PASS — exhaustive source label/pair review agrees with all actual gold values; no unknown/other fallback creates new semantics. Payer `other` and `unknown` have distinct explicit source labels.
- Asian-family demographic recodes (§5b): PASS — bronze separately publishes `Asian` and `Native Hawaiian or Other Pacific Islander`; gold correctly preserves `asian` and `pacific_islander`.
- Demographic mutual exclusivity (§5a): PASS — Hispanic is any race; the six other known race groups are non-Hispanic; the remainder is race_unknown. No combined Asian/Pacific Islander rollup coexists with the split rows.
- Demographic collision aggregation before dedup (§5): N/A — selected source pairs have a one-to-one mapping to canonical groups; no collisions occur.
- Fact-table column order (§1): PASS — `year -> county_fips -> tract_geoid -> demographic -> mother_age -> payer -> pct_births_tobacco_use -> num_births_tobacco_use -> num_births`.
- Forbidden columns absent (§11/§12): PASS — no topic/detail_level field, place name, source label or unrelated crosswalk field is stored.
- Canonical column vocabulary (§16): PASS — descriptive snake_case; count and percent naming agree with the domain vocabulary.
- Shared categorical utilities (§10a): N/A — no academic subject or grade-level column. Shared demographic normalization is used through the births helper.
- Tidy long format (§9): PASS — categorical values occupy rows; no year/demographic/component columns.
- FK keys present in dimension tables (§13): PASS — all 159 county FIPS and nine demographics resolve; both target key columns are unique. Tract is entirely NULL; no school/district FK applies.
- Contract-driven API semantics: PASS — correct roles, grain, filterable breakdown enums, all totals and FK joins. The unreported known-status denominator is explicitly described, so a count/births ratio must not be substituted for the headline percent.
- Standards compliance (§1–§16): PASS — Int32 year, string keys/categoricals, Int64 counts and Float64 percent; state geography nulling; 0–1 scaling; source suppression preserved; masks documented and counted; no impossible metrics; validation and metric summaries use final masked rows. The source decoder is the documented gzipped-JSON reader path.

Field-level lineage:

| Gold field | Source or documented constant | Transform path |
|---|---|---|
| year | Request Times, checked against directory/filename | transform.py:1127–1130; births-percent build_gold |
| county_fips | Geography name -> saved page FIPS, cross-checked with counties dimension | transform.py:1130; births county_fips_map / rate-topic attach_geography |
| tract_geoid | NULL: no tract observations in these requests | transform.py:1130; attach_geography |
| demographic | Eight selected race/ethnicity pairs plus all-minus-known residual | transform.py:1130; births build_one_way_year / add_race_unknown |
| mother_age | Exact Mother's Age labels, or all on other breakdowns | transform.py:1130; births mother_age_rows |
| payer | Exact Payor labels, or all on other breakdowns; owner-approved year exclusions | transform.py:1130; births-percent _payer_rows |
| pct_births_tobacco_use | Named source percent / 100; negative code/no-births/residual/mask rules | transform.py:236–251, 1130, 1138–1139 |
| num_births_tobacco_use | Named source count; null source cell means 0; residual or quality-mask handling | transform.py:236–251, 1130, 1138–1139 |
| num_births | Source Births; residual for unknown race; NULL on race-quality-mask rows | transform.py:1130, 1138 |

## Spot Checks

All source row numbers below are one-based indexes into the response's `rowHeaders` array; metric triplets are births, tobacco-use births, percent.

### Check 1: Earliest year, known-status denominator and scaling

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_none.json.gz`, row 1, Georgia: 132,286; 10,861; 8.34716714316456.
- Transform path: `transform.py:1130` -> build_gold/to_long; source percent divided by 100, not recomputed from all births.
- Gold: `year=2000/states.parquet`, all/all/all: 132,286; 10,861; 0.0834716714316456.
- Result: MATCH — preserved and rescaled. The implied denominator is 130,116, excluding 2,170 unknown-status births.

### Check 2: Latest year, direct preservation

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_none.json.gz`, row 1, Georgia: 125,143; 1,622; 1.2987428937464969.
- Transform path: `transform.py:1130`, selected named metrics and to_long.
- Gold: `year=2025/states.parquet`, all/all/all: 125,143; 1,622; 0.012987428937464969.
- Result: MATCH — preserved and rescaled; denominator 124,890 excludes 253 unknown-status births.

### Check 3: Separate Asian group and publisher suppression

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_race-eth.json.gz`, row 18, Georgia / Asian / Not Hispanic: 6,044; 4; -5.
- Transform path: `transform.py:1130` -> race_eth_rows and decoder; exact Asian/non-Hispanic pair maps to asian; -5 becomes NULL.
- Gold: `year=2025/states.parquet`, asian/all/all: 6,044; 4; NULL. Pacific Islander is separately represented in this response and gold.
- Result: MATCH — correctly recoded; event count preserved and withheld percent not reconstructed.

### Check 4: Positive-percent missing-status mask

- Bronze: `data/bronze/health/oasis/dtt_birth/2004/birth_2004_none.json.gz`, row 24, Catoosa: 808; 82; 26.282051282051285.
- Transform path: `transform.py:1139` -> mask_missing_share. Known-status births = 82 / 0.26282051282051285 = 312; unknown = 496 / 808 = 61.3861%, over 20%.
- Gold: `year=2004/counties.parquet`, FIPS 13047, all/all/all: 808; NULL; NULL.
- Result: MATCH — row and births preserved; count and percent correctly masked.

### Check 5: Zero-percent bound in the 2016 PeachCare era

- Bronze: `data/bronze/health/oasis/dtt_birth/2016/birth_2016_payer.json.gz`, row 8, Georgia / Unknown payors: 344 births, null event cell (source zero), 0 percent. The all-payer row has 6,725 events and 5.208857769137228 percent.
- Transform path: `transform.py:1139` -> known_status_bound / bounded_unknown_births. Total known-status births = 129,107; summed payer lower bounds = 128,903; at most 204 known-status births remain for the zero group. At least 140 / 344 = 40.6977% are unknown.
- Gold: `year=2016/states.parquet`, all/all/unknown: 344; NULL; NULL.
- Result: MATCH — bounded missing-status mask correctly overrides the otherwise published zero.

### Check 6: First full payer year

- Bronze: `data/bronze/health/oasis/dtt_birth/2008/birth_2008_payer.json.gz`, row 2, Georgia / Medicaid payors: 55,053; 6,619; 12.041113334546116.
- Transform path: `transform.py:1130` -> _payer_rows and to_long.
- Gold: `year=2008/states.parquet`, all/all/medicaid: 55,053; 6,619; 0.12041113334546116.
- Result: MATCH — payer detail preserved on its own group denominator.

### Check 7: Derived race residual, including recording-break era

- Bronze: 2025 none total plus `data/bronze/health/oasis/dtt_birth/2025/birth_2025_race-eth.json.gz` selected known groups: births 23,224 + 53,971 + 37,688 + 6,044 + 93 + 135 + 3,224 = 124,379; events 49 + 1,105 + 407 + 4 + 0 + 0 + 54 = 1,619.
- Transform path: `transform.py:1130` -> _births.add_race_unknown; percent deliberately absent.
- Gold: 2025 state race_unknown/all/all: births 125,143 - 124,379 = 764; events 1,622 - 1,619 = 3; percent NULL.
- Additional recomputation: 2008 total 146,464 / 9,232 less the seven known groups yields 6,952 / 560; 2000 yields 3,285 / 83. Both agree with their actual state residuals.
- Result: MATCH — valid aggregation/residual, not a fabricated observation. All 4,160 residuals were independently recomputed before masks; required downstream NULL protection also matches.

### Check 8: Intentional exclusion

- Bronze: `data/bronze/health/oasis/dtt_birth/2005/birth_2005_payer.json.gz`, row 4, Georgia / Private Insurance: null births, null event count, 0 percent; null source cells mean zero.
- Transform path: `transform.py:1130` -> _payer_rows -> payers_served; owner rule excludes payer detail before 2008.
- Gold: no year-2005 payer detail rows. All 1,120 nonsummary payer-detail rows that year are explicitly excluded; the independently checked none total remains.
- Result: MATCH — valid negative/disposition trace; no extra zero observations are fabricated.

## Notes

- No required transformation fixes or unresolved accuracy findings were identified.
- Interpretation limits already documented by the transform remain: the birth certificate changes in mid-2007 (compare levels from 2008); race recording shifts around 2007–2009 and some counties through 2012; the percent denominator omits unknown tobacco status and is not a published count.
- Zero/suppressed rows whose known-status denominator cannot be bounded remain as published under the recorded owner rule; the contract describes that limit. No additional speculative mask was required.
- This audit verifies faithful transformation of the locally saved publisher responses. It does not independently validate birth certificates, refresh the external source, approve the topic, or change serving eligibility.

