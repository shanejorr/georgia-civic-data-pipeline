# Data Review: health_related_social_needs

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The `health_related_social_needs` transform faithfully converts CDC PLACES' 2025-release social-needs rows into gold. Independent recomputation from the shared bronze files reproduces the exact row ledger (20,601 gold rows = 19,488 tract + 1,113 county), the exact seven-measure vocabulary, the /100-scaled metric values and confidence intervals, and the documented 36 county figures that fall outside their own tracts' ranges. All contract quality checks pass under independent recompute, grain is unique, no suppression markers survive, and every geography key resolves in its dimension.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key `['year', 'county_fips', 'tract_geoid', 'measure']` directly in gold parquet: `UNIQUE — grain holds`, 20,601 rows, 0 duplicates.

**P2 — Vocabulary anti-joins.**
- Gold `measure` values are exactly the contract enum: `['food_insecurity', 'housing_insecurity', 'lack_of_reliable_transportation', 'lack_of_social_emotional_support', 'loneliness', 'received_food_stamps', 'utility_shutoff_threat']`; outside set is `[]`.
- Manifest `bronze_values_seen` = `['EMOTIONSPT', 'FOODINSECU', 'FOODSTAMP', 'HOUSINSECU', 'LACKTRPT', 'LONELINESS', 'SHUTUTILITY']`; every value is in `map_used` keys; unmapped set is `[]`.
- Contract enum equals gold values produced; missing-from-gold set is `[]`.

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'null', 'NULL']`; `scan complete`, 0 marker survivors.

**P4 — Reverse column lineage.** Gold columns `['county_fips', 'measure', 'pct_adults', 'pct_adults_age_adjusted', 'pct_adults_age_adjusted_ci_lower', 'pct_adults_age_adjusted_ci_upper', 'pct_adults_ci_lower', 'pct_adults_ci_upper', 'tract_geoid', 'year']` all trace to bronze `data_value`, `high_confidence_limit`, `low_confidence_limit`, `locationid`, `measureid`, `year` or to the documented pivot; untraceable set is `[]`. Bronze `data_value_type` / `datavaluetypeid` are consumed by the pivot and correctly dropped from the wide output.

**P5 — Ledger anchors.** Manifest `total_gold` = 20,601 equals actual gold rows = 20,601. Manifest `years_processed` = 2 (bronze input years 2022 and 2023); actual distinct gold years = `[2023]`, matching the contract `year_range`/`available_years` and the manifest's `by_year.2022.gold = 0`.

## Shadow Recomputation

**R1 — Row ledger.** Read bronze CSVs directly and filtered to `categoryid == 'SOCLNEED'`:
- Tract: 19,488 rows, all `Crude prevalence`, expected gold tract rows = 19,488.
- County: 2,226 rows = 1,113 `Crude prevalence` + 1,113 `Age-adjusted prevalence`; expected gold county rows after pivot = 1,113.
- Expected total = 20,601; actual gold = 20,601 (19,488 tract + 1,113 county). MATCH.

**R2 — Category tally.** Bronze SOCLNEED `measureid` values are exactly `['EMOTIONSPT', 'FOODINSECU', 'FOODSTAMP', 'HOUSINSECU', 'LACKTRPT', 'LONELINESS', 'SHUTUTILITY']`, each appearing 2,784 times in tracts and 318 times in counties. Each maps one-to-one to a gold `measure` enum value. MATCH.

**R3 — Metric totals / value preservation.** Joined bronze to gold on natural keys:
- Tract join: 19,488 rows; 0 `pct_adults` mismatches, 0 CI-lower mismatches, 0 CI-upper mismatches.
- County crude join: 1,113 rows; 0 `pct_adults` mismatches.
- County age-adjusted pivot join: 1,113 rows; 0 mismatches on `pct_adults_age_adjusted`, 0 on lower bound, 0 on upper bound.
- Proportions are non-additive, so sums are not meaningful; every value is preserved exactly after /100 scaling and rounding to 3 decimals.

**R4 — Extremes reachability.**
- Tract `pct_adults`: bronze min/max = 0.0160 / 0.7510; gold min/max = 0.0160 / 0.7510. MATCH.
- County `pct_adults`: bronze min/max = 0.0430 / 0.4340; gold min/max = 0.0430 / 0.4340. MATCH.
- County age-adjusted: bronze min/max = 0.044 / 0.434; gold min/max = 0.044 / 0.434. MATCH.

**R5 — Aggregate reconciliation.** No aggregate rows are derived; the only "aggregation" is the age-adjusted pivot that attaches a county's age-adjusted trio to its crude row. Verified R3 shows every age-adjusted value lands on exactly the right county × measure crude row.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | All seven SOCLNEED measures are included and mapped to snake_case gold names. | R2 category tally + P2 vocabulary anti-join | CONFIRMED | Bronze measureids = EMOTIONSPT, FOODINSECU, FOODSTAMP, HOUSINSECU, LACKTRPT, LONELINESS, SHUTUTILITY; gold measures exactly the 7 contract enum values; unmapped_count = 0. |
| C2 | docstring | Every measure has BRFSS year 2023, so the topic has a single gold year. | Independent year tally + contract quality check | CONFIRMED | Gold distinct years = [2023]; `year != 2023` count = 0; manifest by_year.2022.gold = 0. |
| C3 | docstring | SOCLNEED is published at tract level: 19,488 tract rows (2,784 tracts × 7 measures, crude only). | R1 row ledger + R3 join | CONFIRMED | tract SOCLNEED bronze rows = 19,488; all data_value_type = Crude prevalence; actual gold tract rows = 19,488. |
| C4 | docstring | County bronze has 2,226 rows (159 counties × 7 measures × 2 value types), pivoting to 1,113 gold county rows. | R1 row ledger + R3 pivot join | CONFIRMED | county SOCLNEED rows = 2,226 (1,113 crude + 1,113 age-adjusted); actual gold county rows = 1,113; age-adjusted values match. |
| C5 | docstring | No state row; modeled prevalences are never aggregated into one. | Contract quality check `one_geography_key_per_row_no_state_row` | CONFIRMED | Bad rows = 0; every row has exactly one of county_fips / tract_geoid set; no state-level key. |
| C6 | docstring | `measure` is a grain categorical with no total and is non-additive. | P1 grain uniqueness + contract non_additive property | CONFIRMED | Grain holds; contract declares `non_additive: [{column: measure, ...}]`; each measure has 2,943 rows (2784 tract + 159 county). |
| C7 | docstring | Key metric is `pct_adults` (crude prevalence), a proportion. | Contract key_metric pointer + value range check | CONFIRMED | Contract `key_metric: pct_adults`; all 20,601 rows non-null; bounded [0,1]; tract-only statistic justifies crude headline. |
| C8 | docstring | `pct_adults_age_adjusted` and its CI are present on county rows only, NULL on tract rows. | R3 pivot join + contract quality check | CONFIRMED | 1,113 non-null age-adjusted rows (counties); 19,488 nulls (tracts); `age_adjusted_on_county_rows_only` bad rows = 0. |
| C9 | docstring | No `metric_component` or `pooled_rates` because estimates are modeled, not counts/population. | Contract custom properties | CONFIRMED | Contract has no `metric_component` declarations and no `pooled_rates`; only proportion metrics and the non-additive `measure` column. |
| C10 | docstring | Other five PLACES categories are filtered and recorded as `other_places_category`; county age-adjusted rows are pivoted and recorded as `age_adjusted_row_pivoted_into_crude_row`. | Independent row accounting | CONFIRMED | total bronze = 124,079; SOCLNEED rows = 21,714; other categories = 102,365 = manifest `other_places_category`; age-adjusted county rows = 1,113 = manifest `age_adjusted_row_pivoted_into_crude_row`. |
| C11 | docstring | §4b masks: none; every Georgia estimate and bound is in [0,100] and inside its own interval. | P3 marker scan + contract quality checks | CONFIRMED | 0 marker survivors; `pct_adults` out of [0,1] = 0; crude outside CI = 0; age-adjusted outside CI = 0. |
| C12 | docstring | The 12 special-use/water tracts have no estimates and no rows. | Contract quality check + independent tract distinct count | CONFIRMED | Distinct tract_geoid in gold = 2,784; forbidden tracts present = 0; tracts dimension has 2,796. |
| C13 | docstring | Every county has all 7 measures (159 counties × 7 = 1,113 county rows). | Contract quality check + independent count | CONFIRMED | `every_county_has_every_measure` bad rows = 0; distinct county_fips = 159; counties without 7 measures = 0. |
| C14 | docstring | Every published tract has all 7 measures (2,784 tracts × 7 = 19,488 tract rows). | Contract quality check + independent count | CONFIRMED | `every_tract_has_every_measure_but_documented_gaps` bad rows = 0; distinct tract_geoid = 2,784; tracts without 7 measures = 0. |
| C15 | contract/limitations | 36 of 1,113 county figures fall outside the range of their own tracts' estimates. | Independent tract-range recomputation | CONFIRMED | Recomputed from bronze: 36 county-measure combos outside tract min/max (17 above, 19 below); matches manifest/contract prose. |
| C16 | manifest | total_bronze = 124,079; total_gold = 20,601; total_filtered = 103,478. | R1 + independent accounting | CONFIRMED | 124,079 - 21,714 (SOCLNEED) = 102,365 other-category + 1,113 age-adjusted pivoted = 103,478 filtered. |
| C17 | manifest | filtered_explicit_by_reason: other_places_category = 102,365; age_adjusted_row_pivoted_into_crude_row = 1,113. | Independent accounting | CONFIRMED | Same as C10/C16. |
| C18 | manifest | by_year 2022: bronze = 15,509, gold = 0, filtered = 15,509 (all other categories' 2022 biennial measures). | Independent year tally | CONFIRMED | 2022 bronze rows in SOCLNEED = 0; 2022 rows in gold = 0; manifest matches. |
| C19 | manifest | by_year 2023: bronze = 108,570, gold = 20,601, filtered = 87,969. | Independent year tally | CONFIRMED | 108,570 - 20,601 = 87,969. |
| C20 | manifest/contract | `pct_adults` 2023 stats: min = 0.016, max = 0.751, mean ≈ 0.1939. | R4 extremes + independent mean | CONFIRMED | Gold min = 0.016, max = 0.751, mean = 0.1939 (rounded). |
| C21 | contract | All proportion columns bounded on [0,1]; crude and age-adjusted estimates inside their 95% CIs. | Independent quality recomputation | CONFIRMED | All six proportion out-of-range counts = 0; crude outside CI = 0; age-adjusted outside CI = 0. |
| C22 | contract | `year_range` is 2023–2023 and `available_years` is [2023]. | Gold distinct years + manifest | CONFIRMED | Gold distinct years = [2023]; contract `available_years` = [2023]. |
| C23 | structure doc | Percentage scale 0–100 in bronze is divided by 100 to proportion units in gold. | R3 value-preservation joins | CONFIRMED | 0 mismatches across 20,601 rows when bronze `data_value/100` is compared to gold `pct_adults` (and CI bounds). |
| C24 | structure doc | `locationid` is the geography key (11-digit tract GEOID or 5-digit county FIPS) and FKs resolve in dimensions. | FK check + independent dimension anti-join | CONFIRMED | Validation FK check: all 159 county keys and all 2,784 tract keys resolve; independent anti-join returns empty sets. |

## Code Findings

No refuted claims. Silent-failure constructs audited:

- **`_places._cast_values`** uses `pl.col(c).cast(pl.Float64, strict=False)` (line ~773). This is a silent-failure construct, but it is immediately followed by a `bad` filter that raises on any NULL, non-numeric, or off-scale (outside 0–100) value. The bronze Georgia rows contain no such values, and the structure doc confirms no suppression markers or footnotes. **Verified safe** because the post-cast guard catches the dangerous case.
- **`_places.to_gold`** uses `pl.col("measureid").replace_strict(mapping)` without a `default` (line ~932). An unmapped bronze `measureid` would raise rather than silently fall back. **Verified safe**.
- **`_places._check_geography`** uses `pl.col("locationid").fill_null("").str.contains(...)` (line ~796). A NULL locationid would fail the regex and raise. **Verified safe**.
- **`_places._check_measure_pins`** uses `ne_missing` for label/year comparisons (lines ~755–761). NULL labels or years count as mismatches, never as passes. **Verified safe**.
- **`to_gold` left join** `crude.join(adjusted, on=keys, how="left")` (line ~926) is preceded by an `unpaired` anti-join check that raises if a county crude row lacks its age-adjusted twin or vice versa. **Verified safe**.
- **Conditional geography columns** in `to_gold` (lines ~942–944) use `pl.when(is_county).then(geo_id)` to set `county_fips` and `tract_geoid`. The expected pattern is exactly one non-NULL per row, confirmed by quality check `one_geography_key_per_row_no_state_row` = 0 bad rows. **Verified safe**.
- **Dedup tie-break** `deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)` (transform.py line ~306) is documented as a no-op: the shared reader stops on duplicate geography × measure × value type, and the grain-uniqueness probe confirmed no duplicates. **Verified safe**.

## Notes

- Schema hash: `8023d35f3058adba7245766c7fca2a0c7fea630d50e51be4b48c492a21a09e2b`.
- Validation: 22 pass / 0 fail / 0 warning (`_validation.json` timestamp 2026-10-28T09:24:59, after manifest generated_at 2026-10-28T09:17:57).
- Preconditions: fresh (transform mtime ≤ manifest generated_at; validation timestamp ≥ manifest generated_at); validation passed; no unacknowledged `read_loss` events.
- The manifest's `years_processed: 2` reflects the two BRFSS years present in the raw bronze files (2022 for some sibling-category measures, 2023 for all SOCLNEED measures). Gold itself contains only 2023, consistent with the contract's `year_range` and `available_years`.
- Probe coverage caveat: this topic has no demographic dimension, no suppression-to-NULL semantics, and no aggregate-row derivation beyond the age-adjusted pivot, so the standard demographic/aggregate probes are N/A. The age-adjusted pivot was covered by R3.
