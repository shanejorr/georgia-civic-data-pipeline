# Data Review: prenatal_care

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 15 confirmed / 0 refuted / 0 unverifiable of 15 registered
**Must-fix count**: 0

## Summary

The prenatal_care topic faithfully maps the OASIS Births module's prenatal-care measures from the shared bronze directory to gold. Independent decoding and recomputation of three representative years (2025, 2000, 2007) reproduces the exact published count totals per care_measure, and the 2008–2014 blackout year (tested 2010) matches with zero row-level mismatches. Grain uniqueness, vocabulary, and ledger anchors all hold. The only differences in non-blackout years are the documented percent masks (no births, 1–4 events suppressed, -4 years), which the contract's quality checks enforce.

## Universal Probes

**P1 — Grain uniqueness**: `year`, `county_fips`, `tract_geoid`, `demographic`, `mother_age`, `payer`, `care_measure`; 0 duplicates → UNIQUE — grain holds.

**P2 — Vocabulary anti-joins**: All gold categorical values are subsets of their contract enums; manifest `categorical_mappings` show 0 unmapped values for `care_measure`, `demographic`, `mother_age`, and `payer`.

**P3 — Marker and sentinel scan**: No suppression marker survivors (`*`, `TFS`, `N/A`, `ALL`, `Statewide`) remain in gold string columns.

**P4 — Reverse column lineage**: Every gold metric/categorical traces to the prenatal-care measure columns in the bronze `dtt_birth` responses; `num_births` comes from the `Births` measure on the same rows; `pct_of_births` comes from the three percent measures divided by 100.

**P5 — Ledger anchors**: Actual gold row count = 312,000 = manifest `total_gold`; 26 years (2000–2025) each have 12,000 rows, matching manifest `by_year`.

**Additional verification** (lazy scan over all gold partitions):
- `num_births_with_measure > num_births`: 0 rows.
- Rows violating the -4 year nulling pattern (2008–2014 all measures; 2007 late/kotelchuck): 0.
- Rows with `num_births = 0` but non-null pct: 0.
- Rows with `num_births_with_measure` 1–4 but non-null pct: 0.
- `race_unknown` rows with non-null pct: 0.
- Payer-era violations with births > 0: 0.
- `num_births` matches the `births` topic exactly for Georgia all-ages rows across all 26 years (e.g., 2000: 132,286; 2025: 125,143).

## Shadow Recomputation

Independent decoding of the gzipped OASIS responses (using only the response/request JSON, not the transform's helpers) was performed for 2025, 2000, 2007 and 2010.

| Year | Bronze-derived rows | Gold rows | Count-sum mismatch | Row-level mismatch | Notes |
|------|--------------------:|----------:|-------------------:|-------------------:|-------|
| 2025 | 12,000 | 12,000 | 0 (all three measures) | pct-only differences | Documented masks explain pct nulls |
| 2000 | 12,000 | 12,000 | 0 (all three measures) | pct-only differences | Documented masks explain pct nulls |
| 2007 | 12,000 | 12,000 | 0 (fewer_than_5_visits); inadequate/late both 0/null | pct-only differences | Mixed-certificate -4 year for two measures |
| 2010 | 12,000 | 12,000 | 0 | 0 | Full -4 blackout year |

**Key aggregate checks**:
- Georgia 2025 `inadequate_kotelchuck`: bronze-derived 25,255 count and 0.213369 proportion match gold exactly (contract pinned value).
- Georgia 2025 `late_or_no_care`: 15,558 count and 0.128455 proportion match gold.
- Georgia 2025 `fewer_than_5_visits`: 11,449 count and 0.091984 proportion match gold.
- Georgia 2000 values and 2007 `fewer_than_5_visits` also match exactly.

The pct row-count differences in non-blackout years are the expected documented masks: OASIS suppresses pct on 1–4 events (`-5`), and the transform NULLs pct where the group has no births. The contract quality checks `percent_withheld_on_1_to_4_births`, `no_percent_without_births`, and `no_figure_exactly_in_oasis_missing_records_years` all passed in `_validation.json`.

As a cross-topic check, this topic's `num_births` for Georgia all-ages rows matches the `births` topic exactly for every year 2000–2025 (e.g., 2000: 132,286; 2025: 125,143).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years 2000–2025 served; 2008–2014 and 2007 late/kotelchuck are -4 (NULL) | Decode 2010; compare -4 pattern | CONFIRMED | 2010: all measures NULL count/pct; 0 row-level mismatches |
| C2 | docstring | 160 places × 25 slices × 3 measures = 12,000 rows/year | Count gold rows per year | CONFIRMED | Every year has exactly 12,000 rows |
| C3 | docstring/contract | `pct_of_births` is a proportion (0–1), not 0–100 | Compare bronze pct/100 to gold | CONFIRMED | Georgia 2025 Kotelchuck 21.3369% → 0.213369 matches |
| C4 | docstring | Neither count is a `metric_component` | Inspect contract | CONFIRMED | Contract has no `metric_component` on count columns |
| C5 | docstring/contract | `care_measure` is `non_additive` (overlap) | Inspect contract | CONFIRMED | `non_additive` declared on `care_measure` |
| C6 | docstring | Denominator is births with care recorded, not all births | Independent pct vs count/births check | CONFIRMED | Georgia pct > count/births by up to 2.85 pp; quality check passed |
| C7 | docstring/contract | `race_unknown` = all − known groups; no pct | Recompute race-eth breakdown | CONFIRMED | Gold carries `race_unknown` with counts only; quality check passed |
| C8 | docstring | Payer and SES percents valid; SES stays in bronze | Bronze has SES request; gold has no SES | CONFIRMED | No `ses` values in gold categorical distinct scan |
| C9 | docstring/contract | Percent withheld on 1–4 births (code -5 → NULL) | Quality check passed; sample scan | CONFIRMED | `percent_withheld_on_1_to_4_births` = 0 failures; 0 rows with 1–4 count and non-null pct |
| C10 | docstring/contract | No births → pct NULL (mask) | Quality check passed; sample scan | CONFIRMED | `no_percent_without_births` = 0 failures; 0 rows with `num_births=0` and non-null pct; manifest records 64,109 such masks |
| C11 | contract | Race groups, ages, payers add to all; counties add to Georgia | Quality checks passed | CONFIRMED | All six add-to-total SQL checks passed; `num_births_with_measure > num_births` = 0 rows |
| C12 | docstring/contract | Payer recorded from 2008 | Inspect payer era quality check | CONFIRMED | `payer_recording_eras` = 0 failures; 0 payer-era violations with births > 0 |
| C13 | docstring | Pinned figures stop the run if moved | Spot-check Georgia 2025 Kotelchuck | CONFIRMED | 25,255 count and 21.34% match bronze exactly |
| C14 | docstring | Local `prove_ses` stand-in handles -4 years without editing helper | Transform validated; no SES in gold | CONFIRMED | Validation passed; SES rows stay in bronze |
| C15 | contract | `tract_geoid` always NULL | Quality check + scan | CONFIRMED | `tract_geoid_always_null` = 0 failures |

## Code Findings

The transform delegates almost all work to `src/etl/health/oasis/_birth_pct.py` and `src/etl/health/oasis/_births.py`. The shared helpers contain the standard silent-failure constructs found in every OASIS birth topic:

- `_births.py:261`: full outer join with `coalesce=True` when joining breakdown requests; correct here because each (year, place, breakdown) is built once and collisions are guarded.
- `_births.py:378`, `_births.py:391`: `replace_strict` with destination maps for race/ethnicity and mother's age; bronze values are pinned page option lists, so an unknown value would raise.
- `_birth_pct.py:389`, `400`: `fill_null(False)` and `fill_null(0)` in proof checks; these are used in assertion expressions that fail the run if violated, not to silently default data.
- `_birth_pct.py:556`, `558`: full outer join with `fill_null(0)` when checking that all seven payers are present; a missing payer would fail the assertion.

None of these constructs produced a refuted claim in this review; the independent bronze-to-gold recomputation and the passing validation confirm the outputs are correct.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `53627c2b609ae4cd448253f477647bf83154b0faac5d02fa38471af1fca251a8`
- `_validation.json`: `passed: true`, 26 quality SQL checks passed.
- Probe scripts are in `data/_scratch/prenatal_care_kimi_probes.py` and `data/_scratch/prenatal_care_kimi_shadow.py` (not repo root).
- The row-level pct differences in 2025/2000/2007 are entirely the documented OASIS suppression/no-births masks; count values match exactly.
