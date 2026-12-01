# Data Review: ice_detainers

**Date**: 2026-09-06
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS FIXES
**Claims**: 20 confirmed / 1 refuted / 0 unverifiable of 21 registered
**Must-fix count**: 1

## Summary

The transform faithfully reproduces the bronze ICE detainer records into the immigration gold shape: Georgia counts, calendar years, dedup rules, categorical maps, county resolution, and state/county grains all reconcile exactly with independent recomputation from the four workbooks. The single issue is a contract-semantics mismatch: the emitted contract declares `zero_is_real: false`, but state rows are zero-filled and the limitations text (and domain convention) state that a published state zero is real.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year, month, county_fips, demographic, criminality, ice_program, citizenship_country` has **0 duplicates** in gold.

**P2 — Vocabulary anti-joins.** Gold distinct values for `month`, `demographic`, `criminality`, `ice_program`, and `citizenship_country` are all subsets of the contract enums and no contract enum value is missing from gold. Manifest `unmapped_count` is 0 for every categorical.

**P3 — Marker and sentinel scan.** No sentinel strings (`*`, `**`, `N/A`, `ALL`, `Statewide`, `(b)(6)`) survive in any gold string column.

**P4 — Reverse column lineage.** All derived gold columns trace to documented bronze columns or constants (`year`/`month` from `Detainer Prepared Date`, `county_fips` from `Detention Facility` + `City`, categoricals from their source columns, metrics from `Detainer Lift Reason`). Dropped bronze columns are documented in the structure doc's `not_in_gold` classification.

**P5 — Ledger anchors.** Gold parquet contains **129,963 rows** across years **2022–2026**, matching manifest `total_gold: 129963` and `years_processed: 5`.

## Shadow Recomputation

**R1 — Row ledger.** Independent per-workbook read (FOUO banner row 4 lifted, data from row 5), Georgia filter (`State == 'GEORGIA'`), date parse, coverage filter, exact deduplication on all 44 source columns, and lift-reason `Duplicate` exclusion produced:

```
raw_by_year:            {2022: 936, 2023: 3875, 2024: 5711, 2025: 12528, 2026: 11837}
manifest bronze:        {2022: 936, 2023: 3875, 2024: 5711, 2025: 12528, 2026: 11837}
after coverage filter:  {2022: 936, 2023: 3875, 2024: 5711, 2025: 12528, 2026: 11837}
exact duplicate drops:  662  (manifest: 662)
Duplicate-lift drops:   505  (manifest: 505)
```

State-level totals after dedup matched the gold `month='all', all categories='all'` rows exactly:

```
2022: bronze 922 / gold 922; declined 8/8; honored 428/428
2023: bronze 3814 / gold 3814; declined 14/14; honored 1636/1636
2024: bronze 5641 / gold 5641; declined 17/17; honored 2776/2776
2025: bronze 12360 / gold 12360; declined 33/33; honored 7578/7578
2026: bronze 10983 / gold 10983; declined 21/21; honored 6730/6730
```

**R2 — Category tally.** Raw bronze distinct values observed independently: `Gender` 3 values, `Detainer Prepared Criminality` 3 values, `TOD Final Program` 11 values, `Citizenship Country` 145 values. All are present in the manifest maps; `unmapped_count` is 0 everywhere.

**R3 — Metric totals.** See R1; per-year `num_detainers`, `num_detainers_declined`, and `num_detainers_honored` sums equal gold state totals to the person.

**R4 — Extremes reachability.** Per-year maxima in gold (`num_detainers` up to 12,360, `detainer_decline_rate` up to 1.0) correspond to the annual all-category totals and small cells, with no bronze extreme unaccounted for.

**R5 — Aggregate reconciliation.** County rows are on the complete 159-county × 5-year grid (`expected 795, actual 795`). Replicating the facility/city resolution maps placed **30,775** detainers in a county and left **2,945** state-only, i.e. **91.27%** resolved — matching the contract's 91.3% figure.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Gold `year`/`month` come from `Detainer Prepared Date`, not the workbook FY label; all Georgia dates parse and fall inside the coverage window. | R1 date parse + coverage filter | CONFIRMED | `raw_by_year == after_coverage_by_year` for every year; no coverage drops recorded. |
| C2 | docstring | Two dedup rules: exact duplicates on all 44 source columns collapsed; lift-reason `Duplicate` rows excluded. | R1 exact/dup drops | CONFIRMED | exact_drop_total=662, dup_drop_total=505; manifest filtered_explicit_by_reason matches exactly. |
| C3 | docstring | Geography is the receiving jail's county, resolved via facility/city tiers; state-only entities contribute to state rows only. | R5 county replication | CONFIRMED | placed=30,775, state-only=2,945, share=91.27%; county grid complete (795 rows). |
| C4 | docstring | Corrupt date columns are not promoted; the only date rule is the coverage filter. | R1 coverage filter + manifest masked_values | CONFIRMED | coverage filter dropped 0 rows; no date-mask events in manifest. |
| C5 | docstring | State grain is a full cross product zero-filled; county grain is annual totals on a complete 159-county grid. | P5 + R5 + row math | CONFIRMED | 129,168 state rows + 795 county rows = 129,963 total. |
| C6 | manifest | `total_bronze=34887`, `total_gold=129963`, `years_processed=5`. | P5 + R1 | CONFIRMED | Gold rows=129,963; sum(raw_by_year)=34,887; years=2022–2026. |
| C7 | manifest | `by_year` bronze/gold/filtered/expansion_factor values are accurate. | R1 | CONFIRMED | All per-year bronze/gold counts match; expansion factors consistent with cross-product fill. |
| C8 | manifest | `filtered_explicit_by_reason`: exact duplicates 662, lift-reason Duplicate 505. | R1 | CONFIRMED | exact_drop_total=662, dup_drop_total=505. |
| C9 | manifest | No unmapped categorical values. | P2 + R2 | CONFIRMED | All categorical mappings have `unmapped_count=0`; no bronze value outside its map. |
| C10 | manifest | `citizenship_country` collapses 145 bronze country labels into 22 gold values. | R2 | CONFIRMED | 145 raw distinct values; gold values = contract enum. |
| C11 | manifest | `criminality` (3→3) and `ice_program` (11→vocabulary) maps cover observed bronze values. | R2 | CONFIRMED | Raw criminality 3 values; raw ice_program 11 values; all mapped. |
| C12 | manifest | Per-year metric stats (min/max/mean/null_pct) are accurate. | Metric-stats recompute | CONFIRMED | Independently computed min/max/mean/null_pct match manifest values for every metric and year. |
| C13 | manifest | County disclosure control withholds counts in [0,5). | County null scan | CONFIRMED | County nulls: num_detainers=365, declined=790, honored=442; zero published county cells <5. |
| C14 | contract | Year range 2022–2026; month and categorical enums match gold. | P2 + P5 | CONFIRMED | Gold years 2022–2026; all categoricals within enums. |
| C15 | contract | Count metrics are non-negative; `detainer_decline_rate` is a [0,1] proportion. | Metric stats + reconciliation | CONFIRMED | Count min=0; rate min=0, max≤1; decline-rate reconciliation found 0 mismatches. |
| C16 | contract | `detainer_decline_rate` is the key metric; `num_detainers_declined` numerator, `num_detainers` denominator. | Contract props + reconciliation | CONFIRMED | `key_metric` points to rate; 0 rows where rate ≠ declined/detainers. |
| C17 | contract | County rows are annual totals with all categoricals pinned to `all`. | Quality check + scan | CONFIRMED | `county_rows_are_annual_totals` quality check passed; all county rows have month='all' and categoricals='all'. |
| C18 | contract | State rows have complete counts (no NULL count cells). | State null scan | CONFIRMED | State rows: num_detainers nulls=0, declined nulls=0, honored nulls=0. |
| C19 | contract | `demographic` male + female ≤ all; ICE `Unknown` counts toward `all`. | Quality check | CONFIRMED | `state_gender_parts_within_total` quality check passed. |
| C20 | contract limitations | 91.3% of Georgia detainers resolve to a county (2,945 state-only); 93 declines in the window. | R5 + R1 | CONFIRMED | Replicated resolution: 91.27% placed, 2,945 state-only; declined_by_year sums to 93. |
| C21 | contract null_semantics | A published zero is real on state rows (domain convention and limitations text). | Contract customProperties vs. gold zeros | REFUTED | Contract declares `zero_is_real: false`; gold state rows contain real zeros (min_val=0.0); transform passes `zero_is_real=False`. → Fix 1. |

## Code Findings

The refutation in C21 is caused by the `write_data_dictionary` call in `transform.py:main()`:

```python
write_data_dictionary(
    ...
    suppressed_to_null=True,
    zero_is_real=False,
)
```

The emitted contract therefore contains:

```yaml
customProperties:
- property: null_semantics
  value:
    suppressed_to_null: true
    zero_is_real: false
```

This contradicts the contract `limitations` text ("state rows are complete and a state 0 is a real zero"), the transform docstring ("state zero is real"), and the immigration domain conventions, which require `zero_is_real=True` so that surfaces do not warn users that a published zero may be suppressed when no such zero exists.

Silent-failure constructs audited:

- `parse_datetime(..., strict=False)` / `filter_to_coverage`: Georgia `Detainer Prepared Date` values all parse and fall inside the window; no rows lost silently. **Verified safe.**
- `replace_strict(GENDER_MAP, default=None)`: maps `Unknown` to NULL, which `cube_aggregate` then routes to the `all` marginal. **Verified safe** (Unknown present and handled).
- `replace_strict` with no default for `criminality` and `ice_program`: would raise on unmapped values; manifest shows `unmapped_count=0`. **Verified safe.**
- `citizenship_key_expr` default-to-`other` path: 145 raw values map to `other` or named countries; no unmapped. **Verified safe.**
- `events.join(lookup, ... how="left", nulls_equal=True)`: lookup is built from the distinct `(facility, city)` pairs present in events, so every event matches; row count guard passes. **Verified safe.**
- `suppress_county_cells`: county rows contain no published counts <5; complementary suppression is active. **Verified safe.**

## Required Fixes

### Fix 1: Emit `zero_is_real: true` in the contract
- **Severity**: MEDIUM
- **Issue**: The contract declares `zero_is_real: false`, which tells downstream surfaces that a published zero may be a suppressed cell. State rows are intentionally zero-filled, so state zeros are real; only county cells are suppressed to NULL. This mislabels the state granularity.
- **Evidence**: Contract `customProperties.null_semantics.zero_is_real` is `false`; gold state rows have `min_val=0.0` for all count metrics; the limitations text explicitly says "state rows are complete and a state 0 is a real zero"; immigration domain conventions require `zero_is_real=True` for this suppression model.
- **Location**: `src/etl/immigration/deportation_data/ice_detainers/transform.py`, `main()`, `write_data_dictionary(..., zero_is_real=False, ...)`.
- **Suggested fix**: Change `zero_is_real=False` to `zero_is_real=True` (or omit the argument to use the default `True`) while keeping `suppressed_to_null=True`. Re-run the transform to regenerate the contract and gold.

## Notes

- `schema_hash`: `9c264da9a6a7d5af2d332ba03eb728e34bf8a34dda38b12a5380900b6e016004`.
- Validation: `_validation.json` passed all checks on 2026-09-06T12:03:35.
- Bronze files read independently once each; only the nine source columns plus the full 44-column set needed for exact-row dedup were materialized in memory.
- No read-loss, masked-value, or unmapped-categorical events were unacknowledged.
