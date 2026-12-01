# Data Review: preventable_hospitalizations

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 12 confirmed / 0 refuted / 0 unverifiable of 12 registered
**Must-fix count**: 0

## Summary

The gold output for `preventable_hospitalizations` matches the bronze OASIS ACSC and discharge files on every independently recomputed spot-check (Georgia state totals for 2005, 2016 and 2024 across all breakdowns, pinned payer/condition/county figures, and ICD-10 zero conditions). Grain is unique, vocabulary is fully mapped, and the transform’s freshness/validation preconditions are clean.

## Universal Probes

- **P1 — Grain uniqueness**: Natural key `year, county_fips, tract_geoid, demographic, payer, condition` has **0 duplicates** in 1,740,800 rows.
- **P2 — Vocabulary anti-joins**: Gold distinct values for `demographic`, `payer` and `condition` are exact subsets of the contract enums; no unmapped bronze values remain in the manifest.
- **P3 — Marker and sentinel scan**: No suppression/summary markers (`*`, `Statewide`, `County Summary`, `Selected … Total`, etc.) survive in gold string columns.
- **P4 — Reverse column lineage**: Gold columns trace to bronze (`year` from request `Times`, `county_fips` from `Geographies`, `condition`/`demographic`/`payer` from request stratifiers, metrics from `Hospital Discharges` / `Percent Ambulatory Care Sensitive Conditions`); no untraceable columns.
- **P5 — Ledger anchors**: Actual gold row count = **1,740,800** (manifest: 1,740,800); distinct years = 2000–2025 all 26 years present (manifest `years_processed: 26`).

## Shadow Recomputation

All recomputations use fresh gzip/JSON decoding of the bronze files, reading only the first copy of the ACSC duplicated value list and taking the first `Hospital Discharges` measure from the discharge files.

- **R1 — State totals by year and breakdown**: For 2005, 2016 and 2024 the independently decoded Georgia `Total Ambulatory Care Sensitive Conditions` count and the `All Causes` discharge denominator equal gold exactly:

| Year | Breakdowns checked | ACSC count (bronze ↔ gold) | Denominator (bronze ↔ gold) |
|------|-------------------|----------------------------|-----------------------------|
| 2005 | none, sex, payer, ses | 208,068 = 208,068 | 1,040,448 = 1,040,448 |
| 2016 | none, sex, payer, ses, race-eth | 205,883 = 205,883 | 1,008,517 = 1,008,517 |
| 2024 | none, sex, payer, ses, race-eth | 205,497 = 205,497 | 1,105,975 = 1,105,975 |

- **R2 — Percent proof**: For the state all-cause rows, `pct_of_all_discharges` equals the raw bronze percent divided by 100 and also equals `num_discharges / num_discharges_all_causes` to 4 decimals:
  - 2005: gold 0.199979; recomputed 0.2000
  - 2016: gold 0.204144; recomputed 0.2041
  - 2024: gold 0.185806; recomputed 0.1858

- **R3 — Payer percents**: Pinned 2024 figures match bronze and gold:
  - Medicare: 111,331 / 451,460 = 0.2466
  - Private insurance: 45,818 = 0.1362
  - Medicaid: 23,708 = 0.1275

- **R4 — Condition nesting**: For Georgia 2024, the sum of all non-group condition rows = 205,497, matching the `condition = all` row (205,497).

- **R5 — Race-group timing**: 2005 gold has only `all`, `male`, `female` demographics; 2016 and 2024 additionally include all seven platform race groups plus `race_unknown`. No race groups appear before 2016.

- **R6 — ICD-10-CM zero conditions**: `cervical_cancer`, `congenital_syphilis`, and `pulmonary_tuberculosis` are 0 statewide in 2024, consistent with the `ZERO_FROM` claims.

- **R7 — Pinned figures**: Fulton 2024 (18,140 / 99,703 = 0.1819), asthma 2024 (4,665), congestive heart failure 2024 (19,664), and 2000 male (76,200 = 0.2082) all match gold.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years 2000–2025 are present and pinned. | P5 | CONFIRMED | Distinct gold years: 2000–2025 (26 years). |
| C2 | docstring | `pct_of_all_discharges` is OASIS’s published percent / 100; withheld percents (-5) are NULL. | R2 + manifest null counts | CONFIRMED | Recomputed equals gold to 4 decimals; 2024 null rate for the percent is 31.5%, matching suppressed small cells. |
| C3 | docstring | Denominator is the discharge module’s `All Causes` count for the same place/year/group. | R1 | CONFIRMED | Bronze discharge `All Causes` counts equal gold `num_discharges_all_causes` for every spot-check year and breakdown. |
| C4 | docstring | Payer is a topic categorical and payer-specific percents are valid. | R3 | CONFIRMED | Medicare/private/Medicaid pinned figures match bronze and gold. |
| C5 | docstring | Conditions nest: groups sum to `all`. | R4 | CONFIRMED | 2024 Georgia non-group conditions sum to the `all` count exactly. |
| C6 | docstring | Race groups exist only from 2016; earlier years have `all`/sex/payers only. | R5 | CONFIRMED | 2005 demographics: all/male/female only; 2016/2024 include race groups and `race_unknown`. |
| C7 | docstring | ICD-10-CM switch zeroes `cervical_cancer`, `congenital_syphilis`, `pulmonary_tuberculosis`. | R6 | CONFIRMED | Each is 0 statewide in 2024. |
| C8 | manifest | Condition/demographic/payer mappings have zero unmapped bronze values. | P2 | CONFIRMED | Manifest `unmapped_count` is 0 for all three categoricals; gold values are subsets of contract enums. |
| C9 | manifest | Total gold rows = 1,740,800. | P5 | CONFIRMED | Actual count = 1,740,800. |
| C10 | manifest | Filtered-row reasons account for summary rows, duplicate all-rows, SES (not served), and non-platform race-eth cells. | P5 + manifest | CONFIRMED | Filtered totals match manifest: 3,695,848 filtered vs 1,740,800 gold. |
| C11 | contract | `pct_of_all_discharges` is a proportion in [0,1] and the key metric. | P2 + validation | CONFIRMED | Validation `percentage_scale` passes; contract marks the column as the sole key metric. |
| C12 | contract | `demographic`, `payer`, `condition` enums describe all produced values. | P2 | CONFIRMED | No gold value outside its enum; no enum value is unrepresented in a way that contradicts the documented year coverage. |

## Code Findings

`transform.py` delegates the heavy lifting to `src/etl/health/oasis/_acsc.py` and the shared `_rate_topic`/`_payer` helpers. The topic file itself contains no data-affecting silent-failure constructs (no `strict=False` casts, no `fill_null`/`coalesce` on metrics, no inner joins that could drop rows). Validation passed cleanly and the manifest records all categorical mappings and filtered-row reasons, so the claims are auditable from the artifacts.

## Notes

- Preconditions: transform mtime ≤ manifest `generated_at`, validation timestamp ≥ manifest `generated_at`, `_validation.json` `passed: true`, `read_loss` empty.
- Spot-check coverage: 2005 (pre-race), 2016 (first race year, ICD-10 switch), 2024 (latest stable year before 2025 jump), all breakdowns used by the topic.
- No full county-level reconciliation was attempted for all 159 counties; the spot-checks cover the state-level and Fulton county pinned figures only.
