# Data Review: poverty_by_nativity

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: all 109,760 current gold rows and all six metrics reconcile exactly to the 20 bronze files, but the contract does not fully enforce the derived rate and rate-MOE cross-column invariants required by §15b.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 20 bronze checksums match `bronze-data-structure.md`; the transform mtime is `2026-09-23T21:10:14.407142+00:00`, the manifest was generated at `2026-09-23T21:10:15.772808+00:00`, and the passing validation report is newer at `2026-09-23T21:12:56.282404+00:00`.
- Current-data result: an independent reconstruction from every raw JSON row produced 109,760 expected rows, with 0 missing keys, 0 extra keys, and 0 field mismatches across `poverty_rate`, `poverty_rate_moe`, both counts, and both count MOEs.

## Files Reviewed

- Transform: `src/etl/census/acs/poverty_by_nativity/transform.py`
- Contract: `contracts/census/poverty_by_nativity.odcs.yaml`
- Bronze files: all 20 `acs5_{2020..2024}_{states,counties,districts,tracts}_b1.json` files under `data/bronze/census/acs/poverty_by_nativity/`
- Gold files: all 20 Parquet files under `data/gold/census/poverty_by_nativity/year={2020..2024}/`, four detail files per year
- Manifest: `data/gold/census/poverty_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/poverty_by_nativity/_validation.json`
- Supporting docs/code: `data/bronze/census/acs/poverty_by_nativity/bronze-data-structure.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the data-cleaning and pipeline skill instructions, `src/etl/census/acs/_acs.py`, `src/etl/census/acs/_nativity.py`, `src/etl/census/acs/poverty_by_nativity/download.py`, and relevant contract/manifest/validator utilities

## Contract Verification

- Schema/parquet column match: PASS — every Parquet file has the contract's exact 12-column order: `year`, the three Census geography FKs, the two categoricals, then the six metrics.
- Column roles and grain: PASS — roles match the transform declaration and the natural grain is `year + county_fips + district_code + tract_geoid + citizenship_status + native_birthplace`; actual duplicate count is 0.
- Metric units and derived quality checks: PASS — `poverty_rate` and its MOE are `proportion`; the four count/count-MOE columns are `count`; all nine unit/enum/non-empty derived checks pass. Cross-column coverage is assessed separately below.
- Categorical enums: PASS — contract values exactly equal actual gold and manifest values: citizenship `{all,native,foreign_born,naturalized,noncitizen}` and native birthplace `{all,born_in_us,born_outside_us}`.
- Detail levels and layout metadata: PASS — `states`, `counties`, `districts`, and `tracts` exist for each year; default detail is `counties`; partition columns and `census/poverty_by_nativity/year={year}/{detail}.parquet` match disk.
- Foreign-key descriptors: PASS — district, county, and tract descriptors target the correct dimension objects and columns; validator confirms all 180 district, 159 county, and 2,796 tract keys resolve.
- Schema hash/version consistency: PASS — stored and independently recomputed schema hash both equal `106cf9b88d70cd9cc36951ac565fc025061f719f3414b3868f729a119c9c273d`; version `1.0.0` is coherent for this new, unapproved topic.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-23T21:12:56.282404+00:00` is newer than manifest generation; `passed: true` with 26 passes, 0 failures, and 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain uniqueness, all 23 contract SQL checks, foreign keys, canonical vocabulary, and geography nulling pass.
- Validator warnings explained: N/A — validation reports no warnings, including no null-rate spikes.
- §15b quality-check coverage (cross-column invariants authored): FAIL — hierarchy, row shape, key-rate formula, subset bounds, count-MOE presence, and geographic additivity are well covered, but rate availability is enforced only in the invalid-components -> NULL direction, and no SQL check reconciles `poverty_rate_moe` to its component formula and >1 mask. See Fix 1.

## Manifest Verification

- Files processed coverage: PASS — the 20 current JSON basenames exactly equal `files_processed`; recorded row counts and ordered headers match each file, with no missing or extra inventory.
- Categorical and recode coverage: PASS — both mappings account for all seven B17025 cell combinations, produce the exact contract enums, and have `unmapped_count: 0`. The two-axis sparse cross is semantically faithful and documented.
- Row-count reconciliation: PASS — each year has 3,138 source geography rows; two unmatched SDUs are explicitly removed, leaving 3,136 geographies x 7 rows = 21,952 gold rows/year and 109,760 total. Manifest and Parquet totals agree exactly.
- Metric stats sanity: PASS — current ranges are count-safe and on the correct scale; `poverty_rate` is 0–1, `poverty_rate_moe` is 0.000251–1 when present, counts are non-negative, and no era-local null spike or magnitude discontinuity appears.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every year contains 1 state, 159 county, 182 SDU, and 2,796 tract source rows. All state/county/tract rows are retained; 180 of 182 SDUs are retained after the documented mapping.
- Filter accounting: PASS — exactly 2 SDUs/year (10 total) are filtered: `00003` Fort Stewart School District and `99999` Remainder of Georgia. The manifest records 10 explicit removals with the reason, and the contract limitations disclose the SDU coverage gap.
- Join accounting: PASS — the standard-district lookup has 180 rows, 0 duplicate SDU keys, and 0 duplicate district codes. Each year's 182 left rows yield 180 one-to-one matches and the same two unmatched Census-only SDUs; no join multiplication occurs.
- Deduplication accounting: PASS — reconstruction found 0 duplicate pre-dedup geography/category keys and gold has 0 duplicate contract-grain rows; the explicit `num_poverty_universe` tie-break is therefore not exercised.
- Aggregation/unpivot accounting: PASS — each retained geography expands deterministically to the seven published hierarchy cells. No multiple bronze rows collapse. Subgroup universes are same-row `below + above` calculations, and their MOEs use the documented zero-estimate quadrature rule.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate passes all 20 files, with no unanalyzed bronze inputs; manifest and validation timestamps are current.
- Contract freshness: PASS — transform, manifest, contract, and Parquet were produced together and agree; there is no `_metadata.json` dependency.
- Year coverage: PASS — bronze, manifest, contract, and gold all cover exactly 2020–2024 with four detail files per year.
- Row preservation: PASS — exhaustive reconstruction found 109,760 expected and actual rows, with 0 missing and 0 extra keys; only the 10 explicitly documented SDU source rows are excluded before seven-row expansion.
- Column coverage: PASS — all 30 value columns feed their declared count/MOE lineage; the 15 B17025 cell ids are consumed exactly once across the seven row definitions. Filename vintage and geography components feed the keys; `NAME` is correctly excluded as a dimension attribute.
- Recode accuracy: PASS — all seven cell combinations map to the correct citizenship and birthplace semantics; actual gold has exactly the seven permitted cross-combinations, 15,680 rows each.
- Asian-family demographic recodes (§5b): N/A — B17025 has no race axis or `demographic` column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — this topic uses explicitly hierarchical topic categoricals, not the demographics FK; the hierarchy is intentionally non-additive and prominently documented.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or alias collision occurs.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, the three geography keys, two topic categoricals, then six metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet; detail is encoded by filename and source `NAME` is excluded.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable universal conventions are met (`poverty_rate`; `num_*` counts); education-only names are not applicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, or demographic column exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — source cells are reshaped to two categorical axes and six measures.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — every populated district, county, and tract FK resolves; no school or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, categorical enums/totals, dependent-filter hint, key metric, components, and FK descriptors match the actual sparse cross and join behavior.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL — current values are accurate, but §15b's requirement that hand-verified cross-column invariants be executable contract checks is incomplete for derived rate availability and rate-MOE reconciliation.

## Spot Checks

### Check 1: Earliest-vintage state total

- Bronze: `acs5_2020_states_b1.json`, Georgia: `B17025_002E=1,461,572`, `002M=17,326`, `009E=8,776,797`, and published total `001E=10,238,369`, `001M=2,300`.
- Transform path: `_row_frame()` and rate derivation, `transform.py:637-727`; the `(all, all)` row uses the published total and total MOE.
- Gold: 2020 state `(all, all)` has `num_below_poverty=1,461,572`, `num_poverty_universe=10,238,369`, `poverty_rate=0.1427543781631625`, `num_poverty_universe_moe=2300.0`, and `poverty_rate_moe=0.0016919578378182124`.
- Result: MATCH

### Check 2: Latest-vintage foreign-born county formula

- Bronze: `acs5_2024_counties_b1.json`, Appling County: foreign-born below `B17025_006E/M=268/191`; at-or-above `B17025_013E/M=721/225`.
- Transform path: subgroup universe/MOE at `transform.py:649-655`, row projection at `transform.py:659-672`, and rate/MOE at `transform.py:709-727`.
- Gold: county `13001`, `(foreign_born, all)` has universe `989`, universe MOE `295.1372562046344`, rate `0.27098078867542974`, and rate MOE `0.17537874158609768`.
- Result: MATCH

### Check 3: Published zero and zero-cell MOE rule

- Bronze: `acs5_2024_counties_b1.json`, Appling County: native-born-outside-U.S. below `B17025_005E/M=0/23`; at-or-above `B17025_012E/M=141/127`.
- Transform path: `_acs.moe_sum(..., estimates=...)` at `transform.py:649-655` retains the largest zero-cell margin, then `transform.py:709-727` derives the rate.
- Gold: county `13001`, `(native, born_outside_us)` has universe `141`, universe MOE `129.0658746532173`, rate `0.0`, and rate MOE `0.16312056737588654`.
- Result: MATCH

### Check 4: SDU join and retained district

- Bronze: `acs5_2024_districts_b1.json`, SDU `00001` (Troup County School District): `B17025_002E=11,605`, `B17025_001E=68,672`.
- Transform path: `_acs.sdu_to_district_code()` called at `transform.py:690-692`; the unique standard-district lookup maps SDU `00001` to `district_code='741'`.
- Gold: district `741`, `(all, all)` has below count `11,605`, universe `68,672`, and rate `0.16899172879776328`.
- Result: MATCH

### Check 5: Known-bad rate-MOE mask

- Bronze: `acs5_2020_counties_b1.json`, Atkinson County: native-born-outside-U.S. below `B17025_005E/M=4/8`; at-or-above `B17025_012E/M=0/20`. The zero-cell rule gives universe `4` and universe MOE `21.540659228538015`; the ratio-MOE fallback produces `5.744562646538029`, outside the [0,1] margin scale.
- Transform path: rate/MOE derivation and `null_moe_over_one()` at `transform.py:709-727`.
- Gold: county `13003`, `(native, born_outside_us)` preserves rate `1.0`, both counts and margins, and sets only `poverty_rate_moe` to NULL. Independently recomputed masks equal every manifest event: 5,601 total across years/detail levels.
- Result: MATCH

### Check 6: Intentional filter disposition

- Bronze: `acs5_2024_districts_b1.json` contains SDU `00003` Fort Stewart (`001E=7,545`, `002E=1,433`) and `99999` Remainder of Georgia (`001E=9,499`, `002E=888`); neither key exists in the standard-district mapping.
- Transform path: `_acs.sdu_to_district_code()` at `src/etl/census/acs/_acs.py:205-243`, invoked by `transform.py:690-692`, records and removes unmatched SDUs.
- Gold: 180 mapped districts x 7 categorical rows = 1,260 district rows in 2024; no fabricated mapping exists for either excluded Census-only SDU.
- Result: MATCH

## Required Fixes

### Fix 1: Complete derived rate and MOE quality invariants

- **Severity**: MEDIUM
- **Issue**: The authored quality SQL does not fully enforce the transform's derived-metric semantics. `rate_reconciles_with_components` only evaluates non-NULL rates, and `poverty_rate_null_without_valid_components` only enforces invalid components -> NULL; a regression that NULLed a valid `poverty_rate` would still pass. No authored check requires `poverty_rate_moe` to be NULL when the rate is NULL or reconciles a present/masked MOE with the `_acs.moe_ratio` formula. This leaves hand-verified cross-column invariants unenforced, contrary to §15b.
- **Evidence**: Bronze reconstruction proves the intended relationship on all 109,760 rows: the 7,153 zero-universe rows exactly equal the 7,153 NULL `poverty_rate` rows, there are 0 positive-universe rows with a NULL rate, and there are 0 rows with NULL rate but present rate MOE. The 12,754 NULL rate MOEs equal those 7,153 zero-universe rows plus exactly 5,601 independently recomputed >1 MOE masks (matching the manifest). Gold is currently correct, but contract checks `rate_reconciles_with_components`, `poverty_rate_null_without_valid_components`, and `poverty_rate_moe_positive_when_present` do not test the reverse-presence, co-null, or MOE-formula conditions.
- **Location**: `src/etl/census/acs/poverty_by_nativity/transform.py:405-475` (authored `QUALITY_CHECKS`), governing derivation at `transform.py:709-727`
- **Suggested fix**: Add NULL-guarded contract SQL that (1) requires `poverty_rate` to be present whenever `num_below_poverty` is present and `num_poverty_universe > 0`, (2) forbids a present `poverty_rate_moe` when `poverty_rate` is NULL, and (3) recomputes the `_acs.moe_ratio` branch from the served component counts/MOEs, requiring the MOE to match within a small tolerance when the result is <=1 and to be NULL when the recomputed result exceeds 1. Re-run the transform so the contract and validation report include and execute the checks.

## Notes

- The required fix is an enforcement gap, not a current bronze-to-gold value mismatch; the exhaustive current-data reconstruction passed exactly.
- No prior Claude, Codex, or Kimi review report was read before these findings were completed.
