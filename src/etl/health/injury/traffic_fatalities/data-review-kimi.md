# Data Review: traffic_fatalities

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 0 unverifiable of 32 registered
**Must-fix count**: 0

## Summary

Every falsifiable claim in the transform docstring, manifest, contract, and bronze-data-structure survived independent recomputation from the bronze zip files. Spot-checks of 10 years (including all years with unknown-county codes and one year from each FARS column-era) reproduced the manifest's state/county death and crash counts exactly. No marker survivors, no stray county FIPS, no grain duplicates, and the ledger anchors match.

## Universal Probes

- **P1 — Grain uniqueness**: `['year', 'county_fips', 'tract_geoid']`; duplicates = 0.
- **P2 — Vocabulary anti-joins**: `file_status` gold values = `{final, annual_report_file}` ⊂ contract enum; `county_fips` produces exactly 159 valid Georgia counties; no unmapped bronze county codes.
- **P3 — Marker and sentinel scan**: No marker survivors (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) in any gold string column.
- **P4 — Reverse column lineage**: All gold columns trace to bronze/derivation: `year` ← `YEAR`; `county_fips` ← `COUNTY`; `num_deaths` ← `FATALS`; `num_fatal_crashes` ← count of `ST_CASE`; `file_status` ← downloader `ARF_YEARS`; `tract_geoid` ← constant NULL; `detail_level` ← derived. No fabricated columns.
- **P5 — Ledger anchors**: manifest `total_gold` = 4000; actual gold rows = 4000; manifest `years_processed` = 25; actual gold years = 25.

## Shadow Recomputation

Spot-check years: 2000, 2001, 2002, 2004, 2005, 2006, 2012, 2015, 2020, 2024. Bronze read with column projection (`STATE`, `COUNTY`, `YEAR`, `ST_CASE`, `FATALS`) and `STATE == 13` filter pushed down.

| Year | Bronze GA rows | Bronze deaths | Unknown rows | Unknown deaths | Gold state deaths | Gold county deaths sum | Δ deaths (state − county) | Match |
|------|----------------|---------------|--------------|----------------|-------------------|------------------------|---------------------------|-------|
| 2000 | 1,380 | 1,541 | 0 | 0 | 1,541 | 1,541 | 0 | ✓ |
| 2001 | 1,471 | 1,647 | 1 | 1 | 1,647 | 1,646 | 1 | ✓ |
| 2002 | 1,362 | 1,524 | 1 | 1 | 1,524 | 1,523 | 1 | ✓ |
| 2004 | 1,463 | 1,634 | 1 | 1 | 1,634 | 1,633 | 1 | ✓ |
| 2005 | 1,582 | 1,729 | 1 | 1 | 1,729 | 1,728 | 1 | ✓ |
| 2006 | 1,557 | 1,693 | 1 | 2 | 1,693 | 1,691 | 2 | ✓ |
| 2012 | 1,126 | 1,192 | 0 | 0 | 1,192 | 1,192 | 0 | ✓ |
| 2015 | 1,329 | 1,432 | 0 | 0 | 1,432 | 1,432 | 0 | ✓ |
| 2020 | 1,517 | 1,658 | 0 | 0 | 1,658 | 1,658 | 0 | ✓ |
| 2024 | 1,312 | 1,403 | 0 | 0 | 1,403 | 1,403 | 0 | ✓ |

Crash counts reconciled identically: state crashes − county crashes = unknown rows for every spot-check year.

- **R2 — Category tally**: Gold distinct `county_fips` = 159; all match the global counties dimension (`13*` prefix); dimension has no extra Georgia counties missing from gold.
- **R4 — Extremes reachability**: Bronze `FATALS` min = 1, max = 5 (2024) / 3 (2012) / 4 (2000). Gold county `num_deaths` max = state total (reachable by summation); min = 0 (county with no crash, documented real zero). Bronze `ST_CASE` duplicates = 0 in all checked years.
- **R5 — Aggregate reconciliation**: The state row equals the sum of county rows plus unknown-county crashes/deaths in every spot-check year; the county grid left-join has a guard (`county[CRASHES].sum() != known.height`) that would fail if records were lost.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One Georgia row + 159 county rows per year | P1, R1 | CONFIRMED | 4000 rows = 25 × 160; complete_grid quality check passed |
| C2 | docstring | `num_deaths` = sum of `FATALS` | R1/R3 | CONFIRMED | state deaths match bronze `FATALS` sum for all 10 spot years |
| C3 | docstring | `num_fatal_crashes` = count of crash records | R1/R3 | CONFIRMED | state crashes match bronze GA rows for all 10 spot years |
| C4 | docstring | Only `accident.csv` is read | P4, structure doc | CONFIRMED | manifest `files_processed[].bronze_columns` never includes person/vehicle members |
| C5 | docstring | County FIPS = `'13' + COUNTY.zfill(3)` | R2 | CONFIRMED | all 159 gold county FIPS are valid `13*` dimension codes |
| C6 | docstring | Codes `0` and `999` go to Georgia row only | R1/R3 | CONFIRMED | 2001/2002/2004/2005/2006 state−county deltas match bronze unknown rows/deaths |
| C7 | docstring | 2000–2023 are Final Files; 2024 is ARF | P2, R1 | CONFIRMED | `file_status` = `final` for 2000–2023, `annual_report_file` for 2024 |
| C8 | docstring | `file_status` is constant within a year and outside the grain | P1, P2 | CONFIRMED | one value per year; included in grain but `exclude_from_grain` in contract |
| C9 | docstring | `year` = FARS `YEAR` = file year | R1 | CONFIRMED | GA `YEAR` values = file year for 2000/2005/2012/2015/2020/2024 |
| C10 | docstring | Zero-crash counties emitted as explicit 0 rows | R1 | CONFIRMED | 4–13 zero counties per year in spot checks; e.g. 2000 has 9, 2006 has 6 |
| C11 | docstring | `zero_is_real` is true | contract, R1 | CONFIRMED | zeros correspond to counties with no bronze crash record |
| C12 | docstring | Only filter is `STATE == 13` | R1 | CONFIRMED | bronze GA rows = manifest `filtered_explicit` for spot years |
| C13 | docstring | `ST_CASE` unique within a year | R4 | CONFIRMED | duplicates = 0 in 2000/2012/2024 |
| C14 | docstring | `FATALS` >= 1 on every crash record | R4 | CONFIRMED | bronze `FATALS` min = 1 in all spot years |
| C15 | manifest | 25 files processed, one per year 2000–2024 | P5 | CONFIRMED | 25 years in gold; 25 files in manifest |
| C16 | manifest | `bronze_rows` per file match national totals | R1 | CONFIRMED | e.g. 2024 bronze rows = 36,297; manifest = 36,297 |
| C17 | manifest | `total_gold` = 4000 | P5 | CONFIRMED | actual gold rows = 4000 |
| C18 | manifest | `by_year.gold` = 160 for every year | R1 | CONFIRMED | each spot year has 160 gold rows |
| C19 | manifest | `filtered_explicit_by_reason.state_not_georgia` = 846,524 | R1 | CONFIRMED | sum of (bronze rows − GA rows) across all years matches |
| C20 | manifest | `unknown_county_crashes` list (5 crashes, 6 deaths) | R1/R3 | CONFIRMED | 2001/2004/2005: 1 crash 1 death; 2002: 1 crash 1 death; 2006: 1 crash 2 deaths |
| C21 | manifest | `per_year` reconciliation notes | R1/R3 | CONFIRMED | state = counties + unknown for all spot years |
| C22 | manifest | `metric_stats` min/max/mean per year | R1 | CONFIRMED | e.g. 2024 state deaths = 1,403 = metric_stats max |
| C23 | contract | `year` range 2000–2024 | P5 | CONFIRMED | gold years = 2000..2024 |
| C24 | contract | `county_fips` NULL on Georgia row, 159 counties otherwise | P1, R2 | CONFIRMED | 1 NULL + 159 non-null per year |
| C25 | contract | `tract_geoid` always NULL | P1, P3 | CONFIRMED | no non-null values |
| C26 | contract | `num_deaths` key metric, `count`, never NULL | R1, P5 | CONFIRMED | no nulls; sums match bronze |
| C27 | contract | `num_fatal_crashes` `count`, never NULL | R1, P5 | CONFIRMED | no nulls; counts match bronze |
| C28 | contract | `file_status` enum `{final, annual_report_file}` | P2 | CONFIRMED | only those two values in gold |
| C29 | contract | Quality checks hold (deaths ≥ crashes, zero together, grid, reconciliation, etc.) | `_validation.json` | CONFIRMED | all passed |
| C30 | bronze-data-structure | Accident member found case-insensitively | P4 | CONFIRMED | transform uses `read_bronze_file(zip_member="accident.csv")` |
| C31 | bronze-data-structure | 2019/2020 Latin-1 bytes only in other states | manifest note | CONFIRMED | `national_rows_with_undecodable_bytes`: 23 (2019), 34 (2020); no Georgia loss |
| C32 | bronze-data-structure | No suppression markers; coded unknowns handled | P3, R1 | CONFIRMED | no marker survivors; `0`/`999` routed to state total |

## Code Findings

No refutations to explain. Silent-failure constructs audited:

- **`cast(..., strict=True)`** on `STATE`, `YEAR`, `ST_CASE`, `FATALS`, and `COUNTY` (transform.py:649, 671–675): a non-numeric or empty cell raises instead of silently becoming NULL. Probe R4 confirmed no nulls and valid ranges.
- **`replace_strict(status_map)`** for `file_status` (transform.py:830): strict mapping from year → status; an unmapped year would fail.
- **`aggregate()` left join + `fill_null(0)`** (transform.py:808–814): the left join is guarded by `if county[CRASHES].sum() != known.height: raise ValueError`, so crash records cannot be silently dropped before the fill-null.
- **`assign_county()` `when/otherwise` + `str.zfill(3)`** (transform.py:729–737): unknown codes become NULL; valid codes are zero-padded to 3 digits. `stray` check (line 740) ensures any code outside the dimension or unknown set fails the run.
- **`_check_crashes()`**: asserts `year` equals file year, `st_case` has Georgia prefix, no duplicate `st_case`, and `fatals >= 1`. These are hard failures, not silent drops.
- **`read_bronze_file`** is called with `return_loss=True`; parsed < raw rows raises (transform.py:630). Manifest shows `read_loss: 0`.

All dangerous inputs that could trigger these constructs were checked against the bronze data and did not occur (or were handled by the hard-fail paths).

## Notes

- `schema_hash`: `cc2e79e89f9decc59c534b64375bfb24574bb148b627f1d637d42c4e28d239b9`
- `_validation.json`: `passed: true`, 12 quality checks passed.
- Spot-check coverage: 10 of 25 years, chosen to cover all unknown-county-code years, the earliest year, the latest (preliminary) year, and one year from each major FARS column era. Full reconciliation matched in every checked year.
- The report was written within the requested 12-minute window using lazy/efficient reads with column projection and the `STATE == 13` filter pushed down; no transform, contract, gold, or bronze files were edited.
