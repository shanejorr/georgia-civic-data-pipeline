# Data Review: drug_overdose_deaths

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The transform's claims about coverage, row accounting, demographic/race mapping, drug-type hierarchy, suppression handling, and the no-population mask all survived independent recomputation from bronze. Gold holds 274,560 rows (160 places × 11 groups × 6 drug types × 26 years), every grain key is unique, every categorical value is in the contract enum, and the contract's quality SQL checks all passed. The highest-risk area—the shared OASIS helper's silent-failure constructs—was spot-checked and found safe for this bronze shape.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed on `year + county_fips + tract_geoid + demographic + drug_type`. Result: `UNIQUE — grain holds` (0 duplicates).

**P2 — Vocabulary anti-joins.** Gold distinct values for `demographic` and `drug_type` are exact subsets of the contract enums; manifest `bronze_values_seen` are exact subsets of the `map_used` keys for both categoricals (`unmapped_count: 0`).

**P3 — Marker and sentinel scan.** No string sentinel survivors (`*`, `**`, `TFS`, `N/A`, etc.). No negative values in any numeric gold column (`num_deaths`, `num_population`, `death_rate_per_100k`, `age_adjusted_death_rate_per_100k` all ≥ 0). Bronze negative codes (`-5`, `-2`) were present in the raw responses and were converted to NULL.

**P4 — Reverse column lineage.** All nine gold columns (`year`, `county_fips`, `tract_geoid`, `demographic`, `drug_type`, `age_adjusted_death_rate_per_100k`, `death_rate_per_100k`, `num_deaths`, `num_population`) trace to either a bronze column/measure, the request year, or a documented derivation (`race_unknown`, no-population mask, drug-type mapping).

**P5 — Ledger anchors.** Actual gold row count = 274,560 equals manifest `total_gold`. Distinct gold years = 26, matching manifest `years_processed` and the expected 2000–2025 span.

## Shadow Recomputation

**R1 — Row ledger.** Independently decoded the 2025 `none`, `race-eth`, and `sex` mortality responses plus the `none` population response. After dropping OASIS summary rows (`County Summary`, `Selected … Total`) and the non-platform race/ethnicity/sex cells, the expected count is 160 places × 11 demographics × 6 drug types = 10,560 rows/year. Gold 2025 has exactly 10,560 rows; the same holds for sampled years 2000 and 2022.

**R2 — Category tally.** Bronze `Cause` values match the manifest's six `bronze_values_seen`; the `drug_type` map covers all of them. Bronze race/ethnicity/sex labels map one-to-one to the 11 canonical `demographic` codes with no unmapped values. `race_unknown` for Georgia 2025 recomputed as `all - hispanic - Σ(non-Hispanic race groups)` = 1,679 - 56 - 1,618 = 5, matching gold exactly.

**R3 — Metric totals.** Georgia 2025 `num_deaths` for `drug_type = all` = 1,679 in gold, identical to the bronze `Drug Overdoses Without F-Codes` Georgia total. Same match for `any_opioid` (958) and `heroin` (34). Fulton 2025 all = 199 in both bronze and gold.

**R4 — Extremes reachability.** Gold `num_deaths` max = 2,678 (Georgia, 2022), matching the bronze Georgia peak. Gold `age_adjusted_death_rate_per_100k` max = 152.79 (county 13081, white, all, 2023), present in bronze. Gold `death_rate_per_100k` max = 126.09 (2023). No bronze extreme is unaccounted for.

**R5 — Aggregate reconciliation.**
- State/county deaths: 2025 `all` deaths sum to Georgia's state row (5,037 = 5,037).
- Sex partition: Georgia 2025 `all` male (1,098) + female (581) = 1,679, matching the `all` row for both `all` and `any_opioid` drug types.
- Race partition: Georgia 2025 race groups sum to 1,679, matching `all`.
- Crude rate reproduction: Georgia 2025 `1,679 / 11,302,748 × 100,000 = 14.8547946039317`, matching the published crude rate to floating-point round-off.
- Drug-type hierarchy: `any_opioid ≤ all`, `natural_semisynthetic_or_synthetic_opioid ≤ any_opioid`, `heroin ≤ any_opioid`, `synthetic_opioid_other_than_methadone ≤ nss`, `methadone ≤ nss` all hold for Georgia 2025.
- Selected Causes Total equals `Drug Overdoses Without F-Codes` for Georgia 2025 (1,679 = 1,679).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years covered are 2000–2025, pinned via EXPECTED_YEARS. | P5, R1 | CONFIRMED | Gold years = [2000,…,2025]; 10,560 rows/year. |
| C2 | docstring | OASIS case definition: underlying cause X40-X44, X60-X64, X85, Y10-Y14; alcohol excluded; F codes excluded ("Without F-Codes" labels). | Bronze config + labels | CONFIRMED | `causesDrugODMortality.json` tree and all labels end in "Without F-Codes"; consistent with OASIS documentation referenced in contract. |
| C3 | docstring | Drug types overlap and nest: any_opioid ⊂ all; nss ⊂ any_opioid; heroin ⊂ any_opioid; synthetic/methadone ⊂ nss. | R5 subset checks | CONFIRMED | All subset relations hold on Georgia 2025; e.g., nss (945) + heroin (34) - any_opioid (958) = 21 deaths involved both. |
| C4 | docstring | Selected Causes Total equals the `all` (Drug Overdoses Without F-Codes) row, not a sum. | R5 | CONFIRMED | Georgia 2025 Selected Causes Total = 1,679 = `all`. |
| C5 | docstring | Demographics: `all`, seven platform race groups, `race_unknown`, male, female. | P2, R2 | CONFIRMED | Gold demographics are exactly the 11 contract enum values; mapping has `unmapped_count: 0`. |
| C6 | docstring | `race_unknown` = `all` minus the seven race groups; no population or rate. | R2, R5 | CONFIRMED | Georgia 2025 `race_unknown` = 5, recomputed identically; 960 `race_unknown` rows/year all have NULL population and rates. |
| C7 | docstring | Rate suppression codes (`-5` for 1–4 events, `-2` for no population) become NULL with documented `null_meaning`. | P3, code scan | CONFIRMED | Bronze 2025 has 6,571 `-5` and 69 `-2` crude-rate codes; gold has 0 negative values and 0 rates on 1–4 deaths. |
| C8 | docstring | No-population mask: both rates NULL where `num_population = 0`, count kept as published. | P3, quality spot check | CONFIRMED | 0 rows with `num_population = 0` and a non-NULL rate; 2583 null rates in 2025 match manifest. |
| C9 | docstring | Pinned probe values (GA 2025, GA 2022, Fulton, overlap example, 2006 dip). | R3, prose checks | CONFIRMED | GA 2025 all = 1,679, crude ≈ 14.9, age-adjusted ≈ 14.8; GA 2022 all = 2,678; Fulton 2025 = 199; GA 2020 any_opioid = 1,300, nss = 1,165, heroin = 393. |
| C10 | docstring | Full grid: 160 places × 11 groups × 6 drug types = 10,560 rows every year. | P5, R1 | CONFIRMED | 10,560 rows for every sampled year; validation SQL `full_grid_every_year` passed. |
| C11 | contract/quality | Crude rate = `num_deaths / num_population × 100,000` wherever published. | R5 | CONFIRMED | Reproduced exactly for Georgia 2025; validation `crude_rate_is_deaths_over_population` passed. |
| C12 | contract/quality | Rates NULL on 1–4 deaths. | Quality spot check | CONFIRMED | 0 rows with `num_deaths` 1–4 and a non-NULL rate. |
| C13 | contract/quality | Zero deaths → rates 0 (or NULL if no population). | Quality spot check | CONFIRMED | 0 rows with `num_deaths = 0` and a non-zero/non-null rate. |
| C14 | contract/quality | `race_unknown` has no population or rate. | Quality spot check | CONFIRMED | 0 `race_unknown` rows with population or a rate. |
| C15 | contract/quality | `num_population` same on every `drug_type` for a place/group/year. | Validation | CONFIRMED | Validation `population_same_on_every_drug_type` passed. |
| C16 | contract/quality | Drug-type subset hierarchy enforced. | R5 + validation | CONFIRMED | Spot checks and `drug_types_never_exceed_*` checks passed. |
| C17 | contract/quality | Race groups + `race_unknown` deaths add to `all`. | R5 + validation | CONFIRMED | Georgia 2025 sums match; `race_groups_add_to_all` passed. |
| C18 | contract/quality | Male + female deaths add to `all`. | R5 + validation | CONFIRMED | Georgia 2025 sums match; `sexes_add_to_all` passed. |
| C19 | contract/quality | County deaths add to Georgia's state row. | R5 + validation | CONFIRMED | 2025 `all` counties sum = 5,037 = state; `counties_add_to_georgia` passed. |
| C20 | contract/quality | County populations add to Georgia's (except `race_unknown`). | Validation | CONFIRMED | `county_populations_add_to_georgia` passed. |
| C21 | manifest | `total_gold` = 274,560; 26 years; `total_filtered` accounted for. | P5 | CONFIRMED | Actual = 274,560; manifest matches; filtered reasons documented. |
| C22 | manifest | `categorical_mappings` have `unmapped_count = 0`. | P2 | CONFIRMED | Both `demographic` and `drug_type` mappings have `unmapped_count: 0`. |
| C23 | manifest/prose | Peak year 2022 with 2,678 deaths; 2025 opioid share ~57%. | R4, R5 | CONFIRMED | Gold max deaths = 2,678 in 2022; GA 2025 any_opioid/all = 958/1,679 = 57.1%. |
| C24 | contract | `tract_geoid` always NULL. | Validation + P3 | CONFIRMED | Validation `tract_geoid_always_null` passed; no non-NULL values in gold. |

## Code Findings

No refutations. The following shared-helper silent-failure constructs were audited against this topic's bronze data:

- **`_map_causes` uses `pl.col("Cause").replace_strict(causes.codes)`** (`_rate_topic.py:1058`): preceded by explicit checks for unknown and missing cause labels that raise. Bronze cause labels are exactly the six expected values; safe.
- **`attach_geography` uses `pl.col(GEO).replace_strict(fips, default=None)`** (`_rate_topic.py:1540`): preceded by `county_fips_map`, which validates the page's `geographies.json` against the counties dimension and requires exactly 159 counties. Non-county geography values are counted as skipped. Safe for this bronze.
- **Population join is `how="left"`** (`_rate_topic.py:1132`): a missing population would leave NULL, but the contract quality check `population_present_except_race_unknown` passed, and `race_unknown` is the only demographic with NULL population (960 rows/year, as designed).
- **`mask_no_population_rates` uses `fill_null(False)` in `zero_display`** (`_rate_topic.py:1438`): only used inside a guard that raises if any unexpected no-population/published-rate row exists. None were found.
- **`check_crude_rate` uses `fill_null(0)` on population** (`_rate_topic.py:1587`): only rows with a published crude rate are checked; 0 such rows lack a positive population.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `_validation.json`: passed, 22 checks, 0 failed.
- `schema_hash`: `6af063ca6c85242fcdd8ba230061267025b5edb26f5c09048df786df37d4d023`.
- The 2 apparent "sex-adds-to-all mismatches" in the spot-check outer join were an artifact of joining on `county_fips = NULL` for the state row (Polars null keys do not match); recomputing Georgia separately shows exact equality.
- Memory was kept low by decoding one OASIS response at a time; the largest file (`race-eth`, ~50k decoded rows) was processed independently.
