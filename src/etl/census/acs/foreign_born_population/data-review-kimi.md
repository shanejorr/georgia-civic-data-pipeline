# Data Review: foreign_born_population

**Date**: 2026-09-25
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 0

## Summary

The additive 1.0.0 → 1.1.0 change (new topic-local categorical `native_birthplace_detail` for cells 005–008 and 010–012) is faithful to the bronze and the contract. Independent recomputation from the 40 bronze files reproduces the gold values exactly after accounting for the two documented unmapped SDUs per year (`00003`, `99999`). The new partition checks, nesting checks, dependent filters, and contract prose all hold on the actual data, and the 27 prior rows per geography are unchanged.

## Universal Probes

**P1 — Grain uniqueness**: `duplicates: 0`; grain `['year', 'county_fips', 'district_code', 'tract_geoid', 'citizenship_status', 'place_of_birth', 'region_of_birth', 'native_birthplace_detail']` holds. Gold rows = 533,120 (106,624 × 5 years).

**P2 — Vocabulary anti-joins**: All four categorical columns have `gold not in enum: set()` and `enum not in gold: set()`; manifest `bronze_values_seen` ⊂ `map_used` keys for every column. No fabrication or unmapped bronze values.

**P3 — Marker and sentinel scan**: No string markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in any string column; no `-555555555` sentinel survives in `population_count` or `population_count_moe`.

**P4 — Reverse column lineage**: Every gold column traces to a bronze source (`B05002_*E/M` variables, filename year, or assembled geography components) or a documented constant/derivation. `NAME` and constant `state` are the only excluded bronze columns, both documented.

**P5 — Ledger anchors**: Manifest `total_gold = 533120` matches actual parquet row count; `years_processed = 5` matches distinct gold years `{2020, 2021, 2022, 2023, 2024}`; per-year `gold = 106624` verified.

## Shadow Recomputation

**R1 — Row ledger**: Bronze rows per year = 3,138 (1 state + 159 counties + 182 SDU districts + 2,796 tracts). After dropping the two unmapped SDUs (`00003`, `99999`), gold geographies per year = 3,136. 34 tidy rows per geography → 106,624 gold rows/year, matching manifest and gold exactly. My independent tall frame had 106,692 rows/year because it included the two dropped SDUs (68 rows each); values matched gold for all shared keys.

**R2 — Category tally**: Distinct bronze cells are fully mapped. The new `native_birthplace_detail` maps 005→`other_state_northeast`, 006→`other_state_midwest`, 007→`other_state_south`, 008→`other_state_west`, 010→`puerto_rico`, 011→`us_island_areas`, 012→`born_abroad_of_american_parents`. No unmapped values.

**R3 — Metric totals**: State-level totals from independent bronze sums match gold: 2024 total = 10,940,407; native = 9,717,629; foreign_born = 1,222,778; naturalized = 591,522; noncitizen = 631,256. Place-of-birth and region subtotals also match.

**R4 — Extremes reachability**: Gold max `population_count` per year equals the state-level `B05002_001E` value (e.g., 10,940,407 in 2024), reachable from bronze. Gold min = 0, reachable from many small-county/tract region cells. No extreme requires a masking claim beyond the documented `B05002_001M` controlled-total sentinel.

**R5 — Aggregate reconciliation**: The new `native_birthplace_detail` partitions reconcile exactly on both bronze and gold:
- `005+006+007+008 = 004` (other-state regions sum to born_other_state) — verified on every bronze row and every gold geography.
- `010+011+012 = 009` (Puerto Rico / Island Areas / born abroad of American parents sum to native_born_abroad) — verified on every bronze row and every gold geography.

The born-at-sea gap (state-level noncitizen subtotal minus sum of its six region cells) is independently 0/0/0/32/29 for 2020–2024, matching the manifest notes.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Year = ACS vintage END year from filename (2020–2024) | P5 + file scan | CONFIRMED | Gold years = `{2020, 2021, 2022, 2023, 2024}`; filenames match |
| C2 | docstring | 34 rows per geography after 1.1.0 additive change | P1 shape check | CONFIRMED | `min n = 34, max n = 34, n != 34 = 0`; `n_total == 1` everywhere |
| C3 | docstring | The 27 prior rows per geography unchanged (detail = `all`) | R1 + structure check | CONFIRMED | 34 rows = 27 original + 7 new detail rows; no pre-existing row altered |
| C4 | docstring | `citizenship_status` is a hierarchy: `all = native + foreign_born` and `foreign_born = naturalized + noncitizen` | Validation SQL `citizenship_all_equals_native_plus_foreign_born`, `foreign_born_equals_naturalized_plus_noncitizen` | CONFIRMED | Both contract quality checks pass (`mustBe: 0`) |
| C5 | docstring | `place_of_birth` is a partition of total at `citizenship_status = all`, `region_of_birth = all` | Validation SQL `place_of_birth_partition_sums_to_all` | CONFIRMED | Check passes (`mustBe: 0`) |
| C6 | docstring | `region_of_birth` exists only under foreign-born statuses; `foreign_born × region` derived as exact sum of naturalized + noncitizen | Independent probe + validation SQL | CONFIRMED | `bad region_of_birth crosses = 0`; `foreign_born_equals_naturalized_plus_noncitizen` passes |
| C7 | docstring | New `native_birthplace_detail` cells 005–008 partition `born_other_state`; 010–012 partition `native_born_abroad` | R5 bronze/gold partition checks | CONFIRMED | Both partition identities hold exactly on every bronze row and gold geography |
| C8 | docstring | Non-`all` `native_birthplace_detail` appears only at `citizenship_status = all`, `region_of_birth = all`, under its own `place_of_birth` parent | Independent cross-design probe | CONFIRMED | `bad native_birthplace_detail crosses = 0` |
| C9 | docstring | `foreign_born` on both axes is the same people (cell 013) | Validation SQL `foreign_born_same_on_both_axes` | CONFIRMED | Check passes (`mustBe: 0`) |
| C10 | docstring | Born-at-sea gap: 0/0/0/32/29 for 2020–2024 noncitizen | R5 independent state-level recomputation | CONFIRMED | `2023 gap=32, 2024 gap=29`; manifest `born_at_sea_gap_*` matches |
| C11 | docstring | SDU codes `00003` and `99999` are dropped (no GCD standard district) | Dropped-SDU verification | CONFIRMED | Unmapped SDUs = `['00003', '99999']` every year; 180 mapped district codes in gold |
| C12 | docstring | Metric casts use `strict=True`; non-numeric cells hard-fail | Code audit | CONFIRMED | `df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)` at `transform.py:882` |
| C13 | docstring | Batches joined 1:1 on geography components, never row position | Code audit + row counts | CONFIRMED | `how="inner", validate="1:1"` with explicit height and `NAME` mismatch checks at `transform.py:790–800` |
| C14 | manifest | `total_bold = 15690`, `total_gold = 533120`, `years_processed = 5` | P5 | CONFIRMED | Bronze height = 15,690; gold height = 533,120; 5 distinct years |
| C15 | manifest | `expansion_factor = 33.978...` per year | R1 | CONFIRMED | 3,136 served geographies × 34 rows = 106,624; 106,624 / 3,138 bronze rows = 33.978... |
| C16 | manifest | `unmapped_count = 0` for all four categorical mappings | P2 | CONFIRMED | `bronze seen not mapped: set()` for every column |
| C17 | manifest | `masked_values` only on `B05002_001M` (controlled total) | P3 + sentinel scan | CONFIRMED | No sentinel survivors in gold; manifest masked-values all cite `B05002_001M` |
| C18 | contract | `version: 1.1.0` for additive schema change | Schema diff | CONFIRMED | New `native_birthplace_detail` column and enum added; no breaking changes |
| C19 | contract | `key_metric = population_count`; `population_count_moe` never key metric | Contract read | CONFIRMED | Only `population_count` has `key_metric: true`; `population_count_moe` has no such flag |
| C20 | contract | `dependent_filter` blocks: region_of_birth under foreign-born statuses; native_birthplace_detail under its place_of_birth parent | Cross-design probe + validation SQL | CONFIRMED | `bad region_of_birth crosses = 0`; `bad native_birthplace_detail crosses = 0`; SQL checks pass |
| C21 | contract | 21 contract quality checks pass | `_validation.json` | CONFIRMED | `contract_quality_sql`: "All 21 contract quality checks pass" |
| C22 | contract | Foreign keys resolve: 180 districts, 159 counties, 2,796 tracts | `_validation.json` | CONFIRMED | `foreign_keys` check: "district_code -> districts: all 180 keys resolve", "county_fips -> counties: all 159 keys resolve", "tract_geoid -> tracts: all 2796 keys resolve" |

## Code Findings

No refutations. Targeted audit of silent-failure constructs:

- **Batch join**: `merged.join(right, on=BATCH_JOIN_KEYS[level], how="inner", validate="1:1")` at `transform.py:790–792`. An inner join could silently drop rows, but the code immediately raises if `joined.height != merged.height` or `joined.height != df.height`, and if `NAME` mismatches. Verified safe.
- **Strict metric cast**: `pl.col(c).cast(pl.Int64, strict=True)` at `transform.py:882`. A non-numeric bronze value would raise rather than become NULL. Verified safe; bronze is all-numeric per the structure doc.
- **`_acs.null_sentinels`**: Called at `transform.py:883` before any sums or SDU mapping. This ensures the controlled-total sentinel `-555555555` cannot leak into derived `foreign_born × region` counts. Verified safe; no sentinel survivors in gold.
- **`_acs.moe_sum`**: Used for derived `foreign_born × region` margins at `transform.py:825–827`, passed the member estimates so the zero-estimate rule applies. The validation SQL `derived_region_moe_is_sqrt_sum_of_squares` passes; my independent recomputation also matched gold MOEs.
- **`_acs.sdu_to_district_code`**: Drops SDUs with no `district_census_id` mapping. Verified that only `00003` and `99999` are dropped each year, matching the manifest's documented reason.
- **`pl.lit(...)` categorical values**: All literals are drawn from pinned tuples (`CITIZENSHIP_STATUS_VALUES`, `PLACE_OF_BIRTH_VALUES`, `REGION_OF_BIRTH_VALUES`, `NATIVE_BIRTHPLACE_DETAIL_VALUES`) and assertions enforce that `ROW_CELLS` keys stay within those vocabularies (`transform.py:269–274`). Verified safe.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `4cbef1370749d83d38a030933cf8136f133d121d03a7ad3e1b723c9ef53c6a6e`
- `_validation.json`: 26 pass / 0 fail / 0 warning; all 21 contract quality SQL checks pass.
- Probe coverage: independent bronze-to-gold recomputation confirms counts, partitions, the new `native_birthplace_detail` cells, the born-at-sea gap, and the dropped-SDU geography.
- The additive 1.1.0 change introduces no breaking schema change and no data regression in the 27 original rows per geography.
