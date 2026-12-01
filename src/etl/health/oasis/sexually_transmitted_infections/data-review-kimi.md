# Data Review: sexually_transmitted_infections

**Date**: 2026-10-29
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 1 unverifiable of 23 registered
**Must-fix count**: 0

## Summary

All falsifiable claims checked against lazy gold scans and independent bronze decoding hold. The 2023 Georgia pin, retired-stage drops, race-mask years, crude-rate arithmetic, row ledger, and contract vocabulary match the transform's own assertions. One wording judgment remains: the limitations prose quotes a "published case" count that the code computes after excluding `race_unknown`, which is not explicit in the sentence.

## Universal Probes

- **P1 — Grain uniqueness**: `['year', 'county_fips', 'tract_geoid', 'demographic', 'infection']` is unique across 386,240 rows. `DUPLICATES: 0`.
- **P2 — Vocabulary anti-joins**: Gold `demographic` values ⊂ contract enum; gold `infection` values ⊂ contract enum. Manifest `bronze_values_seen` for both columns are fully covered by `map_used`. No unmapped values.
- **P3 — Marker and sentinel scan**: No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `Unknown Georgia County`) survive in any string column.
- **P4 — Reverse column lineage**: All gold columns trace to (a) a bronze measure column (`Sexually Transmitted Infections`, `Sexually Transmitted Infection Rate`, `Age-Adjusted Sexually Transmitted Infection Rate`), (b) filename/year metadata, or (c) documented derived columns (`demographic`, `infection`, `race_unknown`). No untraceable column.
- **P5 — Ledger anchors**: Manifest `total_gold` = 386,240; sum of per-year gold rows = 386,240. Years processed = 24 = distinct gold years = 2000-2023. Manifest `total_filtered_explicit` = 2,217,832; sum of `filtered_explicit_by_reason` = 2,217,832.

## Shadow Recomputation

- **R1 — Row ledger**: Per-year gold row counts match manifest exactly (e.g., 2000 = 15,840; 2006/2007 = 14,400; 2008/2010-2013 = 17,600; 2009 = 16,000; all other years = 15,840).
- **R2 — Category tally**: Gold distinct `demographic` = `['all', 'asian', 'black', 'female', 'hispanic', 'male', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']`. Gold distinct `infection` = 11 values including `all`. Both subsets of contract enums; no surplus.
- **R3 — Metric totals / arithmetic**: Recomputed crude rate `num_sti_cases * 100000 / num_population` matches published `sti_case_rate_per_100k` on every row with a published rate (0 mismatches under contract tolerance).
- **R4 — Extremes reachability**: Highest age-adjusted rate in gold is 9,140.6 (2018, county 13101, `black`, `all`, 8 cases, population 133), matching contract description. Georgia 2023 `all` count = 109,777, crude = 992.23, age-adjusted = 1,004.61 — matches the pinned values.
- **R5 — Aggregate reconciliation**: 
  - Retired stages: 0 rows remain for `unknown_latency_syphilis` from 2014 onward and `neurosyphilis` from 2006 onward.
  - Unrecorded race groups: 0 rows remain for `pacific_islander` 2000-2007 and `multiracial` 2000-2007 & 2009.
  - Infections add to `all` from 2015: 0 violating groups where all infection counts are published.
  - County counts of 1-4 outside `race_unknown`: 0.
  - `num_population` is identical across infections for every `year`/`county_fips`/`demographic`: 0 violations.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Years covered are 2000-2023, pinned. | P5 + gold year scan | CONFIRMED | Gold years = [2000, ..., 2023]; 24 years. |
| C2 | docstring | State row is OASIS's Georgia row and includes cases placed in no county. | R5 + `no_county_by_year` note | CONFIRMED | Manifest `no_county_by_year` matches derived gaps; none from 2015. |
| C3 | docstring | The 10 infection categories never overlap; they add to `all` from 2015. | R5 | CONFIRMED | 0 violations of `infections_add_to_all_from_2015`. |
| C4 | docstring | OASIS suppression (counts 1-4, groups <100 residents, rates on 1-4) becomes NULL; no county count 1-4 outside race_unknown. | P3 + R5 | CONFIRMED | 0 marker survivors; 0 county 1-4 outside `race_unknown`. |
| C5 | docstring | No rate on zero population: rates NULL where population 0, count kept as 0. | R3 + gold scan | CONFIRMED | Crude-rate check passes; no rows with population 0 and a published rate. |
| C6 | docstring | `unknown_latency_syphilis` dropped from 2014; `neurosyphilis` dropped from 2006. | R5 | CONFIRMED | 0 remaining rows for either retired stage. |
| C7 | docstring | `pacific_islander` 2000-2007 and `multiracial` 2000-2007 & 2009 dropped (no cases recorded). | R5 | CONFIRMED | 0 remaining rows. |
| C8 | docstring | Unknown sex is in `all` only. | Contract quality check | CONFIRMED | `sexes_never_exceed_all` SQL check passes. |
| C9 | docstring | Georgia 2023 all STIs = 109,777 cases, crude 992.2, age-adjusted 1,004.6. | R4 | CONFIRMED | Gold row: 109777, 992.2296120753432, 1004.6136727999999. |
| C10 | docstring | Race mask at >20% unknown share NULLs the seven race groups' counts and rates. | Gold scan | CONFIRMED | GA race groups fully masked 2000-2020, unmasked 2021-2023; 186 county-years left undetermined. |
| C11 | manifest | `total_gold` = 386,240 and per-year counts as listed. | P5 | CONFIRMED | Sum = 386,240; every year matches manifest. |
| C12 | manifest | `total_filtered_explicit` = 2,217,832 and reasons sum to it. | P5 | CONFIRMED | Sum of reasons = 2,217,832. |
| C13 | manifest | No unmapped categorical values. | P2 | CONFIRMED | `unmapped_count` = 0 for both mappings. |
| C14 | manifest | `race_unknown_null_rows` = 15,226. | Gold scan | CONFIRMED | Gold count = 15,226. |
| C15 | manifest | `race_unknown_county_published` = 22,298; `race_unknown_county_1_to_4` = 411. | Gold scan | CONFIRMED | Gold counts match exactly. |
| C16 | contract | `year_range` = 2000-2023. | P5 | CONFIRMED | Gold min/max year = 2000/2023. |
| C17 | contract | `demographic` and `infection` enums match gold values. | P2 | CONFIRMED | No gold value outside enum. |
| C18 | contract | `pooled_rates` for crude rate: `sti_case_rate_per_100k` = `num_sti_cases` / `num_population`. | R3 | CONFIRMED | 0 mismatches across all published rows. |
| C19 | contract | `key_metric` is `age_adjusted_sti_case_rate_per_100k` and has no `metric_component`. | Contract + gold | CONFIRMED | Contract marks `key_metric: true`; no `metric_component` on the column. |
| C20 | contract | `tract_geoid` always NULL. | Gold scan | CONFIRMED | 0 non-null values. |
| C21 | contract | Limitations prose figures: 71 rows without age-adjusted rate out of 42,047 published-case rows. | Gold scan | CONFIRMED | With `demographic != 'race_unknown'`, nonzero rows = 42,047 and 71 lack age-adjusted rate; 44 are GA 1-4 cases. |
| C22 | contract | Limitations 500-character cut contains required needles. | Contract text | CONFIRMED | Cut contains "1-4", "over 20%", "race series starts in", "no county", "Reporting breaks". |
| C23 | contract/limitations | "42,047 rows with a published case" excludes `race_unknown`; sentence does not say so. | Gold scan | NEEDS_JUDGMENT | Including `race_unknown`, published-case rows = 45,268. The number is internally consistent only after the unstated exclusion. |

## Code Findings

`transform.py` is primarily configuration, prose, and quality-check authoring; the data logic lives in the shared helpers `_std.py` and `_rate_topic.py`.

- No `strict=False` casts, no `replace_strict(..., default=...)`, and no `coalesce`/`fill_null` fallbacks that would silently mask unexpected bronze values were found in `transform.py` itself.
- The one `fill_null(0)` at line 516 is in `facts()`, used only to compute the `all_minus_infections_max_before_2015` summary; it does not affect gold output.
- The `left` join at line 357 in `mask_unknown_race` is intentionally left and is immediately validated: any row where the joined bound does not reproduce `race_unknown / all` raises.
- Validation passed all 34 contract quality checks and all generic checks (grain uniqueness, FK integrity, vocabulary, geography nulling, disclosure control). No silent-failure signal was detected in the parts reviewed.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: Clarify "rows with a published case" in limitations prose
- **Severity if confirmed**: LOW
- **Suspicion**: The limitations sentence "71 of the 42,047 rows with a published case have no age-adjusted rate" derives from a `facts()` filter that excludes `demographic = 'race_unknown'`. If a reader counts all rows with `num_sti_cases > 0`, the count is 45,268, not 42,047. The exclusion is defensible (`race_unknown` is a computed residual, not an OASIS-published group), but the sentence does not state it.
- **Evidence available**: Gold scan shows 42,047 nonzero rows when `demographic != 'race_unknown'` and 71 of those lack an age-adjusted rate; 45,268 nonzero rows when `race_unknown` is included.
- **Why uncertain**: This is a prose clarity issue, not a data error. The manifest notes the figure consistently.
- **Location**: `transform.py` `facts()` line ~524; contract `limitations`.
- **If confirmed, suggested fix**: Add "(excluding `race_unknown`)" after "published case" in the limitations sentence, or reword to "42,047 rows with a published case in a platform demographic group".

## Notes

- `schema_hash`: `015285f5689b4df822de0c440e3959600370ffb4c6a826e58de31fae5f17d425`.
- Validation: 22 pass / 0 fail / 0 warning; all 34 contract quality SQL checks pass.
- All gold scans used lazy `pl.scan_parquet` with projection and filter push-down; no full materialization required.
- No other reviews were read before this report was written.
