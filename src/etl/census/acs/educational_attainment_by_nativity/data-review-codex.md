# Data Review: educational_attainment_by_nativity

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: all 392,000 gold rows reconcile exactly to the 40 bronze files, but one authored quality check does not enforce the controlled-estimate location invariant that its description promises.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 40 bronze checksums pass `check_bronze_freshness.py`; transform mtime `2026-09-23T23:01:52.704282+00:00` precedes manifest `generated_at` `2026-09-23T23:02:18.874014+00:00`; validation timestamp `2026-09-23T23:03:19.771548+00:00` is newer and reports `passed: true`.
- Current-data result: an independent reconstruction directly from the raw JSON, including batch joins, SDU mapping, all 25 source-cell pairings, rate/MOE formulae, sentinel masking, and the two documented SDU exclusions, produced 392,000 expected rows. It had zero key mismatches and zero metric mismatches against gold.

## Files Reviewed

- Transform: `src/etl/census/acs/educational_attainment_by_nativity/transform.py`
- Contract: `contracts/census/educational_attainment_by_nativity.odcs.yaml`
- Bronze files: all 40 `acs5_{2020..2024}_{states,counties,districts,tracts}_b{1,2}.json` files (10,549,122 bytes), plus `_provenance.md` and `bronze-data-structure.md`
- Gold files: all 20 Parquet files — `states.parquet`, `counties.parquet`, `districts.parquet`, and `tracts.parquet` for each year 2020–2024
- Manifest: `data/gold/census/educational_attainment_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/educational_attainment_by_nativity/_validation.json`
- Supporting docs/code: `docs/contract-creation.md`, `docs/codex-review-contract.md`, Census domain conventions, data-cleaning standards and review checklist, the bronze/transform/review workflow skills, `src/etl/census/acs/_acs.py`, `src/etl/census/acs/_nativity.py`, and this topic's `download.py`

## Contract Verification

- Schema/parquet column match: PASS — every one of the 20 Parquet files has exactly the contract's 12 columns, in order: `year`, the three Census geography FKs, the two categoricals, then six metrics.
- Column roles and grain: PASS — roles match the transform declaration; the natural grain is `year + county_fips + district_code + tract_geoid + place_of_birth + attainment_level`; actual duplicate count is 0.
- Metric units and derived quality checks: PASS — `attainment_rate` and its MOE are `proportion`; the four published count/MOE columns are `count`; the generated range checks agree with those units.
- Categorical enums: PASS — contract, manifest, and actual gold agree on all five `place_of_birth` values and all five `attainment_level` values. The 25 manifest source-cell pair keys were reviewed exhaustively and map to the correct B06009 block and band.
- Detail levels and layout metadata: PASS — detail levels are states/counties/districts/tracts, `default_detail` is counties, partition column is `year`, path template is `census/educational_attainment_by_nativity/year={year}/{detail}.parquet`, and available years are 2020–2024 with no gaps.
- Foreign-key descriptors: PASS — district, county, and tract descriptors point to the expected dimensions; validator detail confirms all 180 district, 159 county, and 2,796 tract keys resolve.
- Schema hash/version consistency: PASS — recomputing the emitter's hash from the current properties and grain yields `43178600d573756d964e222a815b38fcd4e00e879bc285d93a8f6bc1d317a8c5`, exactly the stored hash; version `1.0.0` is coherent for this new schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation `2026-09-23T23:03:19.771548+00:00` is newer than manifest `2026-09-23T23:02:18.874014+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 26 pass, 0 fail, 0 warning; `contract_parquet_schema`, `grain_uniqueness`, all 26 contract quality SQL rules, `foreign_keys`, and `canonical_vocabulary` pass.
- Validator warnings explained: N/A — there are no validator warnings and no per-year NULL-rate spike.
- §15b quality-check coverage (cross-column invariants authored): FAIL — the current checks cover the two partitions, 25-row shape, component/rate/MOE reconciliation, co-null rules, subset bounds, geography additivity/nesting, and geography exclusivity. However, `count_moe_null_only_on_controlled_total` says an unexpected NULL outside the six known Clarke source cells must not pass, while its SQL allows a NULL `num_adults_25_plus_moe` at any year/geography whenever `place_of_birth = 'all'`. See Fix 1.

## Manifest Verification

- Files processed coverage: PASS — all 40 current JSON files appear once in `files_processed`; each batch records the actual 1/159/182/2,796 source rows for state/county/district/tract. No JSON input is skipped and no unexpected gold file exists.
- Categorical and recode coverage: PASS — each categorical records all 25 source numerator/denominator cell-pair identifiers; both have `unmapped_count: 0`; produced values match actual gold and contract enums exactly.
- Row-count reconciliation: PASS — the two batches are horizontal column slices, so they represent 3,138 unique geographies per year, not 6,276 observations. Removing the two documented unmatched SDUs leaves 3,136 geographies; `3,136 × 25 = 78,400` gold rows per year and 392,000 overall, exactly matching manifest and Parquet.
- Metric stats sanity: PASS — independently recomputed per-year non-null counts, NULL counts, minimum, maximum, mean, and NULL percentage match every manifest value. Counts are non-negative, rates and served rate MOEs are in `[0,1]`, and no metric has an era-localized NULL spike.
- Read-loss and masks: PASS — no read-loss event exists. The six raw `B06009_001M = -555555555` cells are the documented Clarke county/district controlled estimates. Independently recomputed `attainment_rate_moe > 1` masks are 3,502 / 3,354 / 3,566 / 3,449 / 3,466 for 2020–2024 and reconcile exactly with manifest events and gold NULL counts.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one schema era, 2020–2024. Each of the 20 `(year, detail level)` groups consumes exactly two batch files; `_provenance.md` and `bronze-data-structure.md` are metadata, not data inputs.
- Filter accounting: PASS — exactly two merged district rows per year are removed: SDU `00003` (Fort Stewart School District) and `99999` (Remainder of Georgia). The manifest records 10 source-geography removals total; those correspond to 50 potential long rows per year. No other filter exists.
- Join accounting: PASS — all 20 b1/b2 joins have identical geography-key sets, unique keys, equal row counts, and matching `NAME`; independent checks found 0 batch failures. The standard-district crosswalk is 1:1 on 180 SDUs and 180 district codes; all 180 served source SDUs match, the two documented SDUs do not, and no row multiplication occurs.
- Deduplication accounting: PASS — there are no pre-dedup natural-key collisions and no overlap files; the explicit tie-break removes 0 rows. Actual gold has 0 duplicate grain tuples.
- Aggregation/unpivot accounting: PASS — there is no row collapse or aggregate derivation. Each retained geography expands deterministically to the full 5 × 5 categorical cross. The five published band counts remain individual numerators; each published place subtotal is repeated as the denominator on its five band rows. Formula-level rate and MOE checks are included below.

## Reconciliation Checks

- Artifact freshness: PASS — bronze inventory/checksums, transform, manifest, validation, contract, and gold all describe the same run.
- Contract freshness: PASS — emitted schema, current Parquet, detail files, years, enums, and schema hash agree; there is no `_metadata.json` dependency.
- Year coverage: PASS — bronze, manifest, contract, and gold all contain exactly 2020–2024.
- Row preservation: PASS — independent source reconstruction found 0 missing keys, 0 extra keys, and 0 unexplained rows across all 392,000 observations.
- Column coverage: PASS — every B06009 estimate/MOE cell has a disposition: cells 002–006, 008–012, 014–018, 020–024, and 026–030 populate the level numerator/MOE; cells 001/007/013/019/025 populate the repeated denominator/MOE; geography components form FKs; `NAME` is correctly excluded as a dimension attribute.
- Recode accuracy: PASS — `all`, `born_in_state`, `born_other_state`, `native_born_abroad`, and `foreign_born` match the five B06009 blocks; the five attainment keys match the corresponding band labels, including the intentionally combined `some_college_or_associate` band.
- Asian-family demographic recodes (§5b): N/A — this source has no race demographic axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — there is no `demographic` column. `place_of_birth = all` is explicitly marked as the total lane for its topic categorical.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collision exists.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, three Census geography FKs, two topic categoricals, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in any Parquet file.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable count/rate naming is canonical; the validator also passes the vocabulary registry.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, or demographic field exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — the two categorical axes are rows, not columns; each source geography expands to 25 observations.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all populated district/county/tract FKs resolve; school and demographic FKs are not present by design.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, headline metric, both categorical filters, total metadata, default detail, and all three joins agree with actual data.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL — current values and structure comply, but the incomplete controlled-MOE invariant violates the §15b rule that an authored cross-column/source-structure invariant must be enforced by its SQL, not merely described. See Fix 1.

## Spot Checks

### Check 1 — earliest vintage, state formula trace

- Bronze: `acs5_2020_states_b1.json`, Georgia, `B06009_002E/M = 848653/8776` (all places, less than high school) and `B06009_001E/M = 6996425/2142` (all adults 25+).
- Transform path: `_row_frame()` and `_derive_rate()` at `transform.py:814-862`.
- Gold: state / `all` / `less_than_hs` has count `848653 ±8776`, denominator `6996425 ±2142`, rate `0.12129809152531472`, and ratio-formula MOE `0.001253805058958937`.
- Result: MATCH

### Check 2 — latest vintage, cross-batch county trace

- Bronze: Appling County in `acs5_2024_counties_b1.json` + `_b2.json`; `B06009_029E/M = 115/87` (foreign-born bachelor's) and `B06009_025E/M = 852/197` (foreign-born adults 25+).
- Transform path: `merge_batches()` plus `_row_frame()` / `_derive_rate()` at `transform.py:772-862`.
- Gold: county `13001` / `foreign_born` / `bachelors` has the same components, rate `115/852 = 0.13497652582159625`, and MOE `0.0972264079161112`.
- Result: MATCH

### Check 3 — controlled-estimate sentinel

- Bronze: Clarke County in `acs5_2022_counties_b1.json`; `B06009_005E/M = 17848/1022`, `B06009_001E = 73265`, and `B06009_001M = -555555555`.
- Transform path: `_acs.null_sentinels()` called at `transform.py:873-877`, followed by rate/MOE derivation at `transform.py:840-862`.
- Gold: county `13059` / `all` / `bachelors` preserves count `17848`, denominator `73265`, and rate `0.2436088173070361`; `num_adults_25_plus_moe` and `attainment_rate_moe` are NULL while the row survives.
- Result: MATCH

### Check 4 — district crosswalk join

- Bronze: Atlanta City School District in `acs5_2024_districts_b1.json` + `_b2.json`, SDU `00120`; `B06009_030E/M = 15059/1421`, `B06009_025E/M = 38163/1906`.
- Transform path: `_acs.sdu_to_district_code()` called at `transform.py:879-881`, then `_row_frame()` / `_derive_rate()`.
- Gold: the dimension maps SDU `00120` 1:1 to district `761`; its `foreign_born` / `graduate` row has the same four components, rate `0.3945968608337919`, and MOE `0.03159203364470661`.
- Result: MATCH

### Check 5 — derived MOE known-bad mask

- Bronze: `acs5_2024_tracts_b1.json`, tract `13001950202`; native-born-abroad high-school-graduate numerator and group total are both `28 ±51` (`B06009_021` and `B06009_019`).
- Transform path: `_derive_rate()` and `_acs.null_moe_over_one()` at `transform.py:840-862`.
- Gold: rate is correctly retained as `1.0`; the addition-form fallback recomputes a raw MOE of `2.5758889886081375`, so `attainment_rate_moe` is correctly NULL while both published components remain `28 ±51`.
- Result: MATCH

### Check 6 — intentional district exclusions

- Bronze: `acs5_2024_districts_b1.json` has SDU `00003` Fort Stewart with `B06009_001E = 3460` and SDU `99999` Remainder of Georgia with `B06009_001E = 6442`; neither has a standard-district dimension match.
- Transform path: `_acs.sdu_to_district_code()` called at `transform.py:879-881`; the helper records and removes unmatched SDUs after a left join.
- Gold: exactly 180 matched district keys × 25 rows = 4,500 district rows; neither unmatched SDU is fabricated into a district key. The manifest records both removals for every year.
- Result: MATCH

## Required Fixes

### Fix 1: Enforce the known controlled-estimate MOE locations

- **Severity**: MEDIUM
- **Issue**: The `count_moe_null_only_on_controlled_total` quality rule does not enforce the location/year restriction stated in its own description. Its denominator branch accepts any row with `place_of_birth = 'all'`, so a new `B06009_001M` sentinel at an unexpected year, county, district, state, or tract would pass validation silently. This leaves a documented source-structure invariant unenforced under §15b.
- **Evidence**: Direct scanning of all bronze JSON finds exactly six sentinel cells, all `B06009_001M = -555555555`: Clarke County and Clarke County School District in 2022, 2023, and 2024. Gold has exactly the corresponding 30 repeated-denominator NULL rows (five attainment levels at county `13059` and district `629` for each of those three years), and no others. Transform SQL at lines 640-646 rejects a NULL denominator MOE only when `place_of_birth <> 'all'`; it never constrains the allowed Clarke geography or 2022–2024 years, despite lines 629-636 saying a NULL elsewhere must be inspected rather than passed.
- **Location**: `src/etl/census/acs/educational_attainment_by_nativity/transform.py:627-647`
- **Suggested fix**: Tighten this quality SQL (or add a companion SQL check) so a present `num_adults_25_plus` with NULL `num_adults_25_plus_moe` is allowed only for `place_of_birth = 'all'`, years 2022–2024, and either county `13059` or district `629`, with the other geography FKs NULL. Keep the existing level-MOE branch. Re-run the transform so the corrected check is emitted into the contract and executed by validation.

## Notes

- The required fix is a validation-coverage defect, not a current bronze-to-gold value mismatch; current gold values are fully reconciled.
- No aggregation or row-collapse case exists, so no weighted/collapsed-row recomputation was required. Formula checks instead independently recomputed every one of the 392,000 rate and MOE outputs from published source components.
- The contract limitations truthfully disclose the district universe gap and Fort Stewart as an example; the manifest and this review identify the two exact excluded SDUs (`00003`, `99999`).
