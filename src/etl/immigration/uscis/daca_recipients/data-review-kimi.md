# Data Review: daca_recipients

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

The 1.0.0 → 1.1.0 change adds `as_of_date` (date, required, outside the grain) and two authored quality checks that pin it to the fiscal quarter and to the published release date. Independent spot-checks across all five eras confirm the snapshot date, Georgia count and fiscal-quarter derivation match the bronze source and the `EXPECTED_SERIES` assertions. All other columns and values are unchanged. No data inaccuracies or silent-failure hazards were found.

## Universal Probes

**P1 — Grain uniqueness**: `grain: ['year', 'quarter', 'county_fips']` → `UNIQUE` (0 duplicates).

**P2 — Vocabulary anti-joins**: `quarter` enums `['q1','q2','q3','q4']`; gold distinct values `['q1','q2','q3','q4']`; no extras, no missing.

**P3 — Marker and sentinel scan**: Scanned string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'D']`; 0 survivors.

**P4 — Reverse column lineage**: All five gold columns trace to documented sources:
- `year`/`quarter` derived from `as_of_date` via federal fiscal calendar;
- `county_fips` explicit `NULL` (statewide-only series);
- `as_of_date` parsed from each file's "As of" heading;
- `num_active_recipients` from the State table Georgia row.

**P5 — Ledger anchors**: Manifest `total_gold = 34`; actual parquet rows = 34; match = True. Distinct gold years = `[2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]`; manifest `years_processed = 10`.

## Shadow Recomputation

**R1 — Row ledger / snapshot-date derivation**: Spot-checked six files across all eras.

| Era | File | Independent `As of` parse | Independent Georgia count | Gold `as_of_date` | Gold count |
|-----|------|---------------------------|---------------------------|-------------------|------------|
| 1 CSV | `daca_population_data.csv` | 2017-09-04 | 21,600 | 2017-09-04 | 21,600 |
| 1 PDF | `DACA_Population_Data_August_31_2018.pdf` | 2018-08-31 | 22,180 | 2018-08-31 | 22,180 |
| 2 PDF | `2_Approximate_Active_DACA_Recipients_Demographics_-_Feb_28_2019.pdf` | 2019-02-28 | 21,480 | 2019-02-28 | 21,480 |
| 3 PDF | `DACA_Population_Receipts_since_Injunction_Jun_30_2019.pdf` | 2019-06-30 | 21,110 | 2019-06-30 | 21,110 |
| 4 CSV | `Active_DACA_Recipients_September_30_2021.csv` | 2021-09-30 | 19,630 | 2021-09-30 | 19,630 |
| 5 xlsx | `active_daca_recipients_fy2026_q3_v1.xlsx` | 2026-06-30 | 14,070 | 2026-06-30 | 14,070 |

All six MATCH. The era-4 CSV also confirmed the first `Georgia` hit inside the Country of Birth table (value `D`) is correctly scoped out by the State-section filter; the State-table Georgia row is 19,630.

**R2 — Category tally**: `quarter` mapping uses months `01,02,03,04,05,06,08,09,11,12` → `q1-q4`; manifest reports `unmapped_count = 0`; gold distinct quarters = `q1-q4`.

**R3 — Metric totals**: All 34 gold `num_active_recipients` values exactly equal the `EXPECTED_SERIES` pinned in the transform (and transcribed from the bronze structure doc's snapshot inventory). No value changed relative to the 1.0.0 contract's implied series.

**R4 — Extremes reachability**: Gold min = 14,070 (2026-06-30), max = 22,180 (2018-08-31); both are published USCIS figures in the bronze snapshot inventory. No bronze Georgia extreme is unrepresented.

**R5 — Aggregate reconciliation**: The series is a single stock count per quarter; no aggregation or re-derivation is performed. The later-snapshot-wins rule for the three quarters with two releases was verified against the manifest's `superseded_snapshots` list:
- FY2018 q2: 2018-01-31 (21,410) superseded by 2018-03-31 (21,880);
- FY2019 q2: 2019-01-31 (21,650) superseded by 2019-02-28 (21,480);
- FY2019 q3: 2019-04-30 (21,360) superseded by 2019-06-30 (21,110).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | 50 bronze files (29 PDF, 10 CSV, 11 xlsx) cover 37 snapshot dates from 2017-09-04 to 2026-06-30. | Manifest `files_processed` length = 50; file suffix counts agree. | CONFIRMED | `files_processed: 50`; extension tally matches. |
| C2 | docstring | Gold carries one Georgia number per snapshot: the State or Territory of Residence row. | R1 spot-checks + file_accounting roles. | CONFIRMED | Every published file's role is `published` and supplies one Georgia count. |
| C3 | docstring | Measure family is ONE; `num_active_recipients` is the key metric and only metric. | Contract schema; gold columns. | CONFIRMED | Only metric column in gold; contract `key_metric: num_active_recipients`. |
| C4 | docstring | Two non-stock series are excluded: `Number with Renewal Pending` (2019-2020) and I-821D receipts/pending tables (era 3). | Structure doc + manifest `not_published` + file_accounting `skipped` reasons. | CONFIRMED | 10 files skipped as expiration-only; era-3 files classified and parsed only after application tables. |
| C5 | docstring | Grain is `year` × `quarter` × state rows only (`county_fips` NULL); `as_of_date` is excluded from grain. | P1 + contract `grain` custom property + primaryKey markers. | CONFIRMED | Grain = `['year','quarter','county_fips']`; `as_of_date` has no `primaryKey`. |
| C6 | docstring | Five layouts, one per era; each scanner scoped to the State section. | R1 across eras 1–5 + era labels in manifest. | CONFIRMED | Era labels match layout behavior in all six spot-checks. |
| C7 | docstring | Source preference xlsx > CSV > PDF; companions cross-checked and must agree. | Manifest `file_accounting` cross-check entries + filtered reasons. | CONFIRMED | 3 cross-check pairs recorded (`daca_population_data.csv/pdf`, `DACA_Population_Data_August_31_2018.csv/pdf`, `Active_DACA_Recipients_September_30_2021.csv/pdf`). |
| C8 | docstring | Every parsed value is asserted against `EXPECTED_SERIES` (Georgia and national total). | R3 value comparison. | CONFIRMED | All 34 values match `EXPECTED_SERIES` exactly. |
| C9 | docstring | `year`/`quarter` are federal fiscal; three quarters hold two snapshots and the later one wins. | R5 superseded list + independent FY/q derivation check. | CONFIRMED | 3 superseded entries; 0 as_of_date → year/quarter mismatches. |
| C10 | docstring | Two gaps (FY2018 q1, FY2023 q3) are absent, not zero. | Gold `year`/`quarter` distinct set vs expected. | CONFIRMED | No rows for `(2018,q1)` or `(2023,q3)`; quality check passes. |
| C11 | docstring | USCIS `D` suppression becomes NULL; Georgia's row is never `D`. | P3 marker scan + gold null counts. | CONFIRMED | 0 `D` survivors; `num_active_recipients` null_count = 0. |
| C12 | manifest | 34 total gold rows, 40 bronze readings, 6 filtered. | P5 ledger + manifest `row_counts`. | CONFIRMED | `total_gold=34`, `total_bronze=40`, `total_filtered=6`. |
| C13 | manifest | Quarter mapping has 10 bronze month values and 0 unmapped. | P2 + manifest `categorical_mappings.quarter`. | CONFIRMED | `bronze_values_seen` length 10; `unmapped_count=0`. |
| C14 | contract | Version 1.1.0 adds `as_of_date` (date, required) plus two new quality checks. | Git diff + contract schema. | CONFIRMED | `version: 1.1.0`; `as_of_date` present; checks `as_of_date_in_fiscal_quarter` and `as_of_date_matches_release` added. |
| C15 | contract | `as_of_date` falls in its fiscal quarter and equals the pinned release date. | Quality checks + R1. | CONFIRMED | Both SQL checks pass; all 34 rows match expected quarter/date pairs. |
| C16 | contract | `num_active_recipients` is `count`, key metric, with no nulls. | Schema + gold stats. | CONFIRMED | `unit: count`, `key_metric: true`, null rate 0%. |
| C17 | contract/change intent | No other column or value changed in the 1.0.0 → 1.1.0 bump. | Git diff of contract + R3 value check. | CONFIRMED | Contract diff adds only `as_of_date`, `missing_years: [2023]` for q3, and the two checks; schema_hash changed; all 34 metric values match the unchanged `EXPECTED_SERIES`. |
| C18 | structure doc | All 50 files are accounted for with roles matching the snapshot inventory. | Manifest `file_accounting` vs structure doc table. | CONFIRMED | 34 `published`, 3 `cross_check`, 3 `superseded`, 10 `skipped`; 34 + 3 + 3 + 10 = 50. |

## Code Findings

Phase 5 audit found the refutation count at zero, so this section records the silent-failure constructs inspected and their bronze-input verdicts:

- `cast(..., strict=False)` for Georgia/total counts: documented behavior that turns USCIS `D` into NULL. Georgia's row is never `D` in this series; national totals are large and never `D`. **Verified safe** (P3 confirms no `D` survives).
- `replace_strict(FISCAL_QUARTER_BY_MONTH)` for quarter mapping: strict, so an unmapped month would raise. The 10 observed months all map. **Verified safe**.
- `resolve_companions` join `how="anti"` for companion suppression: only removes files whose values already agree with the preferred-format reading. **Verified safe**.
- `pl.lit(None, dtype=pl.Utf8).alias("county_fips")`: explicit NULL for the statewide-only series, consistent with the contract FK. **Verified safe**.
- `scan_grid` total extraction (`next((c for c in cells[j+1:] if c), "")`): correct for era-5 layout where `Total` sits in column 0 and its count in column 3; spot-check on FY2026 Q3 returned 436,350. **Verified safe**.
- `state_sections` scopes every lookup to the State table heading, preventing the Country-of-Birth `Georgia` row from being misread. Era-4 CSV spot-check confirmed the COB `Georgia | D` row is ignored and the State-table `Georgia | 19,630` row is selected. **Verified safe**.

## Notes

- Schema hash: `224ea3d8d0d0187f3cd2b8dc1a7eee55e12fd97627a48dcf516fee492d20a97e` (changed from 1.0.0's `3f676937…` because of the additive `as_of_date` column).
- Validation: `_validation.json` passed with 20/0/0 pass/fail/warning, including all 9 contract quality checks.
- `as_of_date` is correctly treated as an attribute: it is `required: true`, has no `primaryKey`, and the contract's `grain` custom property remains `[year, quarter, county_fips]`.
- The only `value_coverage` change besides the new column is `quarter: q3` gaining `missing_years: [2023]`, which accurately reflects the FY2023 q3 gap.
- Probe coverage caveat: this review spot-checked six representative snapshots rather than re-parsing all 50 files; the transform's own `EXPECTED_SERIES` assertion covers the remaining 28 snapshots at run time, and R3 confirmed all 34 gold values against that pinned series.
