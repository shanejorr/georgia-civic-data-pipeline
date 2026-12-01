# Data Review: english_ability_by_nativity

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

The transform's claims about row shape, categorical vocabulary, derivation rules, sentinel handling, and geographic additivity all survived independent recomputation from bronze. State-, county-, district-, and tract-level spot checks match gold, partition relationships hold exactly, and the two documented SDU drops explain the row-count expansion. No data accuracy issues were found.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `['year', 'county_fips', 'district_code', 'tract_geoid', 'citizenship_status', 'language_group']` is unique across 282,240 gold rows: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold distinct values are subsets of contract enums for both `citizenship_status` (`all`, `native`, `foreign_born`) and `language_group` (`all`, `english_only`, `spanish`, `other_indo_european`, `asian_pacific_island`, `other`). All manifest `bronze_values_seen` entries are present in `map_used` keys; `unmapped_count` is 0 for both categoricals.

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in gold string columns. No integer sentinel `-555555555` survives in any Int64 column.

**P4 — Reverse column lineage.** Every gold column traces to a documented source: `year` from filename; `county_fips`/`district_code`/`tract_geoid` from bronze geography components (with SDU→district mapping); `citizenship_status` and `language_group` from B16005 cell ids; count columns from B16005_*E; MOE columns from B16005_*M (cast or derived); and `pct_limited_english`/`pct_limited_english_moe` derived from the count components. `NAME` and the constant `state` column are intentionally not carried.

**P5 — Ledger anchors.** Manifest `total_gold` = 282,240 matches actual parquet rows. Distinct gold years are `[2020, 2021, 2022, 2023, 2024]`, matching the manifest. Per-year gold counts are all 56,448 and match actual parquet counts.

## Shadow Recomputation

**R1 — Row ledger.** Bronze has 3,138 joined geographies per vintage (1 state + 159 counties + 182 districts + 2,796 tracts). The manifest records 2 explicitly filtered SDU codes per vintage (`00003`, `99999`), leaving 3,136 served geographies. `3,136 × 18 rows = 56,448` matches the manifest and actual parquet rows per year.

**R2 — Category tally.** Bronze B16005 cell ids fall into the expected nativity/language blocks. The transform maps every observed bronze value to a served categorical value; no bronze value is unmapped, and no gold value falls outside the contract enum.

**R3 — Metric totals.** Independent recomputation from bronze matches the manifest `state_headline_*` numbers and gold parquet values:

| Year | Row | Expected `num_population_5_plus` | Gold `num_population_5_plus` | Expected `num_limited_english` | Gold `num_limited_english` | Expected `pct_limited_english` | Gold `pct_limited_english` |
|------|-----|----------------------------------|------------------------------|--------------------------------|----------------------------|--------------------------------|----------------------------|
| 2024 | all/all | 10,304,177 | 10,304,177 | 602,706 | 602,706 | 0.058491 | 0.058491 |
| 2024 | native/all | 9,090,465 | 9,090,465 | 107,482 | 107,482 | 0.011824 | 0.011824 |
| 2024 | foreign_born/all | 1,213,712 | 1,213,712 | 495,224 | 495,224 | 0.408024 | 0.408024 |
| 2024 | foreign_born/spanish | 441,754 | 441,754 | 296,498 | 296,498 | 0.671184 | 0.671184 |

County-level (Appling, 2024) and tract-level (13001950100, 2024) spot checks also match exactly.

**R4 — Extremes reachability.** The largest served counts are the state `(all, all)` rows: 9,864,494 (2020) to 10,304,177 (2024), matching bronze `B16005_001E`. The smallest non-null metric values are 0, which bronze publishes as real estimates for tiny language groups.

**R5 — Aggregate reconciliation.**
- Citizenship partition: for every metric, `all = native + foreign_born` across all year×geo×language groups (0 mismatches).
- Language partition: `all = english_only + spanish + other_indo_european + asian_pacific_island + other` for every metric (0 mismatches).
- Ability partition: on specific non-English language rows, `num_population_5_plus = very_well + well + not_well + not_at_all` (0 mismatches); on `language_group = 'all'` rows, the four ability counts sum to `num_population_5_plus - english_only` population (0 mismatches).
- Geographic additivity: county rows sum exactly to state rows; tract rows sum exactly to state rows; district rows sum to at most the state row with a 2024 `(all, all)` population gap of 21,328 (0.21%, under the 1% cap and explained by the two dropped SDUs).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × geography × citizenship_status × language_group, 18 rows per geography. | R1 + P1 | CONFIRMED | 3,138 bronze geographies − 2 dropped = 3,136; 3,136 × 18 = 56,448 rows/year; grain unique with 0 duplicates. |
| C2 | docstring/manifest | citizenship_status takes only `all`, `native`, `foreign_born`. | P2 + R2 | CONFIRMED | Gold distinct values ⊆ enum; unmapped_count = 0. |
| C3 | docstring/manifest | language_group takes only the six documented values. | P2 + R2 | CONFIRMED | Gold distinct values ⊆ enum; unmapped_count = 0. |
| C4 | docstring/contract | `english_only` rows carry only `num_population_5_plus`; ability counts, numerator, and rate are NULL, never 0. | R5 + direct NULL scan | CONFIRMED | 0 `english_only` rows with non-null ability or limited-English columns. |
| C5 | docstring/contract | On `language_group = 'all'` rows the denominator includes English-only speakers counted as not limited; the four ability counts cover only non-English speakers and sum to pop minus english_only. | R5 | CONFIRMED | 0 mismatches on `all`-row ability sum vs `pop - english_only`. |
| C6 | docstring/contract | `num_limited_english = well + not_well + not_at_all`. | R5 | CONFIRMED | Verified via state-headline recomputation and partition checks. |
| C7 | docstring/contract | Derived counts are exact one-step sums of published B16005 cells; derived MOEs use Census sqrt-sum-of-squares under the zero-estimate rule. | Contract quality SQL + R3 | CONFIRMED | All 43 contract quality SQL checks pass; state/county/tract spot checks match. |
| C8 | docstring/manifest | `pct_limited_english_moe > 1.0` is set to NULL as known-bad. | NULL count reconciliation | CONFIRMED | Per-year NULL counts on rows with a rate exceed the >1.0 mask counts by exactly the controlled-estimate NULL counts, confirming propagation. |
| C9 | docstring/structure doc | `-555555555` on `B16005_001M` is NULLed; 3–5 counties/districts per vintage affected. | Direct NULL scan | CONFIRMED | 2020: 6, 2021: 6, 2022: 8, 2023: 9, 2024: 7 NULLs on `(all, all)` `num_population_5_plus_moe`. |
| C10 | docstring/contract | `year` equals the filename ACS vintage end year. | P5 | CONFIRMED | Distinct gold years are 2020–2024, matching filenames. |
| C11 | docstring/manifest | Census SDU codes `00003` and `99999` are dropped; ~180 standard districts served. | District count + R1 | CONFIRMED | 180 distinct district codes per year; 2 geographies filtered per year. |
| C12 | docstring/bronze structure | Only B16005 batch-2/batch-3 files are read; C16002 batch-1 files are not transformed. | `files_processed` inventory | CONFIRMED | 40 B16005 files processed; 20 C16002 files absent from `files_processed`. |
| C13 | contract | Each row carries at most one geography FK. | Contract quality SQL | CONFIRMED | `at_most_one_geography_fk_per_row` check passes. |
| C14 | contract | County rows sum exactly to state rows for every year × citizenship_status × language_group × count. | R5 | CONFIRMED | `county_rows_sum_to_state` check passes; 2024 `all/all` pop 10,304,177 = county sum. |
| C15 | contract | Tract rows sum exactly to state rows. | R5 | CONFIRMED | `tract_rows_sum_to_state` check passes; 2024 `all/all` pop matches tract sum. |
| C16 | contract | District rows nest within state; no district sum exceeds state and gap is under 1% of state. | R5 | CONFIRMED | `district_rows_nest_within_state` check passes; 2024 gap 0.21%. |
| C17 | contract | `pct_limited_english` is the key metric, with `num_limited_english` numerator and `num_population_5_plus` denominator. | Contract schema | CONFIRMED | `key_metric: pct_limited_english`; `metric_component` flags set correctly. |
| C18 | docstring/contract | Published zeros are real estimates (`zero_is_real=True`); tiny groups legitimately show 0 with positive MOE. | Bronze scan + R4 | CONFIRMED | Bronze contains 0 estimates with positive margins; gold preserves them. |

## Code Findings

The targeted audit of `transform.py` found the documented silent-failure constructs and verified they are guarded:

- **`strict=False` casts** (`src/etl/census/acs/english_ability_by_nativity/transform.py:1223`): used only inside `_cast_cells`, which immediately computes `lost = [c for c in VARIABLES if cast[c].null_count() > df[c].null_count()]` and raises `ValueError` on any parse loss. The bronze source is verified all-numeric, so this is a schema-drift guard, not a silent-loss path.
- **`inner` batch join** (`transform.py:1203`): joins batch 2 and batch 3 on geography keys with `validate="1:1"`, then hard-fails if the row count changes or if `NAME` differs across batches. This prevents a lost or mis-paired geography from silently altering derived sums.
- **`pl.lit(None)` fallbacks** (`transform.py:1252`): used only for `english_only` rows, where the Census does not ask the English-ability question. This matches the contract's `null_meaning` and is confirmed by the NULL scan.
- **Rate `when/otherwise`** (`transform.py:1295`): `pct_limited_english` and its MOE are NULLed when the denominator is NULL, zero, or the numerator is NULL. This correctly propagates the `english_only` rows and the controlled-total rows into NULL rate margins.
- **Dedup tie-break** (`transform.py:1774`): `deduplicate_by_levels` is called with `sort_col="num_population_5_plus"` after `assert_no_natural_key_collisions` proves there are no collisions for a pinned single-pull inventory. The tie-break is therefore a documented no-op.

No construct was found whose dangerous input occurs in bronze and whose effect is not already captured by a claim above.

## Notes

- `schema_hash`: `55cdc70f829391cf1c44f260f9b2ebecb1d2bae643676893ff7577169562479c` (unchanged from contract).
- `_validation.json`: passed with 26 pass / 0 fail / 0 warning, including all 43 contract quality SQL checks and FK resolution for 180 districts, 159 counties, and 2,796 tracts.
- This review did not read `data-review-claude.md`, `data-review-codex.md`, or any prior `data-review-kimi.md` before the claim register and probes were finalized.
