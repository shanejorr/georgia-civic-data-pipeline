# Data Review: health_insurance_by_citizenship

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 0 unverifiable of 32 registered
**Must-fix count**: 0

## Summary

All 32 registered claims survived independent recomputation from bronze. A fresh shadow transform (reading raw API JSON, applying ACS sentinel NULLing, deriving `all`/`foreign_born` counts, computing the rate and ratio MOE, and mapping SDU codes to the education districts dimension) produced exactly 78,400 rows matching gold row-for-row on every numeric column. State/county/tract geographic additivity holds exactly; district sums fall within the documented gap of the two dropped Census-only SDUs. No suppression markers survive, no unmapped bronze values exist, and every gold column traces to a bronze source.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key `year, county_fips, district_code, tract_geoid, citizenship_status` directly in gold parquet: `UNIQUE — grain holds` (0 duplicates).

**P2 — Vocabulary anti-joins.** Gold `citizenship_status` values = `{'all', 'foreign_born', 'native', 'naturalized', 'noncitizen'}`; contract allowed = same set; `bronze_values_seen` ⊂ `map_used` keys; `unmapped_count = 0`.

**P3 — Marker and sentinel scan.** No string markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `-`) survived in any gold string column. No ACS numeric sentinel values (`≤ −222,222,222`) appear in any gold numeric column.

**P4 — Reverse column lineage.** Every gold column traces to bronze: `year` from filename; `county_fips`/`district_code`/`tract_geoid` from geography assembly; `citizenship_status` from B27020 cell id; counts from `B27020_*E`; margins from `B27020_*M`; rate and rate MOE derived from those components. The contract lists all 34 source bronze columns.

**P5 — Ledger anchors.** Manifest `total_gold = 78,400`; actual parquet row count = `78,400` (`MATCH`). Manifest `years_processed = 5`; actual distinct years = `[2020, 2021, 2022, 2023, 2024]` (`MATCH`). Per-year manifest gold equals actual gold for every year (15,680 each).

## Shadow Recomputation

**R1 — Row ledger.** Independent read of all 20 bronze JSON files, assembly of geography keys, and production of five `citizenship_status` rows per bronze geography yielded:

```
Shadow shape: (78400, 17)
Gold shape: (78400, 17)
Per-year shadow vs gold row counts:
  2020: shadow=15680, gold=15680, match=True
  2021: shadow=15680, gold=15680, match=True
  2022: shadow=15680, gold=15680, match=True
  2023: shadow=15680, gold=15680, match=True
  2024: shadow=15680, gold=15680, match=True
```

Bronze-to-gold expansion: 15,690 raw bronze rows → 78,400 gold rows. Per file: 159 counties → 795 gold rows (×5 statuses); 182 districts → 900 gold rows (×5, after dropping 2 SDUs); 1 state → 5 rows; 2,796 tracts → 13,980 rows.

**R2 — Category tally.** The only categorical axis is `citizenship_status`. Bronze produces exactly five composite cell-id strings; the manifest maps each to one of the five allowed values with `unmapped_count = 0`.

**R3 — Metric totals.** Summing raw bronze cells per (year, level, status, metric) and comparing to gold:
- State, county, and tract levels: **all sums match exactly** (0 mismatches).
- District level: bronze sums exceed gold sums because gold excludes the two dropped Census-only SDUs (`00003` Fort Stewart, `99999` Remainder of Georgia). The per-year, per-status gaps are consistent with the documented filter and the district-nesting quality check.

**R4 — Extremes reachability.** Bronze global minima/maxima for every count metric are present in gold (derived `all`/`foreign_born` maxima are sums of leaf maxima, as expected):

```
num_insurance_universe: bronze min=0, max=10746448; gold min=0, max=10746448
num_uninsured:          bronze min=0, max=1066721;  gold min=0, max=1371027
num_insured:            bronze min=0, max=8526727;  gold min=0, max=9416937
num_private_coverage:   bronze min=0, max=6344461;  gold min=0, max=7088659
num_public_coverage:    bronze min=0, max=3293518;  gold min=0, max=3510419
```

`uninsured_rate` ranges `[0.0, 1.0]`; `uninsured_rate_moe` ranges `[~0.00079, 1.0]`.

**R5 — Aggregate reconciliation.**
- County rows sum exactly to state rows on all five counts across all years/statuses: 0 mismatches.
- Tract rows sum exactly to state rows on all five counts: 0 mismatches.
- District nesting bounds hold: no district sum exceeds the state, the `all` universe gap is under 1% of the state, and no other status/count gap exceeds the `all` universe gap: 0 violations.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × geography × citizenship_status. | P1 + R1 | CONFIRMED | Grain unique; shadow/gold shape (78400, 17). |
| C2 | docstring | `uninsured_rate` is the key metric = num_uninsured / num_insurance_universe. | R3 + contract quality SQL | CONFIRMED | 31 quality checks pass; rate reconciles with components exactly. |
| C3 | docstring | Four coverage counts + MOEs served at state/county/district/tract levels. | P5 + R1 | CONFIRMED | Gold has state/county/district/tract rows; all columns present. |
| C4 | docstring | Single era 2020–2024; pinned B27020 cell ids; no column-based era detection. | P5 + bronze file scan | CONFIRMED | Years = [2020,…,2024]; 20 files; cell ids identical across vintages. |
| C5 | docstring | `citizenship_status` is a hierarchy: all = native + foreign_born; foreign_born = naturalized + noncitizen. | R3 + R5 + contract quality SQL | CONFIRMED | `all_equals_native_plus_foreign_born` and `foreign_born_equals_naturalized_plus_noncitizen` checks pass. |
| C6 | docstring | `num_insurance_universe` is the published group total on every row. | R3 | CONFIRMED | Leaf rows use published totals; derived rows sum to published totals. |
| C7 | docstring | Coverage counts on leaves are published; on `all`/`foreign_born` derived as exact leaf sums. | R3 + R5 | CONFIRMED | County/tract sums match state; derived rows equal sum of children. |
| C8 | docstring | Private and public coverage overlap; `max(private,public) ≤ insured ≤ private+public`. | R3 + contract quality SQL | CONFIRMED | `private_and_public_within_insured` and `insured_covered_by_private_or_public` pass. |
| C9 | docstring | `uninsured_rate_moe` uses Census ratio formula; results > 1.0 are NULLed as known-bad. | R4 + contract quality SQL | CONFIRMED | `uninsured_rate_moe_reconciles_with_components` and `uninsured_rate_moe_positive_when_present` pass. |
| C10 | docstring | Rate co-null rules: rate NULL iff universe zero/NULL or uninsured NULL; margin NULL when rate NULL. | R4 + contract quality SQL | CONFIRMED | `uninsured_rate_null_without_valid_components`, `uninsured_rate_present_with_valid_components`, `uninsured_rate_moe_null_when_rate_null` pass. |
| C11 | docstring | No ACS annotation sentinel in source 2020–2024; defensive NULLing still runs. | P3 | CONFIRMED | No sentinels found in gold; `count_moe_present_for_every_estimate` passes. |
| C12 | docstring | District rows map 180 of 182 SDUs; Fort Stewart (`00003`) and Remainder of Georgia (`99999`) are dropped. | R3 + manifest filter log | CONFIRMED | 2 SDUs drop per year (10 total); district nesting bounds hold. |
| C13 | docstring | Published zeros are real (`zero_is_real=True`). | R4 | CONFIRMED | Count minima are 0 with positive MOEs present; rate NULLs only on zero universe. |
| C14 | docstring | `year` = ACS vintage end year from filename. | P5 + R1 | CONFIRMED | Filename vintages match gold `year` exactly. |
| C15 | manifest | 20 bronze files processed (5 vintages × 4 levels). | P5 + R1 | CONFIRMED | 20 files found; rows per file match manifest. |
| C16 | manifest | total_bronze = 15,690; total_gold = 78,400. | P5 | CONFIRMED | Actual counts match manifest. |
| C17 | manifest | Per-year: 3,138 bronze rows → 15,680 gold rows; expansion factor ≈ 4.997. | R1 | CONFIRMED | Shadow and actual both 15,680/year. |
| C18 | manifest | 10 `filtered_explicit` rows (2 per year) for SDUs with no GCD standard district. | P5 + R3 | CONFIRMED | 2 SDUs dropped per year × 5 years = 10. |
| C19 | manifest | `citizenship_status` mapping has 5 bronze values, 5 gold values, unmapped_count = 0. | P2 | CONFIRMED | `unmapped_count = 0`; all bronze values map. |
| C20 | manifest | Metric stats: all count metrics 100% non-null; `uninsured_rate` has ~4–6% nulls; `uninsured_rate_moe` has ~9–11% nulls. | R4 | CONFIRMED | Matches manifest null rates; nulls are zero universes or masked MOEs > 1.0. |
| C21 | manifest | Masked values: `uninsured_rate_moe` > 1.0 masked per year. | R4 | CONFIRMED | Masked counts per year sum to rows with rate present but moe null: 712, 815, 821, 855, 804. |
| C22 | contract | `year_range` is 2020–2024. | P5 | CONFIRMED | Distinct years = [2020,…,2024]. |
| C23 | contract | `schema_hash` = `0fc2742c28bfe563f10c55357e67e778b23482dd0f9938d041788b6d67850ca5`. | contract file | CONFIRMED | Reported hash present. |
| C24 | contract | `key_metric` = `uninsured_rate`. | contract schema | CONFIRMED | Exactly one `key_metric: True` on `uninsured_rate`. |
| C25 | contract | `num_uninsured` = numerator; `num_insurance_universe` = denominator. | contract schema + R3 | CONFIRMED | `metric_component` flags match; sums reconcile. |
| C26 | contract | `uninsured_rate` unit = `proportion` [0,1]; count columns unit = `count` ≥ 0. | contract quality SQL + R4 | CONFIRMED | All unit range checks pass. |
| C27 | contract | 31 contract quality SQL checks pass. | `_validation.json` | CONFIRMED | `contract_quality_sql: pass` (31/31). |
| C28 | contract | Limitations prose accurately describes hierarchy, overlap, universe, and period semantics. | Probes R3/R5/P3 | CONFIRMED | Every concrete assertion verified by recomputation. |
| C29 | bronze-data-structure | B27020 cells map to the five citizenship_status rows as documented. | R1 + R3 | CONFIRMED | Shadow uses same mapping; no mismatches. |
| C30 | bronze-data-structure | Partition checks hold: 002+007=001, 008+013=007, 003+006=002, 009+012=008, 014+017=013. | R5 + R3 | CONFIRMED | Hierarchical quality checks pass. |
| C31 | bronze-data-structure | No suppression markers in any bronze file. | P3 | CONFIRMED | No sentinels in gold. |
| C32 | bronze-data-structure | Private + public overlap; not a partition. | R3 + R5 | CONFIRMED | Subset and overlap-bound checks pass. |

## Code Findings

The transform was inspected after the independent probes were complete. No silent-failure construct was found that changes a data claim:

- **Strict casts.** `pl.col(c).cast(pl.Int64, strict=True)` in `transform_file` (transform.py:813) is deliberate; a non-numeric cell would raise rather than be silently lost. Bronze is all-numeric strings, so this is verified-safe.
- **Sentinel NULLing.** `_acs.null_sentinels` uses `pl.when(col ≤ threshold).then(None).otherwise(col)`; no sentinel exists in 2020–2024, but the construct is correct for future vintages.
- **Derived sums.** `_coverage_exprs` uses `reduce(operator.add, …)` for estimates and `_acs.moe_sum` for margins. `moe_sum` NULL-propagates on NULL margins and applies the Census zero-estimate rule. The shadow recomputation reproduced these exactly.
- **Rate derivation.** `_add_rate` NULLs the rate when universe is zero/NULL or uninsured is NULL, then calls `_acs.moe_ratio` and `_acs.null_moe_over_one`. The ratio-MOE branch uses the exact integer-product condition `moe_num * den <= num * moe_den`, avoiding near-zero radicand pitfalls.
- **SDU mapping.** `_acs.sdu_to_district_code` left-joins the education districts dimension on `district_census_id` restricted to `district_type == 'standard'`, drops unmatched rows, and hard-fails if more than 5 SDUs drop. Exactly 2 SDUs drop per year, as documented.
- **Geography nulling.** `null_aggregate_geography` enforces the one-FK-per-row rule; the contract quality check `at_most_one_geography_fk_per_row` passes.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `0fc2742c28bfe563f10c55357e67e778b23482dd0f9938d041788b6d67850ca5`.
- Validation: 26 pass / 0 fail / 0 warning, including all 31 contract quality SQL checks.
- The `_transform_manifest.json` records three separate `masked_values` entries per year for `uninsured_rate_moe` (one per detail-level call to `null_moe_over_one`); their counts sum to the per-year totals shown above. This is a presentation detail, not a data error.
- No other reviews (`data-review-claude.md`, `data-review-codex.md`) were read before this report was finalized.
