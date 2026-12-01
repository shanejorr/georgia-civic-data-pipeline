# Data Review: deaths_by_cause_nchs_rankable

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS FIXES
**Claims**: 15 confirmed / 1 refuted / 0 unverifiable of 16 registered
**Must-fix count**: 1

## Summary

The gold data, manifest and contract are internally consistent and reproduce the bronze source on every probe attempted: Georgia and county totals, demographic partitions, cause sums, residual and race_unknown calculations, crude-rate arithmetic, COVID zeros before 2020, and the no-population rate mask all hold. The only refuted claim is documentation: the contract `null_meaning` (and the transform docstring) describe the no-population mask as "29,922 rows" and the docstring adds "each year", but the figure is actually 29,922 *cells* per rate column *across all 26 years* (about 30,500 rows with no residents). This misstates the unit and temporal scope of a served explanation.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, tract_geoid, demographic, cause]` checked with lazy scan + projection. `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold distinct values equal contract enums exactly: `demographic` 11/11, `cause` 50/50. No extra gold values; no missing values that should occur.

**P3 — Marker/sentinel scan.** Scanned string columns `county_fips`, `tract_geoid`, `demographic`, `cause` for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'County Summary', 'Selected']`. No survivors.

**P4 — Reverse column lineage.** Every gold column traces to bronze, filename year, or documented derivation: `year` from filename; `county_fips` from OASIS `geographies.json`; `demographic` from race×ethnicity/sex breakdowns plus computed `race_unknown`; `cause` from NCHS cause list plus computed `all_other_causes`; `num_deaths`, `death_rate_per_100k`, `age_adjusted_death_rate_per_100k` from the Mortality module; `num_population` from the Population module; `detail_level` derived from geography. No untraceable columns.

**P5 — Ledger anchors.** Manifest `total_gold` = 2,288,000; actual parquet row count = 2,288,000 (MATCH). Manifest years = actual years = 2000–2025 (MATCH).

## Shadow Recomputation

**R1 — 2024 Georgia all-causes death total.** Independently decoded `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_nchs_c01_none.json.gz` using `_dtt.decode`. Bronze `Georgia`/`All NCHS Rankable Causes` = 96,886 deaths. Gold = 96,886. MATCH.

**R2 — 2024 Cobb all-causes deaths.** Independently decoded the same file; Cobb row = 4,952. Gold = 4,952. MATCH.

**R3 — Residual cause recomputation.** Summed the 48 NCHS category counts for Georgia 2024 from the bronze none file: 79,482. `all` = 96,886 → residual = 17,404. Gold `all_other_causes` for Georgia 2024 = 17,404. MATCH.

**R4 — Race unknown recomputation.** From the bronze race×ethnicity file for Georgia 2024: `all` = 96,886; known seven groups = 96,803 → `race_unknown` = 83. Gold `race_unknown` for Georgia 2024 = 83. MATCH.

**R5 — Crude-rate arithmetic.** For every 2024 row with a published crude rate and positive population, recomputed `num_deaths / num_population * 100000`. Mismatches: 0.

**R6 — No-population mask reachability.** Gold rows with `num_population = 0` and `demographic != 'race_unknown'`: 30,550 total across all years. None of these rows still carry a published rate on the 49 rate-bearing causes. The mask is applied.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years span is exactly 2000–2025. | P5 year set + transform `EXPECTED_YEARS` | CONFIRMED | Actual years = {2000,...,2025}; 26 years. |
| C2 | docstring/manifest | Georgia + 159 counties; county deaths/pop sum to Georgia. | Gold partition sums (2024) | CONFIRMED | county→state death mismatches: 0; population partition check passes in contract quality SQL. |
| C3 | docstring | 48 NCHS causes are mutually exclusive and sum with `all_other_causes` to `all`. | R3 residual recomputation + 2024 cause partition | CONFIRMED | causes+residual→all mismatches: 0; residual 17,404 matches bronze. |
| C4 | docstring/contract | Demographic groups: `all`, 7 race groups, `race_unknown`, `male`, `female`; race groups + `race_unknown` sum to `all`; sexes sum to `all`. | Gold partition sums (2024) + R4 race_unknown recompute | CONFIRMED | race groups→all mismatches: 0; sexes→all mismatches: 0; race_unknown recomputed as 83. |
| C5 | docstring | `num_deaths` is never NULL; counts are whole numbers ≥ 0. | NULL scan + integer check | CONFIRMED | `num_deaths` nulls: 0; no non-integer death counts. |
| C6 | docstring/contract | Rates are NULL where OASIS suppresses; crude rate = deaths/population×100,000 wherever published. | R5 crude arithmetic + 1-4 deaths scan | CONFIRMED | crude mismatches: 0; rows with 1–4 deaths and a rate: 0. |
| C7 | docstring | `all_other_causes` and `race_unknown` have no rates/population respectively. | Gold filter scan | CONFIRMED | No residual row carries a rate; `race_unknown` rows have NULL population and rates. |
| C8 | docstring/contract | Population is the same on every cause row of a place/group. | Contract quality SQL + gold check | CONFIRMED | `population_same_on_every_cause` violations: 0. |
| C9 | docstring/quality check | COVID-19 deaths are zero before 2020. | Gold filter | CONFIRMED | `covid_19` non-zero before 2020: 0. |
| C10 | docstring | "29,922 cells each year" are masked for no population (611 place-group-years each year). | Manifest masked_values + gold no-pop row counts | REFUTED | Masked cells per column total 29,922 *across all years*, not per year; ~17–32 place-group-years per year, not 611. See Fix 1. |
| C11 | contract | Rate `null_meaning` accurately explains why rates are NULL. | Read contract `customProperties.null_meaning` | REFUTED | Says "29,922 rows" for a cell count, and omits that it is total across 26 years. See Fix 1. |
| C12 | docstring/manifest | Summary rows and OASIS race-only/ethnicity-only rows are dropped after cross-check. | Manifest filtered counts + summary_row_checks | CONFIRMED | 4,822,090 summary rows, 4,892,160 non-platform race/eth cells, 407,680 duplicate totals recorded as filtered; summary checks run. |
| C13 | contract/manifest | No unmapped categorical values. | P2 + manifest categorical_mappings | CONFIRMED | `cause` and `demographic` unmapped_count = 0. |
| C14 | docstring/contract | Pinned race-series break figures are reproduced exactly. | Gold query of multiracial/native_american/asian pins | CONFIRMED | multiracial 2007/2008/2009 deaths = 10/253/8; native_american 2005 age-adjusted rate = 1227.8; all match. |
| C15 | docstring/contract | `all_other_causes` share of Georgia deaths is 12%–21% across years. | Manifest prose_facts residual_share_min/max | CONFIRMED | residual_share_min = 0.120 (12.0%), residual_share_max = 0.205 (20.5%). |
| C16 | docstring/contract | The highest published age-adjusted rate is preserved, however extreme. | Manifest prose_facts highest_key_metric | CONFIRMED | Highest = 7,871.98 (multiracial, county 13267, 2008, 8 deaths, population 198). |

## Code Findings

The refutation of C10/C11 traces to two locations:

1. `src/etl/health/oasis/_rate_topic.py:1167-1172` — `rate_null_meaning()` emits "…(our mask, {no_population:,} rows)". The value passed is a count of masked *cells* for one rate column, not rows.
2. `src/etl/health/oasis/deaths_by_cause_nchs_rankable/transform.py:76-77` — the docstring says "29,922 cells each year: 611 place-group-years, mostly pacific_islander". The 29,922 figure is the total across all years (manifest `prose_facts.no_population_masked`); 611 is the approximate count of place-group-years *total*, not per year.

Silent-failure constructs audited (all verified safe):

- `_map_causes` uses `replace_strict(causes.codes)` with no default → raises on unknown cause (verified by the categorical mapping probe).
- `attach_geography` filters to known geographies before `replace_strict(fips, default=None)`, so the default is only applied to Georgia (intended NULL).
- Population join is `how="left"`; the transform raises if any non-`race_unknown` row lacks a population.
- `mask_no_population_rates` raises if a no-population row carries a non-zero published rate or events with a non-coded rate; the guard is active.
- `check_crude_rate` recomputes every published crude rate and would raise on mismatch.

## Required Fixes

### Fix 1: No-population mask wording in contract and docstring misstates unit and scope
- **Severity**: MEDIUM
- **Issue**: The served `null_meaning` for both rate columns tells users the no-population mask applies to "29,922 rows". The number is actually 29,922 *cells* per rate column *across all 26 years* (about 30,500 rows with no residents, of which ~30,532 have no events and are masked). The transform docstring additionally calls this "each year". A reader will overestimate per-year no-population coverage by a factor of ~26.
- **Evidence**: Manifest `prose_facts.no_population_masked` = `{'age_adjusted_death_rate_per_100k': 29922, 'death_rate_per_100k': 29922}`. Per-year masked counts from `masked_values` sum to 29,922 total (e.g., 2000: 1,568 cells per column; 2024: 850 cells per column). Gold scan: 30,550 total rows with `num_population = 0` and `demographic != 'race_unknown'` across all years; no-pop rows per year range 850–1,600. Place-group-years with no population per year range 17–32, not 611.
- **Location**: `src/etl/health/oasis/_rate_topic.py` (`rate_null_meaning`), and `src/etl/health/oasis/deaths_by_cause_nchs_rankable/transform.py` docstring lines 76-77.
- **Suggested fix**: Change `rate_null_meaning` to say "{no_population:,} cells" instead of "rows". Optionally recompute and pass the row count (≈30,532) if the intent is to describe rows, and state "across all years". Update the transform docstring to remove "each year" and note the figure is the 26-year total.

## Notes

- `_validation.json` passed at 2026-10-28T14:18:35; manifest generated 2026-10-28T14:18:34; transform mtime preceded manifest. Preconditions fresh.
- `schema_hash` unchanged by a wording fix; no contract `version` bump required for a `null_meaning` edit.
- No other data inaccuracies, contract vocabulary gaps, or silent-loss constructs were found in this audit.
