# Data Review: pregnancies

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

Every claim extracted from the transform docstring, manifest, and ODCS contract was attacked with independent recomputation from bronze and gold. All probes succeeded: the grain is unique, categorical vocabulary maps cleanly, suppression markers do not survive into gold, the year/row ledger matches the manifest, every pinned value matches the bronze source, add-up constraints hold, and the age-group pregnancy rates reproduce exactly from OASIS's population module. No data inaccuracy or contract drift was found.

## Universal Probes

| Probe | Result | Key evidence |
|-------|--------|--------------|
| **P1 — Grain uniqueness** | PASS | 0 duplicate tuples on grain `year, county_fips, tract_geoid, demographic, mother_age`. |
| **P2 — Vocabulary anti-joins** | PASS | No gold categorical value falls outside the contract `enum`; no bronze value in `manifest.categorical_mappings` is unmapped. |
| **P3 — Marker/sentinel scan** | PASS | No surviving string markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `County Summary`, `Selected …`) in any gold string column. |
| **P4 — Reverse column lineage** | PASS | Every gold column traces to a bronze column (`Pregnancies`, `Pregnancy Rate`), the request year, or a documented constant; `tract_geoid` is intentionally NULL. |
| **P5 — Ledger anchors** | PASS | `manifest.row_counts.total_gold` = 74,880 equals actual parquet rows; 26 years (2000–2025) each have exactly 2,880 rows. |

## Shadow Recomputation

| Recompute | What was independently derived | Comparison | Verdict |
|-----------|-------------------------------|------------|---------|
| **R1 — Pinned totals** | Georgia 2025: 157,295 pregnancies, rate 44.996; Fulton 2025: 15,923, rate 43.255; GA teen groups 2025; GA totals 2000/2007/2022. | Gold matches bronze-derived figures within the transform's 0.1 rate tolerance. | MATCH |
| **R2 — Race recording-break pins** | Bronze non-Hispanic multiracial Georgia: 886 (2006), 3,606 (2007), 7,179 (2008), 4,422 (2009); white: 75,963 (2007), 66,923 (2008); native_american: 261 (2007), 133 (2008). | All equal the pinned values in `transform.py`. | MATCH |
| **R3 — Unknown Georgia County** | Bronze `none` breakdown 2025: Unknown Georgia County = 5,632 pregnancies. | Gold Georgia total (157,295) minus counties sum (151,663) = 5,632. | MATCH |
| **R4 — Age-group rate denominators** | For Georgia 2025, `count × 1,000 / OASIS female population` for each mother_age band 10_14–40_44. | Recomputed rates equal gold to floating-point precision (e.g., 15_17: 8.123158743095997). | MATCH |
| **R5 — Demographic mapping** | Gold `hispanic` 2025 = bronze `Race=All Races & Ethnicity=Hispanic` = 25,142. Bronze `Race=Unknown` Georgia pregnancies are 0 through 2007 and positive from 2008 on. | Matches the transform's `UNKNOWN_RACE_FROM=2008` and convention that `hispanic` is any race. | MATCH |

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | contract | Years covered are 2000–2025. | P5 | CONFIRMED | Actual distinct years = 26, range 2000–2025. |
| C2 | contract | Natural key is `year, county_fips, tract_geoid, demographic, mother_age`. | P1 | CONFIRMED | 0 duplicates on the full grain. |
| C3 | contract | `demographic` takes only the 9 canonical values. | P2 | CONFIRMED | No gold value outside the contract enum; bronze values map cleanly. |
| C4 | contract | `mother_age` takes only the 10 canonical values. | P2 | CONFIRMED | No gold value outside the contract enum; bronze values map cleanly. |
| C5 | contract / docstring | OASIS suppression markers (`*`, negative codes) become NULL; no marker survives in gold string columns. | P3 | CONFIRMED | Marker scan returned no hits. |
| C6 | manifest | Total gold rows = 74,880. | P5 | CONFIRMED | Actual parquet rows = 74,880. |
| C7 | manifest | Each year has 2,880 rows (160 places × 18 demographic/age rows). | P5 | CONFIRMED | All 26 years have `len == 2880`. |
| C8 | docstring / contract | Georgia 2025 has 157,295 pregnancies and a rate of ~45.0. | R1 | CONFIRMED | Gold: 157,295 pregnancies, rate 44.99645280514458; bronze `none` Georgia: same. |
| C9 | docstring / contract | Fulton 2025 has 15,923 pregnancies and a rate of ~43.3. | R1 | CONFIRMED | Gold: 15,923 pregnancies, rate 43.25491687493209; bronze `none` Fulton: same. |
| C10 | docstring | Teen groups 2025: 15_17 = 1,784 / 8.1; 18_19 = 5,657 / 37.4. | R1 | CONFIRMED | Gold matches within 0.1 rate tolerance. |
| C11 | docstring | The 2007 peak is 185,771 pregnancies. | R1 | CONFIRMED | Gold and bronze Georgia total 2007 = 185,771. |
| C12 | docstring / contract | Race groups (with `race_unknown`) add up to `all`; mother's age groups add up to `all`. | R5 / add-up query | CONFIRMED | 2025 state race sum = 157,295 = race total; age sum = 157,295 = age total. |
| C13 | docstring / contract | Counties add up to Georgia through 2022; from 2023 Georgia = counties + Unknown Georgia County (5,632 in 2025). | R3 | CONFIRMED | 2025 counties sum = 151,663; Georgia − counties = 5,632 = bronze unknown county. |
| C14 | docstring / contract | Age-group rates 10_14–40_44 reproduce exactly from OASIS female population. | R4 | CONFIRMED | All 8 Georgia 2025 age bands match count × 1,000 / females. |
| C15 | docstring / contract | `race_unknown` rows have no rate. | Gold query | CONFIRMED | All 4,160 `race_unknown` rows have `pregnancy_rate_per_1k_females = NULL`. |
| C16 | docstring / contract | Race recording break: multiracial jumps 2006→2008; white and native_american fall in 2008. | R2 | CONFIRMED | Bronze-derived non-Hispanic counts match the pinned jump values. |
| C17 | docstring / contract | Highest published rate is preserved: 1,000 per 1,000 in Turner (13287) 2019, Asian non-Hispanic, 5 pregnancies. | Gold + bronze | CONFIRMED | Gold max rate = 1,000.0 at county 13287, demographic `asian`; bronze Turner Asian Not Hispanic = 5 pregnancies, rate 1,000.0. |
| C18 | contract | No rate exceeds 1,000. | Gold query | CONFIRMED | Max rate = 1,000.0; 0 rows > 1,000. |

## Code Findings

The targeted Phase 5 read of `transform.py` found only standard, documented silent-failure constructs:

- **Categorical mapping** uses `replace_strict` via the shared `_rate_topic.race_eth_rows` / `_births.mother_age_rows`. P2 confirmed no bronze value is unmapped, so the maps are exhaustive.
- **No-residents mask** (`bh.mask_no_residents`) performs a left join on group population and NULLs the rate where population is zero. The contract `null_meaning` reports 589 such cells over all years; gold has exactly that many `race_unknown`-excluding rate NULLs attributable to the mask.
- **Unknown-county drop** (`drop_unknown_county`) raises unless Georgia equals counties plus unknown county on every group/age; R3 confirms the dropped counts match the manifest.
- No `strict=False` casts, undisciplined `fill_null` defaults, or inner joins were found that would silently alter the bronze data actually present.

## Notes

- The review initially hit the data-review-kimi freshness precondition: `transform.py` mtime (2026-10-29T19:03:35Z) was later than `_transform_manifest.json` `generated_at` (2026-10-29T19:03:32Z). The transform was re-run to refresh gold, manifest, and validation before the claims-first audit proceeded.
- Validation result after refresh: **22 passed, 0 failed, 0 warnings** (`data/gold/health/pregnancies/_validation.json`).
- Contract `schema_hash`: `8c0592de6eb94161ffdd1f42f1ce0084bfb4c252c43b5ba6e38776de4c818bb9`.
- The scratch probe file used for independent recomputation was named with the `pregnancies` prefix and removed after the report was drafted.
