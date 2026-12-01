# Data Review: naturalizations

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 0 unverifiable of 32 registered
**Must-fix count**: 0

## Summary

The `naturalizations` transform's claims about source scope, gold shape, fiscal-year totals, and FY2024 country/region breakdowns all survived independent recomputation from the raw OHSS workbook. Grain uniqueness, vocabulary, marker survival, column lineage, and ledger anchors were checked set-wise; the shadow recomputation reproduced every served FY2024 value exactly and confirmed the published Table 23 totals for FY2015–FY2024. No data inaccuracies or silent-failure hazards were found.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed natural key (`year`, `county_fips`, `country_of_birth`, `region_of_birth`) over gold parquet:
```
grain: ['year', 'county_fips', 'country_of_birth', 'region_of_birth']
UNIQUE — grain holds
```

**P2 — Vocabulary anti-joins.**
```
country_of_birth gold outside enum: 0 []
region_of_birth gold outside enum: 0 []
country_of_birth bronze seen outside map keys: 0 []
region_of_birth bronze seen outside map keys: 0 []
country_of_birth enum never produced: 1 ['all']   # expected total value
region_of_birth enum never produced: 1 ['all']    # expected total value
```

**P3 — Marker and sentinel scan.** Scanned gold string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', '-', 'D', 'X']`:
```
scan complete
null counts: {'year': 0, 'county_fips': 45, 'country_of_birth': 0, 'region_of_birth': 0, 'num_naturalizations': 0}
```
No marker survivors; `county_fips` is NULL on all 45 rows as expected.

**P4 — Reverse column lineage.**
```
gold columns: ['country_of_birth', 'county_fips', 'num_naturalizations', 'region_of_birth', 'year']
bronze columns from manifest: ['Georgia', 'Region and country of birth', 'State or territory of residence', 'Total']
untraceable gold columns: []
```
Every gold column traces to a bronze column, year metadata, or a documented constant derivation (`county_fips = NULL`, axes set to `'all'`).

**P5 — Ledger anchors.**
```
actual gold rows: 45
manifest total_gold: 45
actual years: [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
manifest years_processed: 10
manifest by_year keys: [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
```

## Shadow Recomputation

Independent recompute used `openpyxl` to read the raw workbook and the shared `src/etl/immigration/dhs_ohss/_countries.py` vocabulary to map bronze country labels to served values.

**R1 — Row ledger.**
- `Table 23`: 63 non-empty sheet rows (1 header + 56 data rows + footnotes/source), matching the manifest's `bronze_rows`.
- `NATZSuppTable1`: 187 non-empty sheet rows, matching the manifest's `bronze_rows`.
- Data rows per sheet: Table 23 = 56 (manifest `data_rows: 56`); Supplemental country block = 168 (manifest `georgia_country_rows: 168`); region block = 7 (manifest `georgia_region_rows: 7`).
- Per-year bronze accounting matches: 2015–2023 = 56 Table-23 rows each; 2024 = 56 (Table 23) + 177 (Supplemental value rows) = 233. Total = 737, matching `row_counts.total_bronze`.

**R2 — Category tally.**
- Bronze country labels (168 distinct) all map to served values; `unmapped_count = 0`. Served breakdown: 26 named countries + `other` + `unknown` = 28 values.
- Bronze region labels (7 distinct) all map to served values; `unmapped_count = 0`.
- `country_of_birth='all'` and `region_of_birth='all'` are the only enum values not produced in FY2024 breakdown rows, which is expected because they are total rows.

**R3 — Metric totals.**
- Table 23 Georgia totals FY2015–FY2024 recomputed from raw cells match gold exactly:
```
2015 gold: 20790 bronze: 20790 match: True
2016 gold: 18870 bronze: 18870 match: True
2017 gold: 16460 bronze: 16460 match: True
2018 gold: 16590 bronze: 16590 match: True
2019 gold: 25860 bronze: 25860 match: True
2020 gold: 18690 bronze: 18690 match: True
2021 gold: 16480 bronze: 16480 match: True
2022 gold: 28440 bronze: 28440 match: True
2023 gold: 20900 bronze: 20900 match: True
2024 gold: 24790 bronze: 24790 match: True
```
- FY2024 country breakdown recomputed sums match gold for all 28 served values (excerpt; all 28 matched):
```
india gold: 2520 recomputed: 2520 match: True
mexico gold: 2500 recomputed: 2500 match: True
vietnam gold: 1690 recomputed: 1690 match: True
other gold: 6290 recomputed: 6290 match: True
unknown gold: 290 recomputed: 290 match: True
```
- FY2024 region breakdown recomputed sums match gold:
```
africa gold: 3740 recomputed: 3740 match: True
asia gold: 9290 recomputed: 9290 match: True
...
unknown gold: 290 recomputed: 290 match: True
```
- Recomputed country sum = 24,820 vs published total 24,790 (gap 30, within rounding tolerance 845). Region sum = 24,790, exact.

**R4 — Extremes reachability.**
- Gold `num_naturalizations` min = 70, max = 28,440. Bronze global max = 818,570 (U.S. total, filtered as not Georgia). Georgia bronze max = 28,440 (FY2022 all/all), present in gold. Georgia bronze min among non-zero cells = 70 (`All other countries2` residual), present in gold as `other` bucket component. Twenty-one country cells are 0 in bronze; these are preserved in gold (within `other` or as named-country 0 rows).

**R5 — Aggregate reconciliation.**
- `other` bucket recomputed as the sum of 141 rounded OHSS country cells = 6,290, matching gold.
- `other` zero-cell count = 21, matching manifest.
- Country of Georgia (the country) = 20 naturalizations, correctly routed to `other`.
- National totals cross-check: Table 23 FY2024 U.S. total = 818,570; Supplemental Table 1 national total = 818,570. Match.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | The source is the DHS OHSS Yearbook 2024 Naturalizations workbook; only `Table 23` and `NATZSuppTable1` are read. | Sheet-name inventory vs workbook | CONFIRMED | Workbook has 9 sheets; in-scope `['Table 23', 'NATZSuppTable1']`; 7 out-of-scope sheets match manifest `sheets_not_read`. |
| C2 | docstring | Measure family is one (`num_naturalizations` is the sole key metric). | Schema inspection + shadow recompute | CONFIRMED | Contract declares one `key_metric`; gold has one metric column; no second event family present. |
| C3 | docstring | Gold grain is `year × county_fips × country_of_birth × region_of_birth`. | Contract + P1 | CONFIRMED | Grain columns match contract; no duplicate grain tuples. |
| C4 | docstring | FY2015–FY2023 emit one row per year with `country_of_birth = region_of_birth = 'all'`. | Gold row count by year | CONFIRMED | 2015–2023 each have exactly 1 row; all are `all/all`. |
| C5 | docstring | FY2024 emits 28 served `country_of_birth` values with `region_of_birth = 'all'`. | R3 country breakdown | CONFIRMED | 28 country rows in gold; all sums match independent recompute. |
| C6 | docstring | FY2024 emits 7 OHSS regions with `country_of_birth = 'all'`. | R3 region breakdown | CONFIRMED | 7 region rows in gold; all sums match independent recompute. |
| C7 | docstring | Total gold rows = 45 (10 all/all + 28 country + 7 region). | P5 | CONFIRMED | Actual gold rows = 45; manifest `total_gold` = 45. |
| C8 | docstring | Georgia is Table 23's `Georgia` row and Supplemental Table 1's `Georgia` column; the country `Georgia` is served as `other`. | Openpyxl row/column lookup + mapping | CONFIRMED | Georgia is row 18 in Table 23 and column index 12 in Supplemental; country `Georgia` GA value = 20 maps to `other`. |
| C9 | docstring | Non-Georgia states/territories and the two Supplemental `Total` rows are dropped. | Row ledger + filtered reasons | CONFIRMED | 550 Table-23 non-Georgia drops (55/yr × 10) + 2 Supplemental Total drops = 552, matching manifest. |
| C10 | docstring | `region_of_birth` is added because the country vocabulary cannot rebuild it; axes are never crossed. | P2 + gold filter | CONFIRMED | No row has both axes non-`all`; region sum = country-block total. |
| C11 | docstring | `country_of_birth` uses shared `_countries.py`; 26 labels map to served countries, `Unknown` → `unknown`, 141 → `other`; fails closed. | R2 + R3 | CONFIRMED | 168 bronze labels all mapped; 26 served + unknown + other; `other` = 141 cells. |
| C12 | docstring | `region_of_birth` uses strict `REGION_OF_BIRTH_MAP`. | R2 + R3 | CONFIRMED | 7 bronze region labels all mapped; no unmapped values. |
| C13 | docstring | OHSS rounds to nearest 10; `zero_is_real=False`; no values are NULL. | P3 + value parity check | CONFIRMED | All 560 Table 23 value cells and 10,089 Supplemental value cells are multiples of 10; gold has 0 NULL counts. |
| C14 | docstring | The `all` value is always OHSS's published Table 23 total, never a recomputed sum. | R3 all/all comparison | CONFIRMED | All 10 all/all values match Table 23 Georgia row exactly. |
| C15 | docstring | FY2024 country rows sum to 24,820 vs published 24,790; gap within rounding tolerance. | R3 | CONFIRMED | Recomputed country sum = 24,820; total = 24,790; gap = 30 ≤ 845 tolerance. |
| C16 | docstring | `other` row is the sum of 141 rounded OHSS cells. | R5 | CONFIRMED | `other` = 6,290 from 141 cells; 21 zero cells. |
| C17 | docstring | FY2024 region rows sum exactly to the published total (24,790). | R3 | CONFIRMED | Recomputed region sum = 24,790. |
| C18 | docstring | Headers are located by column-A text; Table 23 title spans FY2015–FY2024; Supplemental title is FY2024. | Openpyxl title extraction | CONFIRMED | Table 23 title: "FISCAL YEARS 2015 TO 2024"; Supplemental title: "FISCAL YEAR 2024". |
| C19 | docstring | Pinned parse assertions: 56 Table 23 data rows, 10,089 Supplemental value cells, national total 818,570, top-15 countries. | Openpyxl counts + R3 | CONFIRMED | 56 data labels; 10,089 numeric cells; national total = 818,570; top 15 values match expected. |
| C20 | docstring | Each sheet's parsed row count is reconciled to openpyxl's non-blank row count. | Openpyxl non-empty counts | CONFIRMED | Table 23 non-empty = 63 (manifest 63); Supplemental non-empty = 187 (manifest 187). |
| C21 | docstring | Dedup tie-break ranks Table 23 highest and must remove nothing. | `assert_no_natural_key_collisions` + manifest | CONFIRMED | Validation passed; no key collisions; manifest shows 0 unexpected dedup. |
| C22 | docstring | §4b: no masks; every value is a non-negative published count. | Value scan | CONFIRMED | No negative values; min gold value = 70; all bronze cells non-negative. |
| C23 | contract | `year_range` is 2015–2024. | P5 | CONFIRMED | Gold years = [2015, …, 2024]. |
| C24 | contract | `county_fips` is always NULL. | P3 + quality check | CONFIRMED | 45 NULLs; contract quality check `county_fips_always_null` passed. |
| C25 | contract | `country_of_birth` enum has 29 values; `region_of_birth` enum has 8 values. | P2 + contract | CONFIRMED | Enum sizes match; gold produces all breakdown values except `all`. |
| C26 | contract | `num_naturalizations` is `unit: count`, key metric, never NULL. | Schema + P3 | CONFIRMED | Column type `int64`, no NULLs, `key_metric: true`. |
| C27 | manifest | `files_processed` raw row counts: Table 23 = 63, Supplemental = 187. | Openpyxl non-empty count | CONFIRMED | Non-empty rows match exactly. |
| C28 | manifest | `row_counts.total_bronze` = 737, `total_gold` = 45, `total_filtered` = 692. | P5 + row ledger | CONFIRMED | 737 - 692 = 45; per-year accounting reconciles. |
| C29 | manifest | `country_of_birth_served`: 168 OHSS cells, 28 served rows, `other` = 141 cells sum 6,290, 21 zero cells, Georgia country = 20. | R2 + R3 + R5 | CONFIRMED | All figures match independent recompute. |
| C30 | manifest | `country_rows_vs_total`: country sum 24,820 vs total 24,790; region sum 24,790. | R3 | CONFIRMED | Matches. |
| C31 | manifest/contract | 13 contract quality checks pass. | `_validation.json` | CONFIRMED | `contract_quality_sql`: "All 13 contract quality checks pass"; overall `passed: true`. |
| C32 | contract | Limitations prose: fiscal year, Georgia-only, N-400 aged 18+, rounding, `other` bucket, shared vocabulary, non-crossed axes. | Footnote scan + R3 | CONFIRMED | Source footnote states "Based on N-400 data for persons aged 18 and over" and rounding note; all quantitative claims verified. |

## Code Findings

The implementation was audited for silent-failure constructs after the claim register and probes were complete. No constructs were found whose dangerous input exists in bronze and whose effect is not already captured by a claim or validation check:

- `_to_count` uses `cast(pl.Int64, strict=False)`, which would turn a non-numeric bronze cell into NULL; `assert_rounded_counts` immediately rejects any NULL value cell, so a misread cannot propagate.
- `replace_strict` is used for both country and region mapping with maps built from the observed labels, so an unseen bronze label raises rather than falling back silently.
- Joins and deduplication are not used for data assembly; the three source frames are concatenated after key-collision and source-rank safety checks. `deduplicate_by_levels` is required to remove 0 rows.
- Geography nulling uses the shared `null_aggregate_geography` helper with the domain's `states` rule.
- The transform is heavily assertion-guarded: expected Table 23 values, expected Supplemental values, sheet row-count reconciliation, block contiguity, enum completeness, and multi-cell checks all raise on mismatch.

No Required Fixes arise from the code audit.

## Notes

- `schema_hash`: `e1d4799e39bb4084ba1bd663aba586027dba54c40e3d6d1d940d7a9d5467d0fc`
- Validation: `_validation.json` `passed: true` (20 pass / 0 fail / 0 warning).
- Probe coverage: all quantitative claims were independently recomputed from the raw workbook; no claim relied solely on the transform's own output.
- Independence caveat: the shared `src/etl/immigration/dhs_ohss/_countries.py` module was used as the ground-truth vocabulary (not `transform.py`), which is the intended shared source for both the transform and any independent audit.
