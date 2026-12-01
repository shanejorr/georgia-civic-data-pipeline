# Data Review: drug_overdose_hospital_visits

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The topic passed a claims-first falsification audit. Precondition checks show the transform, manifest, and validation are fresh and validation passed. Independent decoding of the raw gzipped OASIS responses confirms the pinned Georgia 2024 values, the fentanyl pre-2021 mask, the population join, the crude-rate formula, setting additivity, and drug-type subset relations. Grain uniqueness, row counts, and category vocabulary all match the contract. No data inaccuracies were found.

## Universal Probes

- **P1 — Grain uniqueness**: Natural key `year`, `county_fips`, `tract_geoid`, `demographic`, `drug_type`, `setting` is unique across all 211,200 rows.
- **P2 — Vocabulary anti-joins**: Gold categoricals are exactly the contract enums; manifest maps have zero unmapped values.
- **P3 — Marker/sentinel scan**: No suppression markers (`*`, `-5`, etc.) survive in gold string columns; negative codes are decoded to NULL as claimed.
- **P4 — Reverse column lineage**: Every gold column traces to a bronze measure, year, or documented derivation (`setting`, `drug_type` rename, `race_unknown` residual).
- **P5 — Ledger anchors**: Manifest `total_gold` 211,200 == actual parquet rows; 10 years 2016-2025, 21,120 rows/year, matching 160 places × 11 demographics × 4 drug types × 3 settings.

## Shadow Recomputation

Independent probes read `data/bronze/health/oasis/dtt_erinpatientdrugoverdoses/*.json.gz` and `dtt_population/*.json.gz` directly (no transform code), parsed the row-major `values` arrays using the request `Measure` lists, and compared to gold.

- **R1 — Pinned value trace (Georgia 2024, none file)**: All 12 drug-type/setting combinations match gold exactly. Examples:
  - `all/all`: bronze count 25738, crude 229.72, adj 230.85 → gold 25738, 229.71726337104775, 230.8538708.
  - `fentanyl/all`: bronze count 1678, crude 14.98, adj 15.48 → gold 1678, 14.976515966144149, 15.4842335.
- **R2 — Fentanyl pre-2021 mask**: Georgia fentanyl counts in 2016-2020 none files are all `null` (OASIS's zero), and gold has NULL count/rate on those rows; 2021 onward has positive counts.
- **R3 — Population join**: Spot checks against `dtt_population` 2024 match gold exactly: Georgia all 11,204,208; Hispanic 1,327,693; Male 5,415,565.
- **R4 — Crude rate formula**: 100-row sample of non-null crude rates with population > 0 all satisfy `visit_rate_per_100k = num_visits * 100000 / num_population` within tolerance.
- **R5 — Setting additivity**: 0 groups violate `all = er + inpatient` among rows with non-null visits.
- **R6 — Drug-type subsets**: 0 violations of `any_opioid <= all`, `heroin <= any_opioid`, `fentanyl <= any_opioid`.
- **R7 — Race-unknown residual**: Across 16,800 place/year/drug/setting groups with non-null `all` and `race_unknown`, `all = sum(known race groups) + race_unknown` with 0 mismatches.
- **R8 — No-population mask**: 2,325 rows have `num_population = 0` and a non-null visit count; none of them carry a non-null crude or age-adjusted rate.
- **R9 — Georgia totals by year**: State-level `all/all` counts and rates trace cleanly from the bronze none file each year (e.g., 2016: 24,384 visits, 236.31 crude, 235.98 adjusted).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years are 2016-2025. | P5 | CONFIRMED | Gold years = [2016, ..., 2025]. |
| C2 | docstring | `setting` values are `all`, `er`, `inpatient`; `all = er + inpatient`. | R5, P2 | CONFIRMED | 0 additivity mismatches; enum exact. |
| C3 | docstring | `drug_type` values are `all`, `any_opioid`, `heroin`, `fentanyl`; children never exceed parent. | R6, P2 | CONFIRMED | 0 subset violations; enum exact. |
| C4 | docstring | Fentanyl counts/rates before 2021 are masked to NULL. | R2 | CONFIRMED | Bronze 2016-2020 fentanyl counts are null; gold has NULL count/rate. |
| C5 | docstring | Payer and SES responses are decoded but filtered from gold. | manifest | CONFIRMED | `filtered_explicit_by_reason` lists payer (72,450) and ses (56,350) filtered. |
| C6 | docstring | Race/ethnicity mapped to platform `demographic` groups. | P2, manifest | CONFIRMED | 11 demographic values in gold; mapping has 0 unmapped. |
| C7 | docstring | `age_adjusted_visit_rate_per_100k` is key metric with no `metric_component`. | contract | CONFIRMED | Contract declares `key_metric: true`; no component tags. |
| C8 | docstring | Crude rate `visit_rate_per_100k` = `num_visits / num_population * 100000`. | R4 | CONFIRMED | 100-row sample matches exactly. |
| C9 | docstring | Population comes from OASIS Population module. | R3 | CONFIRMED | Spot checks match `dtt_population` exactly. |
| C10 | manifest | Total bronze rows = 531,300. | structure doc | CONFIRMED | Breakdowns sum to 53,130/year × 10. |
| C11 | manifest | Total gold rows = 211,200. | P5 | CONFIRMED | Actual parquet rows = 211,200. |
| C12 | manifest | Total filtered rows = 320,100. | P5 | CONFIRMED | 53,130 - 21,120 = 32,010/year × 10. |
| C13 | manifest | 21,120 rows per year. | P5 | CONFIRMED | 160 × 11 × 4 × 3 = 21,120. |
| C14 | manifest | No unmapped categorical values. | P2 | CONFIRMED | `unmapped_count: 0` for all three categoricals. |
| C15 | contract | `demographic` enum has 11 canonical values with `all` total. | P2 | CONFIRMED | Exact match. |
| C16 | contract | `drug_type` enum has 4 values with `all` total. | P2 | CONFIRMED | Exact match. |
| C17 | contract | `setting` enum has 3 values with `all` total. | P2 | CONFIRMED | Exact match. |
| C18 | contract | `tract_geoid` always NULL. | validation | CONFIRMED | `tract_geoid_always_null` SQL check passed. |
| C19 | contract | Quality SQL checks pass. | validation | CONFIRMED | 29/29 contract quality checks passed. |
| C20 | contract | Foreign keys resolve. | validation | CONFIRMED | county_fips → counties, demographic → demographics. |
| C21 | contract | `null_semantics.zero_is_real = true`. | contract | CONFIRMED | Stated; 0 counts are real zeros. |
| C22 | contract | `pooled_rates` declares crude rate = visits/population. | contract | CONFIRMED | `pooled_rates` present with numerator/denominator. |
| C23 | docstring | `race_unknown` is `all` minus the seven known race groups. | R7 | CONFIRMED | 16,800 groups checked, 0 mismatches. |
| C24 | docstring | No rate where population is 0 (no-population mask). | R8 | CONFIRMED | 2,325 rows with pop=0 and visits, all rates NULL. |

## Code Findings

No refuted claims. Targeted inspection of `transform.py` shows the shared `_rate_topic.py` / `_overdose.py` helpers are used as documented. The fentanyl mask (`mask_fentanyl`), setting stack (`build_setting`), and quality checks (`quality_checks`) align with the claims above. The transform's own assertions (`check_bronze`, `facts`, `assert_pins`) are stop-the-run guards; they all passed in this run.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Validation passed (`passed: true`, 22 pass / 0 fail / 0 warning), including all 29 contract quality SQL checks.
- Schema hash: `8de4e66147ca1dcb419ee752bcfaa52c9f59df3939f10e2133c0b2d574e97212`.
- The topic is not approved/served yet (`health` domain has no served topics), so this review is preparatory.
