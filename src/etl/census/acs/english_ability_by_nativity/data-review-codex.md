# Data Review: english_ability_by_nativity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Fresh artifacts, exhaustive raw-cell reconstruction, and targeted edge-case traces show that the current gold output faithfully represents the B16005 persons-5-and-over source with no required transform fix.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 60 bronze checksums match `bronze-data-structure.md`; the transform mtime is 2026-09-23T22:11:53.393102+00:00, the manifest was generated at 2026-09-23T22:12:18.030097+00:00, and passing validation followed at 2026-09-23T22:13:16.990254+00:00.
- Accounting result: independently reconstructed all 282,240 expected rows and all 14 metrics from the raw B16005 cells; there were zero missing keys, zero extra keys, and zero metric mismatches at absolute tolerance 1e-9 for derived floating-point values.

## Files Reviewed

- Transform: `src/etl/census/acs/english_ability_by_nativity/transform.py`
- Contract: `contracts/census/english_ability_by_nativity.odcs.yaml`
- Bronze files: all 60 JSON files for vintages 2020-2024 and four geography levels — 40 B16005 batch-2/3 files processed and 20 C16002 batch-1 files explicitly retained but excluded as a different household-universe measure family
- Gold files: 20 Parquet files — `states.parquet`, `counties.parquet`, `districts.parquet`, and `tracts.parquet` in each `year=2020` through `year=2024` partition
- Manifest: `data/gold/census/english_ability_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/english_ability_by_nativity/_validation.json`
- Supporting docs: `data/bronze/census/acs/english_ability_by_nativity/_provenance.md`, `data/bronze/census/acs/english_ability_by_nativity/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, `.claude/skills/data-cleaning-standards/code-review-checklist.md`, and `src/etl/census/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all 20 Parquet files have the contract's 20 columns in exact order; the validator's `contract_parquet_schema` check passed.
- Column roles and grain: PASS — roles are `year`, three geography FKs, two categoricals, then 14 metrics; the primary grain is `year, county_fips, district_code, tract_geoid, citizenship_status, language_group`, matching 282,240 unique actual keys.
- Metric units and derived quality checks: PASS — `pct_limited_english` and its MOE are `proportion`; count estimates and count MOEs are `count`; `pct_limited_english` is the sole key metric, with `num_limited_english` as numerator and `num_population_5_plus` as denominator. All unit-derived range checks and 26 authored cross-column/geographic checks passed (43 contract quality checks total).
- Categorical enums: PASS — contract values exactly match manifest and gold: citizenship status is `all`, `native`, `foreign_born`; language group is `all`, `english_only`, `spanish`, `other_indo_european`, `asian_pacific_island`, `other`.
- Detail levels and layout metadata: PASS — `states`, `counties`, `districts`, and `tracts`, default `counties`, year partitioning, and `census/english_ability_by_nativity/year={year}/{detail}.parquet` agree with all 20 files.
- Foreign-key descriptors: PASS — district, county, and tract descriptors match the populated key columns; the validator confirmed that every populated FK resolves.
- Schema hash/version consistency: PASS — active contract version `1.0.0`, schema hash `55cdc70f829391cf1c44f260f9b2ebecb1d2bae643676893ff7577169562479c`, available years 2020-2024, and no schema/parquet drift; recomputing the hash from the current properties and grain produced the identical value.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-23T22:13:16.990254+00:00 is later than manifest generation at 2026-09-23T22:12:18.030097+00:00; `passed` is true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — every recorded check passed, including schema/order/types, percentage scale, grain uniqueness, all 43 quality SQL checks, three FK families, canonical vocabulary, and geography nulling at all four levels.
- Validator warnings explained: N/A — `_validation.json` records no warnings; null-rate-spike validation passed.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract enforces citizenship and language partitions, four-ability partitioning, numerator/component reconciliation, english-only NULL structure, rate/MOE co-null and formula rules, one-step MOE rollups, 18-row shape, county/tract additivity, bounded district nesting, and one-geography-FK structure.

## Manifest Verification

- Files processed coverage: PASS — every one of the 40 in-scope B16005 batch-2/3 files appears once with the correct vintage, level row count, and columns. The 20 C16002 batch-1 files are explicitly recorded in the transform and manifest note as collected but not transformed because they count households and have no nativity axis.
- Categorical and recode coverage: PASS — every one of the 18 row-design source-cell keys maps semantically to the correct citizenship and language values; both categoricals have `unmapped_count: 0`, and produced values equal the contract enums and actual gold values.
- Row-count reconciliation: PASS — each vintage reads 3,138 joined geography rows (1 state + 159 counties + 182 SDUs + 2,796 tracts), explicitly filters the two unmapped Census-only SDUs, and expands the remaining 3,136 geographies by exactly 18 rows to 56,448 gold rows; five vintages total 282,240.
- Metric stats sanity: PASS — counts and margins are non-negative, proportions and proportion MOEs are within [0,1], year-to-year ranges are continuous, expected structural NULL rates are stable, and no era-localized null spike exists.
- Mask accounting: PASS — the 36 raw `B16005_001M=-555555555` cells reconcile exactly to the manifest's controlled-estimate masks. After the documented SDU filter, independently recomputed proportion MOEs above 1.0 reconcile to the manifest totals of 4,684 / 4,739 / 4,902 / 5,003 / 5,004 for 2020-2024; each corresponding gold metric is NULL while its row and other metrics remain present.

## Row and Join Accounting

- Bronze file/year disposition: PASS — checksum coverage is 60/60. B16005 b2+b3 supply all 45 estimate/MOE cell pairs for each vintage/level; C16002 b1 is a documented, intentionally unserved household family.
- Filter accounting: PASS — exactly two district-source rows per year are removed after SDU lookup: `00003` Fort Stewart and `99999` Remainder of Georgia. The manifest records 10 explicit removals; the transform's five-per-vintage hard cap prevents broader silent loss.
- Join accounting: PASS — all 20 B16005 batch pairs are independently 1:1 on geography keys: left/right row counts are 1, 159, 182, and 2,796 per vintage; every key set matches; every key is unique; and there are zero `NAME` disagreements. The standard-district lookup is 180 rows and unique on both SDU and `district_code`, with only the two documented unmatched SDUs per year and no row multiplication.
- Deduplication accounting: PASS — there are 282,240 rows and 282,240 natural keys before/at gold; the source has no overlap and dedup removes nothing. The collision guard precedes dedup and the explicit sort column is therefore a no-op.
- Aggregation/unpivot accounting: PASS — each accepted source geography expands to the complete 3 citizenship x 6 language design (18 rows). An independent implementation of the published/derived-cell design, zero-estimate MOE rule, and ratio MOE formula reproduced every metric on every gold row with zero mismatches.

## Field-Level Lineage and Categorical Audit

- `year`: filename vintage, unchanged (`acs5_2024_*` -> 2024), verified for all 40 processed files.
- `county_fips`: raw `state + county`, preserving the 2+3 digit strings; all 159 values per vintage resolve to the counties dimension.
- `district_code`: raw five-digit unified-school-district code -> the unique 180-row standard-district lookup; the two unmatched Census-only codes per vintage are explicitly filtered.
- `tract_geoid`: raw `state + county + tract`, preserving the 2+3+6 digit strings; all 2,796 values per vintage resolve to the tracts dimension.
- Categorical row design: all 18 source signatures are correct. `B16005_001` -> `all/all`; `B16005_002/003/004/009/014/019` -> `native` crossed with `all/english_only/spanish/other_indo_european/asian_pacific_island/other`; `B16005_024/025/026/031/036/041` -> the same six language values under `foreign_born`; and the five paired signatures `003+025`, `004+026`, `009+031`, `014+036`, `019+041` -> citizenship `all` for each specific language group.
- Population counts/MOEs: the published subtotal cell on 13 row signatures; an exact native+foreign-born sum on the other five, with one-step zero-estimate-rule MOEs.
- Ability counts/MOEs: the corresponding four published ability cells on native/foreign-born specific-language rows; exact one-step sums across language and/or nativity on `all` rows; structural NULLs on `english_only`.
- Limited-English numerator/MOE: exact sum of `well + not_well + not_at_all` published cells, never a sum of already-derived rows; the same independently reconstructed sum matched every row.
- Limited-English proportion/MOE: numerator / population when components are valid, plus the Census ratio-MOE formula and >1.0 mask; every value/NULL matched independent recomputation.
- Excluded fields: `NAME` is a dimension attribute; all C16002 cells are a separately scoped household measure family. No gold value lacks a source cell, filename/geography derivation, or documented formula.

## Reconciliation Checks

- Artifact freshness: PASS — bronze freshness gate passes all 60 checksums with no unanalyzed file; transform, manifest, contract, validation, and gold are mutually current.
- Contract freshness: PASS — the emitted contract matches current transform declarations and current Parquet; there is no `_metadata.json` dependency.
- Year coverage: PASS — exactly ACS vintages 2020, 2021, 2022, 2023, and 2024 occur in bronze, manifest, contract, and gold.
- Row preservation: PASS — all in-scope B16005 geographies survive except the 10 explicitly documented SDU removals; all accepted geographies yield all 18 expected rows.
- Column coverage: PASS — every B16005 estimate and MOE cell contributes to at least one gold field; `NAME` is correctly excluded as a dimension attribute; C16002 fields are correctly excluded as a different measure family; every gold field traces to filename/geography, B16005 cells, or a documented deterministic formula.
- Recode accuracy: PASS — all 18 source-cell row keys were checked against the B16005 tree labels; nativity, language groups, English-only treatment, and `all` rollups retain their source meaning.
- Asian-family demographic recodes (§5b): N/A — this topic has no racial-demographic axis. `asian_pacific_island` is the Census language-family label, not a race recode.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no `demographic` column is emitted. The citizenship and language axes are explicit hierarchies with `all` totals and enforced partition checks.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions occur.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, county/district/tract FKs, citizenship status, language group, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in any Parquet file.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — relevant universal rules are satisfied: counts use `num_*`, the share uses `pct_*`, and no forbidden variant appears.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, or demographic field exists; the pinned Census variable-to-axis maps are the source categoricals.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — citizenship status and language group are row axes; the four ability counts are same-event subset metrics deliberately kept together with the rate and components.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — district, county, and tract keys all passed the contract-driven FK check; no school or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, enum filters, total values, key metric, components, default detail, and three dimension joins are coherent with actual data.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — types, 0-1 scaling, sentinel-to-NULL behavior, year partitioning, zero-as-real semantics, one-measure-family scope, exact geography nulling, and Census ACS limitations all agree with the source and domain rules.

## Spot Checks

### Check 1

- Bronze: `acs5_2020_states_b2.json` + `acs5_2020_states_b3.json`, Georgia total. `B16005_001E=9,864,494`; the 24 published less-than-very-well member cells sum to 536,491, and their zero-rule MOE is 8,235.480860277681.
- Transform path: one-step member-cell design in `_build_row_design()` / `_sum_expr()` and rate derivation in `_derive_rate()` (`transform.py:345-377`, `transform.py:1233-1308`).
- Gold: 2020 state, `citizenship_status=all`, `language_group=all`: population 9,864,494, limited-English 536,491, rate 0.05438606379607509, limited-English MOE 8,235.480860277681, and rate MOE 0.0008348384822152604.
- Result: MATCH

### Check 2

- Bronze: `acs5_2024_states_b3.json`, Georgia foreign-born Spanish: population 441,754; ability cells 145,256 very well, 107,389 well, 116,759 not well, and 72,350 not at all; the limited-English numerator is 107,389 + 116,759 + 72,350 = 296,498.
- Transform path: published-row construction and less-than-very-well summation (`transform.py:1248-1280`), then rate/MOE derivation (`transform.py:1283-1308`).
- Gold: 2024 state foreign-born Spanish has the same four ability counts, numerator 296,498, denominator 441,754, and rate 0.6711835093739955; source margins 2,849/3,932/3,275 produce numerator MOE 5,856.880569040144 and rate MOE 0.008888052338328635.
- Result: MATCH

### Check 3

- Bronze: `acs5_2024_counties_b3.json`, Appling County foreign-born Spanish: population 704; ability counts 269/23/301/111; margins 141/28/190/65.
- Transform path: direct cell pass-through plus the derived numerator/rate path (`transform.py:1233-1308`).
- Gold: county `13001` has ability counts 269/23/301/111, limited-English 435, population 704, rate 0.6178977272727273, numerator MOE 202.75354497517424, and rate MOE 0.24843009020361254.
- Result: MATCH

### Check 4

- Bronze: `acs5_2024_counties_b2.json`, Clarke County has `B16005_001E=123,494` and controlled-margin sentinel `B16005_001M=-555555555`; the 24 limited-English cells sum to 6,499.
- Transform path: raw-cell sentinel masking before derivation (`transform.py:1332-1366`, shared `_acs.null_sentinels`) with NULL-propagating MOE and preserved estimates.
- Gold: county `13059`, `all/all` retains population 123,494, limited-English 6,499, and rate 0.05262603851199248 while `num_population_5_plus_moe` and `pct_limited_english_moe` are NULL; other ability metrics remain present.
- Result: MATCH

### Check 5

- Bronze: `acs5_2024_states_b3.json`, Georgia `B16005_025E=251,179` and `B16005_025M=6,088` for foreign-born people who speak only English.
- Transform path: the `english_only` branch deliberately sets ability, numerator, rate, and their MOEs to NULL because the ability question is not asked (`transform.py:1248-1280`).
- Gold: the corresponding state row contains population 251,179 and population MOE 6,088.0; all four ability counts, limited-English count, rate, and related MOEs are NULL.
- Result: MATCH

## Notes

- Negative/disposition trace: all 20 C16002 batch-1 files are accounted for but intentionally excluded because they count households rather than persons and have no nativity axis. This is a documented topic boundary, not row loss.
- Negative/filter trace: the two excluded district rows per year are real Census-only SDUs with no standard GCD district FK. In 2024 these are Fort Stewart (`00003`, population 7,918) and Remainder of Georgia (`99999`, population 13,410); their exclusion is explicit, logged, manifested, bounded, and disclosed in the contract limitations.
- The 36 observed `B16005_001M=-555555555` sentinels exactly match the bronze profile and manifest masks. Derived proportion-MOE masks are also recorded by vintage/level; exhaustive reconstruction confirmed every masked NULL is produced by a pre-mask MOE above 1.0.
- No collapsed-row formula exists beyond deterministic published-cell rollups. The audit nevertheless independently recomputed every rollup, zero-estimate MOE, and rate/MOE formula across the full dataset.
- The structure report's prose summary says the 2024 foreign-born limited-English total is 494,200 (40.7%), but its own detailed source cells — and the actual bronze — sum to 495,224 (`296,498 + 61,467 + 111,596 + 25,663`). Gold correctly serves 495,224. This is a supporting-document arithmetic typo, not a transform defect or unresolved data risk.
- The structure report initially sketches `english_ability` as a long categorical. The transform's documented wide subset hierarchy preserves all four source ability cells as `num_speak_english_*` metrics so the key rate and both metric components remain on one row; exhaustive cell lineage confirms no category or value is lost.
