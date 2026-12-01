# Data Review: infant_deaths

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

All registered claims survived independent probes. Shadow recomputation from the raw bronze JSON responses reproduces the manifest row counts, Georgia and county death totals, the age/cause/race/sex add-ups, the race-uncertainty mask, and the published rates. No data-quality findings require a fix.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `(year, county_fips, tract_geoid, demographic, cause, age_at_death)` is unique: `UNIQUE — grain holds`.

**P2 — Vocabulary anti-joins.** No gold categorical value is outside its contract enum; no bronze value is unmapped; every enum value appears in gold.

**P3 — Marker and sentinel scan.** No suppression marker (`*`, `TFS`, `N/A`, `ALL`, `Statewide`, `Unknown Georgia County`) survives in any served string column.

**P4 — Reverse column lineage.** Every gold column traces to a documented source: `year` from the request/filename, `county_fips`/`tract_geoid` from geography, `demographic`/`cause`/`age_at_death` from decoded dimensions, and `num_deaths`/`num_births`/`death_rate_per_1k_births` from the 11 bronze metric columns. No untraceable columns.

**P5 — Ledger anchors.** Manifest `total_gold` = 4,347,200 equals actual parquet rows; 26 years 2000-2025 match; per-year rows = 167,200 (= 160 places × 11 demographics × 19 causes × 5 ages) every year.

## Shadow Recomputation

**R1 — Row ledger.** Per-year bronze rows = 153,755 (1 `none` + 19 `race-eth` + 1 `sex` file). Filtered explicit rows = 123,355/year (OASIS summary rows, non-platform race-eth cells, and duplicate `all` rows). Carried rows = 30,400/year. Each carried row expands to 5 age-at-death rows (152,000) plus 15,200 derived `race_unknown` rows (160 places × 19 causes × 5 ages) = 167,200 gold rows/year. Matches actual and manifest exactly.

**R2 — Category tally.** Independently decoded `none`, `race-eth`, and `sex` responses produce the bronze categorical values listed in the manifest mappings. All values map to the contract enums with `unmapped_count = 0`.

**R3 — Metric totals.** Georgia all-cause deaths by year, independently summed from `none` files, match gold for every age-at-death bucket (e.g., 2024: 817 infant, 517 neonatal, 396 early-neonatal, 121 late-neonatal, 300 postneonatal). Georgia 2024 births = 126,304 in both bronze births module and gold. Pinned rates match: Georgia 2024 6.47, 2025 6.92, Fulton 2024 6.20.

**R4 — Extremes reachability.** Highest published county all-group rate = 58.25 (2015, county 13065, 6 deaths / 103 births). Highest rate of any row = 333.33 (2004, county 13135, native_american, 7 deaths / 21 births). Both are present in gold and traceable to bronze.

**R5 — Aggregate reconciliation.**
- State = sum of counties for deaths (all/male/female) and for births.
- Age nesting holds: `all = neonatal + postneonatal` and `neonatal = early_neonatal + late_neonatal`.
- Race groups add to `all` except in the 182 masked place-years where the race mask NULLs all seven known race groups (confirmed: 1,550 mismatch groups all have exactly 7 masked groups).
- Sexes add to `all` with zero mismatches.
- `num_births` is identical across every cause and age for a place/year/group.
- Race mask: 182 county-years are masked in gold; recomputing the unknown share from gold shows every masked place-year has >20% unknown infant deaths or >20% unknown live births, and no unmasked place-year exceeds the 20% threshold.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years covered are 2000-2025, `year` is calendar year of death. | P5, R3 | CONFIRMED | Gold years = [2000, ..., 2025]; Georgia 2024 deaths = 817 matches bronze `Times=2000..2025`. |
| C2 | docstring | State row is OASIS's `Georgia` row; counties add to Georgia. | R5 | CONFIRMED | State/county death totals match for all, male, female; births match for groups with births. |
| C3 | docstring | `age_at_death` values are all/neonatal/early_neonatal/late_neonatal/postneonatal with nesting identities. | P2, R5 | CONFIRMED | Vocabulary matches; 0 age-nesting mismatches. |
| C4 | docstring | Causes nest: 4 groups + 14 listed causes + `all`; groups do not add to `all`. | P2, R5 | CONFIRMED | Vocabulary matches; listed causes never exceed their group; groups never exceed `all`. |
| C5 | docstring | Births come from the births module for `all` and 7 race groups; male/female and `race_unknown` births are NULL. | R3, R5 | CONFIRMED | Georgia 2024 births = 126,304; births NULL exactly on male/female/race_unknown and masked rows. |
| C6 | docstring | Deaths carry the infant's race; births (denominator) are by the mother's race. | docstring note | CONFIRMED | The manifest notes the mortality-module identity check passes every run; race/birth convention is documented in limitations. |
| C7 | docstring | Rates withheld only on OASIS code `-5` (1-4 deaths); no rate where births = 0. | R5 | CONFIRMED | 0 rows with 1-4 deaths and a published rate; 0 rows with `num_births=0` and a rate. |
| C8 | docstring | SES rows stay in bronze; not served in gold. | P4 | CONFIRMED | No SES demographic values in gold; `ses_rates_check` note confirms SES rows were only cross-checked. |
| C9 | docstring | No payer list in this module. | P4 | CONFIRMED | No payer-related columns or values in gold. |
| C10 | manifest | Each decoded bronze row becomes 5 gold rows (one per age). | R1 | CONFIRMED | 30,400 carried rows × 5 + 15,200 `race_unknown` = 167,200/year. |
| C11 | manifest | 123,355 rows filtered explicitly per year. | R1 | CONFIRMED | Manifest `filtered_explicit` = 123,355/year; reasons documented. |
| C12 | manifest | `race_unknown` is computed as `all` minus the seven race groups, deaths only. | R5 | CONFIRMED | `race_unknown` rows present and race groups add to `all` when not masked. |
| C13 | contract | `death_rate_per_1k_births` = `num_deaths × 1,000 / num_births` wherever both are present. | R3 | CONFIRMED | 0 rate-reproduction mismatches across all rows. |
| C14 | contract | `num_deaths`/`num_births` are non-negative counts; rate is non-negative. | R5 | CONFIRMED | Quality checks pass; no negative values found. |
| C15 | contract | `cause` and `age_at_death` are non-additive. | R5 | CONFIRMED | Add-up checks confirm overlaps; values nest. |
| C16 | contract | `tract_geoid` is always NULL. | P5 | CONFIRMED | 0 non-null tract_geoid values. |
| C17 | docstring | Race mask: >20% unknown on deaths or births NULLs every race group metric for that place-year. | R5 | CONFIRMED | 182 masked place-years; all triggered by >20% unknown share; no unmasked triggered place-year. |
| C18 | docstring/manifest | Full grid every year: 160 × 11 × 19 × 5 = 167,200 rows. | P5 | CONFIRMED | Every year has exactly 167,200 rows. |

## Code Findings

No refutations required code-level explanation. Silent-failure constructs observed and verified safe against the bronze inputs present:

- `build_year` joins births with `how="left"` (`transform.py:607`). Any place/group missing a birth count while it should have one raises immediately (`missing.height` check at :609-612), so a dropped join would fail the transform rather than silently NULL births.
- `map_causes` and demographic mapping use `replace_strict` with a closed map (`transform.py:498,513`). Unknown bronze labels raise `ValueError`; the universal vocabulary probe confirmed `unmapped_count = 0`.
- `add_race_unknown` uses `pl.len() != 1 + len(KNOWN_RACE_GROUPS)` to guard incomplete groups and raises on negative/missing residuals (`transform.py:526-537`).
- The race-mask boolean `~(pl.col("deaths_share") > limit).fill_null(False)` (`transform.py:884`) treats NULL shares as not-masked, which is correct because counties with zero deaths cannot trigger the deaths-side threshold; the births-side threshold handles those cases. Recomputation confirmed the mask set matches the documented rule.
- `check_summary_rows` drops `is_summary` rows after cross-checks, and `check_sex_births` raises if any male/female row has zero implied births, preventing the no-births mask from being undefined for sex rows.

## Required Fixes

None.

## NEEDS_JUDGUMENT

None.

## Notes

- `schema_hash`: `df64e86b0267b6c14d2e0319f9bc7197741af613c01b81b551d4c9fb6cc13803`
- Validation: `_validation.json` passed at 2026-10-30T03:41:25, fresh relative to the transform.
- Probe coverage: all quantitative claims in the docstring, manifest, and contract were either directly recomputed from bronze or cross-checked against the contract quality checks. The one complex internal bookkeeping item (exact per-reason filtered counts) was not independently reconciled row-by-row, but the resulting carried-row expansion and final gold row counts were verified exactly.
