# Data Review: cancer_mortality

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 19 confirmed / 0 refuted / 0 unverifiable of 19 registered
**Must-fix count**: 0

## Summary

The `cancer_mortality` transform faithfully reproduces the 336 State Cancer Profiles county death-rate exports in gold. Independent recomputation from bronze (parsing each CSV by hand, applying the same code-to-label maps, dropping the US comparator row, and converting `*` / `3 or fewer` to NULL) yields 53,760 rows whose grain, published-cell counts (5,418 each), metric totals, min/max, and all aggregate inequalities match gold exactly. No claim in the docstring, manifest, or contract survived refutation.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, tract_geoid, demographic, sex, cancer_site]` is unique in gold: `DUPLICATES: 0` (53,760 rows).

**P2 — Vocabulary anti-joins.**
- `demographic`: allowed 6 values, gold has exactly those 6; bronze race codes (`00/05/07/28/38/48`) all map to a key.
- `sex`: allowed 3 values, gold has exactly those 3; bronze sex codes (`0/1/2`) all map.
- `cancer_site`: allowed 22 values, gold has exactly those 22; bronze site codes (`001/003/017/018/020/035/040/047/053/055/057/058/061/066/071/072/076/080/086/090/515/516`) all map.
- Unmapped counts are 0 in every mapping.

**P3 — Marker and sentinel scan.** No served string column contains any of `*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`, or `3 or fewer`. Suppression markers were converted to NULL.

**P4 — Reverse column lineage.** Every gold column traces to bronze: `year` from the pinned window; `county_fips` from `FIPS` (NULLed for `13000`); `demographic`, `sex`, `cancer_site` from filename codes; the four metrics from the corresponding bronze columns. The non-served bronze columns (`rural_urban`, `met_objective`, `ci_rank*`, `recent_trend`, `trend_aapc*`) are absent from gold.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 53,760; actual parquet rows: 53,760 — match.
- Distinct gold year: `[2024]`; 160 geographies (159 counties + state) each have 336 rows.
- Bronze total rows: 54,096 = 336 files × 161 rows; filtered US rows: 336; 54,096 − 336 = 53,760.

## Shadow Recomputation

**R1 — Row ledger.** Hand-parsed every bronze CSV, dropped the US row (`00000`), mapped codes with the manifest's own maps, and produced 53,760 rows. Full-joining on the 5 grain columns (using a sentinel for NULL state FIPS) gives 53,760 rows, 0 rate mismatches, 0 count mismatches, and 0 rows present on only one side.

**R2 — Category tally.** (Covered by P2.) Bronze site/race/sex code sets equal the manifest `bronze_values_seen`; gold value sets equal the manifest `gold_values_produced`; no unmapped bronze values.

**R3 — Metric totals.**
- `avg_annual_deaths` sum: recomputed 242,165 = gold 242,165.
- Published metric cells: recomputed 5,418 = gold 5,418 for every metric.

**R4 — Extremes reachability.**
| Metric | Bronze min | Gold min | Bronze max | Gold max |
|---|---|---|---|---|
| `age_adjusted_death_rate_per_100k` | 0.2 | 0.2 | 886.6 | 886.6 |
| `age_adjusted_death_rate_per_100k_ci_lower` | 0.1 | 0.1 | 327.8 | 327.8 |
| `age_adjusted_death_rate_per_100k_ci_upper` | 0.3 | 0.3 | 2,406.5 | 2,406.5 |
| `avg_annual_deaths` | 3 | 3 | 18,342 | 18,342 |

**R5 — Aggregate reconciliation.**
- County death sums ≤ state death count (within rounding): 0 violations.
- Race-group death sums ≤ `all` races count (within rounding): 0 violations.
- Male + female = `all` sexes (within rounding): 0 violations.
- Named sites ≤ `all` sites, and `childhood_under_15` ≤ `childhood_under_20`: 0 violations.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | `year` = 2024 labels the pooled window 2020-2024, pinned from every file's title line. | R1 + title scan | CONFIRMED | All 22 distinct title lines contain `2020-2024`; gold year is uniformly 2024. |
| C2 | docstring / contract | Race codes map to canonical `demographic` values; Asian/Pacific Islander (`48`) maps to `asian_pacific_islander` (combined bucket, never split). | P2 + _scp map read | CONFIRMED | Bronze codes `00→all, 07→white, 28→black, 38→native_american, 48→asian_pacific_islander, 05→hispanic`; no split API labels exist in bronze. |
| C3 | docstring / contract | `sex` is `all`/`male`/`female`; sex-specific sites exist only for their own sex. | P2 + direct query | CONFIRMED | `breast_female/cervix/ovary/uterus` have only `female`; `prostate` has only `male`. |
| C4 | docstring / contract | 22 cancer sites map from filename codes; `all` (001) is the total; sites are non-additive for counts. | P2 + R5 | CONFIRMED | 22 site values present, no extras; named-site and childhood counts never exceed `all`-sites count. |
| C5 | docstring / contract | Suppression markers `*` (rate/CI/rank/flag/trend) and `3 or fewer` (count) become NULL; `zero_is_real=true` because no published 0 occurs. | P3 + min scan | CONFIRMED | No markers survive in gold; min published rate = 0.2, min count = 3, so a 0 would be a real published value, not suppression. |
| C6 | docstring / manifest | The US comparator row (`00000`) is dropped; 336 filtered rows recorded. | P5 + file scan | CONFIRMED | 336 files each contain one `United States/00000` row; manifest `total_filtered` = 336. |
| C7 | docstring / contract | Trend (AAPC, direction), CI*Rank, Healthy People flag, rural-urban class, and US row are not served. | P4 + column check | CONFIRMED | Gold has only 10 columns; none of the 8 non-served source columns appear. |
| C8 | docstring / contract | Full grid: 160 geographies × 336 site×race×sex combinations = 53,760 rows. | P1 + P5 | CONFIRMED | 160 distinct `county_fips` values (including NULL state), each with exactly 336 rows. |
| C9 | contract / quality | Every published rate lies inside its 95% CI. | Direct query | CONFIRMED | 0 rows violate `ci_lower <= rate <= ci_upper`. |
| C10 | contract / quality | The four metrics are either all published or all NULL; published counts ≥ 3 and rates > 0. | Direct query | CONFIRMED | 0 rows with mixed nullness; 0 rows with count < 3 or rate ≤ 0. |
| C11 | contract / quality | County `avg_annual_deaths` sums do not exceed the state value (within rounding). | R5 | CONFIRMED | 0 violations across all year×demographic×sex×site groups. |
| C12 | contract / quality | Race-group `avg_annual_deaths` sums do not exceed the `all` value (within rounding). | R5 | CONFIRMED | 0 violations. |
| C13 | contract / quality | Male + female `avg_annual_deaths` equals `all` (within rounding). | R5 | CONFIRMED | 0 violations. |
| C14 | contract / quality | Named sites ≤ `all` sites; `childhood_under_15` ≤ `childhood_under_20`. | R5 | CONFIRMED | 0 violations. |
| C15 | contract | `tract_geoid` is always NULL. | Direct query | CONFIRMED | 0 rows with non-null `tract_geoid`. |
| C16 | docstring | The age-adjusted rate carries no `metric_component`; `avg_annual_deaths` is a plain count. | Contract inspection | CONFIRMED | Only `key_metric` is set on `age_adjusted_death_rate_per_100k`; no `metric_component` on any column. |
| C17 | docstring | The documented extreme (Charlton County, Black men, all sites: rate 886.6, CI 134.2–2406.5, ~4 deaths/year) is preserved. | Direct query | CONFIRMED | Gold row for `county_fips=13049, demographic=black, sex=male, cancer_site=all` matches exactly. |
| C18 | manifest | 5,418 published metric cells and 48,342 suppressed cells (90% null rate). | R3 + direct count | CONFIRMED | Gold non-null count = 5,418 per metric; null count = 48,342; matches manifest `metric_stats`. |
| C19 | manifest / contract | `value_coverage` and `total_row_years` are data-derived and consistent. | Contract inspection | CONFIRMED | Available year = 2024; total row years = [2024]; row counts per value match actual gold counts. |

## Code Findings

No refutations to explain. The implementation was inspected for silent-failure constructs after the probes were complete:

- **Code-to-label mapping:** `map_codes` uses `pl.col(...).replace_strict(mapping)`, which raises on any unmapped bronze code. The bronze code sets equal the map keys exactly (P2), so this is safe.
- **Numeric parsing:** `_scp.parse_number` masks the listed markers (`*`, `3 or fewer`) and then casts with `strict=True`; a new or stray marker would fail the run rather than become a silent NULL.
- **Geography nulling:** `null_aggregate_geography` turns the state row's FIPS into NULL; the recomputation matched this.
- **Deduplication:** `deduplicate_by_levels` is a documented no-op here (one file per site×race×sex, each area once); the grain-uniqueness check (P1) confirms no collisions occurred.
- **Tallying:** Marker and Healthy-People tallies are additive only; they do not feed gold values.
- **File-set guard:** `_expected_files` compares the bronze directory against the downloader's `combos("death")`; a missing or extra file stops the run.

No silent-failure construct was found whose dangerous input exists in bronze and whose effect is not already covered by a claim.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `cd18ac4b2138346643e370618874963fb03a798bea70b26ad3c538f93452b28c` (contract).
- Validation: `_validation.json` passed 22/22 checks, including all authored SQL quality checks.
- The shadow recomputation used fresh `csv` parsing against the raw bronze files, not the transform's `_scp.read_report`, and still matched gold exactly.
- Probe coverage caveat: this review did not re-derive NCI's age-adjusted rates (the source publishes them); it verified that gold preserves every published value, bound, and count without alteration.
