# Data Review: people_living_with_hiv

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 0

## Summary

All 22 falsifiable claims about the `people_living_with_hiv` transform and gold output survived independent probes. Shadow recomputation against the shared bronze reader (`src/etl/health/dph/_hiv.py`) and against the gold Parquet confirm the documented row counts, the <12 rate rule, the Webster 2020 pin, the Asian/Pacific-Islander era split, the race-group accounting, and the state-rate recalculation. No silent-failure constructs were found in the transform.

## Universal Probes

- **P1 — Grain uniqueness**: `year + county_fips + tract_geoid + demographic` is unique across 1,005 gold rows (`DUPLICATES: 0`).
- **P2 — Vocabulary anti-joins**: `demographic` values are exactly the 10 contract enum values; no bronze county name was unmapped; no enum value is fabricated in gold.
- **P3 — Marker and sentinel scan**: No suppression markers (`<5`, `-`, `--`, `---`, `*`, `TFS`, `N/A`, etc.) survive in gold string columns.
- **P4 — Reverse column lineage**: Gold columns `year`, `county_fips`, `demographic`, `num_people_with_hiv`, and `people_with_hiv_per_100k` all trace to the bronze county/state tables or filename-derived year. The bronze columns classified `fact_key` / `fact_metric` for this topic either land in gold or are documented as left out (district rows, other state breakdowns, diagnoses measures).
- **P5 — Ledger anchors**: Manifest `total_gold = 1005` matches actual; manifest `years_processed = 6` matches distinct gold years; per-year row counts match: 2019–2021 = 167, 2022–2024 = 168.

## Shadow Recomputation

- **R1 — Row ledger**: Independent bronze read of the 2024 and 2019 county tables yields 159 county rows each; after mapping to FIPS, counts match gold exactly except for the documented rate-rule NULLs (2019: 6 counties with counts 5–11 had bronze rates that are NULL in gold). Censored `<5` cells are NULL in both bronze parsed output and gold. Manifest expansion factors and filtered-row reasons align.
- **R2 — Category tally**: `demographic` bronze values all map to canonical codes with `unmapped_count = 0`. County names all map to Georgia FIPS with `unmapped_count = 0`.
- **R3 — Metric totals**:
  - Race groups + `race_unknown` sum exactly to the Georgia count every year (diff = 0 for 2019–2024).
  - County counts sum to less than the state count each year (gap 837–1,238), matching the manifest.
  - Rate rule holds: 0 rows with a non-NULL rate on a count between 1 and 11; 0 rows with NULL count but non-NULL rate.
  - Webster County 2020 count is 3 with NULL rate, as documented.
- **R4 — Extremes reachability**: Gold min/max per metric and year match the manifest exactly (`num_people_with_hiv` min 3–8, max 58,594–66,898; `people_with_hiv_per_100k` min 52.8–64.7, max 1,827.5–3,166.5).
- **R5 — Aggregate reconciliation**: State PWH rate recalculation from the report's own Georgia population reproduces the manifest rates exactly for 2019–2022 (551.9, 559.7, 569.6, 586.3) and matches DPH's printed 2023–2024 rates (591.1, 598.3).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | 167 rows/year 2019–2021, 168 rows/year 2022–2024, 1,005 total | P5 | CONFIRMED | actual per-year counts: 167, 167, 167, 168, 168, 168; total = 1005 |
| C2 | docstring | County rows come from the county table; `<5` → NULL count and rate; `-`/`--`/`---` → NULL rate | R1, P3 | CONFIRMED | bronze→gold county comparison matches; no marker survivors |
| C3 | docstring | Webster County 2020 count of 3 is kept as published; its rate is NULLed | R3 | CONFIRMED | gold shows `num_people_with_hiv = 3`, `people_with_hiv_per_100k = null` for 2020 FIPS 13307 |
| C4 | docstring | One rate rule: rates on counts < 12 are NULLed for all years (20 cells) | R3 | CONFIRMED | 0 rate-rule violations; 2019 had 6 counties with bronze rates on counts 5–11 that are NULL in gold |
| C5 | docstring | Georgia row count from state PWH table; 2023–2024 rate printed, 2019–2022 rate = count × 100,000 / report population | R5 | CONFIRMED | recalculated rates match manifest and printed 2023/2024 rates exactly |
| C6 | docstring | Race rows are statewide only on `demographic` FK | C7 probe | CONFIRMED | 0 rows with `county_fips IS NOT NULL` and `demographic != 'all'` |
| C7 | docstring | 2019–2021 combine Asian + PI as `asian_pacific_islander`; 2022–2024 split as `asian` + `pacific_islander`; never both | C4 probe | CONFIRMED | `asian_pacific_islander` rows in 2019–2021 only; `asian`/`pacific_islander` rows in 2022–2024 only |
| C8 | docstring | `race_unknown` = Georgia count minus race groups | R3 | CONFIRMED | race-group sums equal Georgia count every year (diff = 0) |
| C9 | docstring | District rows left out (no geography key) | manifest row_counts | CONFIRMED | 108 district rows filtered with reason `district_rows_no_geography_key` |
| C10 | manifest | 6 files processed, 2019–2024 | P5 | CONFIRMED | 6 distinct years in gold; filenames match manifest |
| C11 | manifest | Total bronze 1,109; total gold 1,005; filtered 104 | P5, R1 | CONFIRMED | actual gold = 1005; filtered reasons sum to 110 explicit (district + Georgia-total duplicates) |
| C12 | manifest | `county_fips` mapping: 159 counties, unmapped_count = 0 | P2, R1 | CONFIRMED | all bronze county names map to 13001–13321; no unmapped values |
| C13 | manifest | `demographic` mapping: all bronze race labels map, unmapped_count = 0 | P2 | CONFIRMED | bronze race labels all in `map_used`; gold values subset of contract enum |
| C14 | manifest | Metric stats (min/max/mean/null counts) per year | R4 | CONFIRMED | gold min/max match manifest for both metrics all years |
| C15 | manifest | 20 rates masked for being on counts 3–11 under the <12 rule | R3 | CONFIRMED | no rates on counts 1–11; Webster 2020 rate is NULL; counts stay |
| C16 | manifest | Population tables printed totals and `total_minus_groups` | R5 | CONFIRMED | state-rate recalculation uses reported totals; 2019–2022 groups do not sum to total (200k–226k gap) |
| C17 | manifest | Race rows per year with counts and computed rates | R3, R5 | CONFIRMED | race sums reconcile; multiracial and race_unknown rates NULL as documented |
| C18 | contract | Grain = `year + county_fips + tract_geoid + demographic` | P1 | CONFIRMED | 1005 rows, 0 duplicates |
| C19 | contract | `demographic` enum = 10 values, `has_total = true`, total = `all` | P2 | CONFIRMED | gold values exactly contract enum |
| C20 | contract | `people_with_hiv_per_100k` is key metric; `num_people_with_hiv` is `metric_component` numerator | contract read | CONFIRMED | contract custom properties match |
| C21 | contract | `null_semantics.zero_is_real = true`; suppressed counts become NULL | R3 | CONFIRMED | only count 1–4 in gold is Webster 2020 = 3 (pinned); otherwise counts are 0 or ≥5 |
| C22 | contract | Quality SQL checks pass (159 counties + Georgia, race sums, rate rule, etc.) | validation.json | CONFIRMED | `_validation.json` `"passed": true` |

## Code Findings

No refuted claims. Silent-failure construct audit:

- Searched for `strict=False`, `coalesce`, `fill_null`, `fill_nan`, `replace_strict(..., default=...)`, join `how=`, and `pl.lit(None)` fallbacks. Found only three `pl.concat` calls (`how="vertical"` at lines 1077 and 1087; `how="diagonal"` at line 1110). The diagonal concat combines county and state DataFrames with identical projected columns, so no silent NULL introduction occurs.
- No casts with default fallbacks. Race mapping and county-name mapping use explicit dictionaries with asserted unmapped detection.
- The transform stops on unexpected uncensored 1–4 counts (`check_unexpected_uncensored`), unexpected district differences, and unexpected state/county total mismatches, so anomalous bronze input is surfaced rather than silently coerced.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `f21014e7f1f61edb232191d10d3a60fb7bfa289bcea6e0d7a9f3951a98c9527d`
- `_validation.json`: `"passed": true`, timestamp 2026-10-28T12:10:02.416967+00:00, generated after the manifest.
- Bronze is shared at `data/bronze/health/dph/hiv_surveillance/`; the independent county-table probe used the shared `src/etl/health/dph/_hiv.py` bronze reader, not `transform.py`.
- All gold probes used `pl.scan_parquet` with filter predicates pushed down to the Parquet reader.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before the claim register and probes were final.
