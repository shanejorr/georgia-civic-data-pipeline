# Data Review: dementia_er_visits

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 364,320 gold rows match an independent reconstruction from bronze, including exclusions and masks. The transform nevertheless emits a false pooled-rate declaration: consumers return a per-person ratio under a per-100,000 metric name and can calculate rates OASIS withheld.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass checksum and unanalyzed-file gates; current transform/helper files precede the manifest; validation follows the manifest and contract emission.
- Method: independently read the raw JSON `rowHeaders` and row-major `values`, checked saved request years and value-array lengths, selected platform demographic cells, calculated residuals, attached population, applied the documented exclusions and masks, and compared every output key and all four metrics against actual Parquet. This reconstruction did not call the transform's decoder, year builder, joins, mask functions, or exporter. Cause labels were checked against the page tree and the explicit transform/manifest mapping.
- Result: zero missing, extra, duplicate, or mismatched gold observations; all 1,457,280 metric cells reconciled, including NULLs. Floats compared with relative tolerance 1e-12 and absolute tolerance 1e-9; counts and keys compared exactly.

## Files Reviewed

- Transform: `src/etl/health/oasis/dementia_er_visits/transform.py`.
- Shared execution paths: `src/etl/health/oasis/_rate_topic.py`, `_hospital.py`, `_adrd.py`, and `_dtt.py`.
- Contract: `contracts/health/dementia_er_visits.odcs.yaml`.
- Bronze: shared directories resolved through `topic-status.yaml`: `data/bronze/health/oasis/dtt_eradrd/` and `data/bronze/health/oasis/dtt_population/`, including their structure reports, request sidecars, and configuration catalogs/page scripts.
- Actual responses inspected: all 40 ADRD `none`, `race-eth` (two batches), and `sex` responses for 2016–2025; all 27 population `none`, `race-eth`, and `sex` responses for published years 2016–2024.
- Gold: all 18 `data/gold/health/dementia_er_visits/year={2016..2024}/{counties,states}.parquet` files.
- Manifest: `data/gold/health/dementia_er_visits/_transform_manifest.json`.
- Validation report: `data/gold/health/dementia_er_visits/_validation.json`.
- Supporting standards: `CLAUDE.md` / its `AGENTS.md` alias, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` B7, and the required cleaning/workflow skill instructions and checklist.
- Pooling semantics inspected: `src/utils/contract_emitter.py:_build_pooled_rates`, `src/api/registry.py:PooledRate`, and `src/mcp/tools.py:aggregate`.

## Contract Verification

- Schema/parquet column match: PASS — all 18 files share the same nine-column schema and order, matching current `column_specs()` and the contract.
- Column roles and grain: PASS — natural grain is `(year, county_fips, tract_geoid, demographic, cause)`; year is Int32; geography, demographic, and cause are strings; two rates are Float64; counts and population are Int64. Required keys are populated; state geography keys and every tract key are NULL.
- Metric units and derived quality checks: PASS for stored metrics — both rates are `rate_per_population` on their published per-100,000 scale; both counts are `count`; non-negative checks are emitted. The age-adjusted headline correctly has no numerator/denominator components under the health-domain decision. FAIL for the separate pooled-rate formula; see Fix 1.
- Categorical enums: PASS — all 25 explicit cause mappings and 11 produced demographics agree with source labels, manifest, contract, and actual gold; no fallback or unmapped category.
- Detail levels and layout metadata: PASS — `states` and `counties`, default `counties`, year partitioning, local/S3 paths, and 2016–2024 availability match disk. No empty or unexpected Parquet files.
- Foreign-key descriptors: PASS — county -> global counties, tract -> global tracts, demographic -> global demographics, with the correct natural keys.
- Schema hash/version consistency: PASS — version 1.0.0; independently recomputed hash `bd952b6fc9f1b5687bebe348fd21744ee82ce1df072e36b496cd6bd3dca4bcf7` matches. All current authored column units, key-metric flags, NULL meanings, cause values, and 26 authored quality queries match the emitted contract. Pooling declarations are outside this hash.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T04:20:28.842659+00:00`; validation timestamp `2026-10-30T04:20:29.101270+00:00`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 checks pass, zero failures and zero warnings. Independently executed all 33 emitted quality SQL checks against the current combined gold in an in-memory DuckDB connection: all assertions pass.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage: PASS for gold invariants — authored checks cover crude-rate reproduction, source withholding, zero/no-population cases, NULL semantics, population constancy, cause hierarchy, demographic and geography partitions, the F02 cutoff, the race mask in both directions, and the complete grid. These do not validate the false `pooled_rates` declaration, explaining why Fix 1 passes validation.

## Manifest Verification

- Files processed coverage: PASS — all 40 selected ADRD responses appear with exact decoded row counts, including the four held-back 2025 responses. Every year has `none` 4,186 rows, race batches 115,920 and 79,695 rows, and `sex` 16,744 rows: 216,545 total.
- Categorical and recode coverage: PASS — exhaustive actual source cause labels agree with the map; the source separately publishes Asian and Native Hawaiian/Other Pacific Islander cells. All categorical `unmapped_count` values are zero.
- Row-count reconciliation: PASS — 2,165,450 recorded ADRD source rows minus 1,837,130 explicitly filtered rows plus 36,000 derived race-unknown rows = 364,320 gold rows. The manifest's smaller net `total_filtered` (1,801,130) is bronze minus gold, incorporating derived rows; it is not unexplained loss.
- Metric stats sanity: PASS — independently recomputed all yearly metric NULL counts and extrema. Overall adjusted rate: 0–5,253.1870293, 152,398 NULLs; crude rate: 0–7,291.6666667, 81,884 NULLs; visits: 0–4,141, 19,621 NULLs; population: 0–11,204,208, 33,120 NULLs. High rates are source-backed and possible for small populations.
- Read loss: PASS — raw value arrays have exactly three values per header row; no truncated/repeated response block was discarded and no unacknowledged read-loss event is present.

## Row and Join Accounting

### Source-file disposition

The ADRD inventory contains 60 response files, 60 request sidecars, and 11 configuration files (131 profiled files). Forty responses feed this audit; ten payer and ten SES responses stay in bronze under the explicit topic/domain decisions. Sidecars and configuration supply interpretation, not additional observations.

The population inventory contains 130 responses, 130 request sidecars, and 11 configuration files (271 profiled files). The topic uses three responses per published year, 27 total. The remaining 103 population responses are other years or age-specific tables, outside this topic's all-ages published-year denominator. Population inputs are accounted for by the manifest's `derived_rows.population_rows_read` (8,050 each year), rather than individually listed in `files_processed`; this was checked directly against all 27 files.

### Year ledger

| Year | ADRD rows read | Summary rows removed | Other race/ethnicity cells removed | Duplicate total copies removed | Derived unknown rows | Pre-2022 F02 rows removed | Held-back rows | Gold states | Gold counties | Masked county-years |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2016 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 5,280 | 0 | 242 | 38,478 | 37 |
| 2017 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 5,280 | 0 | 242 | 38,478 | 20 |
| 2018 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 5,280 | 0 | 242 | 38,478 | 15 |
| 2019 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 5,280 | 0 | 242 | 38,478 | 10 |
| 2020 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 5,280 | 0 | 242 | 38,478 | 10 |
| 2021 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 5,280 | 0 | 242 | 38,478 | 7 |
| 2022 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 0 | 0 | 275 | 43,725 | 13 |
| 2023 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 0 | 0 | 275 | 43,725 | 6 |
| 2024 | 216,545 | 72,545 | 96,000 | 8,000 | 4,000 | 0 | 0 | 275 | 43,725 | 6 |
| 2025 | 216,545 | — | — | — | 0 | 0 | 216,545 | 0 | 0 | N/A |

2025 is filtered as a whole; its 72,545 summary rows, 96,000 other race/ethnicity cells and 8,000 total copies were inspected but are not counted again in that year's filter ledger.

- Bronze file/year disposition: PASS — years and response batches exactly match the manifest; the deliberate 2025 holdback is documented and pinned.
- Filter accounting: PASS — each published year reduces to 40,000 direct observations before unknown residuals. The three unavailable F02 codes remove 5,280 zero-count rows per year through 2021, including derived unknown rows; zero nonzero-count rows are removed. No geography rows are lost.
- Join accounting: PASS — the race/ethnicity selection lookup has eight unique pair keys including `all`; selected groups do not multiply rows. Population has exactly 1,600 unique `(Geography, demographic)` keys per year; every non-unknown observation matches exactly once. The 4,000 unknown-race rows per year intentionally have no population. County catalog has 159 unique county FIPS matching the 159-row dimension; state maps to NULL. The race-mask lookup has one entry per flagged county-year; applying it preserves every row.
- Deduplication accounting: PASS — no duplicate direct source keys after intentional total-copy removal; derived keys are disjoint; no gold natural-key duplicates. Race/sex total copies equal the `none` measures, including NULLs. Final deduplication is a no-op; no contested observation is silently retained.
- Aggregation/unpivot accounting: PASS — each year adds 4,000 `race_unknown = all - seven known race groups` rows; no averaged age-adjusted rate or synthetic parent-cause total. The 160 places × 11 demographics × 22/25 causes explain every output row. A concrete residual recomputation is included below.
- Masks: PASS — 124 county-years trigger the >20% unknown rule, changing 19,621 visit-count cells, 18,679 crude-rate cells and 11,419 adjusted-rate cells to NULL. Population and rows remain. No-population masks change 4,727 crude-rate cells to NULL; adjusted rates on these rows were already source-coded NULL.

## Reconciliation Checks

- Artifact freshness: PASS — 131 ADRD and 271 population checksums match; no unanalyzed inputs. Current topic/shared code precedes the manifest, and all output values reconcile.
- Contract freshness: PASS — current schema and authored quality queries match gold and the contract; no `_metadata.json` dependency.
- Year coverage: PASS — 2016–2024 served; 2025 explicitly held back; 2022 starts the three new F02 subtypes.
- Row preservation: PASS — exhaustive full-key reconciliation and the ledger above explain all exclusions, synthesis and output files.
- Column coverage: PASS — request `Times` -> year; Geography -> county FIPS; tract -> documented NULL; Race/Ethnicity/Sex -> demographic; Cause -> cause; the three ER measures -> count/crude/adjusted metrics; population module's Population -> denominator. Payer and SES have explicit out-of-scope dispositions.
- Recode accuracy: PASS — all source labels map explicitly; no fabricated fallback values.
- Asian-family demographic recodes (§5b): PASS — separate Asian and NHPI source cells remain `asian` and `pacific_islander`; no combined rollup is introduced.
- Demographic mutual exclusivity (§5a): PASS — Hispanic of any race plus six non-Hispanic groups and the unknown residual partition counts; male/female form their own axis. The source's overlapping race-only totals are excluded.
- Demographic collision aggregation before dedup (§5): N/A — selected source pairs are injective to canonical groups; duplicate `all` copies are explicitly compared and excluded.
- Fact-table column order (§1): PASS — year -> county/tract FKs -> demographic -> cause -> four metrics, identical in every file.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, geography names, source crosswalk identifiers, payer, or SES attributes in facts.
- Canonical column vocabulary (§16): PASS — descriptive snake_case keys, `num_*` counts and `_per_100k` rates.
- Shared categorical utilities applied (§10a): N/A for grades/subjects; shared demographic normalization is used in the rate helper.
- Tidy long format (§9): PASS — cause and demographic are row axes; no wide years or subgroup metric columns.
- FK keys present in dimension tables (§13): PASS — 159 county keys and 11 demographic keys resolve; dimension keys are unique; tract has no populated keys. Education composite school keys are N/A.
- Contract-driven API semantics: FAIL — the `pooled_rates` entry does not express the published rate's multiplier and permits reconstruction of withheld rates (Fix 1).
- Standards compliance: PASS for the stored data and documented filtering/masking; FAIL for the pooling declaration's downstream scale and withholding semantics. Publisher counts of 1–4 are retained, while their rates remain NULL in gold.

## Spot Checks

### Check 1: Earliest-year statewide observation

- Bronze: `data/bronze/health/oasis/dtt_eradrd/2016/eradrd_2016_adrdcauses_c01_none.json.gz`, Georgia / All ADRD Causes: 3,463 visits, crude 33.56063727802783, adjusted 36.1043535. Population `population_2016_none.json.gz`: 10,318,636.
- Transform path: `build_gold()` -> `_hospital.build_gold()` -> `_rate_topic.build_year()`, population join, geography mapping and `finish_year()`.
- Gold: `year=2016/states.parquet`, demographic/cause `all`: exactly those values, NULL geography keys. Crude recomputation: 3,463 × 100,000 / 10,318,636 = 33.56063727802783.
- Result: MATCH — preserved.

### Check 2: Latest-year statewide observation and residual formula

- Bronze: `data/bronze/health/oasis/dtt_eradrd/2024/eradrd_2024_adrdcauses_c01_none.json.gz`, Georgia / All ADRD Causes: 4,141 visits; crude 36.95932813814238; adjusted 31.6997518. Race batches give Hispanic 125, non-Hispanic white 2,544, black 1,325, Asian 31, American Indian/Alaska Native 8, NHPI 2 and multiracial 72.
- Transform path: `_rate_topic.race_eth_rows()` and `add_race_unknown()`; the latter subtracts the seven known counts, with rates NULL.
- Gold: `year=2024/states.parquet`: all matches; `race_unknown` count = 4,141 - (125 + 2,544 + 1,325 + 31 + 8 + 2 + 72) = 34, with both rates and population NULL. Male 1,871 + female 2,270 = 4,141. Population 11,204,208 reproduces the crude rate exactly.
- Result: MATCH — direct values preserved and residual recomputed correctly.

### Check 3: Publisher withholding

- Bronze: `data/bronze/health/oasis/dtt_eradrd/2024/eradrd_2024_adrdcauses_c01_none.json.gz`, header row 2 (1-based), Georgia / Creutzfeldt-Jakob Disease: `[2, -5, -5]` in count/crude/adjusted order.
- Transform path: `_dtt.decode_cell()` converts both -5 codes to NULL; the count stays 2.
- Gold: `year=2024/states.parquet`, `creutzfeldt_jakob_disease`, `all`: count 2, both rates NULL, population 11,204,208.
- Result: MATCH — source withholding preserved in gold. The pooling metadata can bypass it; see Check 8 and Fix 1.

### Check 4: New-code exclusion and first eligible year

- Bronze: `data/bronze/health/oasis/dtt_eradrd/2016/eradrd_2016_adrdcauses_c01_none.json.gz`, header row 5, Georgia / Dementia with Anxiety: `[null, 0, 0]`, where source null encodes zero. In the corresponding 2022 file the row is `[1, -5, -5]`.
- Transform path: `_adrd.f02_drop_rules()` -> `_hospital.drop_rate_rows()` checks zero counts before excluding the three pre-2022 codes.
- Gold: no 2016 anxiety row; the 2022 statewide `dementia_with_anxiety` row has count 1, both rates NULL and population 10,929,992.
- Result: MATCH — valid negative/disposition trace, then preserved first eligible year. Every pre-2022 dropped count was independently verified zero.

### Check 5: Race completeness mask

- Bronze: Hall, 2016, All ADRD Causes: total 79; seven known race groups sum to 6 (white 5, black 1, all others 0), so unknown = 73 and unknown share = 73 / 79 = 92.405%. The white source cell in `eradrd_2016_adrdcauses_c01_race-eth.json.gz` is count 5, crude 4.185501423070484, adjusted 2.896827.
- Transform path: `mask_race()` -> `_hospital.mask_unknown_race()` -> rate helper's county-year mask, threshold >20%.
- Gold: Hall FIPS `13139`, 2016, `all`: total 79, unknown 73; every known race count and rate NULL across causes. White population 119,460 remains. All/sex rows remain, including female 52 and male 27.
- Result: MATCH — source-backed residual and authorized quality mask; no row loss.

### Check 6: No-population mask

- Bronze: 2016 Brooks / NHPI / Alcoholic Degeneration source count is zero and crude rate zero; population module gives zero residents. The age-adjusted rate is coded unavailable.
- Transform path: `_rate_topic.mask_no_population_rates()` after denominator attachment.
- Gold: `year=2016/counties.parquet`, county `13027`, `pacific_islander`, `alcoholic_degeneration_of_nervous_system`: count 0, population 0, both rates NULL.
- Result: MATCH — undefined rate nulled while preserving the observation and true zero count.

### Check 7: Held-back source year

- Bronze: `data/bronze/health/oasis/dtt_eradrd/2025/eradrd_2025_adrdcauses_c01_none.json.gz`: Georgia total 3,070; unspecified dementia 1,541. All four selected responses decode to 216,545 rows.
- Transform path: `record_held_back()` pins these figures and records every selected response as read and filtered; published-year loop excludes 2025.
- Gold: no 2025 partition or rows.
- Result: MATCH — authorized holdback, not accidental year loss.

### Check 8: Contract pooling formula

- Bronze: Georgia 2024 total has published crude rate 36.95932813814238 on 4,141 visits / 11,204,208 population. The corresponding gold values agree exactly.
- Transform path: `emit_contract()` line 1569 declares `er_visit_rate_per_100k` as the unscaled ratio of visit and population sums. Current MCP `aggregate` implements that declaration literally (`src/mcp/tools.py:1803-1815`).
- Gold/consumer reproduction: executing that branch's ratio against the single statewide gold row yields `0.00036959328138142384`, under the per-100,000 result name. Fulton + Cobb similarly yield `0.0003102141328876466` rather than `31.021413288764663` (583 visits / 1,879,347 residents). The ratio's input filter requires only non-NULL numerator and denominator, so Check 3's withheld CJD row also produces `0.00000017850436193258818` despite a NULL published rate.
- Result: MISMATCH — the stored values are accurate, but the authored contract misstates how this metric can be computed.

## Required Fixes

### Fix 1: Remove the unsupported per-100,000 pooled-rate declaration

- **Severity**: HIGH
- **Issue**: The transform declares a `pooled_rates` identity that is false for the stored crude rate. This contract entry means `column = numerator / denominator`; it has no multiplier. The actual column is `num_er_visits * 100000 / num_population`. MCP/Data Talk pooling therefore produces results 100,000 times too small under the rate's existing name and unit. Its count/population eligibility filter also calculates figures for rows whose source rate is withheld.
- **Evidence**: Bronze `data/bronze/health/oasis/dtt_eradrd/2024/eradrd_2024_adrdcauses_c01_none.json.gz`, Georgia / All ADRD Causes, publishes 4,141 visits and crude 36.95932813814238; population bronze publishes 11,204,208. Gold `data/gold/health/dementia_er_visits/year=2024/states.parquet` preserves all three values exactly. `transform.py:1569` emits the unscaled ratio declaration into `contracts/health/dementia_er_visits.odcs.yaml`. The documented declaration semantics (`src/utils/contract_emitter.py:1318` and `src/api/registry.py:202`) and actual consumer SQL (`src/mcp/tools.py:1803-1815`) apply no ×100,000 factor; executing that SQL expression on gold returns 0.00036959328138142384. The same bronze file's CJD row is `[2, -5, -5]` and gold correctly NULLs its rates, but the declaration's non-NULL-count/population filter still allows a calculated result.
- **Location**: `src/etl/health/oasis/dementia_er_visits/transform.py:1569` (`emit_contract`; explanatory claims also appear in the module docstring and crude-rate quality-check description).
- **Suggested fix**: Remove this `pooled_rates` entry from `write_data_dictionary()` and update its accompanying claims in this transform; retain the accurate raw crude-rate column, its per-100,000 unit, denominator, and ×100,000 validation formula. With no metric components on the age-adjusted headline, the current consumer will then refuse unsupported weighted pooling. Re-run the transform and validation to regenerate the contract, then verify this declaration is absent. Restore machine pooling only after a separately implemented contract/consumer capability supports the multiplier and the publisher's rate-withholding policy; do not rescale the stored rate or fabricate a scaled population denominator.

## Notes

- No prior Claude, Kimi or Codex review report was read before these findings were written.
- Only this review report was created/updated; no transform, contract, validator, bronze, gold or other repository file was intentionally modified. No transform or file-writing validator was rerun. Supplemental SQL ran in memory.
- No early-stop condition triggered. Every selected source year/batch and every gold observation was reconciled, beyond the minimum era spot checks.
- This topic is unapproved. The pooling defect is in the current authored serving contract and consumer behavior; this review does not claim it is already exposed in production.
