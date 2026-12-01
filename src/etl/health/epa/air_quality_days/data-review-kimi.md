# Data Review: air_quality_days

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 26 confirmed / 0 refuted / 0 unverifiable of 26 registered
**Must-fix count**: 0

## Summary

The transform faithfully reproduces EPA's annual AQI-by-county files into the gold fact table. Independent recomputation from the zipped bronze CSVs confirms every row count, every county FIPS mapping, every metric total, and every documented extreme. All 25 contract quality checks and all validator checks pass. No silent-failure constructs were found in the implementation.

## Universal Probes

- **P1 — Grain uniqueness**: `grain: ['year', 'county_fips', 'tract_geoid']` → `UNIQUE — grain holds` (0 duplicates across 822 rows).
- **P2 — Vocabulary anti-joins**: The only categorical is `county_fips`. Bronze county names ⊂ manifest map keys, and gold FIPS values ⊂ manifest map values (both exact; unmapped count 0).
- **P3 — Marker and sentinel scan**: No suppression markers (`*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in any string column.
- **P4 — Reverse column lineage**: All 20 gold columns trace to a bronze column, a documented derivation, or a constant (`tract_geoid`). No fabricated columns.
- **P5 — Ledger anchors**: Manifest `total_gold` 822 == actual 822 gold rows; 26 years processed == 26 distinct gold years == bronze file years 2000–2025.

## Shadow Recomputation

- **R1 — Row ledger**: Extracted each zip, filtered `State == "Georgia"`, and compared per-year row counts to gold and the manifest. All 26 years match exactly (e.g., 2000: bronze_ga=33, gold=33, manifest=33; 2025: bronze_ga=26, gold=26, manifest=26). Total 822 = manifest total_gold.
- **R2 — Category tally**: 36 distinct Georgia county names in bronze; manifest `bronze_values_seen` is the same 36 names; gold carries the same 36 FIPS codes. The manifest's name→FIPS map matches an independent lookup from the counties dimension.
- **R3 — Metric totals**: Bronze Georgia sums equal gold sums for every metric column (e.g., `num_days_with_aqi` 223,622; `num_days_good` 122,233; derived numerator 5,595). The key metric reproduces exactly: `max |pct - numerator/denominator| = 0.0`.
- **R4 — Extremes reachability**: Bronze Georgia extremes are present in gold for every metric. The documented extreme holds: Richmond County 2017 has `max_aqi = 357` and the series' only hazardous day (`num_days_hazardous = 1`).
- **R5 — Aggregate reconciliation**: N/A — the source publishes monitored counties only, with no state or tract aggregate rows.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per calendar year × monitored Georgia county. | P1, R1 | CONFIRMED | Grain unique; 822 year-county rows, matching bronze Georgia counts per year. |
| C2 | docstring | Files are pinned to downloader's YEARS; missing/extra zip stops the run. | Code audit | CONFIRMED | `_expected_files()` raises `FileNotFoundError` on missing/extra zips. |
| C3 | docstring | Six AQI-category day counts partition `num_days_with_aqi`. | Source invariant check | CONFIRMED | 0 rows where category sum ≠ `Days with AQI` in bronze Georgia rows. |
| C4 | docstring | Five main-pollutant day counts partition `num_days_with_aqi`. | Source invariant check | CONFIRMED | 0 rows where pollutant sum ≠ `Days with AQI` in bronze Georgia rows. |
| C5 | docstring | Key metric = (USG + Unhealthy + Very Unhealthy + Hazardous) / days with AQI. | R3 | CONFIRMED | Bronze-derived numerator 5,595 = gold numerator 5,595; max pct recomputation diff = 0.0. |
| C6 | docstring | `num_days_unhealthy_for_sensitive_groups_or_above` and `num_days_with_aqi` are the metric_component numerator/denominator. | Contract/code audit | CONFIRMED | Contract marks them `metric_component: numerator/denominator`; transform builds share from them. |
| C7 | docstring | `year` is the calendar year from the file's `Year` column, equal to the file-name year. | Year check | CONFIRMED | No mismatches across 26 files; gold year-county keys match bronze. |
| C8 | docstring | Series starts in 2000, the health domain floor. | P5, validation | CONFIRMED | Gold years are 2000–2025; `year_not_before_2000` quality check passes. |
| C9 | docstring | No state row; `tract_geoid` is NULL on every row. | Geography-shape check | CONFIRMED | `tract_geoid` null count = 822/822; `county_fips` null count = 0. |
| C10 | docstring | EPA suppresses nothing; platform adds no suppression. | P3, null check | CONFIRMED | No marker survivors; no NULLs in any metric column. |
| C11 | docstring | Metric casts use `strict=True`; non-numeric cells stop the run. | Code audit | CONFIRMED | All metric casts in `read_year()` use `strict=True`. |
| C12 | docstring | County names → FIPS via `add_county_fips`; all 36 Georgia names resolve. | R2, FIPS check | CONFIRMED | 0 unresolved names; 36 bronze counties all map to known FIPS. |
| C13 | docstring | Only filter is `State == "Georgia"`, recorded as `state_not_georgia`. | R1, manifest | CONFIRMED | Per-year `filtered_explicit` equals national rows minus Georgia rows; total filtered 26,642 = sum of non-Georgia rows. |
| C14 | docstring | Dedup tie-break is a no-op; each national file lists each county once. | P1, code audit | CONFIRMED | No duplicate year-county keys; collision guard would raise on divergent metrics. |
| C15 | docstring | §4b masks: none; all counts non-negative; `num_days_with_aqi` within year length; median ≤ 90th ≤ max. | Source invariant check | CONFIRMED | 0 negative counts, 0 rows outside year length, 0 ordering violations. |
| C16 | docstring | Max AQI reaches 357 in Georgia (Richmond County, 2017), the series' only hazardous day. | R4, `check_documented_extreme` | CONFIRMED | Richmond 2017 max_aqi=357, hazardous days=1; total hazardous days in series=1. |
| C17 | manifest | 26 files processed, years 2000–2025, era_1, 18 bronze columns each. | P5, file listing | CONFIRMED | Manifest file list matches bronze directory. |
| C18 | manifest | `total_bronze` 27,464; `total_gold` 822; `total_filtered` 26,642. | R1 | CONFIRMED | 27,464 - 26,642 = 822. |
| C19 | manifest | Per-year bronze/gold/filtered counts (e.g., 2000: 1104/33/1071). | R1 | CONFIRMED | All 26 years match independent bronze extraction. |
| C20 | manifest | `categorical_mappings.county_fips` has 36 map entries, unmapped_count 0. | R2 | CONFIRMED | Map matches independent FIPS lookup; no unmapped values. |
| C21 | manifest | `metric_stats` per column per year (non_null_count, min, max, mean). | R4, totals | CONFIRMED | Extremes and totals match independent bronze recomputation. |
| C22 | manifest | `source_invariant_violations` all zero. | Source invariant check | CONFIRMED | All five violation counts are 0 in independent bronze check. |
| C23 | contract | Topic covers 2000–2025 with 26–35 monitored counties per year. | P5, manifest | CONFIRMED | 26 years; per-year county counts range 26–35. |
| C24 | contract | `key_metric` is `pct_days_unhealthy_for_sensitive_groups_or_above`, unit `proportion`. | Contract/code audit | CONFIRMED | Contract sets `key_metric` to that column; transform computes it as a 0–1 share. |
| C25 | contract | `null_semantics.zero_is_real: true`. | P3, null check | CONFIRMED | No suppression; all metrics populated; zeros are real counts. |
| C26 | contract | All 25 quality SQL checks pass. | Validation report | CONFIRMED | `_validation.json`: 20 validator checks pass, including 25 contract quality SQL checks. |

## Code Findings

No refuted claims. Silent-failure audit:

- **Casts**: All metric casts use `strict=True` (`transform.py:719`, `722`). A non-numeric or marker cell would raise before reaching gold.
- **County FIPS join**: `resolve_county_fips()` joins the counties dimension with `how="left"` (`transform.py:757`), but any unresolved name raises immediately (`751–755`). Bronze contains no unresolved Georgia county names, so the left join is verified-safe.
- **NULL handling**: `read_year()` raises if any NULL appears in Georgia rows after casting (`729–730`). EPA publishes no suppression markers, so this is verified-safe.
- **Denominator guard**: `add_key_metric()` raises if `num_days_with_aqi < 1` (`774–775`). Bronze minimum is 11, so verified-safe.
- **No `coalesce`, `fill_null`, `replace_strict`, or conditional `pl.lit(None)` fallbacks** that could silently substitute wrong values.

## Notes

- `schema_hash`: `a9ef0d9b29841d3d7561e0631a582c68b6cd0a71d53f5461a31879182619c177`
- Validation: 20 checks pass, 0 fail, 0 warning (`_validation.json` timestamp 2026-10-28T04:36:40.981856+00:00).
- Freshness: transform mtime 04:35:48 UTC ≤ manifest generated_at 04:36:00 UTC ≤ validation timestamp 04:36:40 UTC.
- No `read_loss`, `masked_values`, or `reclassified` events in the manifest.
