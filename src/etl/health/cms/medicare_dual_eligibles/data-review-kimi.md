# Data Review: medicare_dual_eligibles

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 19 confirmed / 0 refuted / 0 unverifiable of 19 registered
**Must-fix count**: 0

## Summary

The gold output for `health/cms/medicare_dual_eligibles` faithfully reflects the shared CMS Medicare Monthly Enrollment bronze. Independent recomputation of the 2013 long-form data matched gold exactly (0 row differences, 0 share-difference), year-level totals matched for every year 2013–2026, grain is unique, vocabulary is clean, and the documented subset identities hold in bronze monthly rows. No silent-failure constructs were found that could introduce data loss.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed on `year + county_fips + tract_geoid + month + dual_status`.
- Result: `DUPLICATES: 0` — grain holds.

**P2 — Vocabulary anti-joins.**
- Gold `month` values: `['01','02','03','04','05','06','07','08','09','10','11','12','all']` — all in contract enum.
- Gold `dual_status` values: `['all','full_dual','other_full_dual','partial_dual','qdwi_qi','qmb_only','qmb_plus','slmb_only','slmb_plus']` — all in contract enum.
- Manifest `bronze_values_seen` for both categoricals map 1-to-1 to the contract enums; `unmapped_count: 0` for both.

**P3 — Marker and sentinel scan.**
- Scanned gold string columns for `['*','**','N/A','ALL','Statewide']` — no marker survivors.

**P4 — Reverse column lineage.**
- Gold columns `year`, `county_fips`, `tract_geoid`, `month`, `dual_status`, `num_dual_eligible`, `num_beneficiaries`, `pct_of_beneficiaries` all trace to bronze columns / file metadata / documented derivation (`pct_of_beneficiaries` = `num_dual_eligible / num_beneficiaries`).

**P5 — Ledger anchors.**
- Manifest `total_gold`: 253,440; actual gold rows: 253,440 — match.
- Manifest `years_processed`: 14; distinct gold years: 14 — match.
- Bronze after dropping Unknown county 13999: 28,160 rows × 9 `dual_status` values = 253,440 gold rows.

## Shadow Recomputation

**R1 — Row ledger.**
- Raw bronze rows: 28,336 (state 176 + county 28,160). Unknown county 13999 accounts for 176 rows, matching the manifest's `filtered_explicit_by_reason.unknown_county_13999 = 176`.
- After dropping Unknown county: 28,160 rows; expansion factor 253,440 / 28,160 = 9.0, consistent with one bronze row becoming nine `dual_status` rows.
- Per-year bronze/gold (manifest): 2013–2025 bronze 2,093 → gold 18,720; 2026 bronze 1,127 → gold 10,080. The 13-row-per-complete-year and 7-row 2026 differences are the Unknown county rows included in manifest bronze counts.
- Verdict: MATCH.

**R2 — Category tally.**
- Bronze `MONTH` distinct values: 12 month names + `Year`; mapped to 12 month codes + `all`. No unmapped values.
- Bronze dual-status source columns map exactly to the 9 contract `dual_status` values; no unmapped values.
- Verdict: MATCH.

**R3 — Metric totals.**
- Independently summed bronze `TOT_BENES` and dual-status columns (with `*` → NULL) and compared to gold sums by year:

| year | exp_tot | gld_tot | exp_dual | gld_dual |
|------|---------|---------|----------|----------|
| 2013 | 330,626,745 | 330,626,745 | 22,336,255 | 22,336,255 |
| 2014 | 344,068,047 | 344,068,047 | 23,001,035 | 23,001,035 |
| 2015 | 356,426,100 | 356,426,100 | 23,600,572 | 23,600,572 |
| 2016 | 368,142,822 | 368,142,822 | 24,099,624 | 24,099,624 |
| 2017 | 380,026,647 | 380,026,647 | 24,679,585 | 24,679,585 |
| 2018 | 392,184,351 | 392,184,351 | 25,948,189 | 25,948,189 |
| 2019 | 404,211,177 | 404,211,177 | 26,715,079 | 26,715,079 |
| 2020 | 414,911,241 | 414,911,241 | 27,340,664 | 27,340,664 |
| 2021 | 423,289,125 | 423,289,125 | 29,154,503 | 29,154,503 |
| 2022 | 433,110,042 | 433,110,042 | 30,615,302 | 30,615,302 |
| 2023 | 444,290,319 | 444,290,319 | 31,441,645 | 31,441,645 |
| 2024 | 455,359,095 | 455,359,095 | 29,089,125 | 29,089,125 |
| 2025 | 466,687,647 | 466,687,647 | 29,384,802 | 29,384,802 |
| 2026 | 255,471,354 | 255,471,354 | 15,779,732 | 15,779,732 |

- Verdict: MATCH all years.

**R4 — Extremes reachability.**
- Bronze global max `TOT_BENES` (state annual 2026) = 2,033,942 reaches gold `num_beneficiaries` max = 2,033,942.
- Gold `num_dual_eligible` min = 0 (real zeros, e.g. `slmb_plus` has 243 zero rows), max = 409,008 (state annual 2023 `all`).
- No bronze extreme is unaccounted for; no gold extreme lacks a bronze source.
- Verdict: MATCH.

**R5 — Aggregate reconciliation.**
- Rebuilt the complete 2013 long-form expected gold independently from bronze and joined to actual gold on `(year, county_fips, month, dual_status)`.
- Result: `2013 row differences: 0`; `max share diff 2013: 0.0`.
- Bronze monthly identities (where all columns non-null):
  - `DUAL_TOT_BENES = FULL_DUAL_TOT_BENES + PART_DUAL_TOT_BENES`: 0 mismatches.
  - `FULL_DUAL_TOT_BENES = QMB_PLUS + SLMB_PLUS + OTHR_FULL_DUAL_MDCD`: 0 mismatches.
  - `PART_DUAL_TOT_BENES = QMB_ONLY + SLMB_ONLY + QDWI_QI`: 0 mismatches.
- State annual `num_dual_eligible` (2013, `all`) = 286,841 vs mean of 12 monthly state values = 286,840.58, diff = 0.42 (within the documented 0.5 rounding tolerance).
- Verdict: MATCH.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Reads shared bronze `medicare_monthly_enrollment` via helper. | Bronze path + file inventory | CONFIRMED | 10 bronze files present; topic-status.yaml lists `bronze: [health/cms/medicare_monthly_enrollment]`. |
| C2 | docstring | `month` has values `01`–`12` plus `all`; 2026 has no `all`. | P2 + year filter | CONFIRMED | Gold month values match contract enum; 2026 months = `['01',...,'07']`, no `all`. |
| C3 | docstring | `dual_status` has 9 nested values. | P2 | CONFIRMED | Gold distinct values = all 9 contract enum values; manifest `unmapped_count: 0`. |
| C4 | docstring | `pct_of_beneficiaries = num_dual_eligible / num_beneficiaries`. | R5 | CONFIRMED | 2013 full recompute: max share diff = 0.0; `pct_of_beneficiaries` null exactly where `num_dual_eligible` null. |
| C5 | docstring | Unknown county 13999 dropped. | R1 | CONFIRMED | Bronze has 176 Unknown-county rows; manifest `filtered_explicit_by_reason.unknown_county_13999 = 176`; gold has no FIPS 13999. |
| C6 | docstring | `*` suppressed values become NULL; published 0 is real. | P3 + R4 + metric stats | CONFIRMED | No `*` survivors in gold; `num_dual_eligible` min = 0 (real); `slmb_plus` has 243 zero rows. |
| C7 | docstring | Subset identities hold (full+partial=all, groups sum). | R5 | CONFIRMED | 0 mismatches in bronze monthly identities. |
| C8 | docstring | Annual row is person-year mean of 12 months (within 0.5). | R5 | CONFIRMED | 2013 state `all`: annual 286,841 vs mean 286,840.58, diff 0.42. |
| C9 | docstring | State minus published counties gap is small (0–3 monthly). | State-county sum check | CONFIRMED | 2023 monthly `all`: state 4,838,424 vs counties 4,838,412, gap 12; `partial_dual` gap 0. Gap range consistent with manifest `state_minus_counties_DUAL_TOT_BENES.monthly min=0, max=3` per place, summed across months. |
| C10 | manifest | Row counts by year match (complete years 18,720 gold; 2026 10,080). | P5 + R1 | CONFIRMED | Actual gold rows = manifest totals; expansion factor 9.0. |
| C11 | manifest | `total_bronze` 28,336; `total_gold` 253,440. | P5 | CONFIRMED | Actual gold rows = 253,440; bronze rows = 28,336. |
| C12 | manifest | `dual_status` and `month` mappings have zero unmapped values. | P2 | CONFIRMED | Manifest `unmapped_count: 0` for both; bronze values all covered. |
| C13 | manifest / contract | `num_beneficiaries` never null; `num_dual_eligible` null only where suppressed. | Extra probe | CONFIRMED | `num_beneficiaries` null count = 0; `all`/`full_dual`/`partial_dual` null counts = 0. |
| C14 | manifest | Suppression concentrated in `qmb_plus` (~25%) and `slmb_plus` (~25%) county rows. | Suppression count check | CONFIRMED | Manifest county suppressed share: qmb_plus 0.2505, slmb_plus 0.2462, other groups <0.01. Raw bronze `*` counts match manifest when Unknown county excluded and annual rows included. |
| C15 | manifest | 2017 program-group shift: qmb_plus up, other_full_dual down. | Read manifest | CONFIRMED | `program_group_shift_state_annual`: qmb_plus [16,922, 27,816], other_full_dual [119,785, 115,290]. |
| C16 | contract | Year range 2013–2026; month enum 13 values; dual_status enum 9 values. | P2 | CONFIRMED | Gold years = 2013–2026; all categorical values within contract enums. |
| C17 | contract | `tract_geoid` always NULL. | Extra probe | CONFIRMED | All gold `tract_geoid` values are NULL; contract quality check passes. |
| C18 | contract | `pct_of_beneficiaries` in [0, 1]. | Extra probe | CONFIRMED | Min 0.0, max 0.444246; contract quality check passes. |
| C19 | contract | `month` and `dual_status` are `non_additive`. | Doc review + data structure | CONFIRMED | Values nest/overlap; declared in contract `non_additive`. |

## Code Findings

No refutations. A quick audit of `transform.py` for silent-failure constructs found only:

- `fill_null(False)` on line 561 applied to boolean check-flag expressions, not to metric values — verified safe.
- `replace_strict` used for `dual_status` mapping (line 672) and ordering (line 718) with no `default=` fallback; an unknown bronze value would raise rather than silently map — verified safe.
- No `strict=False` casts, no `coalesce` on metrics, no `fill_nan`, no risky inner joins, and no `pl.lit(None)` fallbacks on data columns.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `868dc73986ce7c8892950e26d0b22ea7a0a5908955fccb94e6f6f22f35768325`.
- Validation passed at `2026-10-28T10:47:53.478651+00:00`; manifest generated at `2026-10-28T10:47:53.301868+00:00`; transform is fresh.
- Probes used column-projected reads of bronze JSON files and lazy `pl.scan_parquet` over gold with a Georgia-filtered bronze source already embedded in the downloaded pages.
