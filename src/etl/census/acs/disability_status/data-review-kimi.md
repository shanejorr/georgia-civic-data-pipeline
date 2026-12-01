# Data Review: disability_status

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 0 unverifiable of 28 registered
**Must-fix count**: 0

## Summary

The `census/acs/disability_status` pipeline faithfully maps ACS B18101 / C18108 / S1810 bronze into the claimed 29-row-per-geography gold structure. Independent bronze→gold recomputation for state, county, tract and district samples matched on every count, derived rate, and margin; all partition/additivity checks held; and the targeted code audit found no silent-failure condition with a dangerous bronze input. No required fixes.

## Universal Probes

| Probe | Result | Key evidence |
|-------|--------|--------------|
| P1 — Grain uniqueness | PASS | grain `year, county_fips, district_code, tract_geoid, demographic, age_bracket, race_iteration`; DUPLICATES: 0 |
| P2 — Vocabulary anti-joins | PASS | `demographic`: gold⊄enum = ∅, enum⊄gold = ∅; `age_bracket`: ∅/∅; `race_iteration`: ∅/∅ |
| P3 — Marker/sentinel scan | PASS | No marker survivors; 0 rows with negative `disability_rate`; 0 rows with negative `disability_rate_moe` |
| P4 — Reverse column lineage | PASS | Every gold column traces to a bronze cell / filename year / documented derivation (see Claim Register) |
| P5 — Ledger anchors | PASS | manifest `total_gold` 454720 == actual 454720; 5 years × 90,944 rows; 3,136 geographies/year; 29 rows per geography |

Additional set-level checks run with P5: every geography carries exactly 29 rows (min=max=29); detail-level row counts are state 145, county 23,055, district 26,100, tract 405,420.

## Shadow Recomputation

| Recompute | What was independently derived | Gold/manifest comparison | Verdict |
|-----------|--------------------------------|--------------------------|---------|
| R1 — State totals 2024 | B18101_001E sum over counties, S1810_C02_001E sum, C18108 band sums | County sums: B18101_001E = 10,746,448 (state 10,746,448); S1810_C02_001E = 1,409,891 (state 1,409,891); C18108_003E sum = 95,032 (state 95,032) | MATCH |
| R2 — County sample (Appling 13001, 2024) | B18101 total 18,154; S1810 with 2,891; C18108 one-type sum 1,663; two+ sum 1,228; white race 12,290 / 2,351 | Gold total row: num_population 18,154, num_with_disability 2,891, num_one_disability 1,663, num_two_plus_disabilities 1,228; white race row: num_population 12,290, num_with_disability 2,351 | MATCH |
| R3 — Tract sample (13073030503, 2024) | B18101 total 12,290; S1810 with 2,567; C18108 one-type 1,084; two+ 1,483; male under_5 with 0 / universe 373 | Gold total row matches counts; male under_5 rate 0.0, MOE 0.119403; boundary model recomputed 0.119403220 | MATCH |
| R4 — District sample (district_code 660 / SDU 02280, 2024) | B18101 total 609,352; S1810 with 56,288; S1810_C03_001 9.2 ±0.4 | Gold total row: num_population 609,352, num_with_disability 56,288, disability_rate 0.092374, disability_rate_moe 0.004 | MATCH |
| R5 — Derived MOE formula | Recomputed `moe_ratio` on first 1,000 sex×age rows from served components | 0 mismatches against gold `disability_rate_moe` | MATCH |
| R5 — Published C03 margin grid | `disability_rate_moe × 1000` should be whole number on published rows | 0 rows off the 0.1-point grid | MATCH |
| R5 — Geographic additivity | County and tract totals should sum to state totals for the total row | County→state total mismatches: 0 for all four count columns; tract→state total mismatches: 0 | MATCH |
| R5 — Exact partitions | Sex and age member rows should sum to `all` rows | Sex partition mismatches: 0; age partition mismatches: 0 | MATCH |
| R5 — C18108 identity | `num_one_disability + num_two_plus_disabilities = num_with_disability` | 0 mismatches | MATCH |
| R5 — Race-row structure | `race_iteration != 'all'` only at `demographic='all'` and `age_bracket='all'` | 0 violating rows | MATCH |

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × geography × demographic × age_bracket × race_iteration; 29 rows per geography. | P1 + per-geo row count | CONFIRMED | P1 DUPLICATES: 0; min/max rows per geography = 29/29 |
| C2 | docstring | `year` is the ACS vintage end year taken from the filename. | Bronze filename inspection + gold year distribution | CONFIRMED | Gold years {2020,2021,2022,2023,2024}; filenames `acs5_{vintage}_...` |
| C3 | docstring | Single era 2020–2024; no column-based era detection; schema drift hard-fails via `require_columns`. | Bronze file grouping matches expected 5×4×(3+9) set; transform `group_bronze_files` hard-fails on drift | CONFIRMED | 240 JSON files; transform passed validation |
| C4 | docstring | B18101 provides the 12 sex×age rows (male/female × 6 brackets); counts and margins are the published B18101 cells. | Appling / tract sample B18101 cells vs gold sex×age rows | CONFIRMED | Appling male under_5: B18101_003E=501, B18101_004E=24 → gold num_population=501, num_with_disability=24 |
| C5 | docstring | S1810 provides the 9 aggregate rows (all×all, each sex×all, all×each age); counts asserted equal to B18101 sums; margins are S1810's published C03 margins. | `_assert_s1810_rows` runs before serving; county/state sums match | CONFIRMED | State S1810_C02_001E 1,409,891 = sum of county B18101 with-disability cells |
| C6 | docstring | Race rows (8 values) come from S1810 rows 005–012 only, published at all sexes × all ages; row 004 (White incl. Hispanic) is read but not served. | Gold race iteration set; race-row structure check | CONFIRMED | Gold race_iteration values = contract enum; 0 rows with race_iteration≠'all' and (demographic≠'all' or age_bracket≠'all') |
| C7 | docstring | Race iterations overlap (race-alone groups include Hispanic members) and must not sum to `all`; documented non-additive. | Race rows within total check + contract non_additive declaration | CONFIRMED | `race_iterations_within_total` quality check passed; white+hispanic never exceeds total |
| C8 | docstring | `num_one_disability` / `num_two_plus_disabilities` are served only on the total row as the exact sum of C18108's three age bands. | C18108 identity + only-on-total check | CONFIRMED | C18108 split mismatches: 0; only total rows carry non-NULL split |
| C9 | docstring | `disability_rate` is always derived as `num_with_disability / num_population`. | Rate reconciliation quality check + sample recomputation | CONFIRMED | `rate_reconciles_with_components` passed; Appling rate 2,891/18,154 = 0.159249 matches gold |
| C10 | docstring | A zero/NULL universe yields a NULL rate and margin (not suppression). | Co-null checks + sentinel scan | CONFIRMED | `disability_rate_null_without_valid_components` and `disability_rate_present_with_valid_components` both 0 |
| C11 | docstring | `disability_rate_moe` on aggregate/race rows is S1810's published C03 margin ÷ 100, rounded to 3 decimals. | Published C03 grid check + Appling white race margin | CONFIRMED | 0 rows off 0.1-point grid; Appling white MOE 0.028 = 2.8/100 |
| C12 | docstring | `disability_rate_moe` on sex×age rows is derived via the Census ratio formula (boundary model for 0/100, addition-form fallback, then NULLed if >1.0). | Derived MOE recomputation on 1,000 rows + tract boundary sample | CONFIRMED | 0 derived MOE mismatches; tract 13073030503 male under_5 boundary model = 0.119403220 matches gold 0.119403 |
| C13 | docstring | ACS annotation sentinels (`≤ -222,222,222`) are NULLed before any sum or ratio. | Sentinel scan + manifest masked_values | CONFIRMED | P3 found no marker survivors; manifest records sentinel NULLing on S1810_C03_*M columns |
| C14 | docstring | District rows map Census SDU codes to GCD `district_code` for standard districts only; 00003 and 99999 drop. | SDU mapping probe + district row count | CONFIRMED | Bronze unmatched SDUs = ['00003', '99999']; 180 districts/year × 5 years = 26,100 district rows |
| C15 | manifest | 454,720 total gold rows; 90,944 per year; 3,138 bronze rows per year. | P5 ledger anchors | CONFIRMED | manifest total_gold 454720 == actual 454720; by_year gold 90944 each; bronze 3138 each |
| C16 | manifest | 10 rows filtered_explicit total: SDU codes 00003 and 99999 per year. | District bronze unmatched SDU check | CONFIRMED | 2 unmatched SDUs × 5 years = 10; codes exactly 00003 and 99999 |
| C17 | manifest | `categorical_mappings` has `unmapped_count = 0` for demographic, age_bracket, race_iteration. | P2 vocabulary + manifest inspection | CONFIRMED | All three mappings show unmapped_count 0 |
| C18 | manifest | `metric_stats` recorded for all 10 metric columns across all 5 years. | Manifest inspection | CONFIRMED | 10 metric keys, each with 2020–2024 |
| C19 | contract | `disability_rate` is a proportion on [0,1] and is the sole `key_metric`. | Quality checks + metric role | CONFIRMED | `disability_rate_within_unit_interval` = 0; contract `key_metric: disability_rate` |
| C20 | contract | Count metrics are non-negative (`unit: count`); proportion MOEs are on [0,1]. | Quality checks | CONFIRMED | All `*_non_negative` checks = 0; `disability_rate_moe_within_unit_interval` = 0 |
| C21 | contract | `demographic` and `age_bracket` are exact partitions (male+female=all; six ages=all). | Partition checks | CONFIRMED | `sex_partition_sums_to_all` = 0; `age_partition_sums_to_all` = 0 |
| C22 | contract | County and tract rows sum exactly to the state row for the four count columns. | Geographic additivity recomputation | CONFIRMED | County→state and tract→state total mismatches: 0 for all four counts |
| C23 | contract | Exactly one geography FK is populated per row; state rows have all NULL. | Geography FK check | CONFIRMED | `at_most_one_geography_fk_per_row` = 0 |
| C24 | contract | `race_iteration` is non-additive and only appears with `demographic='all'` and `age_bracket='all'`. | Race-row checks | CONFIRMED | `race_rows_only_at_all_sexes_and_ages` = 0 |
| C25 | contract | Count margins are always present when their estimate is present. | Quality check | CONFIRMED | `count_margins_present_with_estimates` = 0 |
| C26 | bronze-data-structure | S1810 C03 percent sentinels `-666666666.0` / `-222222222.0` become NULL (zero universe). | Sentinel scan + zero-universe semantics | CONFIRMED | No negative or sentinel residuals in gold; zero-universe rows have NULL rate and MOE |
| C27 | bronze-data-structure | B18101 and C18108 publish no suppression markers in these tables. | Sentinel scan on served count cells | CONFIRMED | Manifest masked_values for count cells are only S1810_C03_*M; no B18101/C18108 sentinel rows served |
| C28 | limitations | Disability definition is ACS six-question, not IDEA; universe excludes institutionalized/active-duty; race iterations overlap; consecutive vintages share sample. | Contract prose consistency with bronze | CONFIRMED | Topic scope matches B18101/C18108/S1810 universe labels; no IDEA data in bronze |

## Code Findings

No refuted claims, so this section records the silent-failure constructs audited and their bronze-input verdicts.

- **`strict=True` numeric casts** (`transform.py` lines 906–909). All cast columns are drawn from `INT_VARIABLES` / `FLOAT_VARIABLES`, which include only raw `*E`/`*M` cells. The bronze structure doc reports "No JSON nulls and no empty strings," and the sample reads showed clean numeric strings. A non-numeric value would raise and is therefore safe.
- **Inner joins with `validate="1:1"`** in `_acs.merge_batches` and `transform.py:887`. A lost row or NAME mismatch raises; the manifest records each batch only after the join succeeds. Bronze batch counts matched the expected 3 detailed / 9 subject batches per (vintage, level).
- **`_acs.sdu_to_district_code` left join** (`transform.py:1148`, `_acs.py:292`). Unmatched SDUs are logged, recorded on the manifest, and capped at `MAX_DROPPED_SDUS = 5`. Bronze contained exactly the two documented unmatched codes (`00003`, `99999`), so no silent drop beyond the documented pair.
- **`_acs.null_sentinels` (`<= SENTINEL_THRESHOLD`)**. Threshold is `-222_222_222`; bronze sentinels are `-888888888`, `-666666666.0`, `-222222222.0` — all caught. The manifest records every mask.
- **`moe_ratio` boundary vs interior branch**. The exact-product test `(moe_num * den) <= (num * moe_den)` decides the addition/subtraction form, avoiding Float64 radicand noise. The contract quality check mirrors this logic and passed on all rows.
- **`null_moe_over_one`** (`transform.py:1132`). Derived proportion MOEs above 1.0 are NULLed and recorded; no such value appears in served gold without a mask entry.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- **Schema hash**: `647d06822af8af310d93337b586725600c6e638f369a704ae2c28b66bb89fd9b` (contract `customProperties.schema_hash`).
- **Validation**: 26 checks passed, 0 failed, 0 warnings (`scripts/validate_topic.py census disability_status`).
- **Freshness**: transform mtime ≤ manifest `generated_at`; validation timestamp ≥ manifest `generated_at`; 0 unacknowledged `read_loss` events.
- **Probe coverage**: Independent recomputation covered state totals, one county, one tract, one district, and 1,000 sex×age derived-MOE rows. Set-level checks covered grain, vocabulary, sentinels, partitions, geographic additivity, and race-row structure across the full gold table.
