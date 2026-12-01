# Data Review: median_income_by_nativity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: all 78,400 gold rows and both metric values were reconciled exactly to the 20 B06011 bronze files after the documented two-SDU annual exclusion and five-cell unpivot; no transformation accuracy defects were found.

## Summary

- Review date: 2026-09-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the required shared-directory freshness command passed all 30 checksum checks with no unanalyzed files; the manifest was generated at `2026-09-26T03:13:56.008883+00:00`, and the passing validation followed at `2026-09-26T03:13:58.173552+00:00`.
- Full-value reconciliation: an independent projection of the B06011 estimate/MOE cells, geography identifiers, and the standard-district crosswalk produced 78,400 expected rows; a NULL-aware natural-key comparison against projected lazy Parquet scans found 0 missing, extra, or metric-mismatched rows.

## Files Reviewed

- Transform: `src/etl/census/acs/median_income_by_nativity/transform.py`
- Contract: `contracts/census/median_income_by_nativity.odcs.yaml`
- Bronze files: the 20 `data/bronze/census/acs/median_household_income_by_nativity/acs5_{2020..2024}_{states,counties,districts,tracts}_b1.json` B06011 files; the 10 `acs5subject_*` S0501 files were inventoried and correctly excluded as sibling inputs.
- Gold files: 20 Parquet files under `data/gold/census/median_income_by_nativity/year={2020..2024}/{states,counties,districts,tracts}.parquet`
- Manifest: `data/gold/census/median_income_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/median_income_by_nativity/_validation.json`
- Supporting docs: `data/bronze/census/acs/median_household_income_by_nativity/bronze-data-structure.md` (especially “B06011 — ETL Considerations”), `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, `.claude/skills/data-cleaning-standards/code-review-checklist.md`, and `src/etl/census/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — every Parquet file has exactly `year`, `county_fips`, `district_code`, `tract_geoid`, `place_of_birth`, `median_income`, `median_income_moe`, in contract order and with types Int32/String/String/String/String/Int64/Int64.
- Column roles and grain: PASS — roles and primary-key positions describe `year` plus the three nullable geography FKs plus `place_of_birth`; a projected scan found 0 duplicate natural keys.
- Metric units and derived quality checks: PASS — both estimate and MOE use `currency`; the contract adds source-specific censoring-window, non-negative-MOE, co-null, jam-value, bracketing, shape, geography-completeness, total-presence, and geography-FK checks.
- Categorical enums: PASS — the five contract values exactly match the manifest mapping and gold distinct values: `all`, `born_in_state`, `born_other_state`, `native_born_abroad`, and `foreign_born`.
- Detail levels and layout metadata: PASS — state, county, district, and tract files exist for every year 2020-2024; `default_detail: counties`, year partitioning, and `census/median_income_by_nativity/year={year}/{detail}.parquet` match disk layout.
- Foreign-key descriptors: PASS — county, district, and tract descriptors target the correct dimensions; validation resolved all 159 county, 180 district, and 2,796 tract keys.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `b78cf0f41e43405ce164b68b53b2d841b18550538550b05c4c123ec56f1827a2`, year range 2020-2024, and current emitted schema are coherent.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; its timestamp is 2.16 seconds after manifest generation.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 26 passes, 0 failures, 0 warnings; all 11 contract quality checks passed.
- Validator warnings explained: N/A — the validation report contains no warnings, including no NULL-rate spike or tidy-format warning.
- §15b quality-check coverage (cross-column invariants authored): PASS — the checks enforce estimate bounds, MOE non-negativity, estimate/MOE NULL relationships, jam-value semantics, pooled-median bracketing, five rows per geography, exact geography counts, total-median presence above tract level, and mutually exclusive geography FKs.

## Manifest Verification

- Files processed coverage: PASS — exactly the 20 B06011 files appear, one per vintage/detail combination; the manifest separately records all 10 S0501 files as deliberately skipped sibling inputs.
- Categorical and recode coverage: PASS — all five observed B06011 cell identifiers are mapped in table order; `unmapped_count` is 0 and manifest/gold/contract values agree.
- Row-count reconciliation: PASS — each year has 3,138 bronze geography rows; 2 district rows are explicitly excluded, leaving 3,136 served geographies and 15,680 gold rows after the five-cell unpivot. Totals are 15,690 bronze rows, 10 explicit exclusions, and 78,400 gold rows.
- Metric stats sanity: PASS — `median_income` spans the documented censoring codes 2,499 to 250,001; MOEs are non-negative (50 to 221,867). The 19,028 NULL medians equal the independently counted `-666666666` estimates; MOE NULLs are those same 19,028 paired `-222222222` values plus 263 paired `-333333333` jam-value margins.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 20 B06011 files are processed; all 10 S0501 files are pinned and skipped; no other JSON file exists. Each year contributes 1 state + 159 counties + 182 SDUs + 2,796 tracts = 3,138 bronze rows.
- Filter accounting: PASS — SDU `00003` (Fort Stewart) and `99999` (Remainder of Georgia) are the only exclusions, 2 per year and 10 total; direct bronze inspection confirmed both 2024 source rows, and neither can map to a standard GCD district.
- Join accounting: PASS — the only lookup is SDU -> `district_code`; the projected standard-district dimension supplied a unique mapping for 180 SDUs, the two documented unmatched SDUs were excluded, no row multiplication occurred, and validator FK checks resolved all retained keys.
- Deduplication accounting: PASS — each source file has unique geography keys, the pre-dedup natural-key assertion is present, and gold contains 0 duplicate grain tuples; the explicit median sort is therefore a no-op.
- Aggregation/unpivot accounting: PASS — there is no aggregation or collapsed-row formula. Every retained geography expands deterministically to five rows from cells 001-005, yielding exactly 78,400 rows; an independent all-row comparison found 0 metric-pair mismatches.

## Reconciliation Checks

- Artifact freshness: PASS — the specified shared-directory freshness gate reports all 30 checksums matched and no unanalyzed files.
- Contract freshness: PASS — the contract and validation were emitted after the current transform/manifest run, schema-to-Parquet validation passed, and there is no `_metadata.json` dependency.
- Year coverage: PASS — precisely 2020-2024, with 15,680 rows in each year and all four detail files present.
- Row preservation: PASS — 15,690 source geography rows are fully accounted for as 15,680 served geography-years after 10 documented SDU exclusions, then a fivefold unpivot to 78,400 rows.
- Column coverage: PASS — filename vintage, source geography fields, cell identifiers, estimates, and MOEs trace to every gold key/categorical/metric; `NAME` is correctly excluded as a dimension attribute.
- Recode accuracy: PASS — B06011 cells 001-005 map exactly to the documented five-value place-of-birth vocabulary, without fallback values.
- Asian-family demographic recodes (§5b): N/A — this topic has no race demographic.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — `place_of_birth` is a topic categorical, not the shared demographic FK; its four component populations partition `all`, while the median values themselves are correctly documented as non-additive.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or alias collision occurs.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, three geography keys, `place_of_birth`, then estimate and MOE.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `median_income` and `median_income_moe` are unambiguous and consistent with the structure document; education-only vocabulary is inapplicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — the five wide B06011 estimate/MOE pairs become rows on `place_of_birth`, with one estimate/MOE column pair.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all retained county, district, and tract keys resolve; school and demographic keys are inapplicable.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the contract exposes the correct grain, `place_of_birth` enum/total, headline `median_income`, three FK descriptors, and four-detail layout.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — leading zeros are preserved, sentinels become NULL without dropping rows, jam values remain real published values, impossible-value masks are present, metric stats are post-dedup, and contract prose accurately distinguishes individual from household income and vintage-adjusted dollars.

## Spot Checks

### Check 1

- Bronze: `acs5_2020_states_b1.json`, Georgia: cells 001-005 are `(30916,117)`, `(26329,157)`, `(37304,284)`, `(35254,1032)`, `(30720,260)`.
- Transform path: `read_level` -> `cast_cells` -> `null_sentinels` -> `assemble_geography` -> `to_long` (`transform.py:478-569`).
- Gold: the five 2020 state rows have the identical estimate/MOE pairs under `all`, `born_in_state`, `born_other_state`, `native_born_abroad`, and `foreign_born`, with all geography FKs NULL.
- Result: MATCH

### Check 2

- Bronze: `acs5_2024_counties_b1.json`, Appling County (`state=13`, `county=001`): cells 001-005 are `(29561,3161)`, `(30220,2737)`, `(27376,6785)`, `(36210,13491)`, `(21164,18102)`.
- Transform path: county FIPS assembly and five-cell unpivot (`transform.py:550-569`).
- Gold: `county_fips=13001` contains the identical five pairs. The authenticated live 2024 Census API returned the same source row.
- Result: MATCH

### Check 3

- Bronze: `acs5_2024_counties_b1.json`, Atkinson County (`13003`), cell 004 is estimate `-666666666` with MOE `-222222222`.
- Transform path: `_acs.null_sentinels` NULLs both values while retaining the row, then cell 004 maps to `native_born_abroad` (`transform.py:550-569`).
- Gold: the 2024 `13003` / `native_born_abroad` row exists with both `median_income` and `median_income_moe` NULL.
- Result: MATCH

### Check 4

- Bronze: `acs5_2024_counties_b1.json`, Montgomery County (`13209`), cell 004 is the published top-code estimate `250001` with margin sentinel `-333333333`.
- Transform path: the MOE sentinel becomes NULL; the estimate is preserved as a declared jam value and maps to `native_born_abroad` (`transform.py:550-612`).
- Gold: the row retains `median_income=250001` and has `median_income_moe=NULL`.
- Result: MATCH

### Check 5

- Bronze: `acs5_2024_districts_b1.json` includes Fort Stewart SDU `00003` and Remainder of Georgia `99999`, with valid B06011 values but no standard GCD-district target.
- Transform path: `_acs.sdu_to_district_code` drops and records the two unmatched SDUs before the five-cell unpivot (`transform.py:550-569`).
- Gold: neither source SDU appears as a district key; the year has exactly 180 mapped standard districts and 900 district rows.
- Result: MATCH

## Notes

- The topic intentionally has no `topic-status.yaml` entry because the sync script discovers topics from their own bronze directories and this topic shares its sibling's directory. This is not a data defect and did not affect contract-driven validation.
- The Census API now required the repository's configured API key; authenticated 2024 checks for Georgia and Appling County matched bronze and gold exactly. No credential value was printed or written.
- Gold inspection used lazy Parquet scans with explicit projections. The raw Census JSON files are top-level arrays, so their independently projected fields were parsed directly for the exhaustive reconciliation.
