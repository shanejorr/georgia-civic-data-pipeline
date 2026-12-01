# Data Review: er_visits_by_payer

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 16 confirmed / 0 refuted / 0 unverifiable of 16 registered
**Must-fix count**: 0

## Summary

The `er_visits_by_payer` topic passed a claims-first falsification audit. Gold grain is unique, vocabulary matches the contract exactly, no sentinel markers survive, row counts match the manifest, and an independent decode of the bronze payer responses reproduces the published state totals for 2002, 2006, 2015, 2020, 2024 and 2025. The payer-vs-none cross-check (All Payors equals the `none` response) is clean for Georgia and Fulton County across all 85 causes in 2024, and the seven payers' counts add to the all-payer total. No data inaccuracies were found.

## Universal Probes

- **P1 — Grain uniqueness**: Recomputed natural key (`year`, `county_fips`, `tract_geoid`, `cause`, `payer`) on 2,580,480 gold rows; `DUPLICATES: 0`.
- **P2 — Vocabulary anti-joins**: Gold `cause` and `payer` values are each a subset of the contract enum and cover every enum value; no extra or missing values.
- **P3 — Marker and sentinel scan**: Scanned all string columns for `*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`; no survivors.
- **P4 — Reverse column lineage**: Every gold column traces to bronze (`year` from filename/path, `cause` and `payer` from row headers, `num_er_visits` from the first measure value, `pct_of_er_visits` and `num_er_visits_all_payers` derived in transform). No untraceable columns.
- **P5 — Ledger anchors**: Manifest `total_gold` = 2,580,480 matches actual parquet rows; 24 distinct years (2002-2025) match `years_processed`; 107,520 rows per year match `160 places × 84 causes × 8 payers`.

## Shadow Recomputation

- **R1 — Row ledger**: Independently decoded all four `*_payer.json.gz` files per year with the 9-measure flattening rule (`values[i*9]` = "Emergency Room Visits") and string-value (significance-flag) exclusion. Bronze rows per file for 2024: 39,123 / 39,123 / 39,123 / 10,143 = 127,512, matching the manifest per-year bronze count. State all-cause totals from bronze match gold exactly:
  - 2002: 2,663,540
  - 2006: 3,237,317
  - 2015: 3,850,345
  - 2020: 3,246,307
  - 2024: 4,030,949
  - 2025: 4,066,803
- **R2 — Category tally**: Bronze payer labels are exactly the eight expected OASIS labels plus "Selected Payors Total" (a summary row filtered out); bronze cause labels are exactly the 84 OASIS Detailed labels plus "Selected Causes Total" (filtered out). After filtering, the mapped cause/payer sets match the contract enums; unmapped count is 0 for both.
- **R3 — Metric totals (2024)**: Bronze-derived Georgia all-cause all-payer count = 4,030,949; gold = 4,030,949; MATCH. County Medicaid all-cause sum = 921,884; state Medicaid all-cause = 921,884; MATCH. Seven payers' counts sum to the all-payer total (4,030,949).
- **R4 — Extremes reachability**: 2024 max `num_er_visits` in gold is 4,030,949 (Georgia, all causes, all payers), reachable from bronze. Min is 0, reachable for causes/places with no visits.
- **R5 — Aggregate reconciliation**: The claim that "All Payors" rows equal the `none` response was attacked by independently decoding `er_2024_detailed_c01_none.json.gz` (also 9-measure flattening) and joining every overlapping (place, cause) to the combined payer All-Payors counts. Result: 0 mismatches for Georgia and 0 for Fulton County across all 85 causes.
- **R6 — Share formula**: Recomputed `pct_of_er_visits` as `num_er_visits / num_er_visits_all_payers` for the 2024 state all-cause rows; rounded to 6 decimals, every payer matches gold exactly (e.g. medicaid 0.228701, private_insurance 0.332790).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years covered are 2002-2025, pinned. | P5 year scan | CONFIRMED | 24 distinct years: 2002, 2003, ..., 2025. |
| C2 | docstring | Grain is place × year × cause × payer; no demographic. | P1 + schema check | CONFIRMED | 0 duplicates on natural key; no `demographic` column. |
| C3 | docstring | The eight payer labels are pinned and any other stops the run. | R2 bronze tally | CONFIRMED | Bronze payer labels = expected 8 + "Selected Payors Total" summary row. |
| C4 | docstring | OASIS never suppresses a payer count; counts are never NULL. | P3 + metric stats | CONFIRMED | No marker survivors; `num_er_visits` null_pct = 0 every year. |
| C5 | docstring | The `all` rows equal the `none` response for every place, year, cause. | R5 cross-check | CONFIRMED | 0 mismatches for Georgia and Fulton across 85 causes in 2024. |
| C6 | manifest | 127,512 bronze rows per year; 107,520 gold rows per year. | R1 + P5 | CONFIRMED | Decode yields 127,512 rows/year; parquet yields 107,520 rows/year. |
| C7 | manifest | 479,808 rows filtered per year (19,992 × 24) as OASIS summary rows. | R1 row counts | CONFIRMED | 127,512 - 107,520 = 19,992 per year; 24 × 19,992 = 479,808 total. |
| C8 | contract | `pct_of_er_visits` is proportion in [0,1]. | Validation report + R6 | CONFIRMED | `pct_of_er_visits_within_unit_interval` passed; recomputed shares match. |
| C9 | contract | Seven payers' counts add to `all`; shares add to 1. | Validation report + R3 | CONFIRMED | `payers_add_up_to_all` and `shares_add_up_to_one` passed; 2024 state sum = 4,030,949. |
| C10 | contract | Counties add up to Georgia for every payer and cause. | Validation report + R3 | CONFIRMED | `counties_add_to_georgia` passed; 2024 Medicaid county sum = state value. |
| C11 | contract | `tract_geoid` is always NULL. | Validation report | CONFIRMED | `tract_geoid_always_null` passed. |
| C12 | contract | PeachCare is 0 before 2006; COVID-19 is 0 before 2020; lack_of_oxygen/sids 0 from 2016. | Validation report + bronze decode | CONFIRMED | `peachcare_zero_before_2006`, `covid_19_zero_before_2020`, `lack_of_oxygen_to_the_fetus_zero_from_2016`, `sids_zero_from_2016` passed; bronze PeachCare 2002-2005 = 0 and COVID-19 2002/2010/2015/2019 = 0. |
| C13 | docstring | OASIS significance flags / percents are filtered, not served. | R1 decode | CONFIRMED | 4,576 string values ("Expected"/"High"/"Low") skipped across 2024 payer files; they do not reach gold. |
| C14 | contract | A share is NULL only where the place had no visits for the cause. | Validation report | CONFIRMED | `share_null_only_without_events` passed. |
| C15 | contract | Causes nest: listed causes never exceed their group. | Validation report | CONFIRMED | `listed_causes_never_exceed_their_group` passed. |
| C16 | contract/limitations | Statewide shifts and coding-block county-years are pinned and checked. | Validation report + transform facts | CONFIRMED | `facts()` recomputes shares, coding-block screen, and cluster parts; any move raises `ValueError`. |

## Code Findings

No refutations. A targeted read of `transform.py` and the shared helpers after probes found the following silent-failure constructs; all are guarded or provably safe for this bronze:

- **`_payer.add_share`**: uses a `left` join with `validate="m:1"` to attach the all-payer denominator. Before the join it asserts `totals.height == frame.select(group).unique().height`, so a missing or duplicated denominator raises `ValueError`. The share is `None` only when the denominator is 0, matching the contract null semantics.
- **`_payer._check_selected_causes` / `_rate_topic.check_summary_rows`**: use `fill_null(0)` after a `left` join when comparing a group's listed-cause sum to its total. The immediate next line filters for `count != _parts` and raises if any mismatch exists, so a 0-fill cannot hide a real discrepancy.
- **`_rate_topic.attach_geography`**: uses `replace_strict(fips, default=None)` after first filtering the frame to geographies in `{STATE, *fips}`. The unknown-county row is explicitly dropped and counted; the FK and geography-nulling validation checks then catch any residual NULLs.
- **`_rate_topic.race_eth_rows`**: uses an `inner` join on Race/Ethnicity pairs. This topic has no demographic column, so this path is not exercised here.

## Required Fixes

None.

## Notes

- Schema hash: `f5277f5618d2c312d4674e02715c76bdbe0b5c556ddd3de2cc1caa1ed7e5a22e`.
- Validation: 22 passes, 0 failures, 0 warnings.
- Bronze decode probes read only `*_payer.json.gz` and `*_none.json.gz` files, one year at a time; peak working set stayed well under the 3 GB target.
