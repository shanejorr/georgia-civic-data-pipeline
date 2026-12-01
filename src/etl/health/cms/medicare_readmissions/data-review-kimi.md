# Data Review: medicare_readmissions

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 21 confirmed / 0 refuted / 0 unverifiable of 21 registered
**Must-fix count**: 0

## Summary

The `health/cms/medicare_readmissions` pipeline faithfully carries CMS's 30-day hospital readmission count and rate from the shared `geographic_variation` bronze into gold. Independent recomputation from bronze matches the manifest and gold on row counts, suppression tallies, metric sums, extremes, and the state age-bracket partition. No data claims survived refutation.

## Universal Probes

All probes used lazy scans with column projection and the Georgia filter pushed down (`pl.scan_parquet` for gold; `pl.read_json` → lazy `select` + `filter` for bronze).

- **P1 — Grain uniqueness**: `DUPLICATES: 0` on natural key `(year, county_fips, tract_geoid, age_bracket)`.
- **P2 — Vocabulary anti-joins**: Gold `age_bracket` values are `{all, under_65, 65_plus}`; bronze `BENE_AGE_LVL` values are `{All, <65, >=65}`. No unmapped bronze values; contract enum matches gold values produced.
- **P3 — Marker/sentinel scan**: `ACUTE_HOSP_READMSN_CNT` has 49 `*` markers and 0 `NA`; `ACUTE_HOSP_READMSN_PCT` has 49 `*` markers and 0 `NA`. No other sentinel survivors in gold string columns.
- **P4 — Reverse column lineage**: Every gold column traces to a documented source: `year` from `YEAR`; `county_fips` from `BENE_GEO_CD`; `tract_geoid` set to NULL by domain rule; `age_bracket` from `BENE_AGE_LVL`; `readmission_rate` from `ACUTE_HOSP_READMSN_PCT`; `num_readmissions` from `ACUTE_HOSP_READMSN_CNT`. The only readmission columns in bronze are exactly those two (`ACUTE_HOSP_READMSN_CNT`, `ACUTE_HOSP_READMSN_PCT`).
- **P5 — Ledger anchors**: Manifest `total_gold = 1782` matches actual gold row count. Per-year bronze = 163, gold = 162, filtered = 1 across all 11 years; filtered rows are GA-UNKNOWN (`BENE_GEO_CD = 13000`), matching `filtered_explicit_by_reason: unknown_county_13000 = 11`.

## Shadow Recomputation

- **R1 — Row ledger**: Bronze per year = 159 county + 3 state + 1 GA-UNKNOWN = 163. After dropping GA-UNKNOWN, gold per year = 159 county + 3 state = 162. Total bronze 1793 → gold 1782 → filtered 11. Matches manifest exactly.
- **R2 — Category tally**: Bronze `BENE_AGE_LVL` values `{All, <65, >=65}` map 1-to-1 to gold `{all, under_65, 65_plus}` with `unmapped_count = 0`. No bronze age value is lost or fabricated.
- **R3 — Metric totals**: County `num_readmissions` summed independently from bronze matches gold sums exactly per year (e.g., 2014 bronze 43291 = gold 43291; 2024 bronze 28277 = gold 28277). Published county cells per year match the manifest's non-null counts.
- **R4 — Extremes reachability**: Bronze min/max count = 11 / 43307; gold min/max count = 11 / 43307. Bronze min/max rate = 0.0866 / 0.4167; gold min/max rate = 0.0866 / 0.4167. The 11 minimum confirms the published-count floor; no bronze extreme is silently lost.
- **R5 — Aggregate reconciliation**: State age-bracket partition holds exactly: `all - under_65 - 65_plus = 0` readmissions for every year. The `all` rate lies between the bracket rates in every year. Georgia's `all` count exceeds the sum of published counties every year (gap = GA-UNKNOWN + suppressed counties), and the validation's `state_at_least_published_counties` check reports 0 violations.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Key metric is `readmission_rate` (`ACUTE_HOSP_READMSN_PCT`), a proportion on [0,1], published by CMS and never recomputed. | Contract + gold scan | CONFIRMED | Contract declares `unit: proportion`, `key_metric: true`; gold max = 0.4167, min = 0.0866; no values outside [0,1]. |
| C2 | docstring | `num_readmissions` is the numerator of `readmission_rate`, sourced from `ACUTE_HOSP_READMSN_CNT`, `unit: count`. | Contract + R3 | CONFIRMED | Contract declares `metric_component: numerator`, `unit: count`; county sums match bronze exactly. |
| C3 | docstring | `num_om_beneficiaries` is not served in this topic. | P4 lineage | CONFIRMED | Gold columns are exactly `year`, `county_fips`, `tract_geoid`, `age_bracket`, `readmission_rate`, `num_readmissions`; `BENES_OM_CNT` is listed only under `source_columns_not_in_gold.enrollment_context_medicare_enrollment`. |
| C4 | docstring | Georgia state rows keep `age_bracket` (`all`, `under_65`, `65_plus`); county rows are `all` only. | P2 + gold scan | CONFIRMED | County rows with `age_bracket != all`: 0; state rows have all 3 brackets every year. |
| C5 | docstring | The two age brackets partition `all`: readmissions add up exactly and the `all` rate lies between bracket rates. | R5 | CONFIRMED | `all - under_65 - 65_plus = 0` for all 11 years; `all` rate is between bracket rates each year. |
| C6 | docstring | Count and rate are suppressed together on county rows. | P3 + null-mismatch scan | CONFIRMED | 49 `*` markers each in bronze count and rate; gold rows where one is NULL and the other is not: 0. |
| C7 | docstring | A NULL count/rate means the county had fewer than 11 readmissions; every published count is at least 11. | Gold scan | CONFIRMED | Published counts < 11: 0; smallest published count = 11. |
| C8 | docstring | Georgia's rows are never suppressed. | Gold scan | CONFIRMED | Georgia suppressed rows: 0. |
| C9 | docstring | GA-UNKNOWN (`13000`) is fully suppressed and dropped. | P5 | CONFIRMED | 11 bronze rows per year with `BENE_GEO_CD = 13000` filtered; `filtered_explicit_by_reason: unknown_county_13000 = 11`. |
| C10 | docstring | CMS's `NA` (not produced) never occurs in `num_readmissions` or `readmission_rate`. | P3 marker scan | CONFIRMED | `NA` markers in readmission columns: 0. |
| C11 | docstring | `zero_is_real` stays default (true) because CMS suppresses counts under 11 and 0 never occurs. | Gold scan | CONFIRMED | No 0 values in `num_readmissions`; contract declares `zero_is_real: true`. |
| C12 | docstring | `year` is the calendar year of the first (index) hospital stay, 2014–2024. | P5 + gold scan | CONFIRMED | Gold years span 2014–2024 with no gaps; matches bronze `YEAR` values. |
| C13 | docstring | Readmissions never exceed the place's inpatient stays. | R5 cross-check | CONFIRMED | Bronze rows where `ACUTE_HOSP_READMSN_CNT > IP_CVRD_STAYS_PER_1000_BENES × BENES_OM_CNT / 1000`: 0; manifest `readmissions_above_inpatient_stays: 0`. |
| M1 | manifest | `files_processed`: 33 state rows, 1760 county rows; total bronze 1793. | P5 | CONFIRMED | Bronze row counts match exactly. |
| M2 | manifest | Total gold 1782, total filtered 11, 11 years processed. | P5 | CONFIRMED | Gold = 162 × 11 = 1782; filtered = 1 × 11 = 11. |
| M3 | manifest | `age_bracket` mapping: `All→all`, `<65→under_65`, `>=65→65_plus`, `unmapped_count = 0`. | P2 | CONFIRMED | Bronze values seen = `{All, <65, >=65}`; gold values produced = `{all, under_65, 65_plus}`; `unmapped_count: 0`. |
| M4 | manifest | 38 county rows suppressed across all years. | P3 + gold scan | CONFIRMED | Suppressed county rows per year sum to 38 (2+2+1+1+3+5+7+4+5+8). |
| M5 | manifest | `count_matches_rate_check`: 0 cells without a whole-admissions count. | Admissions-whole-number probe | CONFIRMED | Independent recomputation: 0 cells fail the whole-admissions interval test. |
| M6 | manifest | `state_at_least_published_counties`: 0 years where state count is below county sum. | R5 | CONFIRMED | State `all` count exceeds published county sum every year. |
| CO1 | contract | `readmission_rate` is `unit: proportion` with range [0,1]. | Validation + gold scan | CONFIRMED | Validator `percentage_scale: pass`; no values outside [0,1]. |
| CO2 | contract | `num_readmissions` is `unit: count`, non-negative. | Validation + gold scan | CONFIRMED | Validator `data_types: pass`; no negative values. |
| CO3 | contract | `tract_geoid` is always NULL. | Gold scan | CONFIRMED | Rows with non-null `tract_geoid`: 0. |

## Code Findings

Phase 5 inspected `transform.py` after probes were complete. No refuted claims required explanation. Silent-failure constructs were audited against actual bronze inputs:

- **`strict=False` casts** (`gv.cast_values`): used to turn `*` and `NA` into nulls. Verified safe — the only non-numeric strings in `ACUTE_HOSP_READMSN_CNT` / `ACUTE_HOSP_READMSN_PCT` are `*` (49 each) and no `NA`.
- **`replace({'*': None, 'NA': None})`**: same as above; input set is exactly the documented markers.
- **Left join for inpatient-stays cross-check** (`check_inpatient_stays`): the join raises if the row count changes; it did not, and 0 rows violate the plausibility check.
- **`deduplicate_by_levels` with `sort_col=KEY_METRIC`**: documented no-op because the helper asserts unique `(YEAR, BENE_GEO_CD, BENE_AGE_LVL)` keys; bronze row counts confirm no duplicates.
- **`null_aggregate_geography`**: state rows receive NULL `county_fips` and `tract_geoid`; gold scan confirms 3 state rows per year and 0 non-null `tract_geoid` values.
- **`source_columns_not_in_gold` family classification**: every non-readmission bronze column is routed to a declared sibling family or the enrollment context; the run raises on any unknown column. Independent inspection of bronze headers shows exactly two readmission columns, matching `SOURCE_COLUMNS`.

## Notes

- `schema_hash`: `d96c0db2527e1c93eb7781393e450c77afd103d8bcc429872889f577b83f1982`.
- `_validation.json`: all 21 checks passed (`passed: true`), including `contract_quality_sql`, `grain_uniqueness`, `foreign_keys`, `geography_nulling`, `disclosure_control`, and `percentage_scale`.
- Probe coverage: row ledger, category lineage, metric sums, extremes, age partition, suppression consistency, and whole-admissions agreement were all independently recomputed from bronze. No data claim required judgment.
- No early termination was triggered.
