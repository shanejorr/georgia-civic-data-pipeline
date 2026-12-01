# Data Review: school_attendance_zone_block_groups

**Date**: 2026-10-04
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent recomputation. The block-group crosswalk reconciles exactly to the unchanged, approved tract crosswalk (67,762 school-grade-tract combos, 0 mismatches), block-group totals match the `block_groups` dimension on all 7,257 overlapping groups, and the newly added `block_group_household_shares_sum_to_one` quality check passes. The gold parquet file is byte-identical to the reviewed build (sha256 `b6659732…`).

## Universal Probes

**P1 — Grain uniqueness**: Natural key `(year, district_code, school_code, grade_level, block_group_geoid)` is unique; duplicates = 0.

**P2 — Vocabulary anti-joins**: `zone_level` and `grade_level` values in gold are exactly the contract enums; no extras or missing values.

**P3 — Marker and sentinel scan**: No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in any string column.

**P4 — Reverse column lineage**: Every gold column traces to a source:
- `H1_002N` → `num_households`, `num_block_group_households`
- `state`/`county`/`tract`/`block` → `block_group_geoid`
- zones gold → `district_code`, `school_code`, `zone_level`, `grade_level`
- constant → `year` (2027), `detail_level` (`schools`)
- derived in `xw.build` / transform → population and share columns

**P5 — Ledger anchors**: Manifest `total_gold` = 139,190; actual parquet rows = 139,190. Distinct gold year = [2027], matching the manifest's single processed year.

## Shadow Recomputation

**R1 — Block-group → tract reconciliation**
Independently summed block-group rows to tracts and joined to the tract crosswalk gold.
- BG-by-tract rows: 67,762
- Tract crosswalk rows: 66,888
- Difference (tracts dropped as slivers in the tract crosswalk): 874
- Mismatches: **0**
- Verdict: **MATCH** — summed people equal the tract crosswalk exactly.

**R2 — Tract crosswalk unchanged**
Computed the topic gold hash using the same `_hash_paths` method as `scripts/approve_topic.py` (relative path + file bytes).
- Computed tract gold hash: `ed94d49449d828883a16e960449b2700068be33322b623c9f9e9bb151ae388b6`
- Approved tract gold hash: `ed94d49449d828883a16e960449b2700068be33322b623c9f9e9bb151ae388b6`
- Verdict: **UNCHANGED**

**R3 — Block-group totals vs dimension**
Compared the repeated block-group totals in gold to the `block_groups` dimension.
- Block groups appearing in gold: 7,257
- Block groups in dimension: 7,446
- Mismatches on `population_2020` or `households_2020`: **0**
- Verdict: **MATCH**

**R4 — Metric stats vs manifest**
Recomputed min/max/mean/non-null counts for every metric column; all match the manifest to 4 decimal places.

**R5 — New household share-sum quality check**
Independently ran the `block_group_household_shares_sum_to_one` predicate:
- Violations: **0**
- Same for `block_group_population_shares_sum_to_one`: **0**
- Verdict: **MATCH**

**R6 — Largest-zone flag**
Exactly one row per `(block_group_geoid, grade_level)` has `is_largest_zone_for_block_group = true`; bad groups = 0.

**R7 — Share identities**
- Bad `pct_of_block_group_population` rows: 0
- Bad `pct_of_block_group_households` rows: 0
- Bad `pct_of_zone_population` rows: 0

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Block groups are assigned with the same blocks/rules as the tract crosswalk; only grouping differs. | R1 | CONFIRMED | 67,762 BG-by-tract rows; 0 mismatches with tract crosswalk `num_population`. |
| C2 | docstring | Households are 2020 P.L. `H1_002N` per block, apportioned with the same block weights as persons. | R3, R5 | CONFIRMED | 0 household share-sum violations; block-group household totals match dimension. |
| C3 | docstring | `pct_of_block_group_households` is the household share; `pct_of_block_group_population` is the population share. | R7 | CONFIRMED | 0 share-identity violations. |
| C4 | docstring | Zones must have passed validation after being written; manifest pins zones sha256 and validation time. | sha256 check | CONFIRMED | Manifest zones sha256 `63bb09d0…` matches actual `zones.parquet`. |
| C5 | docstring | Every block has a household count; block-group totals equal the `block_groups` dimension. | R3 | CONFIRMED | 0 mismatches across 7,257 block groups. |
| C6 | docstring | Summed to tracts, rows equal the tract crosswalk `num_population` for every `(school, grade, tract)`. | R1 | CONFIRMED | 0 mismatches. |
| C7 | docstring | Rows with nobody covering <0.1% of block-group land are dropped; households in those rows are counted. | manifest | CONFIRMED | 5,444 sliver rows dropped; 0 sliver households dropped. |
| C8 | manifest | Gold contains 139,190 rows, all year 2027. | P5 | CONFIRMED | Parquet row count = 139,190; distinct years = [2027]. |
| C9 | manifest | 5,444 rows filtered as slivers with the stated reason. | manifest / R4 | CONFIRMED | `filtered_explicit` = 5,444; reason matches. |
| C10 | manifest | 0 sliver households dropped. | manifest | CONFIRMED | `sliver_households_dropped` = 0. |
| C11 | manifest | Tract crosswalk check: 67,762 school-grade-tract rows, 0 mismatches. | R1 | CONFIRMED | Recomputed 67,762 rows; 0 mismatches. |
| C12 | contract | Grain is `(year, district_code, school_code, grade_level, block_group_geoid)`. | P1 | CONFIRMED | 0 duplicates. |
| C13 | contract | `zone_level` ∈ {elementary, middle, high}; `grade_level` ∈ {k, 01-12}. | P2 | CONFIRMED | Exact enum match. |
| C14 | contract | `num_population` and `num_households` are non-negative counts. | metric stats | CONFIRMED | Min = 0, max values match manifest, no negatives. |
| C15 | contract | `pct_*` columns are proportions in [0, 1]. | metric stats / validation | CONFIRMED | All within bounds; validation `percentage_scale` pass. |
| C16 | contract | `is_largest_zone_for_block_group` is true exactly once per `(block_group_geoid, grade_level)`. | R6 | CONFIRMED | 0 groups with count ≠ 1. |
| C17 | structure doc | Block-group totals in gold equal the dimension's `population_2020` and `households_2020`. | R3 | CONFIRMED | 0 mismatches. |
| C18 | user context | Gold parquet is byte-identical to the reviewed build (sha256 `b6659732…`). | sha256 check | CONFIRMED | Pure file sha256 = `b6659732b64bd7d74855c0172b7cfd7727aef77eaef024c60030e3d162fef89a`. |
| C19 | user context | Tract crosswalk (approved) gold is unchanged. | R2 | CONFIRMED | Directory hash matches approved `ed94d494…`. |
| C20 | user context | New quality check `block_group_household_shares_sum_to_one` was added and passes. | R5 / validation | CONFIRMED | 0 violations; validation reports 19/19 quality checks pass. |

## Code Findings

No refutations. Targeted audit of `transform.py` silent-failure constructs:

- **Household read / join**: `read_block_households` casts `H1_002N` with `strict=True` and hard-fails on duplicates or negative counts. The left join against the block layer is guarded by `check_against_dimension`, which fails if any block lacks households.
- **`check_against_dimension`**: Uses a full join against the dimension and fails on any population/household mismatch. Verified safe — 0 mismatches.
- **`check_against_tract_crosswalk`**: Uses `fill_null(0)` only for the equality comparison, correctly handling sliver rows dropped on either side.
- **Share computation**: `pct_of_block_group_households` uses `pl.when(denominator > 0).then(…)` with no explicit `.otherwise`, so the result is `NULL` when the denominator is zero — matching the contract's `null_meaning`.
- **Rename map**: `RENAMES` consistently maps tract-named columns from `xw.build` to block-group-named gold columns, aligned with the structure doc.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `58174ac48ecb9e3690fd18b0ed91a77df355be2469fcd64eead74aa8edfe53ce`
- Validation: 20/20 checks pass, including all 19 contract quality checks.
- The block-group gold directory hash (as computed by `approve_topic.py`, which includes the relative path) is `187951d1…`, while the pure parquet file hash is `b6659732…`; the user's byte-identical reference matches the pure file hash.
- Tract crosswalk approved hash uses the same directory-hash method and matches, confirming the approved tract crosswalk gold is unchanged.
