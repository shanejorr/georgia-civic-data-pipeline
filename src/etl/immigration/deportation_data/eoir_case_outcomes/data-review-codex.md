# Data Review: eoir_case_outcomes

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The projected Georgia-only audit found exact bronze-to-gold agreement for counts, removal-order rates, valid-duration averages, categoricals, years, and tested county cells; one contract description authored in `transform.py` incorrectly identifies `num_cases_decided` as the exact N of `avg_days_to_decision` even though four invalid durations are correctly excluded from that average.

## Summary

- Review date: 2026-09-06
- Review mode: Contract-and-manifest-first, bounded focused review using lazy Parquet scans with column projection and the `state_fips_code == "13"` predicate pushed into the scan
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the expected split source is the sole bronze Parquet, its 10,853,283-row/119-column metadata matches the profile and manifest, it predates the profile and transform outputs, the manifest was generated at 2026-09-06T14:40:10.857783+00:00, and validation followed at 2026-09-06T14:40:35.402128+00:00. Per the requested no-whole-file constraint, the profile's recorded SHA-256 was not recomputed.

## Files Reviewed

- Transform: `src/etl/immigration/deportation_data/eoir_case_outcomes/transform.py`
- Shared aggregation/suppression logic: `src/etl/immigration/deportation_data/_shared.py`
- Contract: `contracts/immigration/eoir_case_outcomes.odcs.yaml`
- Bronze files: split-parent source `data/bronze/immigration/deportation_data/eoir_cases/eoir_cases_2026-08-01.parquet` (10,853,283 rows x 119 columns, with projected Georgia slice of 384,027 rows); `ddp_eoir_codebook.html` is supporting source documentation, not a data input
- Gold files: 60 Parquet files under `data/gold/immigration/eoir_case_outcomes/year=1997/` through `year=2026/` (one `states.parquet` and one `counties.parquet` per year)
- Manifest: `data/gold/immigration/eoir_case_outcomes/_transform_manifest.json`
- Validation report: `data/gold/immigration/eoir_case_outcomes/_validation.json`
- Supporting docs: `data/bronze/immigration/deportation_data/eoir_cases/bronze-data-structure.md`, `data/bronze/immigration/deportation_data/eoir_cases/_provenance.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `src/etl/immigration/CLAUDE.md`, and the repository ETL/data-cleaning workflow instructions

## Contract Verification

- Schema/parquet column match: PASS — all 60 Parquet files have the contract's exact 12-column order: `year`, `month`, `county_fips`, `demographic`, `custody`, `in_absentia`, `citizenship_country`, and the five metrics.
- Column roles and grain: PASS — roles and primary-key positions describe `year` + `month` + nullable county FK + demographic FK + three topic categoricals; 0 duplicate tuples were found at that natural grain.
- Metric units and derived quality checks: PASS — three counts use `count`, `removal_order_rate` uses `proportion`, and unclassified days correctly has authored non-negative and coverage-window checks. The contract has exactly one key metric (`removal_order_rate`) and its numerator/denominator components are declared.
- Categorical enums: PASS — set equality holds between every contract enum and actual gold values for month, demographic, custody, in-absentia, and citizenship country.
- Detail levels and layout metadata: PASS — `counties`/`states`, default `states`, year partitioning, and `immigration/eoir_case_outcomes/year={year}/{detail}.parquet` match disk.
- Foreign-key descriptors: PASS — county and demographic descriptors match the global dimensions; validation resolved all 159 county keys and all 3 demographic keys.
- Schema hash/version consistency: PASS — current contract version is 1.0.0 with schema hash `40d07515cd534e6c5a1f6563c36a7a41e1b39af4e3c3057effb473bc77cd2c4e`; contract and Parquet were emitted by the current transform run.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation timestamp 2026-09-06T14:40:35.402128+00:00 follows manifest generation at 2026-09-06T14:40:10.857783+00:00; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 validator checks passed, including all 42 contract quality SQL checks; 0 failed.
- Validator warnings explained: N/A — 0 warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — the 42 checks cover grid completeness, geography/pinning, partitions, subset bounds, rate-component equality/co-nulls, duration bounds/co-nulls, and county disclosure rules.

## Manifest Verification

- Files processed coverage: PASS — the sole data Parquet is recorded as release era `ddp_release_2026-08-01` with 10,853,283 rows and all 119 columns; the split-parent bronze path is intentional.
- Categorical and recode coverage: PASS — actual Georgia distinct sets exactly equal manifest `bronze_values_seen` for all five recorded mappings (including 222 non-null nationalities and 27 observed non-null outcome labels); every `unmapped_count` is 0.
- Row-count reconciliation: PASS — `total_bronze` is the 384,027-row Georgia case slice and `total_gold` is the fixed 358,380-row publication grid. The manifest's derived `total_filtered: 25647` is not source-row loss: the generic field is `max(bronze rows - gold grid rows, 0)` and is not meaningful for an aggregation/grid transform; `filtered_explicit` is 0, the coverage predicate drops 0 Georgia cases, and annual all-category state counts reconcile to all 384,027 source cases.
- Metric stats sanity: PASS — counts are non-negative, removal-order rate stays in [0,1], duration averages stay in [0, 10,531], and all tested values agree with direct bronze recomputation.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 384,027 Georgia cases from the one release are assigned by `nta_date` to 1997–2026; all have unique non-null `idncase`, all have a valid five-character county FIPS, and no Georgia row lies outside 1997-10-01 through 2026-08-01.
- Filter accounting: PASS — the national-to-Georgia predicate intentionally selects 384,027 in-scope cases; the subsequent coverage filter removes 0. No person rows are otherwise discarded.
- Join accounting: PASS — there is no source-enrichment join. `fill_grid()` anti-joins aggregates to the declared grid and raises on orphans, then performs a unique-key left join; the current output has the exact grid size and no natural-key duplicates. The county dimension supplies a unique 159-code grid, and all output FKs validate.
- Deduplication accounting: PASS — collision assertion found no natural-key collision before the documented grid-formality dedup; actual gold has 0 duplicate key groups.
- Aggregation/unpivot accounting: PASS — state output is exactly 377 covered year/month slots x 900 categorical combinations = 339,300 rows; county output is exactly 30 years x 159 counties x 4 custody values = 19,080 rows. Thus total gold is 358,380. The 1997 partial year has 4 x 900 + 636 = 4,236 rows; full years have 13 x 900 + 636 = 12,336; 2026 has 9 x 900 + 636 = 8,736.

## Reconciliation Checks

- Artifact freshness: PASS — source/profile inventory, manifest, contract, gold layout, and validation chronology agree.
- Contract freshness: PASS — contract is from the current transform/gold and has no `_metadata.json` dependency.
- Year coverage: PASS — exactly 1997–2026, with partial 1997 and 2026 coverage represented by the correct month grids.
- Row preservation: PASS — annual state `all` totals match bronze for cases, decided cases, and removal orders in all 30 years; the sum of annual `num_cases` totals is 384,027.
- Column coverage: PASS — every published key/categorical/metric has direct lineage; other bronze fact candidates belong to the three declared split siblings or are explicitly excluded from the fact table.
- Recode accuracy: PASS — Female/Male, three custody labels, Boolean in-absentia, the complete observed nationality set, and all 27 Georgia outcome labels follow the declared maps; no fallback creates an uncontrolled key.
- Asian-family demographic recodes (§5b): N/A — the topic has recorded sex only, not race.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — female and male are mutually exclusive; `all` is the only overlapping total lane, and missing sex contributes only to `all`.
- Demographic collision aggregation before dedup (§5): N/A — the two observed non-null labels map one-to-one to female/male; no alias collision exists.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order follows the immigration-domain exception with `month` immediately after `year`, then county, demographic, topic categoricals, and metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no case ID, person field, name, `topic`, or `detail_level` is stored in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — immigration counts use canonical `num_*` names and the rate omits a redundant `_pct` suffix.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject field exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — each breakdown is a row key and metrics alone are columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 county keys and all 3 demographic values resolve; no school/district FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — grain, filters, and FKs are correct, but the served description of `num_cases_decided` incorrectly says it is the N used by `avg_days_to_decision`; the transform's §4b mask makes that false for four cases.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — impossible durations are nulled without dropping cases, state zeros are real, county 0–4 counts and required complementary cells are withheld, percentages use decimal scale, and only one measure family is published.

## Spot Checks

### Check 1

- Bronze: 1997 Georgia filings total 536 cases, all decided, with 356 removal orders.
- Transform path: `read_georgia_cases()` -> `prepare_cases()` -> `cube_aggregate()` -> `_with_derived_metrics()` (`transform.py:1015-1133`, `1282-1302`).
- Gold: state/year=1997/month=`all`, all categoricals: 536 cases, 536 decided, 356 removal orders, removal rate 0.664179104477612.
- Result: MATCH

### Check 2

- Bronze: 2023 Georgia filings total 61,971 cases, 31,082 decided, and 20,105 removal orders.
- Transform path: `_decided`/`_removal` classification and state cube (`transform.py:1146-1163`, `1266-1302`).
- Gold: state/year=2023/month=`all`, all categoricals: the same three counts and `removal_order_rate = 20105 / 31082 = 0.6468373978508462`.
- Result: MATCH

### Check 3

- Bronze: Fulton County (`13121`), 2023 has custody totals: all 5,117/2,217/1,370 (cases/decided/removal); detained throughout 8/8/4; never detained 4,966/2,154/1,326; released 143/55/40.
- Transform path: county custody cube, complete grid, derived rates, then primary/complementary suppression (`transform.py:1305-1357`, `1512-1526`; `_shared.py:512-672`).
- Gold: all and never-detained counts/rates match exactly; detained removal 4 is withheld; released removal 40 and its rate are secondarily withheld because otherwise the custody partition reveals the suppressed 4. Other publishable values and averages match exactly.
- Result: MATCH

### Check 4

- Bronze: state January 2024, female + never detained + not in absentia + Guatemala has 197 cases, 22 decided, 8 removal orders, and mean valid duration 518.5454545454545 days.
- Transform path: categorical recodes plus the state marginal cube (`transform.py:1136-1215`, `1282-1302`).
- Gold: same cell has 197, 22, 8, removal rate 0.36363636363636365, and average 518.5454545454545.
- Result: MATCH

### Check 5

- Bronze: four decided cases have impossible negative durations (-70, -70, -18 in 2022; -1 in 2026). Therefore the 2022 state annual average uses 14,736 valid durations while `num_cases_decided` is 14,739; 2026 uses 6,903 while decided is 6,904.
- Transform path: `_null_impossible_durations()` retains the cases/decided flags but nulls their durations before averaging (`transform.py:1223-1258`), then `_with_derived_metrics()` divides `_sum_days` by `_n_days` (`1266-1279`).
- Gold: 2022 annual average 594.1798317046688 and 2026 annual average 43.196870925684486 both exactly match direct bronze means over valid durations; the cases remain in decided counts as intended.
- Result: MATCH

## Required Fixes

### Fix 1: Correct the stated denominator of average days to decision

- **Severity**: LOW
- **Issue**: The `num_cases_decided` contract description says it is "the N avg_days_to_decision is taken over," but the implemented and correct average uses only decided cases with a valid, non-masked duration. Because four decided cases have impossible durations that are nulled, `num_cases_decided` is not the exact average N. This is inaccurate served metadata even though the gold values are correct.
- **Evidence**: Bronze has three 2022 decided cases with invalid durations (-70, -70, -18) and one 2026 decided case at -1; transform logic preserves their `_decided` flags while nulling `_days`. Gold correctly reports 14,739 decided cases in 2022 but averages 14,736 valid durations, and 6,904 decided cases in 2026 but averages 6,903 valid durations. The emitted contract nevertheless states that `num_cases_decided` is the average's N.
- **Location**: `src/etl/immigration/deportation_data/eoir_case_outcomes/transform.py:854-860`
- **Suggested fix**: Change the `num_cases_decided` description to say it is the denominator of `removal_order_rate` and that `avg_days_to_decision` is computed over decided cases with a valid duration, whose effective N may be smaller when §4b masks impossible durations. Re-run the transform so the corrected description is emitted into the ODCS contract and validation remains current.

## Notes

- The split layout is valid: bronze remains under `eoir_cases`, while transform, gold, contract, and this report use `eoir_case_outcomes`.
- No prior Claude, Kimi, or Codex review report was read.
- The review intentionally stopped after the focused projected checks requested; it did not materialize the national source or inspect unrelated bronze columns.
