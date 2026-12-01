# Data Review: children_of_immigrants

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1
Summary: Current bronze-to-gold values, the new parent-nativity detail rows, and all derived margins reconcile exactly, but the new district completeness SQL has a false-negative when an entire district year is absent.

## Summary

- Review date: 2026-09-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 40 current bronze JSON checksums match `bronze-data-structure.md`; the manifest covers the same 40 files and was generated at 2026-09-26T03:04:45.866873+00:00; validation followed at 2026-09-26T03:04:46.438718+00:00 and passed.
- Re-review focus: contract 1.0.0 -> 1.1.0 additive `parent_nativity_detail`, the two new MOE checks, district completeness, dependent filters, and revised prose.
- Direct data result: an independent projected reconciliation of all 1,270,080 gold rows against all raw B05009 estimates and margins found 0 missing rows, 0 count mismatches, and 0 MOE mismatches at tolerance 1e-9.

## Files Reviewed

- Transform: `src/etl/census/acs/children_of_immigrants/transform.py`
- Contract: `contracts/census/children_of_immigrants.odcs.yaml`
- Bronze files: 40 API JSON files — two batches for each of vintages 2020-2024 at states, counties, districts, and tracts — plus `data/bronze/census/acs/children_of_immigrants/bronze-data-structure.md`
- Gold files: 20 Parquet files — states, counties, districts, and tracts for each year 2020-2024
- Manifest: `data/gold/census/children_of_immigrants/_transform_manifest.json`
- Validation report: `data/gold/census/children_of_immigrants/_validation.json`
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, Census ETL conventions, data-cleaning standards, and the workflow/review skills required by the review contract
- External corroboration: authenticated live Census ACS 2024 API response for Georgia B05009 cells 007-012 and 025-030

## Contract Verification

- Schema/parquet column match: PASS — all 20 Parquet files have the contract's exact 11-column schema and order: year; three geography FKs; five categoricals including `parent_nativity_detail`; and the count/MOE pair.
- Column roles and grain: PASS — the natural key is year + nullable geography FKs + all five categoricals; an independent full-key scan found 0 duplicate groups.
- Metric units and derived quality checks: PASS — both metrics are count-valued, `children_count` is the sole key metric, and all 25 emitted SQL checks pass. The general MOE query reaches exactly 689,920 derived-row groups (44 x 3,136 geographies x 5 years), so it covers all 44 derived rows per geography rather than a subset.
- Categorical enums: PASS — contract, manifest, and Parquet agree on all enum values. Every manifest mapping has `unmapped_count: 0`.
- Detail levels and layout metadata: PASS — states/counties/districts/tracts, counties default, year partitioning, path template, year range 2020-2024, and local/S3 locations are coherent.
- Foreign-key descriptors: PASS — the validator resolves all 180 district, 159 county, and 2,796 tract keys.
- Schema hash/version consistency: PASS — version 1.1.0 correctly represents the additive categorical; emitted schema hash is `196580c375ec6fbdc35b0483bc8f61fd557e701ef86ecd4c51db3fb16cf8fbb2`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-26T03:04:46.438718+00:00 is newer than the manifest timestamp; `passed` is true with 26 passes, 0 failures, and 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain uniqueness, all 25 quality SQL checks, all three FK families, geography nulling, and canonical vocabulary pass.
- Validator warnings explained: N/A — no warnings were emitted.
- §15b quality-check coverage (cross-column invariants authored): FAIL — current-data invariants are extensive and the new general MOE check covers every derived row, but `one_hundred_eighty_districts_per_year` does not test expected years that have zero district rows. See Fix 1.

## Manifest Verification

- Files processed coverage: PASS — 40 current JSON inputs equal the 40 manifest entries; five years x four levels x two batches are present. All recorded bronze row counts agree with the actual files.
- Categorical and recode coverage: PASS — all 81 distinct cell compositions are recorded for each categorical; `parent_nativity_detail` produces exactly `all`, `both_foreign_born`, and `one_native_one_foreign_born`; every mapping has zero unmapped values.
- Row-count reconciliation: PASS — each year starts with 3,138 merged source geographies, explicitly drops the two documented Census-only SDUs, and expands 3,136 served geographies x 81 rows to 254,016 rows. Total gold is 1,270,080. The 1.0.0-compatible lane is 63 `parent_nativity_detail = all` rows per geography (197,568/year); the additive lane is 18 non-`all` rows per geography (56,448/year).
- Metric stats sanity: PASS — both metrics are fully populated and non-negative; counts range from 0 to 2,391,853 and margins remain positive. No sentinel-derived nulls occur.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every JSON file is processed; no unexpected JSON is ignored. `_provenance.md` and the structure report are documentation rather than fact inputs.
- Filter accounting: PASS — exactly two district source rows per vintage (SDU `00003` Fort Stewart and `99999` Remainder of Georgia) are explicitly removed because they have no standard GCD district key; 10 removals are recorded across five years. No other source geography is filtered.
- Join accounting: PASS — each of 20 vintage/level groups joins its two batches 1:1 on the appropriate geography key with equal row counts and matching `NAME`. The district lookup is unique after `district_type = standard`, maps 180 of 182 SDUs, and does not multiply rows.
- Deduplication accounting: PASS — the pre-dedup natural-key collision assertion succeeds and the final full-key scan finds 0 duplicate groups; dedup therefore removes no legitimate record.
- Aggregation/unpivot accounting: PASS — each served geography expands deterministically to 81 rows: 37 published-cell rows and 44 one-step derived sums. Full raw-cell recomputation confirms all counts and zero-estimate-rule margins exactly.

## Reconciliation Checks

- Artifact freshness: PASS — structure checksums, manifest inventory, gold partitions, and validation timestamps agree.
- Contract freshness: PASS — Parquet and contract contain the new column and the contract is emitted from the current transform; there is no `_metadata.json` dependency.
- Year coverage: PASS — 2020-2024 are present at all four detail levels; every year has 159 counties, 180 districts, 2,796 tracts, and one state geography.
- Row preservation: PASS — after the documented two-SDU exclusion, every source geography has all 81 expected rows. Exhaustive raw-to-gold comparison found no absent or extra row.
- Column coverage: PASS — all fact keys/categoricals and both fact metrics have explicit lineage from filename/geography fields or B05009 E/M cells; `NAME` is correctly excluded as a dimension attribute.
- Recode accuracy: PASS — the 37 published cell meanings match the B05009 labels; the new detail maps 007-009/025-027 to `both_foreign_born` and 010-012/028-030 to `one_native_one_foreign_born`. The `all` detail is their exact parent where applicable.
- Asian-family demographic recodes (§5b): N/A — no race demographic exists.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — this topic has no shared `demographic` column. The two nativity axes are explicitly documented as overlapping partitions and are not presented as a single summable demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization occurs.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order conforms.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — all are absent from Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): N/A — none of those vocabulary families applies; the topic-specific names are clear and consistent.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject column exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — the five analytical axes are row categoricals; B05009 cell IDs do not survive into gold.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 180 district, 159 county, and 2,796 tract keys resolve; no school or demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — `parent_nativity_detail` is a grain contributor and filterable enum. Its two dependent filters correctly identify both required pins: `parent_nativity = any_foreign_born_parent` and `living_arrangement = two_parents`. Contract prose consistently explains the sparse cross and warns that the parent- and child-nativity partitions overlap.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs retain leading zeros, year/count/string/Float64 types are correct, aggregate geography keys are NULL rather than sentinels, zeros are retained as real estimates, and no impossible values or suppressed strings survive.

## Spot Checks

### Check 1

- Bronze: `acs5_2020_states_b1.json` / `_b2.json`, both-foreign-born-parent all-ages detail: 007E 80,957 + 025E 182,504 = 263,461; MOE `sqrt(3,086^2 + 5,419^2)` = 6,236.101105658888.
- Transform path: `_UNDER_6_LEAVES` / `_AGE_BLOCK_OFFSET` -> `_build_row_cells()` -> `_row_frame()` one-step `moe_sum`.
- Gold: 2020 state, `age_band=all`, `living_arrangement=two_parents`, `parent_nativity=any_foreign_born_parent`, `parent_nativity_detail=both_foreign_born`, `child_nativity=all` is 263,461 ± 6,236.101105658888.
- Result: MATCH

### Check 2

- Bronze: `acs5_2024_states_b1.json` / `_b2.json`, one-native/one-foreign-born all-ages detail: 010E 48,757 + 028E 94,884 = 143,641; MOE `sqrt(2,062^2 + 4,067^2)` = 4,559.861072445081.
- Transform path: `_UNDER_6_LEAVES` / `_AGE_BLOCK_OFFSET` -> `_build_row_cells()` -> `_row_frame()`.
- Gold: corresponding 2024 state detail row is 143,641 ± 4,559.861072445081.
- Result: MATCH

### Check 3

- Bronze: 2024 Georgia two-parent `any_foreign_born_parent`, under 6, detail `all`: 007E 73,213 + 010E 48,757 = 121,970; MOE `sqrt(2,986^2 + 2,062^2)` = 3,628.7794091126566.
- Transform path: two-cell collapsed parent row in `_UNDER_6_LEAVES`, calculated directly from published members rather than from another rollup.
- Gold: corresponding row is 121,970 ± 3,628.7794091126566; its two detail children are 73,213 and 48,757.
- Result: MATCH

### Check 4

- Bronze/API: a live Census ACS 2024 API request for Georgia B05009 007-012 and 025-030 returned the same estimates and margins as both bronze state batches, including 007 = 73,213 ± 2,986; 010 = 48,757 ± 2,062; 025 = 194,459 ± 5,577; and 028 = 94,884 ± 4,067.
- Transform path: direct published rows plus `_row_frame()` one-step age/detail rollups.
- Gold: all 24 requested E/M values and their corresponding detail rows/rollups reconcile; the all-ages detail rows are 267,672 ± 6,326.067103659271 and 143,641 ± 4,559.861072445081.
- Result: MATCH

### Check 5

- Bronze: each district batch has 182 SDUs; `00003` and `99999` have no standard district mapping.
- Transform path: `sdu_to_district_code()` drops and records only those two keys per vintage.
- Gold: 180 district codes and 14,580 district rows (180 x 81) in every year; neither excluded key is fabricated.
- Result: MATCH

## Required Fixes

### Fix 1: Make the district completeness check detect an entirely missing year

- **Severity**: MEDIUM
- **Issue**: `one_hundred_eighty_districts_per_year` only groups years that have at least one non-NULL `district_code`. If a whole district partition/year disappears while state, county, or tract rows for that expected year remain, the SQL emits no group for the missing district year and still returns zero failures. The check therefore does not fully enforce its stated invariant, "every year serves exactly 180 distinct district_code values."
- **Evidence**: Bronze contains district inputs for every vintage 2020-2024 (182 SDUs/year), and current gold correctly contains 180 mapped districts/year. However, executing the authored contract query against the same current gold with all 2020 district rows excluded still returns `0` (pass), even though 2020 then has zero districts. The gap comes directly from `WHERE district_code IS NOT NULL GROUP BY year`, which cannot emit missing-year groups.
- **Location**: `src/etl/census/acs/children_of_immigrants/transform.py:790`
- **Suggested fix**: Drive the check from the expected vintage set (for example `VALUES (2020), ... (2024)` or the distinct dataset years) and left join per-year district counts, then fail when `COALESCE(n, 0) <> 180`. Ensure a year present only at another detail level is still tested; keep the current 180-count assertion for populated years.

## Notes

- The report was written independently without reading either prior review report.
- Gold scans used lazy Parquet scans with explicit projection; raw JSON was read only for the required B05009 source columns and geography keys.
- The current served data is accurate. The sole required fix is a contract quality-check coverage defect, not a current value mismatch.
