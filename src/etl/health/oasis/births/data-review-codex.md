# Data Review: births

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 74,880 gold rows reconcile to bronze under the documented rules, but the transform emits a pooling declaration that makes the fertility rate 1,000 times too small when consumed.

## Summary

- Review date: 2026-10-30 (UTC)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH by bronze checksums, manifest/validation ordering, and independent reconciliation of current source data, current transformation rules, schema and gold values. See the modification-time qualification in Notes.
- Scope covered: 26 years, 78 birth responses and 130 supporting population responses; all 52 gold Parquet files. No prior review report was read.
- Method: independent extraction of the three birth measures directly from the gzipped response arrays using saved request measure positions; independently reconstruct the natural keys, populations, residuals and masks; compare every expected row and metric to projected lazy Parquet scans. Predicate and projection pushdown were verified in the optimized Polars plan. JSON response arrays require per-file decompression/decoding; they were processed one year at a time.

## Files Reviewed

- Transform: `src/etl/health/oasis/births/transform.py`
- Contract: `contracts/health/births.odcs.yaml`
- Bronze files: `data/bronze/health/oasis/dtt_birth/{2000..2025}/birth_{year}_{none,race-eth,mage}.json.gz`, their request sidecars and saved page configuration; all 130 population responses under `data/bronze/health/oasis/dtt_population/{2000..2025}/`, with sidecars and configuration. Inventoried the remaining birth payer and SES responses without importing them into this topic.
- Bronze structure reports: `data/bronze/health/oasis/dtt_birth/bronze-data-structure.md` and `data/bronze/health/oasis/dtt_population/bronze-data-structure.md`.
- Gold files: `data/gold/health/births/year={2000..2025}/{counties,states}.parquet`, 52 files.
- Manifest: `data/gold/health/births/_transform_manifest.json`
- Validation report: `data/gold/health/births/_validation.json`
- Shared transformation logic: `src/etl/health/oasis/_births.py`, `src/etl/health/oasis/_rate_topic.py`, `src/etl/health/oasis/_dtt.py`.
- Supporting implementation: relevant manifest, validation, schema-hash and contract-reader code in `src/utils/transformers.py`, `src/utils/validators.py`, `src/utils/contract_emitter.py`, `src/utils/contract_reader.py`; population-rate consumption in `src/api/registry.py` and `src/mcp/tools.py`.
- Supporting standards: `CLAUDE.md` / its `AGENTS.md` symlink, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, relevant OASIS entries in `docs/health-data-sources.md`, and the cleaning, bronze profiling, transformation, review, fix-loop and pipeline skill instructions/checklist.
- Dimension data: `data/gold/_dimensions/counties.parquet` and `data/gold/_dimensions/demographics.parquet`; the contract's tract FK has no populated values.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files have the same nine columns in contract order, with `Int32` year, string keys/categoricals, `Float64` rates and `Int64` counts.
- Column roles and grain: PASS — `(year, county_fips, tract_geoid, demographic, mother_age)` is unique; state rows null both geography keys, county rows populate county FIPS only. `tract_geoid` is always NULL.
- Metric units and derived quality checks: FAIL — both rates correctly use `rate_per_population`, and both counts use `count`; the authored GFR `pooled_rates` entry incorrectly declares an unscaled count/count ratio for a per-1,000 metric (Fix 1).
- Categorical enums: PASS — the actual nine demographics and ten mother-age values exactly match the contract and manifest, with no unmapped values.
- Detail levels and layout metadata: PASS — `counties` and `states`, default counties, partition `year`, and `health/births/year={year}/{detail}.parquet` match every observed file.
- Foreign-key descriptors: PASS — county, tract and demographic descriptors agree with the actual keys; all 159 county and nine demographic keys resolve. No school/district FK applies.
- Schema hash/version consistency: PASS — recomputed schema hash `23d16b5045a3aab4f1776901496b30b44baf09a215d9598272982bdb19b40047` matches; version is `1.0.0`; year coverage is exactly 2000–2025. Pooling metadata is outside this hash and therefore is not protected by it.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T03:23:12.739877+00:00`; validation timestamp `2026-10-30T03:23:13.017872+00:00`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 checks pass, zero failures or warnings. Independently executed all 25 contract quality SQL statements in an in-memory DuckDB connection: all assertions pass. All 18 current authored checks match the emitted contract after the emitter adds `type: sql`.
- Validator warnings explained: N/A — no reported warnings. Actual metric null counts match manifest statistics in every year.
- §15b quality-check coverage (cross-column invariants authored): PASS for the stored values — checks cover rate/count consistency, suppression, zero births, rate bounds/order, total-row populations, one-way breakdowns, race/age partitions, county/state totals, the race-quality mask, full grids and null tract keys. Those checks do not execute the emitted pooling declaration, which is why Fix 1 survives validation.

## Manifest Verification

- Files processed coverage: PASS for primary birth facts — exactly 78 files, three requests per year, with observed counts matching every manifest entry. Supporting population inputs are demonstrably used but are not listed in `files_processed`; this provenance limitation is recorded under Needs Follow-up.
- Categorical and recode coverage: PASS — every actual mother-age label is mapped explicitly; race × ethnicity selection preserves Hispanic of any race plus six non-Hispanic races. The manifest's demographic labels describe that intermediate normalization rather than every raw race × ethnicity combination; excluded combinations are accounted for below. Both categorical `unmapped_count` values are zero.
- Row-count reconciliation: PASS — 238,602 decoded birth rows minus 167,882 explicit exclusions plus 4,160 derived residual rows = 74,880 gold rows. The manifest's net `total_filtered` of 163,722 equals explicit exclusions minus derived additions; it is not a second unexplained loss.
- Metric stats sanity: PASS — all 104 metric/year combinations match actual non-null counts, null counts, minima, maxima and rounded means. Overall: birth rate 0–964.0468227424749, 17,687 NULL; GFR 0–960, 48,912 NULL; births 0–150,804, 679 NULL; females 216–2,341,527, 70,720 NULL. Extreme race-era rates are source values and documented; none exceeds the possible bound of 1,000.
- Read-loss events: none recorded; independent response-array cardinality checks and repeated display-block comparisons found no loss or conflicting copy in the audited measures.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every year has the same request/header structure. Birth `none`, `race-eth` and `mage` feed this topic; payer feeds the separate payer family; SES rates are explicitly out of scope. Other birth measures belong to their documented sibling families or excluded low-priority characteristics. Request bodies and configuration are decoding/geography metadata, not extra fact observations.
- Filter accounting: PASS — each year removes 2,297 source summary rows, 3,840 race/ethnicity combinations outside the platform race convention, and 320 duplicate total rows after cross-checking them; no non-Georgia geography rows are dropped. The 31,218 published GFR cells on mother-age rows are intentionally NULLed because their denominator is all women 15–44, not women of that age.
- Join accounting: PASS — the female lookup has 160 unique geography keys each year. All birth rows match it; population is published only on the 160 all/all rows. Both group-population lookups have 1,280 unique `(Geography, demographic)` keys each year; all 2,720 non-residual output rows match, while the 160 `race_unknown` rows intentionally have no population match. No row multiplication or accidental missing population was found. All 159 geography-name/FIPS mappings resolve to the county dimension.
- Deduplication accounting: PASS — each selected birth source slice has unique source keys; the assembled 2,880-row yearly grid has unique natural keys before final export, so final deduplication is a no-op. Actual gold has zero duplicate natural-key groups. The 320 overlapping all/all request rows are explicitly reconciled before exclusion.
- Aggregation/unpivot accounting: PASS — no wide metric unpivot is needed. Per year, 160 residual race rows are derived; seven female age cells per place sum to the GFR denominator; 11 age bands for eight platform population groups sum to the no-age-population check. Formula examples appear below.

The following ledger applies independently to **each year 2000–2025**; every file was read, rather than inferring later years from one sample.

| Source/step | Rows in each year | Disposition |
|---|---:|---|
| `birth_{year}_none.json.gz` | 161 | Drop 1 County Summary; keep 160 totals |
| `birth_{year}_race-eth.json.gz` | 7,245 | Drop 2,125 summary rows; 5,120 body rows remain |
| Race body selection | 5,120 | Keep 1,280 selected platform cells; exclude 3,840 other cells |
| Race duplicate total | 1,280 | Drop 160 checked all/all duplicates; keep 1,120 known-race rows |
| `birth_{year}_mage.json.gz` | 1,771 | Drop 171 summaries; 1,600 body rows remain |
| Mother-age duplicate total | 1,600 | Drop 160 checked duplicates; keep 1,440 age rows |
| Concatenation | 2,720 | 160 totals + 1,120 race rows + 1,440 age rows |
| Race residual | +160 | Add one traceable `race_unknown` row per place |
| Population joins, geography and dedup | 2,880 | Preserve row count |
| `counties.parquet` | 2,862 | 159 counties × 18 rows |
| `states.parquet` | 18 | Georgia × 18 rows |

Supporting population reads per year: `none` 161 rows (1 summary), `race-eth` 7,245 (2,125 summaries), `sex` 644 (164 summaries), `age-sex` 14,168 (4,088 summaries), `age-race-eth` 159,390 (51,870 summaries). Female-population construction selects 1,120 constituent rows per year and sums to 160 place rows; the age/race construction selects 14,080 constituent rows and sums to 1,280 group rows. These are denominator/check inputs and do not add birth fact observations.

The high-unknown-race policy retains every row but masks seven known-race groups in 97 county-years: 679 birth-count cells. Yearly masked count cells are 2000:42, 2001:42, 2002:35, 2003:35, 2004:21, 2005:21, 2006:42, 2007:28, 2008:98, 2009:84, 2010:70, 2011:84, 2012:77; none after 2012. The no-residents and no-residents-aged-10–59 rules independently explain 592 and 195 additional NULLs per rate before the race-quality mask. Source rate codes independently reproduce the manifest: birth rate `-5`:12,199, `-2`:59, `-3`:2; GFR `-5`:5,937, `-2`:90, `-3`:18 (GFR counts exclude intentionally removed age-row values).

## Reconciliation Checks

- Artifact freshness: PASS by content — 271 checksummed files in each shared bronze directory match all 542 recorded SHA-256 values; no unprofiled response, request or configuration files. Gold rows/values match independent reconstruction from all current relevant inputs; see Notes on transform mtime.
- Contract freshness: PASS for stored schema/values — actual order/types/enums and authored column specifications agree; no `_metadata.json` dependency. The current authored pooling declaration is itself incorrect, rather than a stale contract copy.
- Year coverage: PASS — 26 consecutive years, 2000–2025, in source, manifest, contract and gold.
- Row preservation: PASS — 74,880 expected and actual keys; zero missing, extra or duplicate keys; every metric compared with NULL-aware equality and relative tolerance `1e-8` for floating-point values.
- Column coverage: PASS — year from request/filename; county FIPS from the checked saved geography list; tract NULL by county/state scope; demographic from race × ethnicity plus a guarded count residual; mother age from the saved explicit list; birth count and both rates from their named response measures; female count from seven population-module age cells. Other measure families and disallowed rate breakdowns have explicit dispositions.
- Recode accuracy: PASS — every actual selected race/ethnicity combination and mother-age label has the expected canonical result; no fallback-generated categories.
- Asian-family demographic recodes (§5b): PASS — source explicitly separates Asian from Native Hawaiian or Other Pacific Islander throughout; separate gold rows are correct.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race, six non-Hispanic race groups, and the residual partition the total before quality masking; no combined Asian/Pacific Islander rollup exists.
- Demographic collision aggregation before dedup (§5): N/A — source selection creates one row per canonical demographic key; no alias collisions were found.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified actual Parquet order against all nine contract properties.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the standard domain FKs, categorical keys and metrics are present; `tract_geoid` is the authorized geography FK.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — health column names conform; education-specific names are inapplicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject columns.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — race and mother age are row keys, never crossed.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all nine demographics resolve; no education geography applies. All 159 county keys also resolve and dimension lookup keys are unique.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — keys, enums, totals and joins are correct, but `weighted_rate` follows an incorrect unscaled declaration (Fix 1).
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS apart from Fix 1 — counts and rates preserve their types/scales; source negative cell codes become NULL, source `null` means true zero; documented quality masks preserve rows; shared geography nulling and final contract validation are present. Four metrics all belong to the live-birth event family or its denominator.

## Spot Checks

### Check 1: Earliest-year state total

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_none.json.gz`, Georgia: births 132,286, birth rate 47.11857077776666, GFR 69.4370593783807.
- Transform path: `MEASURES` projection; `build_year()` and `add_females_15_44()`; shared geography attachment.
- Gold: `data/gold/health/births/year=2000/states.parquet`, all/all, NULL geography FKs: those exact values; females 1,905,121.
- Result: MATCH — preserved, with a source-backed denominator join.

### Check 2: Latest-year denominator aggregation and rate formula

- Bronze: `data/bronze/health/oasis/dtt_population/2025/population_2025_age-sex.json.gz`, Georgia female counts for 15–17, 18–19, 20–24, 25–29, 30–34, 35–39, 40–44: 219,619 + 151,153 + 389,772 + 402,004 + 396,357 + 397,482 + 385,140 = 2,341,527. `birth_2025_none.json.gz` has 125,143 births, birth rate 35.7989198219537, GFR 53.44503821651426.
- Transform path: `_births.read_female_population()` aggregation, then `add_females_15_44()`.
- Gold: `data/gold/health/births/year=2025/states.parquet`, all/all: females 2,341,527 and the exact source rates/count. Recomputed `125143 * 1000 / 2341527 = 53.44503821651426`.
- Result: MATCH for stored values — explicit collapsed-row formula trace. The pooling declaration fails separately in Check 8.

### Check 3: Mother's age and intentionally excluded GFR

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_mage.json.gz`, Georgia, `15 - 17`: births 1,353; birth rate 6.160669158861483; GFR 0.5778280583567903.
- Transform path: `drop_gfr_on_age_rows()` and explicit mother-age mapping. The source GFR is `1353 * 1000 / 2341527`, demonstrating its whole-place denominator. The age-specific birth rate is `1353 * 1000 / 219619`.
- Gold: 2025 state, demographic all, mother_age `15_17`: births 1,353; birth rate 6.160669158861483; GFR and female-count column NULL.
- Result: MATCH — preserved age-specific rate; invalid age-group GFR deliberately excluded.

### Check 4: Publisher suppression

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_mage.json.gz`, Appling, `10 - 14`: `(Births, Birth Rate, General Fertility Rate) = (1, -5, -5)`.
- Transform path: shared cell decoder maps `-5` to NULL; `finish_year()` preserves the published count; age-row GFR is excluded.
- Gold: 2000 county `13001`, demographic all, mother_age `10_14`: births 1; both rates NULL.
- Result: MATCH — count preserved, suppressed rates never reverse-calculated.

### Check 5: Race/ethnicity normalization

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_race-eth.json.gz`, Fulton, All Races × Hispanic: births 1,244, birth rate 35.97247122780637, GFR 50.244355587867034.
- Transform path: `_rate_topic.race_eth_rows()` selects Hispanic of any race; demographic normalization yields `hispanic`; geography maps Fulton to `13121`.
- Gold: 2025 county `13121`, demographic hispanic, mother_age all: exact source values; female-count column NULL because female-by-race population is unavailable.
- Result: MATCH — no accidental pooling denominator attached to a race row.

### Check 6: Race residual aggregation

- Bronze: `data/bronze/health/oasis/dtt_birth/2008/birth_2008_race-eth.json.gz`, Georgia total 146,464. Seven platform groups: Hispanic 25,709; non-Hispanic white 57,568; black 44,690; Asian 4,402; Native American 91; Pacific Islander 91; multiracial 6,961. Their sum is 139,512; residual is 6,952.
- Transform path: `_births.add_race_unknown()` subtracts complete, uncoded group counts from the total; never creates rates for the residual.
- Gold: 2008 state, demographic race_unknown, mother_age all: births 6,952, both rates and females NULL.
- Result: MATCH — complete residual formula; split Asian/Pacific Islander convention remains intact.

### Check 7: Documented quality mask and negative row disposition

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_race-eth.json.gz`, Catoosa non-Hispanic white: births 310; rates 18.303123339434375 and 27.915353444394416. Catoosa total births 708; platform unknown residual 381, or 53.8%.
- Transform path: `mask_race()` applies the explicit more-than-20%-unknown policy to known-race counts and both rates, preserving the row. Separately, the race-request All Races × All Ethnicities and mother's-age All Mothers Reproductive rows match `none` request totals and are dropped as duplicate observations.
- Gold: 2000 county `13047`, white/all row exists with all four metrics NULL; the all/all row remains single and carries 708 births. Exactly one total exists at each natural key.
- Result: MATCH — documented masking and duplicate-total exclusions; no valid observation silently deduplicated away.

### Check 8: Pooled fertility-rate semantics

- Bronze: 2025 all/all birth counts and population inputs sum across 159 counties to 125,143 births and 2,341,527 women aged 15–44; Georgia's source GFR is 53.44503821651426.
- Transform path: `emit_contract()` line 1138 emits `pooled_rates` with `num_births` and `num_females_15_44`, but no scale. The supported declaration means numerator / denominator. `src/mcp/tools.py` lines 1803–1815 implements exactly that unscaled ratio of sums.
- Gold: projected lazy aggregation of the 2025 county all/all rows gives `125143 / 2341527 = 0.053445038216514265`; the published rate and correct per-1,000 pooled figure are 53.44503821651426.
- Result: MISMATCH — emitted serving semantics understate GFR by a factor of 1,000, despite correct Parquet values.

## Needs Follow-up

- Runtime provenance completeness: the transform reads five population responses per year through shared helpers, but its manifest lists only the 78 birth responses, not the 130 population responses. All population files were independently checksummed and inspected here, and the female totals/masks reconcile exactly, so this is not evidence that population data was skipped. The missing support-file inventory limits future manifest-only freshness/lineage auditing.

## Required Fixes

### Fix 1: Remove the unscaled pooling declaration for the per-1,000 fertility rate

- **Severity**: HIGH
- **Issue**: `emit_contract()` declares `general_fertility_rate_per_1k` as a plain `num_births / num_females_15_44` pooled rate. That contract interface and its consumers support a ratio of sums with no multiplier, whereas the published metric is the ratio multiplied by 1,000. The emitted declaration therefore produces a fertility rate 1,000 times too small for MCP weighted aggregation and downstream Data Talk pooling when this topic is served.
- **Evidence**: Bronze `data/bronze/health/oasis/dtt_birth/2025/birth_2025_none.json.gz` publishes Georgia GFR 53.44503821651426 with 125,143 births. The seven female population age bands sum to 2,341,527. Gold `data/gold/health/births/year=2025/counties.parquet` sums to those same two counts on all/all rows; gold `states.parquet` correctly stores GFR 53.44503821651426. The declaration authored at line 1138 is emitted unchanged in `contracts/health/births.odcs.yaml`; the ratio-of-sums expression in `src/mcp/tools.py:1814` returns 0.053445038216514265. `PooledRate` in `src/api/registry.py` has only column/numerator/denominator fields, so a scale is neither encoded nor inferred.
- **Location**: `src/etl/health/oasis/births/transform.py:1138`
- **Suggested fix**: Remove this `pooled_rates` argument from `emit_contract()` while the shared declaration supports only unscaled ratios, and adjust transform prose that claims this declaration enables pooling. Keep the correctly scaled gold rate, real female count, and explicit `SUM(num_births) * 1000 / SUM(num_females_15_44)` usage formula. Re-enable automatic pooling only after a separately coordinated contract/consumer change can represent and execute the 1,000 multiplier. Do not rescale the stored female population or publish a per-woman value under the per-1,000 metric name. Verify that the regenerated contract no longer advertises this unsafe pooled rate, or, after scale support exists, that the 2025 county pool equals 53.44503821651426.

## Notes

- Only this report was written; transform, bronze, gold, contracts, validator output and other reports were not changed. No transform or report-writing validator was rerun.
- The transform file's mtime is `2026-10-30T03:30:07.566292+00:00`, later than the runtime manifest; it is therefore not evidence of a later successful transform execution. Reviewability here rests on the fresh passing validation relative to its manifest and on independent reconstruction of every current gold key/value from current bronze under the current rules, plus agreement of current authored schema and contract. No schema/value drift was found. The report does not claim that mtime proves the file was executed after its last edit.
- Health topics remain unapproved in the tracker. Fix 1 describes the deterministic behavior of the emitted contract and current serving implementation; this review does not claim an affected production answer was observed.
- Independently compared all 59,722 excluded birth summary rows to their corresponding Georgia/all-list rows on the three audited measures: no differences. All three birth request shapes have one stable schema era across all 26 years.
- No critical-failure early-stop condition triggered. Formula checks cover both the residual and the population aggregation; primary source/value coverage is exhaustive rather than spot-check-only. No live source refresh or web research was needed for this on-disk accuracy audit.
