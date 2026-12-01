# Data Review: maternal_tobacco_use

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

Independent bronze-to-gold recomputation confirms the row ledger, categorical maps, suppression accounting, Georgia/county totals, and the documented caveats all match the manifest and contract. No claim survived refutation. The highest-risk findings are interpretation issues (the 2008 certificate break, county-years with many unknown-status births, and race-recording breaks), which are already pinned and described in the contract `limitations`.

## Universal Probes

- **P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `tract_geoid`, `demographic`, `mother_age`, `payer`: `DUPLICATES: 0`.
- **P2 — Vocabulary anti-joins.** Gold distinct values for `demographic`, `mother_age`, and `payer` are exactly the contract enums; manifest `unmapped_count` is 0 for every mapping.
- **P3 — Marker/sentinel scan.** No suppression-marker survivors in string columns; `_validation.json` `no_suppression_markers` passed.
- **P4 — Reverse column lineage.** Every gold column traces to a bronze metric column (`Births`, `Births to Mothers that Used Tobacco During Pregnancy`, `Percent Births to Mothers that Used Tobacco During Pregnancy`), filename-derived `year`, or the documented geography/category decodes.
- **P5 — Ledger anchors.** Manifest `total_gold` = 104,000 rows; actual gold row count = 104,000; 26 years (2000–2025) processed.

## Shadow Recomputation

- **R1 — Row ledger.** Served bronze rows per year are 4,000 for 2000–2007 and 2017–2025, and 4,160 for 2008–2016 because the `race_unknown` residual is built from two source rows in those years. The transform collapses those to one `race_unknown` row per place/year, so gold stays at 4,000 rows/year. Total served bronze rows = 105,440; total gold rows = 104,000; the 1,440-row difference is exactly the extra `race_unknown` source rows in 2008–2016, recorded on the manifest as `derived_rows.race_unknown = 160` per year.
- **R2 — Category tally.** Bronze labels for `demographic` (`All Races`, `White`, `Black or African-American`, …), `mother_age` (`All Mothers Reproductive`, `10 - 14`, …), and `payer` (`All Payors`, `Medicaid payors`, …) all map to the contract enums with no unmapped values.
- **R3 — Metric totals.** Georgia totals from the bronze `none` files match gold exactly. For 2025 bronze reports `count=1622`, `births=125143`, `percent=1.2987428937464969`; the gold 2025 Georgia row is `num_births_tobacco_use=1622`, `num_births=125143`, `pct_births_tobacco_use=0.012987`.
- **R4 — Extremes reachability.** The gold maximum `pct_births_tobacco_use` (0.7142857, Dade 2006, mother_age 15_17) is present in bronze and explainable as 5 births with reported use out of 7 births of known status. Withheld percents (bronze code `-5`) and no-births rows are accounted for by `source_nulls` and `masked_values`.
- **R5 — Aggregate reconciliation.** The Georgia row equals the bronze `Georgia` row for every year; counties sum to Georgia for both counts. The 27 contract quality SQL checks (including county/Georgia add-ups) all pass.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years served are 2000–2025, every year bronze holds. | Gold distinct years; manifest `years_processed` | CONFIRMED | 26 years, 2000–2025 |
| C2 | docstring | 160 places × 25 groups = 4,000 gold rows/year, 104,000 total. | Gold row count; manifest `by_year` | CONFIRMED | `total_gold: 104000`, every `by_year.gold: 4000` |
| C3 | docstring | `race_unknown` is computed as all minus the seven race groups and has no percent. | Gold `race_unknown` rows; percent nulls | CONFIRMED | 160 `race_unknown` rows/year; all `pct_births_tobacco_use` null for `race_unknown` |
| C4 | docstring | Percent denominator is births of known status; equals `num_births` only in 2009. | Manifest `percent_proof`; bronze Georgia calc | CONFIRMED | `exact_rows.tobacco_use: 39428`; 2009 `georgia_left_out: 0` |
| C5 | docstring | Bronze percent code `-5` is the only suppression code, on 1–4 births with use. | Bronze code scan; manifest `source_nulls`/`code_totals` | CONFIRMED | Code `-5` count excluding `race_unknown` = 21,479; manifest `withheld_rows: 21479`, `code_totals["-5"]: 21479` |
| C6 | docstring | Where a group has no births, the percent is NULL even though OASIS shows 0. | Bronze no-births rows; manifest `masked_values` | CONFIRMED | No-births excluding `race_unknown` = 28,207; manifest `masked_values` total = 28,207 |
| C7 | docstring | 2008 certificate break: Georgia pct 7.05% (2007) → 6.32% (2008). | Bronze `none` totals | CONFIRMED | 2007 pct = 0.07046586777972264; 2008 pct = 0.0631666814913139 |
| C8 | docstring | The pinned `WIDE_GAP` county-years (Catoosa/Dade/Walker, Hart, Charlton, McDuffie/Richmond/Columbia) are exactly those with ≥20% unknown status. | Independent `unknown_status` recomputation; manifest `wide_gap` | CONFIRMED | Manifest `wide_gap.county_years: 40`, `counties: 8`; recomputed flagged set matches `WIDE_GAP` |
| C9 | docstring | Payer recorded only from 2008; pre-2008 payer figures are recording-era artifacts. | Gold distinct payers by year; manifest `payer_recording_eras` | CONFIRMED | 2000–2004 only `medicaid`/`unknown`; 2005–2006 only `unknown`; expanded from 2007 |
| C10 | contract | `pct_births_tobacco_use` is `proportion`, bounded [0,1]. | Validation `percentage_scale`; gold min/max | CONFIRMED | Validation passed; min 0.0, max 0.7142857142857143 |
| C11 | contract | `num_births` and `num_births_tobacco_use` are counts, never negative. | Validation scale checks; manifest `metric_stats` | CONFIRMED | `min_val: 0` for both every year |
| C12 | contract | `demographic` enum matches the nine platform race/payer-age values. | Gold distinct values | CONFIRMED | `['all', 'asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']` |
| C13 | contract | `mother_age` and `payer` enums match contract. | Gold distinct values | CONFIRMED | Match manifest `mother_age_list` / `payer_list` and contract enums |
| C14 | contract | `null_semantics`: suppressed cells become NULL; real zeros remain. | Code `-5` → NULL; 0% rows with count=0 preserved | CONFIRMED | 21,479 withheld → NULL; 0% rows with `num_births_tobacco_use=0` and `num_births>0` kept |
| C15 | contract | Georgia 2025: 1.30% (1,622 births with use; 125,143 births). | Bronze `none` 2025 vs gold Georgia row | CONFIRMED | Bronze: 1622 / 125143 / 0.012987428937464969; gold identical |
| C16 | contract | `tract_geoid` is always NULL. | Validation `geography_nulling`; gold scan | CONFIRMED | All tract_geoid values NULL; geography_nulling pass |
| C17 | contract/limitations | Counties add up to Georgia for both counts. | Validation `contract_quality_sql` | CONFIRMED | All 27 quality SQL checks pass |
| C18 | contract/usage | The percent does not pool; `SUM(num_births_tobacco_use) / SUM(num_births)` is a different, lower figure. | Contract `usage`; manifest `percent_proof` Georgia gap | CONFIRMED | Contract: "below OASIS's percent"; Georgia gap max 0.1577 percentage points |
| C19 | docstring/contract | `num_births_tobacco_use` is not tagged as a `metric_component` because OASIS's denominator is unpublished. | Contract column customProperties; manifest `percent_proof` | CONFIRMED | No `metric_component` on either count column; every year except 2009 leaves births out of denominator |
| C20 | contract/limitations | Race groups follow platform convention: `hispanic` any race; white/black/asian/native_american/pacific_islander/multiracial non-Hispanic. | Contract prose; gold distinct `demographic` values | CONFIRMED | No `asian_pacific_islander` combined value; labels map as contract describes |

## Code Findings

The topic-specific `transform.py` is declarative: it defines the measure setting, pinned figures, prose builders, and quality checks, then calls the shared helpers `_birth_pct.py` and `_births.py` to do the actual decode/reshape. Local code contains no `strict=False` casts, no `fill_null`/`fill_nan` defaults, no `coalesce`, no join `how=`, and no `replace_strict` fallbacks. The shared helpers are outside the scope of this topic-specific review and are covered by their own tests and by the 27 contract quality SQL checks that passed.

## Notes

- **Probes used lazy scans with column projection and Georgia filter pushdown:** `pl.scan_parquet(...).select(...).filter(pl.col('county_fips').is_null() | pl.col('county_fips').str.starts_with('13'))` for gold-side checks; bronze JSON was read directly and filtered to Georgia rows before expansion.
- Preconditions check: transform mtime ≤ manifest `generated_at`; validation timestamp ≥ manifest `generated_at`; validation `passed: true`; zero unacknowledged `read_loss` events. Status: FRESH.
- Probe script: `data/_scratch/maternal_tobacco_use_kimi_probes.py` → `data/_scratch/maternal_tobacco_use_kimi_probes.out`.
- `_validation.json`: 22/22 checks passed, including all 27 contract quality SQL checks.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before finalizing the claim register.
