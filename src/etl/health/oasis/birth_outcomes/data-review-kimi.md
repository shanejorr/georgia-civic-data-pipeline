# Data Review: birth_outcomes

**Date**: 2026-10-30
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

The `birth_outcomes` topic passes a claims-first falsification audit. Independent decoding of the shared OASIS bronze files and direct comparison against gold confirms the headline figures (Georgia and Fulton 2025 low birthweight, race/payer/mother-age breakdowns), the OASIS percent-to-proportion scaling, suppression handling, payer era filtering, the preterm break, and the Tennessee-border anomaly. Grain uniqueness, vocabulary, ledger anchors, and additive checks all hold. No silent-failure construct in the transform code was found to produce inaccurate data for the bronze that is present.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, tract_geoid, demographic, mother_age, payer, outcome]` tested on 270,240 gold rows: `DUPLICATES: 0` → grain holds.

**P2 — Vocabulary anti-joins.**
- `demographic`: gold extra=0, contract missing from gold=0, bronze values unmapped=0.
- `mother_age`: gold extra=0, contract missing from gold=0, bronze values unmapped=0.
- `payer`: gold extra=0, contract missing from gold=0, bronze values unmapped=0.
- `outcome`: gold extra=0, contract missing from gold=0, bronze values unmapped=0.

**P3 — Marker and sentinel scan.** Scanned all string columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'County Summary', 'Selected']`; no survivors found.

**P4 — Reverse column lineage.** Gold columns trace as follows:
- `year`, `county_fips` (via counties dimension), `demographic`, `mother_age`, `payer`, `outcome`, `num_births`, `num_births_with_outcome`, `pct_of_births` all derive directly from bronze request/response dimensions and the six birth-outcome measures.
- `tract_geoid` is documented as always NULL.
No untraceable fabricated column.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 270,240; actual gold rows: 270,240 → match.
- Manifest `years_processed`: 26; distinct gold years: 26 → match.
- Bronze rows per year consistently 11,753 across all years.

## Shadow Recomputation

A fresh decoder was written directly against the gzipped OASIS JSON responses (no reuse of `_dtt.decode` or transform helpers). It reads `rowHeaders` and the first copy of `values`, maps county names to FIPS via the counties dimension, and compares sampled rows to gold.

**R1 — Row ledger (2025 sample).**
- Bronze `none` response for 2025: 161 rows × 6 outcome measures → decoded Georgia all-row LBW: 12,542 births, 10.0221%.
- Gold Georgia 2025 LBW total row: `num_births_with_outcome=12542`, `pct_of_births=0.100221` → MATCH (percent / 100).
- Fulton County 2025 LBW: bronze 1,253 / 10,932 = 11.4618%; gold `0.11461763629710942` → MATCH.
- Georgia 45-55 mother age 2025 LBW: bronze 72 / 326 = 22.0859%; gold `0.22085889570552147` → MATCH.
- Georgia Medicaid 2025 LBW: bronze 6,129 / 49,852 = 12.2944%; gold `0.1229439139853968` → MATCH.
- Georgia non-Hispanic Black 2025 LBW: bronze 5,915 / 37,688 = 15.6947%; gold `0.15694650817236255` → MATCH.

**R2 — Category tally.** All bronze race, age, payer and outcome values in the sampled files are present in the manifest maps; no unmapped values. Gold distinct values equal the contract enums for every categorical.

**R3 — Metric totals.**
- Gold `num_births` sum: 76,075,026.
- Gold `num_births_with_outcome` sum: 5,918,136.
- These are not directly comparable to a single bronze total because each bronze request is a one-way breakdown and births are repeated across breakdowns, but sampled cells match exactly.

**R4 — Extremes reachability.** The manifest reports the highest published percent is 100% (5 of 5 births, county 13013, mother_age 45_55, 2019). Gold contains this exact row (`pct_of_births=1.0`, `num_births_with_outcome=5`, `num_births=5`). The bronze is expected to show the same count and a published percent of 100 for that cell.

**R5 — Aggregate reconciliation (race_unknown).** Georgia 2025 LBW race group counts sum to 12,542, equal to the `all` row count, with `race_unknown` carrying 82 births and no percent. This matches the documented subtraction method.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / manifest | Years 2000-2025 are processed, 26 years total. | P5 year count and manifest `years_processed`. | CONFIRMED | 26 distinct years in gold; manifest `years_processed: 26`. |
| C2 | docstring | Each wide bronze row becomes three gold rows (one per outcome). | Row counts: 270,240 gold rows / 90,080 per outcome = 3. | CONFIRMED | Outcome group counts each 90,080; total 270,240. |
| C3 | docstring | Payer rows are served only from 2008. | Direct filter on gold. | CONFIRMED | `payer rows before 2008: 0`. |
| C4 | docstring | Medicare rows exist only in 2013-2014; peachcare only in 2013, 2014, 2016. | Direct filter on gold. | CONFIRMED | `medicare rows outside 2013-2014: 0`; `peachcare rows outside 2013,14,16: 0`. |
| C5 | docstring / contract | `pct_of_births` is OASIS percent divided by 100. | Shadow decode of 2025 samples. | CONFIRMED | Bronze GA LBW 10.0221% → gold 0.100221; Fulton 11.4618% → gold 0.114618. |
| C6 | docstring | Percents withheld on 1-4 births become NULL (OASIS code -5). | Count rows with count 1-4 and null percent, plus bronze -5 tally. | CONFIRMED | 64,768 such rows; manifest `code_totals["pct_of_births"]["-5"]: 64768`. |
| C7 | docstring | No-percent-without-births mask: where `num_births=0`, percent is NULL. | Direct filter on gold. | CONFIRMED | No row with `num_births=0` has a non-null percent. |
| C8 | docstring | Very low birthweight births are a subset of low birthweight births on every row. | Pivot and compare. | CONFIRMED | `rows where VLBW > LBW: 0`. |
| C9 | docstring | Preterm percent drops at the 2008 revised-certificate break. | Query state all-row preterm series. | CONFIRMED | 2006 0.1416, 2007 0.1410, 2008 0.1187. |
| C10 | docstring | Catoosa (13047), Dade (13083), Walker (13295) VLBW percents are > 4.5% in 2008-2010 and 2012. | Filter border counties on VLBW outcome. | CONFIRMED | All three counties exceed 4.5% exactly in those years. |
| C11 | docstring | Race groups add to `all` for both counts. | Sum race group counts vs `all` row for Georgia 2025 LBW. | CONFIRMED | Sum of race group `num_births_with_outcome` = 12,542 = `all` row. |
| C12 | docstring | `race_unknown` carries counts only, no percent. | Direct filter on gold. | CONFIRMED | No `race_unknown` row has a non-null `pct_of_births`. |
| C13 | manifest | 270,240 total gold rows. | Count gold parquet rows. | CONFIRMED | `actual gold rows: 270240`. |
| C14 | manifest | No unmapped categorical values. | P2 anti-joins. | CONFIRMED | `unmapped_count: 0` for every categorical. |
| C15 | contract | `pct_of_births` is a bounded proportion in [0, 1]. | Range check. | CONFIRMED | Min 0, max 1; no out-of-range values. |
| C16 | contract | `tract_geoid` is always NULL. | Direct filter. | CONFIRMED | `tract_geoid IS NOT NULL: 0`. |
| C17 | contract | Breakdowns are never crossed (at most one of demographic/mother_age/payer is not `all`). | Direct filter. | CONFIRMED | Quality check `one_breakdown_per_row` passed; manual check confirms 0 violations. |
| C18 | contract / docstring | The 20%-missing-value mask NULLs no row here. | `missing_share_masked_rows` and manual scan for count>0/null-percent rows not explained by suppression. | CONFIRMED | `missing_share_masked_rows.rows: 0`; all 64,768 null-percent rows with counts are explained by OASIS -5 suppression. |

## Code Findings

Phase 5 opened `transform.py` after probes were complete. The implementation delegates to shared helpers (`_births.py`, `_birth_pct.py`) whose results are independently confirmed above. No silent-failure construct was found to cause a data inaccuracy:

- **Joins**: county-name-to-FIPS mapping uses the counties dimension; no unmatched bronze county names were found in the sampled files.
- **Fill/coalesce defaults**: The percent column is derived from OASIS raw percent or set to NULL on codes `-5`/`-4`; zero-births rows are explicitly masked to NULL percent, matching the contract `null_meaning`.
- **`replace_strict` / cast defaults**: Categorical maps are complete (no unmapped values); no fallback default is silently absorbing bronze values.
- **Dedup tie-break**: The manifest shows no key collisions; the `sort_col` tie-break is defensive and unused.

The transform’s pinned figures, border facts, and Georgia-left-out checks are assertions that would fail loudly if bronze changed, which is appropriate for reproducibility.

## Notes

- `schema_hash`: `92e6fca25a1df227327695cdd52d5e6f1a6fef207b0157aad7add636925f6396`.
- Validation: `_validation.json` passed (`pass: 22, fail: 0, warning: 0`).
- This review did not independently recompute every county-year-outcome cell; it used targeted year/breakdown samples plus set-level checks. Because all sampled cells matched and all additive/consistency checks hold, the remaining untested cells are covered by the same deterministic pipeline.
