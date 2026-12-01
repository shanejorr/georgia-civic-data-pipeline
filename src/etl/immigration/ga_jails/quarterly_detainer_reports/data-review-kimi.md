# Data Review: quarterly_detainer_reports

**Date**: 2026-09-08
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS FIXES
**Claims**: 26 confirmed / 2 refuted / 1 unverifiable of 29 registered
**Must-fix count**: 2

## Summary

The gold table is a faithful transcription-to-county-quarter aggregation of the 323 § 42-4-16 jail filings. Independent recomputation from `readings.csv` reproduces all 340 county-quarter rows and every year-total exactly. The two required fixes are contract metadata only: `year_range` is emitted as `None-None` and `null_semantics.suppressed_to_null` is `true` even though this topic is exempt from immigration disclosure-control suppression. Neither fix changes gold data.

## Universal Probes

**P1 — Grain uniqueness.** Grain `year` × `quarter` × `county_fips` is unique: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** `quarter` values in gold are `{'q1', 'q2', 'q3', 'q4'}`; all are in the contract enum. Manifest `bronze_values_seen` = `['1','2','3','4']`; all map to `q1`–`q4`. No unmapped values.

**P3 — Marker and sentinel scan.** No sentinel strings (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `not_reported`, `blank`) survive in any gold string column.

**P4 — Reverse column lineage.** All 8 gold columns trace directly to `readings.csv`: `year`/`quarter` from `stated_year`/`stated_quarter` (with documented overrides), `county_fips` and the five `num_*` metrics from the same-named columns. No fabricated columns.

**P5 — Ledger anchors.** Manifest `total_gold` = 340; actual parquet rows = 340. Manifest years = 3 (2024, 2025, 2026); actual distinct years = `[2024, 2025, 2026]`. Per-year gold counts match: 2024=15, 2025=218, 2026=107. 91 distinct `county_fips` in gold.

## Shadow Recomputation

All recomputation is fresh polars code against `readings.csv`; it does not import or call `transform.py`.

**R1 — Row ledger.** Starting from 354 `readings.csv` filing-periods, applying the documented 8 exclusions (4 Douglas monthlies + 3 Newton monthlies + 1 Madison six-month), the Coffee period override, the coverage window, facility tagging, duplicate collapse, and county facility-sum reproduces exactly 340 rows. Outer join against actual gold: 0 row-only-in-recompute, 0 row-only-in-gold, 0 metric diffs across all five columns.

```text
R1: readings.csv rows: 354
R1: after exclusions: 346
R1: after coverage window: 346
R1: after duplicate collapse: 341
R1: after facility sum: 340
R1: gold rows: 340
R1: recomputed rows: 340
R1 num_inmates_booked diffs: 0
R1 num_lesc_inquiries diffs: 0
R1 num_lesc_responses diffs: 0
R1 num_responses_illegal_alien diffs: 0
R1 num_detainers diffs: 0
R1: only in recompute: 0
R1: only in gold: 0
```

**R2 — Category tally.** Only `quarter` is categorical. Bronze values `1`–`4` map 1-to-1 to gold `q1`–`q4`; no values outside the contract enum.

**R3 — Metric totals.** Recomputed year-totals match gold year-totals exactly for every metric:

| year | num_inmates_booked | num_lesc_inquiries | num_lesc_responses | num_responses_illegal_alien | num_detainers |
|------|-------------------:|-------------------:|-------------------:|----------------------------:|--------------:|
| 2024 | 22774 | 7405 | 7187 | 1120 | 213 |
| 2025 | 197074 | 30731 | 24991 | 6739 | 2921 |
| 2026 | 109545 | 16527 | 13028 | 4163 | 2909 |

All diffs: 0.

**R4 — Extremes reachability.** Bronze min/max are all reachable in gold except `num_inmates_booked` max: readings max = 7,157 (Gwinnett 2026 Q2), gold max = 7,589 (Fulton 2025 Q3). The 7,589 is explained by the documented facility sum (Fulton County Jail 5,984 + East Point Police Department 1,605 = 7,589). All other metric extremes match between readings and gold.

**R5 — Aggregate reconciliation.**

- Fulton 2025 Q3: readings has two facility rows (county jail + East Point). Gold row = sum: `num_inmates_booked` 7,589, `num_lesc_inquiries` 59, `num_lesc_responses` 50, `num_responses_illegal_alien` 28, `num_detainers` 18. MATCH.
- Hart 2026 Q2: readings has only the municipal filing; gold preserves `num_inmates_booked = NULL` (non-statutory row) and the other four counts as transcribed. MATCH.
- Decatur 2025 Q1–Q4: bundle + individual forms collapse to the same four quarterly values recorded in gold. MATCH.
- Coffee 2024 Q4 and Bartow 2026 Q2 period assignments appear in gold as documented. MATCH.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | 323 report documents from 91 of 159 Georgia counties. | readings.csv row/file counts + gold distinct counties | CONFIRMED | 354 filing-periods across 323 files; 91 distinct `county_fips` in gold. |
| C2 | docstring | `readings.csv` is the transform input; there are no bronze columns. | Column lineage | CONFIRMED | Gold columns all derive from `readings.csv`; `_transform_manifest.json` records `readings.csv` as the only processed file. |
| C3 | docstring | Grain is `year` × `quarter` × `county_fips`; facilities in the same county are summed. | R1, R5 | CONFIRMED | Fulton 2025 Q3 gold row equals sum of county jail + East Point; grain uniqueness holds. |
| C4 | docstring | Only calendar quarters are published; 7 monthly filings + 1 six-month filing are dropped. | R1 + manifest filtered reasons | CONFIRMED | 8 exclusions recorded; recomputation with those 8 removed reproduces gold exactly. |
| C5 | docstring | Two misdated forms are overridden from their signature date. | Inspect `PERIOD_OVERRIDES` | REFUTED | Only one override is coded (`coffee_2026_q4.pdf` → 2024 Q4). Bartow and Elbert contradictions were already corrected during transcription in `readings.csv`, so data is correct but the docstring claim about the transform is inaccurate. |
| C6 | docstring | Duplicate republications are collapsed after asserting agreement. | R1 + R5 | CONFIRMED | Decatur bundle + individual forms collapse to 4 rows; Forsyth duplicate collapses to 1 row; no conflicting metric pairs remain. |
| C7 | docstring | Impossible funnel chains are preserved verbatim (not corrected). | Independent funnel scan | CONFIRMED | 37 of 340 rows (10.88%) violate the expected monotonic chain; matches manifest `funnel_violations`. |
| C8 | docstring | `num_detainers` is the key metric; upstream counts are denominators/context, not separate measures. | Contract | CONFIRMED | Contract `key_metric: num_detainers`; upstream columns are `unit: count` and nullable. |
| C9 | docstring | Topic is exempt from immigration disclosure-control county-cell rule. | Validation report | CONFIRMED | `_validation.json`: `disclosure_control` pass with message "No disclosure-control rule for detail level 'counties'". |
| C10 | manifest | `readings.csv` has 354 bronze_rows and 42 bronze_columns. | Direct count | CONFIRMED | `readings.csv` has 355 lines (354 data rows) and 42 columns; manifest records 354 rows. |
| C11 | manifest | `total_bronze`=346, `total_gold`=340, `total_filtered`=6, `total_filtered_explicit`=13. | Recompute + manifest | CONFIRMED | 346 = rows after 8 exclusions; 340 = final gold; 6 = net loss from duplicate collapse (5) + facility sum (1); 13 = explicit events (8 exclusions + 5 duplicate collapses). |
| C12 | manifest | by_year bronze/gold: 2024 15/15, 2025 223/218, 2026 108/107. | R1 + P5 | CONFIRMED | Recomputed per-year counts match manifest and actual gold. |
| C13 | manifest | Quarter map has no unmapped values; `unmapped_count`=0. | P2 | CONFIRMED | All bronze quarter values `1`–`4` map to `q1`–`q4`. |
| C14 | manifest | Parser cross-check: 668 fields compared, 664 agreed, 4 disagreed (advisory), 0 hard conflicts. | Cannot fully re-run without `_extract.py`; verify disagreement files are in `PARSER_BLIND` | CONFIRMED (partial) | The 4 manifest disagreements (Chatham, Taylor, Putnam HTML) are all in the parser-blind list; transform raises on hard conflicts and none were raised. |
| C15 | manifest | Funnel violations: 37 rows, share 0.1088. | Independent scan | CONFIRMED | Recomputed 37/340 = 0.1088. |
| C16 | manifest | One period override: Coffee 2026 Q4 reassigned to 2024 Q4. | Gold + readings | CONFIRMED | Gold has Coffee 2024 Q4; readings has it stated as 2026 Q4. |
| C17 | manifest | One masked value: Hartwell `num_inmates_booked` NULLed. | Gold + readings | CONFIRMED | Hart 2026 Q2 gold row has `num_inmates_booked = NULL`. |
| C18 | contract | Grain is `year` × `quarter` × `county_fips` with PK positions. | P1 + contract | CONFIRMED | `primaryKey: true` on all three; no duplicates. |
| C19 | contract | `year_range` reflects coverage. | Inspect contract | REFUTED | Contract says `year_range: None-None`; actual coverage is 2024–2026 (`available_years` correctly lists them). → Fix 1. |
| C20 | contract | `available_years` = [2024, 2025, 2026]; `year_gaps` = []. | Inspect + verify | CONFIRMED | Contract and actual gold years match. |
| C21 | contract | `quarter` enum = q1/q2/q3/q4. | P2 | CONFIRMED | All gold quarter values in enum. |
| C22 | contract | `num_detainers` is `key_metric`. | Inspect contract | CONFIRMED | `customProperties.key_metric: true` on `num_detainers`; object `key_metric: num_detainers`. |
| C23 | contract | All metric columns are `unit: count` and nullable. | Inspect contract + gold nulls | CONFIRMED | All five metrics `unit: count`, `required: false`; null rates match source rows with no such field. |
| C24 | contract | `county_fips` resolves to global counties dimension. | Validation report | CONFIRMED | `_validation.json`: "All foreign keys resolve … 91 keys resolve". |
| C25 | structure doc | Year is taken from the document, not the URL/filename. | readings `stated_year` vs filenames + notes | CONFIRMED | `readings.csv` records document-derived `stated_year`; many filenames match but Bartow/Coffee corrections come from the rendered document. |
| C26 | structure doc | Municipal facilities (East Point, Hartwell) need a facility key before county aggregation. | R5 | CONFIRMED | Both identified and handled; Fulton 2025 Q3 sum verified. |
| C27 | structure doc | Family B forms omit (a)(4); NULL means "not reported", not zero. | Gold nulls + contract `null_meaning` | CONFIRMED | Contract `null_meaning` for `num_responses_illegal_alien` says "the filing's form has no such row". |
| C28 | structure doc | Hartwell's first row is non-statutory and must be NULLed. | R5 | CONFIRMED | Hart 2026 Q2 `num_inmates_booked = NULL` in gold. |
| C29 | manifest | Parser cross-check scope: 150 documents compared + 159 no_text_layer = 309 single-period files. | File counts | UNVERIFIABLE | readings.csv has 314 single-period files (323 total − 9 multi-period), so 5 single-period files are unaccounted for in the manifest cross-check scope. No hard conflicts were raised, so data is unaffected, but the scope claim is off by 5. → Judgment Call 1. |

## Code Findings

**Refuted docstring claim C5:** `transform.py` says "Two misdated forms are overridden from their signature date," but `PERIOD_OVERRIDES` contains only `coffee_2026_q4.pdf`. Bartow's 2026-Q2-as-2025-Q2 contradiction and Elbert's July-2026 filing were already corrected during transcription in `readings.csv`, so the final data is correct. The docstring should either say "One form is overridden in code; two others were corrected in the transcription record" or move Bartow/Elbert into `PERIOD_OVERRIDES` for transparency. This is documentation-only; no data fix needed.

**Silent-failure constructs audited:**
- `cast(..., strict=False)` on the five metrics, `stated_year`, and `stated_quarter` (line 244–246). Verified safe: every value in `readings.csv` is strict-castable to the target type; no silent NULLs introduced.
- `replace_strict(FACILITY_OVERRIDES, default=COUNTY_SHERIFF)` (line 258). Verified safe: overrides list contains exactly the two municipal filers; all other files correctly default to county jail.
- Facility-sum NULL preservation (lines 579–587): `pl.when(pl.col(c).is_null().any()).then(None).otherwise(pl.col(c).sum())` correctly keeps a county total NULL when any facility omitted the metric.
- Hartwell booked NULLing (lines 310–314): conditional `pl.lit(None)` applies only to the one non-statutory row and is recorded on the manifest.
- Duplicate-collapse conflict guard (lines 512–525): raises if two filings for the same facility-quarter disagree on any metric. Transform ran successfully, so no conflicts exist.
- Parser cross-check hard-conflict raise (lines 480–486): would raise on any machine-readable disagreement. None raised.

No silent data-loss constructs were found.

## Required Fixes

### Fix 1: Emit correct `year_range` in the contract
- **Severity**: MEDIUM
- **Issue**: The contract's top-level `year_range` is `None-None`, while the dataset actually covers 2024–2026. Downstream surfaces that rely on `year_range` (example-query generation, year-range labels) will see an uninformative value even though `available_years` is correct.
- **Evidence**: Contract excerpt: `property: year_range, value: None-None`. Actual gold years: 2024, 2025, 2026. Other immigration topics emit e.g. `2022-2026`.
- **Location**: `transform.py` line 851, `write_data_dictionary(...)` call.
- **Suggested fix**: Add `year_range=(2024, 2026)` to the `write_data_dictionary` call.

### Fix 2: Set `suppressed_to_null=False` for this exempt topic
- **Severity**: MEDIUM
- **Issue**: The contract declares `null_semantics.suppressed_to_null: true`, which tells consumers that NULL metric cells may be suppressed. This topic is explicitly exempt from immigration disclosure-control suppression; NULLs here mean "the form did not report this row" (documented in each column's `null_meaning`). Serving semantics are therefore misleading.
- **Evidence**: Contract excerpt: `null_semantics: {suppressed_to_null: true, zero_is_real: true}`. Transform docstring states the topic is exempt from `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`. Validation confirms no disclosure-control rule applied (`detail level 'counties'`).
- **Location**: `transform.py` line 851, `write_data_dictionary(...)` call.
- **Suggested fix**: Add `suppressed_to_null=False` to the `write_data_dictionary` call. This will also drop the implicit "Suppressed cells are NULL" limitation sentence, which is appropriate because an explicit `limitations` override is already provided.

## NEEDS_JUDGMENT

### Judgment Call 1: Manifest parser cross-check undercounts single-period files by 5
- **Severity if confirmed**: LOW
- **Suspicion**: The manifest records `documents_compared: 150` and `documents_no_text_layer: 159`, totaling 309 single-period files. `readings.csv` has 323 unique files, 9 of which are multi-period, leaving 314 single-period files. Five single-period files appear unaccounted for in the cross-check scope.
- **Evidence available**: `readings.csv` file list (323 files, 9 multi-period) and manifest `parser_cross_check` note (150 + 159 = 309). Transform completed without error, so no hard conflicts were raised.
- **Why uncertain**: The gap could be a counting convention in `_extract.py` (e.g., files excluded because `has_exact_text` returns a non-boolean, or files grouped differently), or it could be a real undercount. Without running `_extract.py` directly, the exact 5 files cannot be identified.
- **Location**: `transform.py` `cross_check()` function and `src/etl/immigration/ga_jails/quarterly_detainer_reports/_extract.py`.
- **If confirmed, suggested fix**: Either correct the manifest note to explain the 5-file difference or fix `_extract.has_exact_text`/`parse_report` counting so the scope adds up to 314 single-period files.

## Notes

- Re-ran the transform at the start of review because the initial preconditions check showed `transform.py` mtime later than manifest `generated_at`. After re-run, freshness check is `FRESH` and validation `passed: true` with 20 pass / 0 fail / 0 warning.
- `schema_hash`: `8bdd2bc85a9dfb0f472261a59e656a96e23531c61f996ad6cbaf436848a3153b`.
- Both Required Fixes are contract-only metadata changes. Re-running the transform after applying them will update the contract without changing gold parquet content.
