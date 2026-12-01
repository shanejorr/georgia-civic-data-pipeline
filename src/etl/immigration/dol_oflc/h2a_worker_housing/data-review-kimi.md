# Data Review: immigration / dol_oflc / h2a_worker_housing

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0
**Blocker**: none

## Summary

Independent recomputation of FY2020 (older form) and FY2026 (copied-county addendum) from the shared bronze exactly reproduces the manifest's pinned state totals, and every universal probe passes. The county reconciliation gaps, the 159-county complete grid, and the FY2026 per-job-order county copy are all confirmed by fresh queries. No claim survived refutation; no required fixes.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips]` holds; no duplicate grain tuples.
```
grain: ['year', 'county_fips']
UNIQUE — grain holds
total rows: 1120
years: [2020, 2021, 2022, 2023, 2024, 2025, 2026]
```

**P2 — Vocabulary anti-joins.** The only categorical recorded is `case_status_filter`; all 6 bronze raw status values are mapped to `kept`/`dropped` with `unmapped_count: 0`. Gold has no string categorical columns, so no enum anti-join applies.

**P3 — Marker and sentinel scan.** No suppression markers survive in gold string columns.
```
marker scan complete
```

**P4 — Reverse column lineage.** Every gold column traces to documented bronze/derivation:
- `year` → filename token / `DECISION_DATE` fiscal year.
- `county_fips` → `HOUSING_COUNTY` / `PHYSICAL_LOCATION_COUNTY` (with certain-only ZIP override, ZIP fallback, or NULL for unplaced).
- `num_housing_beds` → `TOTAL_OCCUPANCY`.
- `num_housing_units` → `TOTAL_UNITS`.
- `num_housing_sites` → row count of kept sites.
- `num_applications` → distinct `CASE_NUMBER` of kept sites.
- `detail_level` → emitted by `export_to_parquet` then dropped from parquet.

**P5 — Ledger anchors.** Manifest totals match actual parquet.
```
manifest total_gold: 1120
actual parquet rows: 1120
manifest years_processed: 7
actual distinct years: 7
MATCH
```
Every year has exactly 1 state row and 159 county rows with 159 distinct counties.

## Shadow Recomputation

**R1 — Row ledger / state totals.** Recomputed from raw bronze for the boundary years FY2020 and FY2026 using fresh polars code (only the shared `read_oflc_workbook` reader) with column projection and Georgia filters pushed down.

FY2020:
```
2020 main GA sites: 400 addendum GA sites: 580 orphans: 0 null capacity: 0
2020 kept sites: 945 beds: 40036 units: 4189 apps: 375
```
Matches manifest / contract: `945 sites / 40,036 beds / 4,189 units / 375 applications`.

FY2026:
```
2026 main GA sites: 751 addendum GA sites: 875 orphans: 0 null capacity: 0
2026 kept sites: 1593 beds: 62105 units: 7265 apps: 739
```
Matches manifest / contract: `1,593 sites / 62,105 beds / 7,265 units / 739 applications`.

**R2 — Category tally.** Only `case_status_filter` is mapped; bronze raw values are exactly the 6 values in the manifest, all mapped, no orphans.

**R3 — Metric totals.** State totals from gold parquet exactly match the manifest pins for all years:
```
┌──────┬──────────────────┬───────────────────┬───────────────────┬──────────────────┐
│ year ┆ num_housing_beds ┆ num_housing_units ┆ num_housing_sites ┆ num_applications │
├──────┼──────────────────┼───────────────────┼───────────────────┼──────────────────┤
│ 2020 ┆ 40036            ┆ 4189              ┆ 945               ┆ 375              │
│ 2021 ┆ 50206            ┆ 5849              ┆ 1321              ┆ 521              │
│ 2022 ┆ 51931            ┆ 5549              ┆ 1380              ┆ 609              │
│ 2023 ┆ 54493            ┆ 5897              ┆ 1472              ┆ 701              │
│ 2024 ┆ 66485            ┆ 7552              ┆ 1805              ┆ 827              │
│ 2025 ┆ 71648            ┆ 8166              ┆ 1866              ┆ 851              │
│ 2026 ┆ 62105            ┆ 7265              ┆ 1593              ┆ 739              │
└──────┴──────────────────┴───────────────────┴───────────────────┴──────────────────┘
```

**R4 — County reconciliation.** State row minus county-row sums matches the documented unplaced sites:
```
┌──────┬──────────┬───────────┬───────────┐
│ year ┆ beds_gap ┆ units_gap ┆ sites_gap │
├──────┼──────────┼───────────┼───────────┤
│ 2020 ┆ 0        ┆ 0         ┆ 0         │
│ 2021 ┆ 0        ┆ 0         ┆ 0         │
│ 2022 ┆ 15       ┆ 1         ┆ 1         │
│ 2023 ┆ 0        ┆ 0         ┆ 0         │
│ 2024 ┆ 0        ┆ 0         ┆ 0         │
│ 2025 ┆ 304      ┆ 39        ┆ 8         │
│ 2026 ┆ 216      ┆ 11        ┆ 11        │
└──────┴──────────┴───────────┴───────────┘
```
Matches contract quality check `county_rows_reconcile_to_state_rows`.

**R5 — FY2026 copied-county defect.** Independent measurement of the FY2026 Addendum B workbook confirms the per-job-order county copy:
```
{'job_orders_with_3plus_zips_in_a_state': 775, 'single_county': 774, 'share': 0.9987, 'county_is_per_job_order': True}
```
Matches manifest `addendum_county_per_job_order.2026.share = 0.9987`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Measure family is ONE topic: worker housing capacity listed on certified H-2A job orders, distinct from certified positions. | Domain review of structure doc family assessment + R1 totals | CONFIRMED | Structure doc verdict "SINGLE TOPIC" and R1 reproduces housing totals independent of position counts. |
| C2 | docstring / contract | `year` is the federal fiscal year of the final determination (`DECISION_DATE`), not calendar year. | R1 reads FY2020/FY2026 files and aggregates by file token; manifest state totals pin these years. | CONFIRMED | FY2020 main=14,063 rows; FY2026 main=20,638 rows; totals land in 2020/2026 state rows. |
| C3 | docstring / contract | FY2026 is partial (Q3 only) and will be replaced. | Contract `limitations` + manifest `files_processed` lists FY2026 Q3 file. | CONFIRMED | File `H-2A_Disclosure_Data_FY2026_Q3.xlsx`, manifest `bronze_rows: 20638`. |
| C4 | docstring | Gold has one state row per year (`county_fips` NULL) and county rows on complete 159-county grid. | P5 + county-row probe | CONFIRMED | 1 state row and 159 county rows per year; 159 distinct counties each year. |
| C5 | docstring / contract | Only `certified` and `partially_certified` job orders are kept; withdrawn/denied sites are dropped. | R1 joins sites to main-file `case_status`; manifest categorical mapping | CONFIRMED | `case_status_filter` maps 6 raw values to kept/dropped; dropped counts recorded (e.g. FY2020 35 sites / 1,264 beds). |
| C6 | docstring | Georgia membership is by housing state field: main `HOUSING_STATE == 'GA'`, addendum `PHYSICAL_LOCATION_STATE == 'GEORGIA'`. | R1 applies exact filters and matches manifest site counts. | CONFIRMED | FY2020 main GA=400, addendum GA=580; FY2026 main GA=751, addendum GA=875. |
| C7 | docstring | Every addendum row joins to its year's main file on `CASE_NUMBER`; zero orphans. | R1 anti-join per year | CONFIRMED | `orphans: 0` for both FY2020 and FY2026. |
| C8 | docstring / contract | `num_housing_beds` = sum of `TOTAL_OCCUPANCY`; `num_housing_units` = sum of `TOTAL_UNITS`; no blank/fractional/negative values on Georgia sites. | R1 parses capacities and sums; null capacity count = 0. | CONFIRMED | FY2020 beds=40036, units=4189; FY2026 beds=62105, units=7265; `null capacity: 0`. |
| C9 | docstring | `TOTAL_HOUSING_RECORDS` is not used because it is inconsistent with its definition. | Structure doc finding 6 + manifest notes; no gold column for it. | CONFIRMED | No `total_housing_records` or related column in gold; contract classification lists it as `not_in_gold`. |
| C10 | docstring / contract | DOL county is corrected only by the certain-only ZIP+city rule; otherwise kept or ZIP fallback; never hand-mapped. | R4 gaps match documented unplaced counts; manifest `reclassified` records overrides per year. | CONFIRMED | FY2022 1 unplaced site; FY2025 8; FY2026 11; overrides: FY2020 5, FY2021 18, ..., FY2026 4. |
| C11 | docstring | FY2026 Q3 Addendum B gives one county per job order, copied to every site, so those counties are treated as blank. | R5 independent measurement | CONFIRMED | `share: 0.9987`, `county_is_per_job_order: true`. |
| C12 | docstring / contract | `num_applications` is NOT additive across counties; a job order with sites in multiple counties counts in each. | P5 county sums vs state row | CONFIRMED | County sums of applications exceed state rows (e.g. FY2025 county sum=1,024 vs state=851). |
| C13 | contract | No suppression; `zero_is_real: true`; empty cells are real zeros. | P3 marker scan + contract `null_semantics` + validation passed | CONFIRMED | `suppressed_to_null: false`, `zero_is_real: true`; no suppression markers found. |
| C14 | contract | `num_housing_beds` is the key metric; units, sites, applications are same-event count metrics. | Contract `key_metric` property + validation | CONFIRMED | `key_metric: num_housing_beds`; all metrics have `unit: count`. |
| C15 | contract | Quality SQL checks pin state totals, county reconciliation, grid completeness, metrics non-null, and value invariants. | Validation report + P5 | CONFIRMED | All 13 contract quality checks pass; `passed: true`. |
| C16 | manifest | 14 files processed: 7 main disclosure + 7 Addendum B Housing workbooks, FY2020–FY2026 Q3. | `files_processed` list + bronze structure doc | CONFIRMED | 14 entries covering years 2020–2026 with correct eras. |
| C17 | manifest | `read_loss` is zero events. | Precondition check | CONFIRMED | `read_loss: 0 events, 0 unacknowledged`. |
| C18 | manifest / validation | Validation passed fresh after transform. | Precondition check | CONFIRMED | `validation pass: True`; manifest `generated_at: 2026-09-26T04:35:52.961836+00:00`, validation timestamp `2026-09-26T04:35:53.855165+00:00`; `FRESH`. |

## Code Findings

Targeted audit of `src/etl/immigration/dol_oflc/h2a_worker_housing/transform.py` for silent-failure constructs:

- `replace_strict(...)` for status mapping (line ~471) and numeric parsing (via `parse_number_expr`, line ~984) have no `default=` fallback; a new raw status or unparseable number raises and stops the run. Verified safe.
- `fill_null` appears in `_housing_records_facts` (line ~853) only to treat missing addendum counts as 0, which is semantically correct. Verified safe.
- Join of addendum sites to main-file `apps` uses `how='left'` (line ~944); R1 confirms 0 orphans, so the left join cannot silently drop Georgia sites. Verified safe.
- `blank_reason_expr` returns `None` for counties that are actually used (line ~1207); the subsequent `add_georgia_county_fips` raises on any unresolved used county name. Verified safe.
- Deduplication tie-break (lines ~537–546) sorts by decision/received date and projected columns, then keeps `first`; manifest confirms no duplicated case lists Georgia housing, so the tie-break cannot move Georgia totals. Verified safe.

No construct was found whose dangerous input exists in bronze and whose effect is unclaimed.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `5808dea8a31ed862d2ec6974d0524ab5d6e7bd8bd171243f19eb3b7cc96bb632`.
- Validation: 22 pass / 0 fail / 0 warning.
- This review read the shared bronze directly for only FY2020 and FY2026 as the highest-risk boundary years; the remaining years are covered by the manifest pins and the passing contract quality SQL checks.
- No prior `data-review-claude.md`, `data-review-codex.md`, or `data-review-kimi.md` was read before the claim register and probes were finalized.
