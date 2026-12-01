# Data Review: births_by_payer

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The `births_by_payer` transform faithfully reproduces OASIS's birth payer counts and shares. Independent recomputation from the 26 gzipped JSON payer responses matches gold exactly: 33,280 rows, the full 160-place × 8-payer grid every year, every count equal to bronze, the share formula correct, and the `payer = 'all'` rows identical to the `births` topic. The recording-era pins and the county coding-block screen also hold in fresh recomputation. No data accuracy issue was found.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed on `['year', 'county_fips', 'tract_geoid', 'payer']`.
- Result: `DUPLICATES: 0` — grain holds.

**P2 — Vocabulary anti-joins.**
- Gold `payer` values: `['all', 'medicaid', 'medicare', 'other', 'peachcare', 'private_insurance', 'self_pay', 'unknown']`.
- Gold payers ⊂ contract enum: True. Contract enum ⊂ gold payers: True.
- Bronze payer labels seen: `['All Payors', 'All other payors', 'Medicaid payors', 'Medicare payors', 'Peachcare payors', 'Private Insurance', 'Self-Pay payors', 'Unknown payors']`; all map to the contract enum; unmapped set = `set()`.

**P3 — Marker and sentinel scan.** Scanned string columns `['county_fips', 'tract_geoid', 'payer']` for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'County Summary', 'Selected']`.
- Result: `scan complete` — 0 survivors.

**P4 — Reverse column lineage.**
- Gold columns: `year` (filename/request `Times`), `county_fips` (bronze `Geography` via counties dimension), `tract_geoid` (constant NULL for state/county-only topic), `payer` (bronze `Payor`), `pct_of_births` (derived `num_births / num_births_all_payers`), `num_births` (bronze `Births`), `num_births_all_payers` (all-row `Births` repeated).
- Untraceable columns: none.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 33,280. Actual gold rows: 33,280.
- Manifest `years_processed`: 26. Distinct gold years: 26 (2000–2025).
- Per-year gold rows: 1,280 every year; matches manifest `by_year`.

## Shadow Recomputation

**R1 — Row ledger.** Read every `birth_*_payer.json.gz`, dropped `County Summary` and `Selected Payors Total` rows, extracted the first-copy `Births` value (measure index 0 from the request), mapped `Payor` labels to gold codes, mapped county names to FIPS, and compared to gold `num_births`.
- Bronze rows kept: 33,280 (= 26 years × 1280).
- Full join vs gold: 33,280 rows, 0 mismatches, 0 rows missing on either side.
- Verdict: MATCH.

**R2 — Category tally.** Bronze `Payor` distinct labels exactly the 8 labels in `PAYER_CODES`; no extra label appears in any year. Gold produces exactly the 8 mapped codes. `unmapped_count` = 0.
- Verdict: MATCH.

**R3 — Metric totals.** Summed bronze `Births` per year (including the `all` row) and compared to the sum of gold `num_births` per year.
- Diff max across 26 years: 0.
- Verdict: MATCH.

**R4 — Extremes reachability.** Bronze global max `Births` per year equals gold max `num_births` per year (the Georgia `all` row, e.g., 150,804 in 2007). Bronze min 0 is present in gold as published zeros for unrecorded payers.
- Diff max: 0.
- Verdict: MATCH.

**R5 — Aggregate reconciliation.**
- (a) The seven payers' `num_births` add up to the `all` row's `num_births` on every place-year: 0 mismatches.
- (b) The `none`-response `Births` (no breakdown) equals the payer topic's `payer = 'all'` rows place-for-place and year-for-year: 4,160 place-years compared, 0 mismatches.
- (c) State vs county totals: county `num_births` sum to Georgia's row for every payer-year: 0 mismatches.
- Verdict: MATCH.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years covered are 2000–2025, every year bronze holds. | P5 + distinct gold years | CONFIRMED | Gold years = `[2000,…,2025]`; 26 years × 1,280 rows. |
| C2 | docstring | Grain is place × year × payer, 160 places × 8 payers = 1,280 rows/year. | P1 + P5 + R1 | CONFIRMED | 0 duplicates; 1,280 rows/year; join covers every place-payer. |
| C3 | docstring | Payer list is pinned to the 8 OASIS labels. | P2 + R2 | CONFIRMED | Only the 8 labels appear in any bronze response; all mapped. |
| C4 | docstring | OASIS never suppresses a birth count; counts are never NULL. | R1 + NULL scan | CONFIRMED | `num_births` null count = 0; no coded/fractional/negative counts survive. |
| C5 | docstring | `payer = 'all'` rows equal the `births` topic totals. | R5(b) | CONFIRMED | 4,160 place-years compared, 0 mismatches. |
| C6 | docstring | OASIS's payer birth "rates" divide by the all row's females, not the payer's mothers; not served. | Transform's own `check_payer_rates` count | CONFIRMED | Manifest notes `payer_birth_rates_checked: 26831`; the run stopped on no mismatch. |
| C7 | docstring | Recording eras: 2000–2004 only medicaid/unknown have births; 2005–2006 only unknown; mix from 2008. | Era probe | CONFIRMED | 2000–2004 non-medicaid/unknown births = 0; 2005–2006 non-unknown births = 0. |
| C8 | docstring | Medicare births only in 2013, 2014; PeachCare only in 2013, 2014, 2016. | Era probe | CONFIRMED | `medicare` outside 2013–14 with births = 0; `peachcare` outside 2013/14/16 with births = 0. |
| C9 | docstring | County coding-block screen flags 107 county-years in 39 counties from 2008–2025. | Independent screen | CONFIRMED | Recomputed 107 county-years, 39 counties; matches `CODING_BLOCKS` manifest note. |
| C10 | manifest | 26 files processed, 1,449 bronze rows each, 1,280 gold rows each. | P5 + R1 | CONFIRMED | Files/years match; per-year counts match. |
| C11 | manifest | `categorical_mappings.payer` uses the 8-label map with `unmapped_count = 0`. | P2 + R2 | CONFIRMED | Map keys exactly the bronze labels; no unmapped value. |
| C12 | manifest | `row_counts.total_gold = 33,280`. | P5 | CONFIRMED | Actual gold rows = 33,280. |
| C13 | contract | `payer` enum has exactly the 8 canonical codes. | P2 | CONFIRMED | Gold values == enum values == 8 codes. |
| C14 | contract | `pct_of_births` is a proportion in [0, 1]. | Share check | CONFIRMED | 0 rows outside [0, 1]; 0 formula mismatches where denominator > 0. |
| C15 | contract | `num_births` is count (numerator); `num_births_all_payers` is count (denominator). | R1 + type check | CONFIRMED | Both are non-negative integers; numerator ≤ denominator on every row. |
| C16 | contract | `payer` is `non_additive` for `num_births_all_payers` only. | R5(a) | CONFIRMED | Denominator repeats on payer rows; the seven numerators sum to the all row. |
| C17 | contract | Quality checks hold (share formula, all row = denominator, shares sum to 1, counties add to Georgia, etc.). | Validation report + independent checks | CONFIRMED | All 22 contract quality SQL checks passed; independent recomputation of additivity and state/county equality found 0 mismatches. |
| C18 | contract/structure | `year` is the calendar year from the request `Times`. | Filename-year vs gold-year check | CONFIRMED | Every bronze file's folder/filename year matches the gold `year` for its rows; no offset. |
| C19 | structure doc | Summary rows (`County Summary`, `Selected Payors Total`) are dropped; first value copy read. | R1 row accounting | CONFIRMED | 1,449 decoded rows − 169 summary rows = 1,280 kept rows/year; kept counts match gold. |
| C20 | structure doc | `null` in a response means zero; negative codes are not present for `Births` in the payer breakdown. | R1 + `check_counts` | CONFIRMED | No coded/null/fractional `Births` values in any payer response; zeros kept as 0. |

## Code Findings

Phase 5 opened `transform.py` and the shared `_payer.py` helper. The code paths that could silently fail are guarded:

- `map_payers` first computes `unknown = set(frame[PAYER_DIM]) - set(PAYER_CODES)` and raises before calling `replace_strict(PAYER_CODES)`, so a stray label cannot be silently mapped to a default.
- `add_share` joins the `all` row totals with `validate="m:1"` and raises if any place lacks exactly one `all` row; `check_summary_rows` already proves every place has an `All Payors` row whose count equals the sum of the seven payers.
- `check_counts` raises on any coded, NULL, fractional or negative count for `Births`; the structure doc confirms `Births` has 0 coded cells in the payer breakdown, so the claim that counts are never suppressed is enforced at runtime.
- `finish_year` runs `assert_no_natural_key_collisions` before deduplication and `null_aggregate_geography`; the grain uniqueness probe (P1) confirms no collision survived.
- The `all`-row-vs-`births` cross-check (`check_all_rows_match_births`) uses a full join with `nulls_equal=True` on `county_fips` and raises on any mismatch, so a FIPS-mapping drift would stop the run.

No silent-failure construct was found whose dangerous input occurs in this bronze and whose effect is not already caught by a raised check.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `465691830b659a33343a7689151d15af4f391551182707addb9871d7de327f32`.
- Validation: 22 pass / 0 fail / 0 warning; grain uniqueness, foreign keys, contract quality SQL, geography nulling, and categorical normalization all passed.
- The topic's open product questions (whether to start serving in 2008, whether to NULL PeachCare's 2000–2005 zeros, whether to show `payer = 'all'` whose share is always 1) are explicitly labeled HIGH judgment items for Shane in the transform docstring and are not treated as data bugs.
- Probe coverage: every year (2000–2025), every place (Georgia + 159 counties), every payer (8 codes), every bronze payer response, and the cross-check `none` responses were included in the independent recomputation.
