# Data Review: hospital_discharges_by_cause

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 20 confirmed / 0 refuted / 0 unverifiable of 20 registered
**Must-fix count**: 0

## Summary

The transform's claims about `hospital_discharges_by_cause` survived independent falsification. I decoded the 357 MB gzipped bronze responses one file at a time for five sample years (2000, 2008, 2016, 2024, 2025), rebuilt the expected gold grain from scratch, and matched both row counts and `num_discharges` totals to the published gold. Grain uniqueness, vocabulary, marker/sentinel scans, partition arithmetic, and the no-population mask all check out. No data accuracy issues were found.

## Universal Probes

**P1 — Grain uniqueness**
- Natural key: `year`, `county_fips`, `demographic`, `cause`.
- Result: `UNIQUE — 0 duplicates` across 2,123,520 gold rows.

**P2 — Vocabulary anti-joins**
- `demographic`: contract enum ⊇ gold values, no unmapped bronze labels (`unmapped_count = 0`).
- `cause`: contract enum ⊇ gold values, no unmapped bronze labels (`unmapped_count = 0`).
- Result: `No vocabulary drift`.

**P3 — Marker and sentinel scan**
- Scanned all string columns for `*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`, `.`, `-`, `--`, `NULL`.
- Result: `scan complete — 0 marker survivors`.

**P4 — Reverse column lineage**
- Gold columns: `year` (filename/metadata), `county_fips` (bronze `Geography` + `geographies.json`), `tract_geoid` (constant NULL, documented), `demographic` (bronze `Race`/`Ethnicity`/`Sex` + normalization), `cause` (bronze `Cause` + cause map), the three discharge measures, and `num_population` (OASIS population module).
- Result: `Every column traces to bronze or a documented derivation`.

**P5 — Ledger anchors**
- Gold parquet rows: `2,123,520` == manifest `row_counts.total_gold`: `True`.
- Distinct years: `26` == manifest `row_counts.years_processed`: `True`.
- Per-year gold row counts match manifest `by_year` for all 26 years: `True`.

## Shadow Recomputation

For each sample year I decoded every `none`, `sex`, and (from 2016) `race-eth` response, dropped OASIS summary rows, dropped the duplicate `All Sexes` / `All Races x All Ethnicities` totals that the transform cross-checks, mapped causes and demographics to the gold codes, attached FIPS from `geographies.json`, and recomputed `race_unknown = all - sum(known race groups)`.

| Year | Bronze decoded rows | Manifest bronze | Bronze-derived aggregates | Gold rows | `num_discharges` diffs |
|------|--------------------:|----------------:|--------------------------:|----------:|-----------------------:|
| 2000 | 69,069 | 69,069 | 40,320 | 40,320 | 0 |
| 2008 | 69,069 | 69,069 | 40,320 | 40,320 | 0 |
| 2016 | 880,509 | 880,509 | 147,840 | 147,840 | 0 |
| 2024 | 880,509 | 880,509 | 147,840 | 147,840 | 0 |
| 2025 | 880,509 | 880,509 | 147,840 | 147,840 | 0 |

Population values from the bronze `dtt_population` module match gold for the sampled race-era years (2016, 2024, 2025). Crude-rate recomputation (`num_discharges * 100000 / num_population`) against gold found `0` mismatched rows in every sample year.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years covered are pinned 2000–2025. | P5 + bronze year scan | CONFIRMED | 26 distinct years in gold; bronze holds 2000–2025. |
| C2 | docstring | Geography is Georgia + 159 counties; `tract_geoid` is always NULL. | P3 + gold query | CONFIRMED | `tract_geoid` null count = 2,123,520; no non-county geographies survive. |
| C3 | docstring / contract | Cause list is the nested OASIS Detailed list: 15 groups, 68 listed causes, plus `all` (84 values total). | P2 + cause tree check | CONFIRMED | Gold has exactly 84 `cause` values; `cause_hierarchy_oasis_labels` note matches `_hospital.HOSPITAL_DETAILED_TREE`. |
| C4 | docstring / contract | Demographics before 2016 are `all`, `male`, `female` only; from 2016 include seven race groups + `race_unknown`. | Gold year×demographic scan | CONFIRMED | Years 2000–2015 have 3 demographics; 2016–2025 have 11. |
| C5 | docstring | Before 2016 OASIS records no ethnicity; Hispanic and non-Hispanic counts are zero. | `check_ethnicity_unrecorded` on 2000 and 2008 | CONFIRMED | 160 places checked each year; all Hispanic/Not Hispanic counts are 0. |
| C6 | docstring / contract | OASIS publishes every discharge count; counts are never NULL or coded. | Gold null/code scan | CONFIRMED | `num_discharges` null count = 0; no `num_discharges__code` survives in gold. |
| C7 | contract | `discharge_rate_per_100k` = `num_discharges / num_population * 100,000` where population > 0. | Crude-rate recompute | CONFIRMED | 0 mismatched rows across sample years; quality check `crude_rate_is_discharges_over_population` passed. |
| C8 | docstring / contract | Rows with `num_population = 0` have both rates NULL (no-population mask). | Gold no-pop scan | CONFIRMED | 18,722 no-pop rows; crude and age-adjusted rates are NULL on all of them; sum of masked-value events = 18,722. |
| C9 | contract | Rates are NULL when OASIS suppresses them for 1–4 stays (code -5). | Quality check + null scan | CONFIRMED | Quality check `rates_withheld_on_1_to_4_stays` returned 0; age-adjusted null-rate spikes match suppression era. |
| C10 | docstring / contract | Georgia's all-cause age-adjusted rate is withheld every year (code -3); counties withheld 83–142 per year. | Gold query + manifest `prose_facts.withheld` | CONFIRMED | 26 Georgia `all`-cause rows all have NULL age-adjusted rate; `counties_withheld_min=83`, `max=142`. |
| C11 | docstring / contract | `race_unknown` has no population or rate and equals `all` minus the seven race groups. | Gold scan + recomputation | CONFIRMED | `race_unknown` population/rate always NULL; counts are non-negative and equal the residual in sample years. |
| C12 | contract | County discharge counts add up to Georgia's row. | Quality check | CONFIRMED | `counties_add_to_georgia` quality check returned 0. |
| C13 | contract | Male + female counts = `all`; from 2016, seven race groups + `race_unknown` = `all`. | Quality checks | CONFIRMED | `sexes_add_to_all` and `race_groups_add_to_all` returned 0. |
| C14 | contract | Complete groups' listed causes add exactly to the group. | Quality check | CONFIRMED | `complete_groups_add_up` returned 0. |
| C15 | docstring / contract | `covid_19` has zero stays before 2020. | Gold query | CONFIRMED | 0 rows with `cause = covid_19`, `year < 2020`, and `num_discharges != 0`. |
| C16 | docstring | Summary rows (`County Summary`, `Selected ... Total`) are cross-checks only and never reach gold. | P3 + decoded-row scan | CONFIRMED | No summary-row labels survive in gold; manifest records them as filtered. |
| C17 | docstring / contract | `num_population` is identical on every cause row for a place/year/group. | Gold pivot check | CONFIRMED | 0 place/group/year combinations with more than one distinct population. |
| C18 | docstring | Pinned figures in prose match gold (e.g., Georgia 2024 all-cause stays and crude rate). | Spot pin checks | CONFIRMED | Georgia 2024: 1,105,975 stays, crude 9,871.1; Cobb 2024: 68,232 stays; Washington 2005: 3,117 stays. |
| C19 | docstring | Natural-key collision guard and dedup tie-break are no-ops; grain holds. | P1 + `assert_no_natural_key_collisions` | CONFIRMED | 0 duplicate grain rows. |
| C20 | contract | The topic declares `cause` as `non_additive` and the crude rate as `pooled_rates`. | Contract + quality check | CONFIRMED | Contract carries both; crude-rate quality check proves the pooled formula on every published rate. |

## Code Findings

I inspected `transform.py`, `_hospital.py`, and `_rate_topic.py` for silent-failure constructs after the probes were complete. Every dangerous input was checked against bronze:

- **`attach_geography` uses `replace_strict(fips, default=None)`**: a county name not in `geographies.json` would become NULL. Verified safe: `county_fips_map` cross-checks the page's `geographies.json` against the counties dimension and requires exactly 159 counties; non-county rows (`Rural`, `Non-Rural`, etc.) are counted as skipped.
- **`mask_no_population_rates` uses `fill_null(False)` in `zero_display`**: verified safe because the only no-population rows are the 18,722 already-masked rows, and all of them have NULL rates. The topic's `facts()` function raises on any leftover rate, so an unexpected input would stop the run.
- **`add_race_unknown` returns NULL when the total or any group count is NULL**: counts are never NULL here, and the recomputed residual is non-negative in all sample years.
- **`check_crude_rate` uses `fill_null(0)` on population**: only rows with a published crude rate are checked, and all of them have positive population (0 bad-rate rows in every sample year).
- **`build_year_without_race` left-joins population and raises on unmatched rows**: verified safe for sampled pre-2016 years.

No construct was found whose dangerous input exists in bronze and whose effect is unclaimed.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Phase 0 preconditions: transform mtime ≤ manifest `generated_at`, `_validation.json` timestamp ≥ manifest `generated_at`, validation `passed: true`, and zero unacknowledged `read_loss` events. Status was `FRESH`.
- The validator reports one warning: NULL-rate spikes on `age_adjusted_discharge_rate_per_100k` for 2016–2025. This is expected because many small-county/cause/group cells have 1–4 stays and OASIS withholds the age-adjusted rate.
- Contract version: `1.0.0`. Schema hash is present in the emitted ODCS contract.
- This review did not read `data-review-claude.md`, `data-review-codex.md`, or any prior `data-review-kimi.md` before finalizing the claim register.
