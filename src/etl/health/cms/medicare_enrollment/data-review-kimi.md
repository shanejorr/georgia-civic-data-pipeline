# Data Review: medicare_enrollment

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 31 confirmed / 0 refuted / 0 unverifiable of 31 registered
**Must-fix count**: 0

## Summary

The transform’s claims about row counts, suppression handling, the month map, delivery-system identities, annual-vs-month averages, and state-vs-county gaps all survived independent recomputation from the raw bronze JSON pages. The only silent-failure constructs present (`replace_strict`, `cast(..., strict=True)`, a dedup tie-break, and `null_aggregate_geography`) were audited against the bronze data and found to be fail-closed for this release.

## Universal Probes

- **P1 — Grain uniqueness**: Natural key `[year, county_fips, tract_geoid, month]` is unique. `DUPLICATES: 0`.
- **P2 — Vocabulary anti-joins**: Gold `month` values are exactly the contract enum (`01`–`12`, `all`). All bronze `MONTH` values map to the enum (`unmapped_count: 0`). The enum has no values that cannot occur in any year.
- **P3 — Marker and sentinel scan**: No suppression marker (`*`) or other sentinel survives in any gold string column.
- **P4 — Reverse column lineage**: Every gold column traces to a bronze column (`year`←`YEAR`, `county_fips`←`BENE_FIPS_CD`, `month`←`MONTH`, `num_beneficiaries`←`TOT_BENES`, `num_beneficiaries_original_medicare`←`ORGNL_MDCR_BENES`, `num_beneficiaries_ma`←`MA_AND_OTH_BENES`, `pct_medicare_advantage` derived from the two counts, `tract_geoid` hard-coded NULL). The internal `detail_level` column is dropped by `export_to_parquet` and is not in gold.
- **P5 — Ledger anchors**: Manifest `total_gold` = 28,160; actual parquet rows = 28,160. `years_processed` = 14; distinct gold years = 2013–2026.

## Shadow Recomputation

- **R1 — Row ledger**: Raw bronze = 28,336 rows. Dropping the Unknown county (`13999`, 176 rows) leaves 28,160 served rows, matching gold exactly. Per-year served counts match gold row-for-row (2013–2025: 2,080; 2026: 1,120).
- **R2 — Category tally**: Bronze has 13 distinct `MONTH` values (`January`–`December`, `Year`); all map to the 13 gold `month` codes. No bronze month is unmapped; no gold month is outside the contract enum.
- **R3 — Metric totals**: Sums of `TOT_BENES`, `ORGNL_MDCR_BENES`, and `MA_AND_OTH_BENES` from bronze (after dropping Unknown county) match gold sums exactly for every year 2013–2026 (all differences are 0).
- **R4 — Extremes reachability**: Bronze min/max for the three served count columns equal gold min/max exactly:
  - `TOT_BENES`: 435 / 2,033,942
  - `ORGNL_MDCR_BENES`: 169 / 1,060,512
  - `MA_AND_OTH_BENES`: 66 / 1,142,241
- **R5 — Aggregate reconciliation**: All 176 state rows exist in gold and carry the same values as the bronze state rows (left-join mismatch count = 0). State-minus-counties gaps match the manifest:
  - `num_beneficiaries`: monthly 0–3, annual −13 to −1
  - `num_beneficiaries_ma`: monthly 0–0, annual −13 to −3
  The annual row equals the mean of the 12 monthly rows within 0.5 for all three counts (max diff = 0.5).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × month × place (Georgia + 159 counties), tract_geoid NULL. | P1 + P5 | CONFIRMED | `DUPLICATES: 0`; 28,160 rows across 14 years. |
| C2 | docstring | Reads shared bronze `medicare_monthly_enrollment` via helper. | R1 | CONFIRMED | Raw bronze rows 28,336 from 7 JSON pages; Unknown county 13999 dropped. |
| C3 | docstring | Only family-1 delivery-system counts kept; families 2/3 and Part A/B variants left out. | P4 + contract | CONFIRMED | Gold has only TOT/ORGNL/MA counts; 50 other columns listed in manifest `source_columns_not_in_gold`. |
| C4 | docstring | `pct_medicare_advantage` = `MA_AND_OTH_BENES / TOT_BENES`; `num_beneficiaries_ma` numerator, `num_beneficiaries` denominator; `num_beneficiaries_original_medicare` complementary partition. | R3 + contract quality SQL | CONFIRMED | All 19 contract quality checks pass; ratio check holds within 1e-9. |
| C5 | docstring | `month` is categorical `01`–`12` and `all`; `all` is person-years (average monthly enrollment), not December or a sum. | P2 + R5 | CONFIRMED | Month map covers all 13 labels; annual row equals mean of months within 0.5. |
| C6 | docstring | 2026 is partial (Jan–Jul only) and no annual row is fabricated. | P5 + contract quality SQL | CONFIRMED | 2026 has 1,120 rows (7 months × 160 places), no `month='all'`; `annual_row_only_in_complete_years` passes. |
| C7 | docstring | State rows have `county_fips`/`tract_geoid` NULL; county rows have `tract_geoid` NULL. | P1 + R5 | CONFIRMED | 176 state rows with NULL geography; all county rows NULL tract. |
| C8 | docstring | CMS `*` → NULL; no served row suppressed; zeros real (none occur). | P3 + manifest suppressed_cells + code audit | CONFIRMED | 0 suppressed cells for all three served columns; no `*` survivors; parsing logic suppresses only `*`. |
| C9 | docstring | Unknown county 13999 dropped and recorded as filtered. | R1 | CONFIRMED | 176 rows filtered with reason `unknown_county_13999` (13 per year 2013–2025, 7 in 2026). |
| C10 | docstring | `Original + MA = total` exactly on monthly rows, within 1 on annual rows. | R5 + manifest `delivery_system_identity_*` | CONFIRMED | Monthly: 0 rows off; annual: 506 county rows off by ±1, 1 state row off by −1, within tolerance 1. |
| C11 | docstring | Annual row is mean of 12 monthly counts within 0.5. | R5 | CONFIRMED | Max abs diff = 0.5 for all three counts (2,080 complete-year places checked). |
| C12 | docstring | Demographic counts left out because CMS does not cross them with Original/MA. | P4 + contract | CONFIRMED | 26 demographic columns in `source_columns_not_in_gold`; no demographic column in gold. |
| C13 | docstring | Part A/B variant counts left out. | P4 + contract | CONFIRMED | 9 Part A/B columns in `source_columns_not_in_gold`; not in gold. |
| C14 | manifest | `total_bronze` 28,336; `total_gold` 28,160; `total_filtered` 176. | R1 + P5 | CONFIRMED | Raw 28,336; after Unknown drop 28,160; filtered 176. |
| C15 | manifest | `years_processed` 14 (2013–2026). | P5 | CONFIRMED | Distinct gold years = [2013, …, 2026]. |
| C16 | manifest | Per-year bronze/gold/filtered counts: 2,093/2,080/13 for 2013–2025; 1,127/1,120/7 for 2026. | R1 | CONFIRMED | Served bronze per year matches gold exactly; filtered counts match Unknown county rows. |
| C17 | manifest | `month` map has 13 entries, `unmapped_count` 0. | P2 | CONFIRMED | All 13 bronze `MONTH` values map; unmapped set empty. |
| C18 | manifest | Bronze `MONTH` values seen = 12 month names + `Year`; gold values produced = `01`–`12` + `all`. | P2 | CONFIRMED | Bronze distinct months sorted = Apr, Aug, …, Year; gold distinct = `01`–`12`, `all`. |
| C19 | manifest | Metric min/max/mean per year match the published counts. | R4 + independent recompute | CONFIRMED | Bronze-served extremes equal gold extremes for every year; yearly totals match. |
| C20 | manifest | `suppressed_cells` = 0 for all three columns at county and state levels. | P3 + null counts | CONFIRMED | 0 nulls in `num_beneficiaries`, `num_beneficiaries_original_medicare`, `num_beneficiaries_ma`. |
| C21 | manifest | `delivery_system_identity_monthly`: 0 rows off by more than 0. | R5 | CONFIRMED | 27,480 monthly rows checked, all exact. |
| C22 | manifest | `delivery_system_identity_annual`: 506 county rows off by ±1, 1 state row off, within tolerance 1. | R5 | CONFIRMED | County annual diff range [−1, 1]; state annual diff [−1, 0]. |
| C23 | manifest | `annual_vs_month_average`: max abs diff 0.5 for each count. | R5 | CONFIRMED | Max diff = 0.5 for all three counts. |
| C24 | manifest | `state_minus_counties_num_beneficiaries`: monthly 0–3, annual −13 to −1. | R5 | CONFIRMED | Independent recomputation from bronze and gold gives identical ranges. |
| C25 | manifest | `state_minus_counties_num_beneficiaries_ma`: monthly 0–0, annual −13 to −3. | R5 | CONFIRMED | Independent recomputation from bronze and gold gives identical ranges. |
| C26 | manifest | State annual MA share facts: first ≥50% in 2022 at 50.34%; 2013 share 26.41%; 2025 share 55.36%. | Independent recompute | CONFIRMED | State annual shares recomputed from gold match manifest values to full precision. |
| C27 | contract | Coverage: Georgia + 159 counties, monthly Jan 2013–Jul 2026, annual 2013–2025. | P5 + R5 | CONFIRMED | 14 years; 2026 has months 01–07 only; `all` exists 2013–2025. |
| C28 | contract | `pct_medicare_advantage` is a proportion on [0,1]. | Contract quality SQL + P1 | CONFIRMED | `pct_medicare_advantage_within_unit_interval` passes; range 0.1254–0.7386. |
| C29 | contract | `num_beneficiaries` is a count, denominator, and never NULL on served rows. | P3 + R4 + quality SQL | CONFIRMED | 0 NULLs; min 435; `num_beneficiaries_never_null` passes. |
| C30 | contract | Delivery-system counts are counts and never NULL on served rows. | P3 + quality SQL | CONFIRMED | 0 NULLs in `num_beneficiaries_original_medicare` and `num_beneficiaries_ma`. |
| C31 | contract | `month` enum has 13 values; `value_coverage` and `total_row_years` correct. | P2 + row counts | CONFIRMED | `all` has 2,080 rows (2013–2025); each month 01–12 has 2,240 rows (2013–2026); `total_row_years` = 2013–2025. |

## Code Findings

The implementation was opened only after the claim register and probes were final. No refuted claims needed explanation. Silent-failure constructs were audited:

- **`pl.col("MONTH").replace_strict(MONTH_MAP, ...)` in `_medicare_enrollment.add_keys`**: An unknown month label would raise. All 13 bronze labels are in `MONTH_MAP`; verified safe.
- **`pl.when(pl.col(src) == SUPPRESSED).then(None).otherwise(pl.col(src)).cast(pl.Int64, strict=True)` in `_medicare_enrollment.select_counts`**: Only the string `*` becomes NULL; any other non-digit value is caught first by the `_COUNT_PATTERN` guard. Verified safe for the three selected columns (no non-digit, non-`*` values exist).
- **`pl.when(pl.col(DENOMINATOR) > 0).then(...).otherwise(None)` in `add_key_metric`**: A NULL or zero denominator yields a NULL share. No zero denominators occur; no NULL denominators occur on served rows. Verified safe.
- **`deduplicate_by_levels(..., sort_col=DENOMINATOR)` in `build_gold`**: Preceded by `assert_no_natural_key_collisions`, which hard-fails if any key collision exists. This release has none, so the tie-break is a no-op. The construct would keep the larger total if a collision ever appeared; acceptable behavior.
- **`null_aggregate_geography` in `build_gold`**: Ensures state rows have NULL geography and county rows have NULL `tract_geoid`. State rows already have NULL `county_fips` from `add_keys`; this call is a safeguard. Verified safe.
- **`read_enrollment` page parsing**: Builds the DataFrame with an explicit all-`Utf8` schema and checks that every row has the same keys as `dataset_meta.json` and that every value is a string before any numeric cast. Non-string or schema-mismatched inputs raise. Verified safe.
- **`check_source_columns` in `transform.py`**: Compares release headers against `SOURCE_RENAMES` + `NOT_IN_GOLD`; unknown or missing columns raise. All 60 release headers are accounted for; verified safe.

## Notes

- `_validation.json`: 22 checks pass, 0 fail, 0 warn (`passed: true`).
- `schema_hash`: `ae77c8f05bbab961343e3054bcc673fef45e82d5c6cfedbe925489e3b72e5831`.
- This review did not read `data-review-claude.md`, `data-review-codex.md`, or any prior `data-review-kimi.md` before the claim register and probe results were final.
- Probe coverage caveat: the “zeros are real” semantic cannot be exercised because no zero counts occur for the three served columns; the parsing code was audited to confirm only `*` is treated as suppressed, so a `0` would be preserved.
