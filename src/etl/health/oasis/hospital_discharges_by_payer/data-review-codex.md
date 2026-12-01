# Data Review: hospital_discharges_by_payer

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independently decoded every payer source response and reconciled all 2,354,240 gold rows, with zero missing keys, extra keys, duplicate keys, count mismatches, denominator mismatches, or share mismatches. All 998,746 excluded source rows have an explicit, verified disposition.

## Summary

- Review date: 2026-10-30 (UTC)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review; shared helper logic included.
- Artifact freshness: FRESH — all 2,195 profiled bronze file checksums match, no unanalyzed files; manifest generated `2026-10-30T03:37:11.859716+00:00`, passing validation timestamp `2026-10-30T03:37:13.081311+00:00`.
- Coverage: all 130 payer responses, all 26 Detailed/no-breakdown responses used to check denominators, every year 2000–2025, and all 52 gold Parquet files.
- Method: gold uses Polars lazy Parquet scans, projected columns, explicit year paths, pushed-down filters for traces, and streaming collection of reconciliations. Compressed JSON is decoded one response at a time, selecting only the count measure; expected records are bounded to one year. No transform or validator was run, and no data artifacts were rewritten.
- Independence: no previous Claude, Codex, or Kimi review report was read.

## Files Reviewed

- Transform: `src/etl/health/oasis/hospital_discharges_by_payer/transform.py` (including schema, pins, descriptions, quality rules, and final validation call).
- Shared implementation: `src/etl/health/oasis/_payer.py`, `_hospital.py`, `_rate_topic.py`, and `_dtt.py`.
- Contract: `contracts/health/hospital_discharges_by_payer.odcs.yaml`.
- Bronze files: shared directory `data/bronze/health/oasis/dtt_discharge/`, resolved by the topic's `bronze:` entry; `2000/` through `2025/discharge_{year}_detailed_c01_payer.json.gz` through `c05_payer.json.gz`, their request sidecars, and each year's `discharge_{year}_detailed_c01_none.json.gz` with its request sidecar. Read the saved payer, cause, geography and page configurations.
- Gold files: `data/gold/health/hospital_discharges_by_payer/year={2000..2025}/{counties,states}.parquet` (52 files).
- Manifest: `data/gold/health/hospital_discharges_by_payer/_transform_manifest.json`.
- Validation report: `data/gold/health/hospital_discharges_by_payer/_validation.json`.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, root and ETL `CLAUDE.md` instructions, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md` (OASIS and B3), shared bronze `bronze-data-structure.md`, data-cleaning standards and checklist, and the bronze/transform/review/fix/pipeline workflow skills. Relevant contract-reader/emitter and transformer utilities were inspected.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year, county_fips, tract_geoid, cause, payer, pct_of_discharges, num_discharges, num_discharges_all_payers`, in that order; types are `Int32, String, String, String, String, Float64, Int64, Int64`.
- Column roles and grain: PASS — year, two geography FKs, two categorical axes, and three metrics; grain is `(year, county_fips, tract_geoid, cause, payer)`. County FIPS is NULL on state rows, tract GEOID always NULL, counts never NULL, and share nullable only on a zero denominator.
- Metric units and derived quality checks: PASS — share is the single key metric with `unit: proportion`; the two `count` columns declare numerator and denominator. Derived bounds and all authored checks are present with `type: sql`.
- Categorical enums: PASS — 84 cause codes and seven payer codes match actual gold and manifest; payer correctly declares `has_total: false`. Source `All Payors` becomes the denominator, with no redundant total payer row.
- Detail levels and layout metadata: PASS — `counties` and `states`, county default, year partitioning, local gold server and `health/hospital_discharges_by_payer/year={year}/{detail}.parquet` agree with disk; no unexpected partitions or Parquet files.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips`, `tract_geoid -> tracts.tract_geoid`, both global. All 159 populated county keys resolve; no tract keys are populated.
- Schema hash/version consistency: PASS — current authored properties, contract properties, and grain independently reproduce `c6123840f031a01d76e7137793731e2f17cc4daff8dd69f6169817dd9f308e4c`; version `1.0.0`. Current column descriptions and all authored quality-rule fields also match the emitted contract.
- Additivity semantics: PASS — nested causes are declared non-additive; payer non-additivity is scoped to the repeated `num_discharges_all_payers`, while payer counts partition that denominator. Unknown payer is included.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp is later than manifest generation; `passed: true`, 22 passes, zero failures, zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all pass, including all 23 SQL rules and both detail levels' geography checks. Independent scans also found zero duplicate grain groups, unresolved county keys, payer-partition violations, or county/state count differences.
- Validator warnings explained: N/A — no warnings. The share's 534,230 NULLs correspond exactly to 78,885 place/cause/year groups without discharges; the counts remain zero.
- §15b quality-check coverage (cross-column invariants authored): PASS — formula, NULL iff zero denominator, no total payer row, common denominator, payer counts/shares partitioning, numerator bound, county/state reconciliation, cause hierarchy, full yearly grid, dated payer/cause exclusions, pre-2020 COVID zeros, tract nulling and minimum year are enforced. Current authored rules match the contract after allowing the emitter's added `type: sql` field.

## Manifest Verification

- Files processed coverage: PASS — exact coverage of the 130 current Detailed/payer responses, five per year; each manifest file's row count equals its actual JSON header count. The 26 Detailed/none responses are checks, recorded separately as 13,685 decoded rows per year in `none_rows_read_for_cross_check`.
- Categorical and recode coverage: PASS — actual non-summary source distincts equal `bronze_values_seen` for both axes; every source label has an explicit mapping, current cause mappings equal the manifest, and both `unmapped_count` values are zero. All eight source payer labels are present in each request and the saved page list. Final gold has seven payers after removing `all`; the dated PeachCare/cause exclusions match value coverage.
- Row-count reconciliation: PASS — 3,352,986 source rows minus 557,466 summary rows, 349,440 total-payer rows, 80,640 pre-2006 PeachCare rows and 11,200 post-2015 uncodable-cause rows equals 2,354,240 gold rows exactly. Manifest and independent ledgers agree by year and file.
- Metric stats sanity: PASS — independently recomputed every metric's per-year non-null/null count, NULL fraction, minimum, maximum and mean; all agree at the manifest's stored precision. Payer counts range 0–479,077; shares range 0–1. Counts and denominators have zero NULLs. No read-loss events are recorded; exact response dimensions and an exhaustive row ledger account for all records.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the shared inventory has 1,092 compressed responses, 1,092 request sidecars, 11 configuration files and two documentation files. This topic reads 130 payer responses and checks 26 Detailed/none responses; the other 936 responses are other breakdowns or rankable lists outside this topic's declared payer/Detailed family. They do not represent skipped payer years or measures needed for its share.
- Filter accounting: PASS — every excluded summary, total payer and dated zero-only row was counted independently. No geography was unmatched or removed: the non-summary rows contain Georgia and the 159 mapped counties. All dropped PeachCare and uncodable-cause counts were verified zero before removal.
- Join accounting: PASS — the denominator lookup has exactly one `All Payors` row per geography/cause, 13,440 keys each year (349,440 overall), with eight pre-filter payer rows per key. Its left lookup is many-to-one and adds no rows; zero unmatched denominator keys. The separate no-breakdown source has the same 349,440 keys and identical counts, with no missing/extra keys. County-name/FIPS mapping is bijective over 159 counties and resolves completely in the dimension. Summary comparison joins are checks only and do not feed gold; independently verified unique response header tuples and exact compared keys.
- Deduplication accounting: PASS — no duplicate source header tuple within a response, no repeated non-summary place/cause/payer key across batches, and no duplicate final natural key. The largest-count tie-break is a no-op; neither conflicting observations nor legitimate rows are collapsed.
- Aggregation/unpivot accounting: N/A — source payer rows are already long; no row aggregation, unpivot, synthetic state rollup or residual cause construction feeds this topic. The published state rows are preserved. Share calculation and an independent county-sum recomputation are demonstrated below.

The following ledger applies to **each individual year** in the indicated range; every year was scanned and reconciled separately.

| Years | Responses/year | Bronze/year | Summary removed | All payer removed | PeachCare removed | Uncodable cause removed | State gold/year | County gold/year | Total gold/year |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000–2005 | 5 | 128,961 | 21,441 | 13,440 | 13,440 | 0 | 504 | 80,136 | 80,640 |
| 2006–2015 | 5 | 128,961 | 21,441 | 13,440 | 0 | 0 | 588 | 93,492 | 94,080 |
| 2016–2025 | 5 | 128,961 | 21,441 | 13,440 | 0 | 1,120 | 581 | 92,379 | 92,960 |

File-level accounting uses the exact pattern `data/bronze/health/oasis/dtt_discharge/{year}/discharge_{year}_detailed_{batch}_payer.json.gz`:

| Batch and years | Bronze/file | Summary removed | All payer removed | Additional exclusion | Gold/file |
| --- | ---: | ---: | ---: | --- | ---: |
| Each of c01, c02, c03, c04; 2000–2005 | 28,980 | 4,660 | 3,040 | 3,040 PeachCare | 18,240 |
| c05; 2000–2005 | 13,041 | 2,801 | 1,280 | 1,280 PeachCare | 7,680 |
| Each of c01, c02, c03, c04; 2006–2015 | 28,980 | 4,660 | 3,040 | 0 | 21,280 |
| Each of c01, c02, c03; 2016–2025 | 28,980 | 4,660 | 3,040 | 0 | 21,280 |
| c04; 2016–2025 | 28,980 | 4,660 | 3,040 | 1,120 uncodable cause | 20,160 |
| c05; 2006–2025 | 13,041 | 2,801 | 1,280 | 0 | 8,960 |

Each retained payer has 13,440 observations per year through 2015 (84 state + 13,356 county), or 13,280 from 2016 (83 state + 13,197 county). PeachCare has no observations before 2006. Exhaustive key/value comparison proves preservation within every cause/payer/geography group, beyond matching aggregate counts. Independently rechecked 372,554 source payer partitions, 20,826 County Summary/state comparisons, and 188,370 selected-cause subtotal comparisons; all agree with manifest counters.

## Reconciliation Checks

- Artifact freshness: PASS — checksum inventory, manifest file coverage, gold layout and validation agree. The shared hospital helper has a later filesystem timestamp than validation; this alone did not establish output drift: current maps, dated rules, schema hash, descriptions and quality rules match the artifacts, and exhaustive current-rule reconstruction matches all gold keys and values.
- Contract freshness: PASS — current authored schema hash, descriptions and quality rules match; no `_metadata.json` dependency or fallback.
- Year coverage: PASS — exactly 2000–2025, no gaps, five payer inputs and two output files each year; no unsupported gold year.
- Row preservation: PASS — all 3,352,986 source rows have a verified disposition; all 2,354,240 surviving rows match gold exactly, using full outer joins with NULL-equal geography keys and one-to-one validation.
- Column coverage: PASS — request `Times` supplies year; `Geography` maps to county FIPS or the NULL state key; `Cause` and `Payor` map explicitly; `Hospital Discharges` supplies numerator and its `All Payors` counterpart supplies denominator; share is their quotient. `tract_geoid` is a documented NULL constant. Invalid payer population rates, significance flags, redundant source percentages and the separate deduplicated-person measure family are intentionally excluded. Race/sex/SES observations are separate request shapes, not silently removed attributes of payer rows.
- Recode accuracy: PASS — all 84 cause mappings and eight source payer mappings have complete observed coverage with no fallback; seven final payer values. The saved page cause hierarchy matches the current 15-group/68-listed-cause tree plus all causes. Source-label distinctions and explicit clinical-code glosses in the shared cause definitions are retained in contract descriptions.
- Asian-family demographic recodes (§5b): N/A — no demographic or race axis in payer requests/output.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column; payer partition verified independently instead.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collision aggregation.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — exact ordered schema verified in every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the eight declared fact columns are stored; approved county FIPS/tract GEOID geography keys remain.
- Canonical column vocabulary (§16): PASS — `num_*` counts and `pct_of_discharges` share; no redundant rate suffixes or alternate names.
- Shared categorical utilities applied (§10a): N/A — no grade or subject; shared hospital cause and payer maps are used.
- Tidy long format (§9): PASS — one payer and cause per observation, no categorical or year values encoded as metric columns.
- FK keys present in dimension tables (§13): PASS — all 159 counties resolve, and their source names agree with dimension names; tract is always NULL. No education or demographic FKs apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — primary key, two categorical axes, key metric/component pair, payer choice without a total, geography joins, nested-cause and repeated-denominator non-additivity are coherent with actual rows.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — one event family, correct numeric types and scale, no negative/fractional counts or fabricated fills, proper geography nulling through shared rules, no empty files, no suppressed count reconstruction, final-frame manifest statistics, and validation last in `main()`.

## Spot Checks

All source header indexes below are zero-based JSON `rowHeaders` indexes. Gold paths are under `data/gold/health/hospital_discharges_by_payer/`; source paths are under `data/bronze/health/oasis/dtt_discharge/`.

### Check 1: Earliest year and ordinary share

- Bronze: `2000/discharge_2000_detailed_c01_payer.json.gz`, header 1, Georgia / All Causes / Medicaid payors = 188,749; All Payors = 944,990.
- Transform path: `transform.py:317` `build_gold`, delegating to `_payer.read_year`, `map_payers`, `map_causes`, `add_share`, geography attachment and finish.
- Gold: `year=2000/states.parquet`, `cause=all, payer=medicaid`, NULL geography keys; count 188,749, denominator 944,990, share `0.19973650514820263` = 188,749 / 944,990. Disposition: preserved with calculated share.
- Result: MATCH.

### Check 2: First retained PeachCare year

- Bronze: `2006/discharge_2006_detailed_c01_payer.json.gz`, header 5, Georgia / All Causes / Peachcare payors = 1,329; All Payors = 1,059,596.
- Transform path: `PAYER_TOPIC.drop` uses `peachcare_rules`; the rule ends before 2006, followed by the normal count/denominator share path.
- Gold: `year=2006/states.parquet`, `cause=all, payer=peachcare`, count 1,329, denominator 1,059,596, share `0.0012542516204289182`. Disposition: preserved.
- Result: MATCH.

### Check 3: County lookup and coding anomaly preserved

- Bronze: `2016/discharge_2016_detailed_c01_payer.json.gz`, header 8466, Dougherty / All Causes / All other payors = 8,499; All Payors = 10,390.
- Transform path: `_rate_topic.attach_geography` maps Dougherty to `13095`; `add_share` computes the share; `coding_blocks`/pins describe the anomaly without changing its value.
- Gold: `year=2016/counties.parquet`, `county_fips=13095, cause=all, payer=other`, count 8,499, denominator 10,390, share `0.8179980750721848`. Disposition: preserved, with source coding caveat.
- Result: MATCH.

### Check 4: Latest year

- Bronze: `2025/discharge_2025_detailed_c01_payer.json.gz`, header 2, Georgia / All Causes / Medicare payors = 479,077; All Payors = 1,143,661.
- Transform path: normal payer and cause recodes, denominator lookup and share calculation; year comes from the matching request `Times`.
- Gold: `year=2025/states.parquet`, `cause=all, payer=medicare`, count 479,077, denominator 1,143,661, share `0.41889773280718673`. Disposition: preserved.
- Result: MATCH.

### Check 5: Small published count and aggregate recomputation

- Bronze: `2024/discharge_2024_detailed_c01_payer.json.gz`, header 235, Appling / COVID-19 / Medicaid payors = 1; All Payors = 20. Separately, the same file's 159 county All Causes/Medicaid counts sum to 185,973, exactly its Georgia All Causes/Medicaid count.
- Transform path: county FIPS mapping and `add_share`; no extra small-count suppression or synthetic state aggregation. The numerator is a published count rather than a reconstructed suppressed rate.
- Gold: `year=2024/counties.parquet`, `county_fips=13001, cause=covid_19, payer=medicaid`, count 1, denominator 20, share `0.05`; `year=2024/states.parquet` All Causes/Medicaid count is 185,973. Disposition: source rows preserved; county-sum formula independently reconciles the published state row.
- Result: MATCH. No collapsed-row formula exists in this transform; the explicit division and independent sum provide the applicable formula checks.

### Check 6: Negative disposition — pre-recording payer

- Bronze: `2005/discharge_2005_detailed_c01_payer.json.gz`, header 5, Georgia / All Causes / Peachcare payors has raw JSON `null` (OASIS zero); All Payors = 1,040,448.
- Transform path: the decoder interprets raw `null` as zero; `_payer.peachcare_rules` and `_hospital.drop_rules` verify zero numerator then remove the row under decision 5a. Across all six early years and all places/causes, 80,640 such rows were verified zero and accounted for.
- Gold: no `year=2005` PeachCare row; the other payer rows retain their all-payer denominators. Disposition: intentionally filtered under the explicit project rule.
- Result: MATCH.

### Check 7: Negative disposition — uncodable cause

- Bronze: `2016/discharge_2016_detailed_c04_payer.json.gz`, header 82, Georgia / Lack of Oxygen to the Fetus / Medicaid payors: raw numerator and All Payors are `null`, decoded as zero.
- Transform path: `PAYER_TOPIC.drop` includes `_hospital.no_icd10cm_rules`; zero numerator is verified before removal from 2016 onward (decision 1).
- Gold: no corresponding `year=2016` row. The exhaustive check verified all 11,200 removed retained-payer rows have zero source counts. Disposition: intentionally filtered.
- Result: MATCH.

### Check 8: True zero denominator, retained observation

- Bronze: `2000/discharge_2000_detailed_c01_payer.json.gz`, header 55, Georgia / COVID-19 / Medicaid payors: raw numerator and All Payors are `null`, decoded as zero.
- Transform path: `_dtt.decode_cell` converts source zero encoding; `add_share` returns NULL when denominator is zero. This cause is retained before 2020 under the documented project convention.
- Gold: `year=2000/states.parquet`, `cause=covid_19, payer=medicaid`, count 0, denominator 0, share NULL. Disposition: preserved, undefined share.
- Result: MATCH. The same NULL-share rule holds across all 534,230 zero-denominator rows.

## Notes

- The profiling document's older proposed `all` payer row is superseded by the explicit 2026-10-29 decision 5b in the current transform and health conventions; treating its removal as unexplained loss would be incorrect. Its published count survives as the denominator on each payer row.
- Raw JSON contains 1,700,753 null-encoded zero count cells among all payer response rows, including summaries. These are source zeros, not suppressed or absent counts; no negative count code or fractional count was found. After decoding, both gold count columns are fully populated.
- County payer-coding blocks and statewide coding shifts remain source limitations, already described by the transform/contract. The audit verifies faithful preservation rather than correcting those published observations.
- Review completion was within the requested first 10 minutes. Only this report was created or updated; bronze, gold, contracts, transforms and validation output were left untouched.
