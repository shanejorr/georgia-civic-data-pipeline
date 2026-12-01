# Data Review: births

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 23 confirmed / 0 refuted / 0 unverifiable of 23 registered
**Must-fix count**: 0

## Summary

The `census/pep/births` gold output is a faithful representation of the shared
PEP Vintage 2025 national CSV. Independent recomputation from bronze confirms
the 800-row ledger, the derived `avg_population` denominator, the verbatim
published rates, and the county→state partition for both births and the
derived denominator. No suppression markers, categorical drift, grain
collisions, or silent-loss constructs were found.

## Universal Probes

**P1 — Grain uniqueness (set-level).** Natural key
`[year, county_fips, district_code, tract_geoid]` has **0 duplicates** in gold.

```
P1 DUPLICATES: 0
```

**P2 — Vocabulary anti-joins.** The topic has no categorical enum columns.
`district_code` and `tract_geoid` are NULL on all 800 rows. `year` takes exactly
`[2021, 2022, 2023, 2024, 2025]`. `county_fips` is non-NULL on 795 rows
(5 years × 159 counties) and NULL on the 5 state rows.

**P3 — Marker and sentinel scan.** No string markers (`*`, `**`, `TFS`, `N/A`,
`ALL`, `Statewide`, `-`) survive in any string column. No metric column contains
a Census annotation sentinel value `<= -222,222,222`.

```
P3 scan complete
```

**P4 — Reverse column lineage.** Every gold column traces to bronze or a
documented constant/derivation:

| Gold column | Bronze source / derivation |
|---|---|
| `year` | column-name suffix `2021–2025` |
| `county_fips` | `STATE` + `COUNTY` when `SUMLEV == '050'`; NULL for state row |
| `district_code` | explicit NULL constant (source has no district geography) |
| `tract_geoid` | explicit NULL constant (source has no tract geography) |
| `num_births` | `BIRTHS{Y}` cast Int64 |
| `avg_population` | mean of `POPESTIMATE{Y-1}` and `POPESTIMATE{Y}` |
| `birth_rate_per_1k` | `RBIRTH{Y}` served verbatim |

**P5 — Ledger anchors.** Manifest values match bronze/gold exactly:

| Claim | Manifest | Actual | Match |
|---|---|---|---|
| total gold rows | 800 | 800 | yes |
| years processed | 5 | 5 | yes |
| bronze file rows | 3,195 | 3,195 | yes |
| bronze file columns | 99 | 99 | yes |
| Georgia rows in bronze | 160 | 160 | yes |
| dropped other-state rows | 3,035 | 3,035 | yes |

## Shadow Recomputation

**R1 — Row ledger.** The bronze file contains 160 Georgia rows (1 state + 159
counties). The transform unpivots each row to 5 served years, so the expected
gold row count is `160 × 5 = 800`. Actual gold rows per year:

```
2021: 160
2022: 160
2023: 160
2024: 160
2025: 160
```

**R2 — Category tally.** No categorical recoding is performed; the only
dimension-like key is `county_fips`. The 159 distinct non-null county FIPS codes
per year all resolve to the global counties dimension (validation FK check
passed).

**R3 — Metric totals.** For every served year, the bronze `BIRTHS{Y}` sum equals
the gold `num_births` sum exactly, and the independently derived
`avg_population` sum equals the gold sum exactly:

```
2021: births bronze=242,750 gold=242,750; avg bronze-derived=21,525,633.0 gold=21,525,633.0
2022: births bronze=251,494 gold=251,494; avg bronze-derived=21,723,030.0 gold=21,723,030.0
2023: births bronze=252,530 gold=252,530; avg bronze-derived=21,993,661.0 gold=21,993,661.0
2024: births bronze=251,416 gold=251,416; avg bronze-derived=22,267,877.0 gold=22,267,877.0
2025: births bronze=252,892 gold=252,892; avg bronze-derived=22,506,956.0 gold=22,506,956.0
```

**R4 — Extremes reachability.** Bronze global minima and maxima for births and
rates are present in gold (state row provides the high end; tiny counties
provide the low end). Example for 2025:

```
bronze BIRTHS2025 min=12 max=126,446
gold   num_births  min=12 max=126,446
bronze RBIRTH2025 min=5.28249885 max=19.43510905
gold   birth_rate_per_1k min=5.28249885 max=19.43510905
```

**R5 — Aggregate reconciliation.** The state row equals the sum of the 159
county rows for both `num_births` and `avg_population` in every year. Maximum
rate reproduction error across all rows and years is `5.44e-09`, well inside the
contract's `1e-06` tolerance.

```
max rate err 2021: 5.44e-09
max rate err 2022: 5.41e-09
max rate err 2023: 5.40e-09
max rate err 2024: 5.32e-09
max rate err 2025: 5.13e-09
```

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Reads exactly the pinned Vintage 2025 file, never a `co-est*` glob | Inspect transform imports + processed file | CONFIRMED | processed file: `co-est2025-alldata.csv`, era `vintage_2025` |
| C2 | docstring | `year` is estimate year; 2020 partial column dropped; serves 2021–2025 | Gold years + bronze column inventory | CONFIRMED | gold years `[2021,2022,2023,2024,2025]`; `BIRTHS2020` absent from gold |
| C3 | docstring | Detail levels are state (`SUMLEV 040`) and county (`SUMLEV 050`) only; `district_code`/`tract_geoid` are NULL everywhere | SUMLEV scan + null checks | CONFIRMED | Georgia SUMLEV distinct `['040','050']`; district/tract NULL on all 800 rows |
| C4 | docstring | CSV read with `infer_schema_length=0` (all Utf8) and `utf8-lossy` encoding | Read code + verify zero-padded FIPS survive | CONFIRMED | transform calls `read_bronze_file(..., infer_schema_length=0, encoding="utf8-lossy")`; sample `county_fips` like `13001` preserves leading zero |
| C5 | docstring | Metric casts use `strict=True` so non-numeric cells hard-fail | Code audit + bronze numeric scan | CONFIRMED | `BIRTHS{Y}`, `POPESTIMATE{Y}`, `RBIRTH{Y}` casts all use `strict=True`; bronze values are all numeric |
| C6 | docstring/contract | `birth_rate_per_1k` is key metric; `num_births` is numerator; `avg_population` is denominator | Contract custom properties | CONFIRMED | contract `key_metric: birth_rate_per_1k`; `num_births metric_component: numerator`; `avg_population metric_component: denominator` |
| C7 | docstring | `avg_population` = mean of `POPESTIMATE{Y-1}` and `POPESTIMATE{Y}`; rate reproduces from count/avg to ~5e-9 | R3 + R5 | CONFIRMED | derived avg sums match gold exactly; max rate error 5.44e-09 |
| C8 | docstring | No §4b mask; births are non-negative counts (12–12,501); rates 4.46–21.88; county sums equal state row | P3 + R3 + metric stats | CONFIRMED | no markers/negatives; min births=12, max=126,446; min rate=4.46, max=21.88; state/county sums match |
| C9 | docstring | No categorical columns; no `record_categorical` calls | Gold schema + manifest `categorical_mappings` | CONFIRMED | `categorical_mappings` is `{}`; no enum columns in gold |
| C10 | docstring/contract | Dedup tie-break is a documented no-op; one row per natural key | P1 | CONFIRMED | 0 duplicate grain tuples |
| C11 | manifest | `files_processed`: one file, 3,195 bronze rows, 99 bronze columns | P5 | CONFIRMED | bronze CSV has 3,195 rows and 99 columns; manifest column list matches exactly |
| C12 | manifest | `row_counts`: total_bronze=800, total_gold=800, total_filtered=0, years_processed=5 | P5 + R1 | CONFIRMED | gold has 800 rows; 5 distinct years |
| C13 | manifest | `by_year`: bronze=160, gold=160, filtered=0, expansion_factor=1.0 for 2021–2025 | R1 | CONFIRMED | 160 Georgia bronze rows × 1.0 = 160 gold rows per year |
| C14 | manifest | `metric_stats` min/max/mean for `num_births`, `avg_population`, `birth_rate_per_1k` | Recompute from gold | CONFIRMED | recomputed stats match manifest to declared precision |
| C15 | manifest note | Georgia filter: state_fips=13, national_rows=3,195, georgia_rows=160, dropped=3,035 | Bronze filter | CONFIRMED | `STATE == '13'` yields 160 rows; 3,035 other-state rows dropped |
| C16 | manifest note | Dropped partial-period `BIRTHS2020`; Georgia state-row value 29,838 | Read bronze state row | CONFIRMED | `BIRTHS2020` on Georgia state row = 29,838 |
| C17 | manifest note | County sums equal state row for births and avg_population every year | R5 | CONFIRMED | per-year `match: true` in manifest; recomputed sums equal |
| C18 | contract | Schema types/nullability match in-code declarations | Validation `data_types` + gold dtypes | CONFIRMED | validation data_types pass; dtypes match contract |
| C19 | contract/quality | All authored quality SQL checks pass | Validation `contract_quality_sql` | CONFIRMED | 11/11 quality checks pass |
| C20 | contract | `year_range` 2021–2025, no year gaps | Gold distinct years | CONFIRMED | `available_years: [2021,2022,2023,2024,2025]`; `year_gaps: []` |
| C21 | bronze-data-structure | Shared source file is `co-est2025-alldata.csv`, 99 columns, 160 Georgia rows, 2020 partial dropped | P5 + file read | CONFIRMED | matches bronze CSV exactly |
| C22 | bronze-data-structure | Rate denominator is mean of bracketing `POPESTIMATE` values; `RBIRTH` reproduces | R5 | CONFIRMED | max reproduction error 5.44e-09 |
| C23 | bronze-data-structure | No suppression markers; all values numeric | P3 | CONFIRMED | zero marker survivors; zero numeric sentinels |

## Code Findings

No claims were refuted. The implementation was audited for silent-failure
constructs; all are verified safe given the actual bronze input:

- **`utf8-lossy` encoding**: Could in theory mangle non-ASCII names. The only
  non-ASCII byte in the national file belongs to Doña Ana County, New Mexico,
  which is dropped by the Georgia filter before any value is used.
  **Verified safe.**

- **`strict=True` metric casts** on `BIRTHS`, `POPESTIMATE`, and `RBIRTH`:
  Any non-numeric cell would raise rather than silently NULL. Bronze cells are
  all numeric. **Verified safe.**

- **`pl.when(is_county).then(STATE + COUNTY).otherwise(NULL)` for
  `county_fips`**: The filter ensures `SUMLEV` is either `040` (state, COUNTY
  `000`) or `050` (county, COUNTY != `000`). Georgia rows contain no other
  `SUMLEV`. **Verified safe.**

- **`pl.lit(None, dtype=pl.Utf8)` for `district_code`/`tract_geoid`**:
  Explicit NULL constants for columns the source does not publish.
  **Verified safe.**

- **`deduplicate_by_levels(..., sort_col="num_births")`**: Grain uniqueness
  probe shows zero duplicates; the documented no-op is genuine.
  **Verified safe.**

- **`null_aggregate_geography` with census domain rules**: Validation
  `geography_nulling` passes for both `states` and `counties`; state rows have
  NULL `county_fips`, county rows retain it. **Verified safe.**

No `coalesce`, `fill_null`, `fill_nan`, `replace_strict` with a default,
inner joins, or hazardous rename maps are used in this transform.

## Notes

- `schema_hash`: `96b6d091efcc8c7355d007db3a4c34721e2a3f2bd3e9dccecf7565d0c845c041`
- Validation: 22 pass / 0 fail / 0 warning (`contract_quality_sql`: 11/11 pass)
- Transform, manifest, and validation are fresh (`transform.py` mtime ≤
  `generated_at`; validation timestamp ≥ `generated_at`).
- `read_loss`: 0 events.
- This review did not read `data-review-claude.md` or
  `data-review-codex.md` before the claim register and probes were finalized.
