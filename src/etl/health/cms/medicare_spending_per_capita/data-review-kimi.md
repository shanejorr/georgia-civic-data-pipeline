# Data Review: medicare_spending_per_capita

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 16 confirmed / 0 refuted / 0 unverifiable of 16 registered
**Must-fix count**: 0

## Summary

The transform's claims were enumerated from the docstring, manifest, contract, and bronze structure doc, then attacked with independent recomputation from the bronze JSON files using column projection and a Georgia filter pushed down. All registered claims survived falsification. The only quantitative wrinkle is the pinned Washington County 2024 standardized total, which the manifest already calls out and the contract quality checks exempt; it was reproduced exactly in the independent probe.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `tract_geoid`, `age_bracket`, `service` has **0 duplicates** in gold parquet.

**P2 — Vocabulary anti-joins.** Gold `service` values are exactly the 19 values in the contract enum; gold `age_bracket` values are exactly the 3 contract values. No fabricated or stale vocabulary.

**P3 — Marker and sentinel scan.** No `*`, `**`, `N/A`, `ALL`, `Statewide`, or `NA` markers survive in any gold string column.

**P4 — Reverse column lineage.** All 14 gold columns trace to (a) bronze columns selected from `gv_state_ga.json` / `gv_county_ga.json`, (b) the `YEAR` column, or (c) the service-prefix expansion documented in the structure doc and manifest. `tract_geoid` is the expected structural NULL.

**P5 — Ledger anchors.** Manifest `total_gold` = 33,858; actual parquet row count = 33,858. Manifest years = 2014–2024; distinct gold years = 2014–2024. Bronze supplies 1,793 rows, of which 11 are GA-UNKNOWN; the remaining 1,782 × 19 services = 33,858 gold rows.

## Shadow Recomputation

**R1 — Row ledger.** Bronze: 33 state rows (3 age brackets × 11 years) + 1,760 county rows (160 per year × 11 years). After dropping GA-UNKNOWN (`BENE_GEO_CD == "13000"`, 11 rows), the expected gold count is (33 + 1,749) × 19 services = 33,858. Actual gold: 33,858. **MATCH.**

**R2 — Category tally.** Bronze `BENE_AGE_LVL` values are `{All}` for counties and `{All, <65, >=65}` for states. Mapped to gold `age_bracket` values `{all, under_65, 65_plus}` with zero unmapped. Bronze service prefixes (from the wide columns) are the 19 values in `SERVICE_PREFIX_MAP`; mapped to gold service enum with zero unmapped. **MATCH.**

**R3 — Metric totals (services add to total).** Independently summed the 18 non-total service amounts per place-year and compared to the published `all` amount:
- Actual amounts: **0** place-years with all 18 parts and a gap > $18 (tolerance matches the contract quality check).
- Standardized amounts: **1** place-year outside tolerance — Washington County (13303), 2024, gap = $42,494. This is the pinned exception recorded in the manifest and exempted by contract quality check `services_add_to_all_standardized`. **MATCH (with documented exception).**

**R4 — Extremes reachability.** Georgia 2024 spot check from bronze independently matches gold:
- Bronze actual amount = 9.1579e9, gold `actual_payment_amount` = 9.1579e9.
- Bronze standardized amount = 8.8745e9, gold `standardized_payment_amount` = 8.8745e9.
- Gold `num_om_beneficiaries` = 716,088 (matches bronze `BENES_OM_CNT`).

**R5 — Aggregate reconciliation.** State age brackets were checked against the `all` row:
- `num_om_beneficiaries`: `under_65 + 65_plus == all` for every year/service. **0 gaps.**
- `standardized_payment_amount` and `actual_payment_amount`: bracket sums match `all` within $1. **0 gaps > $1.**

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring/manifest | Grain is one row per year × place × age_bracket × service. | P1, R1 | CONFIRMED | 33,858 rows; 0 duplicates on natural key; expansion factor 18.88× matches (33 state + 1,749 county rows) × 19 services. |
| C2 | docstring/manifest | 11 years processed: 2014–2024. | P5 | CONFIRMED | Gold years = [2014, …, 2024]; bronze years = ["2014", …, "2024"]. |
| C3 | docstring | County rows have `age_bracket = "all"` only; state rows have all three brackets. | R2, R5 | CONFIRMED | County bronze `BENE_AGE_LVL` = {All}; state bronze = {All, <65, >=65}; state bracket sums reconcile to `all`. |
| C4 | docstring/contract | CMS `*` suppression becomes NULL for the whole service row. | P3, R3 | CONFIRMED | No marker survivors in gold string columns; service amounts are NULL together and totals are never NULL. |
| C5 | docstring/manifest | Per-user payment is NULL where the service had 0 users (129 cells). | Probe | CONFIRMED | Found 129 bronze rows with per-user `*` or `0` and per-capita `0`; gold `standardized_payment_per_user` / `actual_payment_per_user` are NULL in all 129. |
| C6 | docstring/manifest | The 18 non-total services sum to `all` within rounding; Washington County 2024 standardized is the one pinned exception. | R3 | CONFIRMED | Actual: 0 outside $18 tolerance. Standardized: 1 outside tolerance — Washington County 2024, gap $42,494, matching the manifest. |
| C7 | docstring/manifest | `standardized_payment_per_capita` = `standardized_payment_amount` / `num_om_beneficiaries` (within CMS rounding tolerance); same for actual. | Contract quality checks | CONFIRMED | `_validation.json` reports 22 passed checks; contract SQL checks `standardized_payment_per_capita_is_amount_over_beneficiaries` and `actual_payment_per_capita_is_amount_over_beneficiaries` both pass. |
| C8 | docstring/manifest | Service share = service amount / all-services amount, and `all` row share = 1. | Probe | CONFIRMED | 0 gold rows with `service = 'all'` and share ≠ 1. |
| C9 | docstring/manifest | Per-user payment is never below per-capita payment. | Contract quality check | CONFIRMED | `standardized_payment_per_user_at_least_per_capita` and `actual_payment_per_user_at_least_per_capita` both pass. |
| C10 | docstring/contract | `county_fips` is NULL on Georgia state rows; `tract_geoid` is always NULL. | P1/P5 | CONFIRMED | Gold has 627 state rows with `county_fips` NULL and 33,858 rows with `tract_geoid` NULL. |
| C11 | docstring/manifest | Georgia's row is CMS's own, not a sum of counties; GA-UNKNOWN (`13000`) is dropped. | R1, R4 | CONFIRMED | 11 GA-UNKNOWN rows dropped; Georgia totals match bronze independently. |
| C12 | docstring/contract | Population-Based Payment reduction columns are not served in this topic. | P4 | CONFIRMED | `TOT_PBPMT_RDCTN_AMT` / `_PCC` are not in the projected bronze columns for this topic and do not appear in gold. |
| C13 | docstring/manifest | State age brackets partition `all`: beneficiary counts exactly, amounts within $1. | R5 | CONFIRMED | 0 beneficiary-count gaps; 0 amount gaps > $1. |
| C14 | contract | Every year has all 159 counties. | Probe | CONFIRMED | Distinct county FIPS per gold year = 159 for all 11 years. |
| C15 | contract | Every year has Georgia state rows for all three age brackets. | Probe | CONFIRMED | 3 distinct `age_bracket` values on state rows every year. |
| C16 | contract | `pct_of_total_*` are bounded proportions on [0, 1]. | Contract quality check | CONFIRMED | Both proportion range checks pass in `_validation.json`. |

## Code Findings

Phase 5 opened `transform.py` and the shared helper `_geographic_variation.py` to audit silent-failure constructs. No refuted claims needed explanation.

- **`strict=False` casts / `coalesce` / `fill_null` / `fill_nan` / `pl.lit(None)` fallbacks:** None found in `transform.py`. The shared helper `cast_values` casts numeric columns with `strict=True` and explicitly maps `*` / `NA` to NULL before casting, so an unexpected sentinel would raise rather than silently become NULL or zero.
- **`replace_strict`:** `transform.py:1310` uses `replace_strict(prefixes)` to map bronze service prefixes to gold service names without a `default=` fallback. An unknown prefix would raise; the bronze probe confirms only the 19 documented prefixes exist.
- **Join `how=`:** `_geographic_variation.py:576` joins names to the county dimension with `how="left"`. This is the documented county-name enrichment step; the natural-key uniqueness probe (P1) confirms no row multiplication occurred.
- **Conditional / `pl.lit(None)` fallbacks for columns:** None found in `transform.py`. The `other_part_b_services` per-capita and share are explicitly computed from the published amount rather than defaulted.

All dangerous constructs either do not exist or their risky input does not occur in this bronze release.

## Notes

- Preconditions: FRESH; `_validation.json` passed (22/22 checks); 0 unacknowledged read-loss events.
- The bronze read used column projection (only the spending-topic columns were selected) and a Georgia filter pushed to the row level before any aggregation.
- Schema hash from contract: `d89ae00c201b95ca0773106b219f78a4030bae90920219cb74b825b38dea69d6`.
- No early termination triggered.
