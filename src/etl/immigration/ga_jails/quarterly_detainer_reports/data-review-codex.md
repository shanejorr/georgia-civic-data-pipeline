# Data Review: quarterly_detainer_reports

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 2

Summary: The 340 gold rows reconcile exactly to the 354 verified transcription rows after the documented exclusions, period corrections, semantic masks, duplicate collapse, and facility aggregation; no sampled transcription error was found. Two issues remain: one limitations paragraph contradicts the actual (a)(4) handling, and a self-calibrating funnel quality threshold cannot detect the regression it claims to guard against.

## Summary

- Review date: 2026-09-08
- Review mode: Contract-and-manifest-first, with rendered-page checks for this no-column bronze corpus
- Scope: 323 published filings -> `readings.csv` -> `transform.py` -> ODCS contract -> 340-row gold dataset
- Artifact freshness: PASS — all 324 documented bronze artifacts (323 filings plus `report_index.csv`) match their recorded checksums; transform, contract, manifest, validation, and gold are fresh relative to `readings.csv`
- Independent parser cross-check: PASS — 664/668 parsed fields agree; all four advisory disagreements were checked against the source and `readings.csv` is correct; there are no hard conflicts
- Validation artifact: PASS — 20 passed, 0 failed, 0 warnings

## Bronze and Gold Reconciliation

- `report_index.csv` has 323 unique filing rows. `readings.csv` has 354 unique `(file, period_index)` rows covering all 323 filenames with no missing or extra filing.
- All five metric values are non-negative integers or NULL. Every non-NULL metric has a source label; every NULL metric has a reason; `num_detainers` is present in every transcription and every gold row.
- An independent reconstruction from `readings.csv`, including the two documented period overrides and the 18 documented (a)(4) semantic masks, exactly equals all 340 gold rows and all five metric columns at grain `(year, quarter, county_fips)`.
- Row disposition is complete: 354 transcription rows - 8 excluded monthly/six-month rows - 5 duplicate republications - 1 county-row compression for Fulton County's two filers = 340 gold rows.
- The five duplicate groups (Decatur 2025 Q1-Q4 and Forsyth 2026 Q2) agree on every metric. Fulton 2025 Q3 correctly sums the Fulton County jail and East Point municipal jail; NULL-propagating facility aggregation is appropriate.
- Gold schema, column order, dtypes, natural-key uniqueness, quarter vocabulary, nonnegative count ranges, and county foreign keys match the contract. The contract and Parquet schemas agree; `year_range` is now `2024-2026`, `suppressed_to_null` is false, the quarter description accounts for excluded and non-calendar periods, and the public title/summary accurately describe partial county/municipal coverage.

## Source Checks

- Checked source evidence across all eight documented layout families: standard form, jail-management-system printout, free-text/bulleted form, agency memo, HTML, unclassified/alternate prose, Excel workbook, and alternate partial statistical report. The checked figures and period evidence agree with `readings.csv` and the transform decisions.
- All 300 filings marked `source=vision` have at least one cached rendered PNG; the cache contains 484 rendered pages. Machine-readable samples were checked from their original HTML/XLSX content.
- Confirmed Coffee's printed `2026 Q4` is internally impossible beside its `001/06/2025` certification; assigning it to 2024 Q4 is the least-assumption correction.
- Confirmed Union's printed `Quarter 3: (October, November, December)` and 01/06/26 certification support 2025 Q4.
- Confirmed Newton pages 4-6 are separately signed October-, November-, and December-end Q4 forms with roughly monthly booking volumes; excluding them rather than treating them as three quarterly alternatives is conservative and avoids inventing a quarterly total.
- Confirmed the parser's damaged/OCR readings against source evidence: Chatham prints 214 responses (not 274), Taylor prints 41 responses (not 47), and Putnam's prose prints 26 inquiries, 23 responses, 9 illegal-alien responses, and 2 detainers.
- Ambiguous source wording remains transcribed verbatim in `readings.csv`. Gold conservatively NULLs 14 `Responses of Foreign-Born` values and four Barrow values printed under one combined `Detainers / Confirmations` label, while retaining the separately printed detainer counts. The source pages support those semantic masks.

## Manifest Verification

- Manifest totals are internally consistent: 354 bronze rows, 340 gold rows, 14 net filtered/compressed rows, 13 explicit exclusions/republications, and one additional facility-to-county aggregation.
- Quarter mapping is complete (`1..4` -> `q1..q4`) with `unmapped_count: 0`; produced values match the contract enum.
- Per-year metric summaries reproduce from Parquet. The 37 non-monotone funnel rows are documented and intentionally preserved because they are source-published values, not transform-created errors.
- The manifest records both period corrections (Coffee to 2024 Q4 and Bartow to 2026 Q2), the Hartwell booking guard, and all 18 (a)(4) masks with filenames and reasons.
- The manifest parser note reports 150 exact-text documents, 159 no-text-layer documents, 668 compared fields, 664 agreements, four advisory disagreements, and no hard conflicts; the underlying conflicts were independently reproduced and resolved against source pages/text.
- No unacknowledged read-loss event was found.

## Needs Follow-up

- Union 2025 Q4 is resolved from the printed October-December months and 01/06/26 certification even though its stale heading says “Quarter 3”; that correct judgment remains only in `readings.csv` notes rather than the manifest.
- `files_processed` names only `readings.csv`, not the 323 source filings. The separate checksum document plus the exact filename reconciliation proves current coverage, but an automated transform-time assertion that index filenames equal reading filenames would guard against a future omitted filing.

## Required Fixes

### Fix 1: Make the limitations match the (a)(4) masks

- **Severity**: MEDIUM
- **Issue**: The general limitations still say “about a fifth” of filings omit (a)(4) and “Every value is published as the jurisdiction filed it.” The regenerated column contract says 28/340 gold rows are NULL but describes all ten raw NULLs as missing rows; one is instead a present-but-blank Baldwin cell. Both passages need the actual 9 omitted + 1 blank + 18 semantic-mask breakdown.
- **Evidence**: Current gold has 28 `num_responses_illegal_alien` NULLs (8.2%). Only 10/323 filing artifacts have a raw NULL (3.1%): nine `not_reported` and one `blank`, not about a fifth. The manifest records another 14 `Responses of Foreign-Born` masks and four combined `Detainers / Confirmations` masks, so those 18 printed values are intentionally not published into the metric.
- **Location**: `LIMITATIONS` and the `num_responses_illegal_alien` description in `transform.py` (near lines 776-784 and 975-984)
- **Suggested fix**: Make both passages state the 9-omitted/1-blank/18-withheld breakdown, and clarify that every retained non-NULL figure is published as filed while semantically non-equivalent figures are NULLed. Rerun the transform and verify the contract is internally consistent.

### Fix 2: Use a fixed funnel regression threshold

- **Severity**: MEDIUM
- **Issue**: The new `statutory_funnel_exceptions_bounded` quality check cannot detect a transform regression because its limit is recalculated from the output being validated. Whatever the transform produces, the check permits ten more violations than that same output already contains.
- **Evidence**: Current gold has 37 funnel-violating rows and the emitted contract uses `mustBeLessThan: 47`. `funnel_quality_checks(violations)` always sets `threshold = violations + 10`; if a future parsing or column-order bug produced 100 violations, the same run would emit a threshold of 110 and pass, contrary to the check description.
- **Location**: `funnel_quality_checks()` and its call from `main()` in `transform.py` (near lines 817-856 and 1122)
- **Suggested fix**: Define a reviewed fixed ceiling independent of the current output (for example `MAX_FUNNEL_VIOLATIONS = 47`), fail the transform when the measured count reaches the ceiling, and emit the same fixed ceiling into contract quality. Keep the measured count and by-link counts in the manifest for review.
