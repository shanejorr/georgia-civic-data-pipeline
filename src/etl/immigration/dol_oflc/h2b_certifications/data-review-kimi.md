# Data Review: h2b_certifications

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

The three 1.1.0 contract changes — the new `nature_of_need` categorical, the pinned SOC ranking, and the corrected `(Returned)` gloss — were independently recomputed from the bronze workbooks and match the gold output. All registered quantitative claims held; county/state reconciliation, era logic, and vocabulary mapping were confirmed with set-level probes. No data accuracy issues were found.

## Universal Probes

- **P1 — Grain uniqueness**: natural key `[year, county_fips, case_status, soc_occupation, cap_status, nature_of_need]`; `8463` gold rows, `0` duplicates.
- **P2 — Vocabulary anti-joins**:
  - No gold categorical value falls outside its contract `enum`.
  - No manifest `bronze_values_seen` value is missing from the corresponding `map_used` keys.
  - Contract enum values absent from gold are era-only coverage gaps (none flagged as stale).
- **P3 — Marker/sentinel scan**: no `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `-`, or empty-string survivors in any gold string column.
- **P4 — Reverse column lineage**: all 9 gold columns trace to bronze columns, filename year, or documented constants; the needed bronze columns are all present in `files_processed[].bronze_columns`.
- **P5 — Ledger anchors**: actual total rows `8463` = manifest `total_gold` `8463`; 7 distinct years; per-year counts `1209` each match manifest `by_year`.

## Shadow Recomputation

- **R1/R3 — Row ledger + metric totals**: Georgia totals were recomputed from each main disclosure workbook with a projected column set and `WORKSITE_STATE == 'GA'` filter pushed down. Results match gold state totals exactly:

  | Year | Apps | Certified | Requested |
  |------|------|-----------|-----------|
  | 2020 | 160  | 3,958     | 4,595     |
  | 2021 | 172  | 3,745     | 4,470     |
  | 2022 | 299  | 5,870     | 7,650     |
  | 2023 | 295  | 5,744     | 8,492     |
  | 2024 | 338  | 6,271     | 8,360     |
  | 2025 | 330  | 6,289     | 8,484     |
  | 2026 | 328  | 5,993     | 8,178     |

- **R2 — Category tally**:
  - `case_status`: 7 raw bronze values seen; `(Returned)` variants present and folded into base statuses; per-year folded distribution matches gold.
  - `nature_of_need`: 4 raw values (`Intermittent`, `One-Time Occurrence`, `Peakload`, `Seasonal`); all mapped; per-year distribution matches gold.
  - `cap_status`: derived from `CAP_EXEMPT` flag (FY2020–FY2023/FY2024 older-form rows) and `CAP_SUBJECT_WORKERS`/`CAP_EXEMPT_WORKERS` counts (FY2024+); distribution matches gold, including `mixed` only from FY2024 and the single FY2026 `unknown` row.
  - `soc_occupation`: 137 raw Georgia SOC codes; normalized top-six ranking matches the pinned values exactly: `37-3011` 19,595; `45-4011` 4,671; `51-3022` 1,504; `37-2012` 1,099; `53-7064` 969; `47-4051` 963 (sixth, in `other`).

- **R4 — Extremes reachability**: bronze global minima are `0` (real zeros); bronze maxima are the year-level Georgia totals, all present in the gold state `all` rows. No unreached bronze extreme.
- **R5 — Aggregate reconciliation**: county rows sum to state rows; FY2022 shows the claimed unplaced gap of `0` certified, `6` requested, `2` applications. All other years reconcile to `0`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` is the federal fiscal year from the filename, with decision dates inside that fiscal year. | Decision-date min/max per workbook | CONFIRMED | 2020: 2019-10-07 → 2020-09-30; 2026: 2025-11-04 → 2026-06-26 (partial). |
| C2 | docstring | Only rows with `WORKSITE_STATE == 'GA'` are kept; variants stop the run. | Georgia row counts vs. manifest `georgia_profile_bronze_derived` | CONFIRMED | Bronze GA rows per year: 160, 172, 299, 295, 338, 330, 328. |
| C3 | docstring / contract | State rows per year form the full 1,050-cell cross product of case_status × soc_occupation × cap_status × nature_of_need. | Count state rows per year | CONFIRMED | 1,050 state rows every year. |
| C4 | docstring / contract | County rows are the complete 159-county grid with all four categoricals pinned to `all`. | Count county rows and distinct counties per year | CONFIRMED | 159 county rows, 159 distinct counties every year. |
| C5 | docstring | `num_positions_certified` = Σ `TOTAL_WORKERS_CERTIFIED` over Georgia rows, blank → 0. | Recompute per-year sums from bronze | CONFIRMED | Matches gold state totals exactly (e.g., 2026 5,993). |
| C6 | docstring | `TOTAL_WORKERS_REQUESTED` is blank only for 5 FY2023 rejected applications and counted 0. | Scan blank requested rows in Georgia bronze | CONFIRMED | Exactly 5 blank rows, all `Determination Issued - Rejected`. |
| C7 | docstring | `case_status` strips prefix and folds `(Returned)` into the base status. | Raw values + returned counts | CONFIRMED | Returned variants present; folded distributions match gold. |
| C8 | contract limitations | Returned certifications per year: 14/399, 0/0, 5/52, 6/195, 7/88, 6/121, 37/1,198. | Count returned applications and positions from bronze | CONFIRMED | Output matches the contract prose exactly. |
| C9 | docstring / contract | SOC codes normalize to 7-character SOC; top five named occupations are pinned; all others are `other`. | Recompute normalized SOC ranking from bronze | CONFIRMED | Top-six ranking matches pins; `other` bucket includes 47-4051 (963) and all lower codes. |
| C10 | docstring / contract | `cap_status` uses the flag through FY2023, worker counts from FY2024, `mixed` only from FY2024, and one FY2026 `unknown`. | Derive cap_status from bronze cap fields | CONFIRMED | Distributions match gold; no pre-2024 `mixed`. |
| C11 | docstring / contract (1.1.0) | `nature_of_need` maps the four raw values strictly; any new value stops the run. | Raw bronze values and gold distribution | CONFIRMED | Four raw values mapped to `intermittent`, `one_time_occurrence`, `peakload`, `seasonal`; gold distributions match. |
| C12 | docstring / contract | Counties are assigned via street-address geocoder, certain overrides, or ZIP recovery; unplaced FY2022 rows count at state grain only. | County/state reconciliation diff | CONFIRMED | FY2022 gap 0 cert / 6 req / 2 apps; other years 0. |
| C13 | contract | `zero_is_real: true`; no suppression; every metric cell is published. | Check null counts in gold metrics | CONFIRMED | `num_positions_certified`, `num_positions_requested`, `num_applications` all have 0 nulls. |
| C14 | manifest | National totals match DOL selected-statistics PDFs (hard-fail). | Manifest `dol_selected_statistics_national_check` + validation passed | CONFIRMED | Manifest reports exact match and validation `passed: true`. |
| C15 | contract quality | `num_positions_certified <= num_positions_requested` everywhere. | Recompute from bronze and check gold quality check | CONFIRMED | 0 violations in bronze; contract SQL check passes. |
| C16 | contract quality | Non-certifying statuses certify no positions; certifying statuses certify at least one per application. | Bronze blank certified scan + gold SQL checks | CONFIRMED | Blanks only on withdrawn/denied/rejected; certifying rows have certified ≥ applications. |
| C17 | contract quality | County rows have `case_status = soc_occupation = cap_status = nature_of_need = 'all'`. | Filter county rows in gold | CONFIRMED | 0 county rows violate the rule. |
| C18 | contract quality | State totals match the pinned Georgia bronze sums. | Recompute from bronze vs. gold | CONFIRMED | All three metrics match the pinned values for every year. |

## Code Findings

No refuted claims. Silent-failure constructs audited:

- **`replace_strict` mappings** for `case_status`, `nature_of_need`, and `cap_status` are exhaustive; a new raw value raises rather than silently defaulting.
- **`fill_null(0)` on requested/certified counts** happens only after assertions that pin blank cells to the expected rejected rows (5 FY2023 blanks) and non-certifying statuses.
- **`parse_number_expr(..., strict=False)`** returns `NULL` for non-numeric strings, but the transform asserts integrality/non-null before any aggregation, so junk cannot slip through.
- **Left joins** on `year` for county-recovery aggregates are safe because every processed year is present.
- **`pl.lit(None).cast(pl.Utf8).alias("county_fips")`** is used only when building state-level grid rows, which is intentional.

## Notes

- `schema_hash`: `216345ac14729403ae6ab11d8e2adff7c22df3df2836dcf0602f9d6b369ee90e`.
- `_validation.json`: `passed: true`.
- Bronze probes used column projection and processed one disclosure workbook at a time, keeping only Georgia rows in memory.
- The review focused on the 1.1.0 changes; all three were confirmed by independent recomputation.
