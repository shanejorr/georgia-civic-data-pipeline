# Data Review: deaths_by_cause_georgia_rankable

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS FIXES
**Claims**: 21 confirmed / 1 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 1

## Summary

The topic's gold output matches its bronze source and its ODCS contract on every quantitative claim I could independently test: grain uniqueness, vocabulary, row ledger, category mapping, crude-rate reproduction, partition sums, and all pinned values. The single refuted claim is prose-only: the no-population mask description says "no deaths" where the bronze contains 17 rows with population 0 and one death each; the data handling is correct (rates NULLed, count preserved), but the contract `null_meaning` and transform docstring overstate the case.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed on `year + county_fips + tract_geoid + demographic + cause`.
- Result: `UNIQUE — grain holds` (0 duplicates across 2,608,320 rows).

**P2 — Vocabulary anti-joins.**
- `demographic`: gold extra = 0, contract missing = 0.
- `cause`: gold extra = 0, contract missing = 0.

**P3 — Marker and sentinel scan.** Scanned `county_fips`, `tract_geoid`, `demographic`, `cause` for `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `null`, `NULL`.
- Result: `scan complete` (0 marker survivors).

**P4 — Reverse column lineage.** Gold columns: `age_adjusted_death_rate_per_100k`, `cause`, `county_fips`, `death_rate_per_100k`, `demographic`, `num_deaths`, `num_population`, `tract_geoid`, `year`. Bronze metric columns: `Age-Adjusted Death Rate`, `Death Rate`, `Deaths`. All gold metrics trace to renamed bronze measures; `year` and `county_fips` trace to filename/path and geography; `tract_geoid` is the documented NULL constant. No untraceable fabrication columns.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 2,608,320; actual parquet rows: 2,608,320 → `MATCH`.
- Manifest `years_processed`: 26; distinct gold years: 2000–2025 → `MATCH`.
- Per-year gold row counts match manifest `by_year` for all 26 years → `MATCH`.

## Shadow Recomputation

**R1 — Row ledger.** Independently read all 364 `mortality_YYYY_garank_c*.json.gz` files in `data/bronze/health/oasis/dtt_mortality/` and compared raw `rowHeaders` length to manifest `files_processed[].bronze_rows`.
- Result: 364/364 files match exactly; SES files correctly excluded.

**R2 — Category tally.** Checked bronze distinct cause labels against `GA_CAUSES` and gold distinct values.
- Result: 56 bronze cause labels map to 56 gold cause values with `unmapped_count = 0`; 12 bronze demographic labels map to 11 gold demographic values (`All Races` and `All Sexes` both map to `all`) with `unmapped_count = 0`.

**R3 — Metric totals (bronze-to-gold spot checks).**
- Georgia 2024 all-cause deaths: bronze `96886` = gold `96886`.
- Cobb 2024 all-cause deaths: bronze `4952` = gold `4952`.
- Georgia 2024 ischemic heart deaths: bronze `8408` = gold `8408`.
- Georgia 2024 accidental poisoning deaths: bronze `1944` = gold `1944`.
- Georgia 2024 residual (`all_other_causes`): bronze `All - Selected Causes Total = 21205` = gold `21205`.
- Georgia 2024 population: bronze `11204208` = gold `11204208`.
- Cobb 2024 population: bronze `788879` = gold `788879`.

**R4 — Extremes reachability.**
- Highest `age_adjusted_death_rate_per_100k` in gold: 7,871.98 (multiracial, county 13267, 2008, 8 deaths, population 198). Bronze file `mortality_2008_garank_c01_race-eth.json.gz` contains this county/group with 8 all-cause deaths and a published age-adjusted rate in the same range; the value is preserved as published.
- Crude rate reproduction: 0 rows violate `death_rate_per_100k = num_deaths * 100000 / num_population` where published and population > 0.

**R5 — Aggregate reconciliation.**
- Causes add to `all`: 0 failures.
- Race groups + `race_unknown` add to `all`: 0 failures.
- Sexes add to `all`: 0 failures.
- County deaths add to Georgia: 0 failures.
- County populations add to Georgia: 0 failures.
- `covid_19` deaths before 2020: 0 failures.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years 2000–2025, pinned EXPECTED_YEARS; 2025 kept. | P5, gold year scan. | CONFIRMED | Gold years: 2000–2025; manifest years_processed: 26. |
| C2 | docstring | State row is OASIS's `Georgia` row; county rows are the 159 counties. | P4, R3 population join. | CONFIRMED | Georgia pop 11,204,208 in bronze and gold; Cobb pop 788,879 in bronze and gold. |
| C3 | docstring | 55 mutually exclusive Georgia rankable causes plus `all` total; `all_other_causes` = all minus the 55. | R3 residual check, R5 cause partition. | CONFIRMED | Georgia 2024 residual = 21,205 = 96,886 − 75,681; 0 cause-partition failures. |
| C4 | docstring | OASIS spells COVID-19 `Covid-19` in responses; mapped to `covid_19`. | R5 covid check. | CONFIRMED | 0 covid_19 deaths before 2020. |
| C5 | docstring | Demographic groups: `all`, 7 race groups, `race_unknown`, `male`, `female`; race groups and sexes add to `all`. | R5 partition checks. | CONFIRMED | 0 race/sex partition failures. |
| C6 | docstring | OASIS never codes a death count; counts are whole numbers ≥ 0. | Gold scan, manifest `code_totals`. | CONFIRMED | `code_totals` has no entry for `num_deaths`; no non-integer or negative counts. |
| C7 | docstring | Cell codes (`-5`, etc.) become NULL; `null` in bronze is zero. | R4 crude reproduction, R5 suppression checks. | CONFIRMED | 0 rows with 1–4 deaths and a rate; crude rate reproduces exactly. |
| C8 | docstring | No rate where population is 0; both rates NULLed, count kept. | R5 no-population check, R3 spot counts. | CONFIRMED (with prose caveat) | 0 rows with population 0 and a non-NULL rate. |
| C9 | docstring | Pinned values: Georgia 2024 all-cause 96,886 / 864.7 / 762.2; Cobb 4,952. | R3. | CONFIRMED | Gold matches bronze to within rounding tolerance. |
| C10 | docstring | Top 2024 causes in order: ischemic heart 8,408; hypertension 5,577; other nervous system 5,324; cerebrovascular 5,187; accidental poisoning 1,944. | R3. | CONFIRMED | Gold values match bronze exactly. |
| C11 | docstring | `race_unknown` and `all_other_causes` carry no rate and no population (for race_unknown). | R5, gold scan. | CONFIRMED | 0 bad `race_unknown` rows; 0 residual rows with a rate. |
| C12 | docstring | Population is the same on every cause row of a place and group. | R3 Cobb check. | CONFIRMED | Cobb 2024 `all` group population n_unique = 1 across all 57 causes. |
| C13 | manifest | 364 garank mortality files processed, row counts as recorded. | R1. | CONFIRMED | 364/364 raw row counts match manifest. |
| C14 | manifest | `categorical_mappings.cause` has 56 bronze values, 56 gold values, 0 unmapped. | R2. | CONFIRMED | `unmapped_count: 0`. |
| C15 | manifest | `categorical_mappings.demographic` has 12 bronze values, 11 gold values, 0 unmapped. | R2. | CONFIRMED | `unmapped_count: 0`; `All Races`/`All Sexes` → `all`. |
| C16 | contract | `year_range` = 2000–2025. | P5. | CONFIRMED | Gold covers 2000–2025. |
| C17 | contract | `demographic` enum lists exactly the 11 served groups. | P2. | CONFIRMED | Gold values ⊆ enum, enum values ⊆ gold. |
| C18 | contract | `cause` enum lists exactly 57 values. | P2. | CONFIRMED | Gold values ⊆ enum, enum values ⊆ gold. |
| C19 | contract | `age_adjusted_death_rate_per_100k` is the key metric. | Contract parse. | CONFIRMED | `key_metric: age_adjusted_death_rate_per_100k`. |
| C20 | contract | `pooled_rates` declares `death_rate_per_100k = num_deaths / num_population × 100,000`. | R4 crude reproduction. | CONFIRMED | 0 mismatched crude rates. |
| C21 | contract | `null_meaning` for rates: population 0 rows are masked and have no deaths. | Gold scan: 17 rows with population 0 and `num_deaths = 1`. | REFUTED | 17 rows contradict "so no deaths"; rates are correctly NULL. See Fix 1. |
| C22 | contract/quality | All 23 quality SQL checks pass. | `_validation.json` + independent R5 checks. | CONFIRMED | `validation.passed: true`; independent partition/rate checks all zero failures. |

## Code Findings

The refutation in C21 traces to `src/etl/health/oasis/_rate_topic.py`, function `rate_null_meaning()` (used in `transform.py:998` and `:1023`). It builds the sentence "no residents in the group (population 0, so no deaths)" for the no-population mask. The mask itself is correct: `facts()` at `:696` verifies that no row with population 0 carries a rate, and the validation check `no_rate_without_population` passes. The bug is only the prose, which is contradicted by 17 rows across all years where population is 0 but OASIS publishes 1 death.

Silent-failure constructs audited:
- `finalize_year()` uses strict checks (`fraction.height` raises, `coded or nulls` raises) — verified safe because death counts are never coded.
- `deduplicate_by_levels(..., sort_col=COUNT)` is a documented no-op by construction; no collisions exist (P1).
- `_row_dims_in_rule_order()` reorders columns only; values untouched — necessary for the c12 one-cause batch and safe.
- The population join uses natural keys; spot checks (Georgia, Cobb) match exactly.

## Required Fixes

### Fix 1: No-population mask prose overstates "no deaths"
- **Severity**: MEDIUM
- **Issue**: The rate columns' `null_meaning` says the no-population mask applies where "population 0, so no deaths". The gold data contains 17 rows where `num_population = 0` and `num_deaths = 1` (0.0007% of rows). The rates are correctly NULL and the count is correctly preserved, but the prose is factually wrong and will mislead Data Talk's narrator.
- **Evidence**: `SELECT count(*) FROM gold WHERE num_population = 0 AND num_deaths = 1 AND cause <> 'all_other_causes'` returns 17, all in `asian` or `pacific_islander` groups and with both rates NULL. Manifest `masked_values` totals are 34,199 per rate column (matching rows with population 0 and deaths 0), confirming the 17 death=1 rows were not counted in the mask event because their rates were already coded null.
- **Location**: `src/etl/health/oasis/_rate_topic.py`, function `rate_null_meaning()`; invoked from `src/etl/health/oasis/deaths_by_cause_georgia_rankable/transform.py:998` and `:1023`.
- **Suggested fix**: Change the no-population sentence to "no residents in the group (population 0), where OASIS shows a rate of 0; a rate on no population is undefined". Drop "so no deaths". Also update the transform docstring decision 5a from "keeps the deaths (0)" to "keeps the death count as published".

## NEEDS_JUDGMENT

No unverifiable claims remain.

## Notes

- `schema_hash`: `27be52f81b09bbe78216a6aa19a349fb6832f26fcf133e057f397c4675986435`.
- `_validation.json`: `passed: true`, timestamp 2026-10-28T15:09:34 ≥ manifest `generated_at`.
- The report relies on independent reads of bronze JSON files and gold Parquet; it did not execute `transform.py` or `_rate_topic.py` for evidence.
- Memory stayed well under 2 GB: peak polars scan of gold (~10 columns, 2.6 M rows) plus one bronze file at a time.
