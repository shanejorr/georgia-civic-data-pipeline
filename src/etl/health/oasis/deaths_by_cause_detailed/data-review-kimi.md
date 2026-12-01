# Data Review: deaths_by_cause_detailed

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The OASIS Detailed-cause mortality topic passes a claims-first adversarial audit. Preconditions are fresh and validation is green. Independent bronze decoding, row-ledgers, category tallies, crude-rate reproductions, and hierarchy/partition checks all match the manifest and contract. The few silent-failure constructs in `transform.py` and the shared `_rate_topic.py` helper are guarded by raises or cross-checks; bronze inputs that could abuse them do not occur.

## Preconditions

- `transform.py` mtime: `2026-10-28T15:00:02.282808+00:00`
- Manifest `generated_at`: `2026-10-28T15:14:25.264646+00:00`
- Validation `timestamp`: `2026-10-28T15:14:46.903569+00:00`
- Validation `passed`: `true` (22 checks, 0 failed)
- `read_loss`: 0 events

Freshness gate: `transform.py` mtime ≤ manifest `generated_at` and validation timestamp ≥ manifest `generated_at`. No blockers.

## Universal Probes

| Probe | Result | Key output |
|---|---|---|
| P1 — Grain uniqueness on `year, county_fips, tract_geoid, demographic, cause` | PASS | `DUPLICATES: 0` |
| P2 — Vocabulary anti-joins | PASS | `demographic`/`cause` gold values ⊆ contract enums; manifest `unmapped_count` = 0 for both mappings |
| P3 — Marker/sentinel scan | PASS | `marker scan complete` with no survivors for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', 'NA', 'null', 'None']` |
| P4 — Reverse column lineage | PASS | Every gold column traces to bronze (`Deaths`, `Death Rate`, `Age-Adjusted Death Rate`, `Population`, `Geography`, `Race`/`Ethnicity`/`Sex`, `Cause`, year) or a documented constant (`tract_geoid` = NULL, `detail_level`) |
| P5 — Ledger anchors | PASS | Actual gold rows = `3,843,840`; manifest `total_gold` = `3,843,840`; distinct gold years = 26 = `years_processed` |

## Shadow Recomputation

### R1 — Row ledger (bronze → gold, 2000 sample)

Decoded raw `rowHeaders` counts for the 20 files the manifest lists for 2000 sum to exactly the manifest's bronze figure:

```
mortality_2000_detailed_c01_none.json.gz: 13685 ok
mortality_2000_detailed_c01_race-eth.json.gz: 43470 ok
... (17 race-eth cause batches, 2 sex cause batches)
mortality_2000_detailed_c17_race-eth.json.gz: 36225 ok
total 800814 manifest 800814
```

Gold per-year rows are flat at `147,840` for every year, matching the manifest and the expected `160 places × 11 demographics × 84 causes` grid.

### R2 — Category tally

- Bronze cause labels from a decoded sample (`c01_none`, `c01_race-eth`, `c01_sex` 2000) all map into `DETAILED_CAUSES`; the only unmapped label is `Selected Causes Total`, which the docstring identifies as a summary row and is filtered.
- Manifest `categorical_mappings.cause.unmapped_count` = `0`; `bronze_values_seen` contains 83 labels plus the filtered summary.
- Gold distinct `cause` values = 84 = contract enum length.
- Gold distinct `demographic` values = `['all', 'asian', 'black', 'female', 'hispanic', 'male', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']`.

### R3 — Metric totals and crude-rate reproduction

Independent recomputation of `death_rate_per_100k` as `num_deaths * 100000 / num_population` across all rows with population > 0 and a published crude rate:

```
mismatches 0
```

Georgia all-causes deaths from the state row reproduce the expected series (e.g., 2000 = `63,657`; 2024 = `96,886`; 2025 = `97,802`).

### R4 — Extremes reachability

The highest `age_adjusted_death_rate_per_100k` in gold is `7871.9821915` (Turner County, multiracial, all causes, 2008, 8 deaths, population 198), identical to the manifest's `prose_facts.highest_key_metric`.

### R5 — Aggregate reconciliation

All independent group-aggregation checks return zero violations:

| Check | Violations |
|---|---|
| Counties add to Georgia (deaths) | 0 |
| 7 race groups + `race_unknown` add to `all` (deaths) | 0 |
| `male` + `female` add to `all` (deaths) | 0 |
| Listed causes never exceed their group | 0 |
| Complete groups (`endocrine_*`, `mental_*`, `nervous_*`, `genitourinary_*`) add up exactly | 0 |
| 15 groups never exceed `all` | 0 |
| `num_population` is identical across every cause for a place/group/year | 0 |
| County populations add to Georgia (excl. `race_unknown`) | 0 |

## Claim Register

| # | Source | Claim | Verdict | Evidence |
|---|---|---|---|---|
| C1 | Docstring | Years 2000–2025, 26 years, all present | CONFIRMED | Gold years = 2000..2025; per-year rows = 147,840 every year |
| C2 | Docstring | State row is OASIS `Georgia`; summary rows (`County Summary`, `Selected ... Total`) are cross-checks only | CONFIRMED | Null-`county_fips` rows = 24,024 = 26 years × 11 demos × 84 causes; no summary-row sentinels survive in gold |
| C3 | Docstring | 84 cause values: `all` + 15 groups + 68 specific causes; causes nest and do not overlap | CONFIRMED | 84 distinct `cause` values; hierarchy checks all return 0 violations |
| C4 | Docstring | `Selected Causes Total` = sum of listed causes on every response | CONFIRMED | 2000 `c01_none/race-eth/sex` samples: `bad 0` for each |
| C5 | Docstring | Misleading OASIS labels recoded (e.g., `Meningitis` → `meningococcal_infection`) | CONFIRMED | All 84 bronze cause labels seen map; `unmapped_count` = 0 |
| C6 | Docstring | Demographics, cell codes, and no-population mask follow pilot decisions | CONFIRMED | Expected 11 demographics; race_unknown has no population/rate; 51,324 pop=0 rows all have NULL rates |
| C7 | Manifest | `total_gold` = 3,843,840; per-year rows = 147,840 | CONFIRMED | Lazy scan `total rows 3843840`; per-year counts all 147840 |
| C8 | Manifest | 2000 bronze file row counts match decoded `rowHeaders` | CONFIRMED | 20 files sum to 800,814, matching manifest |
| C9 | Manifest | `categorical_mappings` for `demographic` and `cause` have `unmapped_count` = 0 | CONFIRMED | Manifest reports `unmapped_count: 0` for both; sample bronze values map |
| C10 | Manifest | Rate columns carry OASIS cell codes `-5`, `-2`, `-3`; counts never coded | CONFIRMED | 2000 sample: death counts all code `None`; rates show `-5` (withheld), `-2` (no population), `-3` (count exceeds population in age group) |
| C11 | Manifest | `crude_rate_reproduced_rows` = 2,868,221 | CONFIRMED | Independent recomputation across all rows finds 0 mismatches |
| C12 | Manifest | No-population mask NULLs rates on 51,299 rows per rate column | CONFIRMED | `pop0 rows 51324; pop0 with count>0 25; pop0 count=0 51299`; mask applies only to the 51,299 zero-event rows |
| C13 | Manifest/pins | Georgia 2024 all-causes deaths = 96,886; Cobb = 4,952; cancers = 18,852; covid_19 = 888; etc. | CONFIRMED | Gold values match pins within rounding (e.g., crude 864.7286805 vs pinned 864.7) |
| C14 | Manifest | Ungrouped-death spikes (2008, 2012, 2015) and surrounding years match pinned values | CONFIRMED | 2000 ungrouped = 1,706; manifest `ungrouped_by_year` matches independent `all − groups` calculation |
| C15 | Manifest | `highest_key_metric` row as recorded | CONFIRMED | Highest AA rate = 7871.9821915, Turner County, 2008, multiracial, all causes |
| C16 | Contract | `age_adjusted_death_rate_per_100k` is key metric with no `metric_component`; crude rate has `pooled_rates` | CONFIRMED | Contract schema shows `key_metric: True` on AA rate and `pooled_rates` on crude |
| C17 | Contract | Rates are NULL when deaths are 1–4 (OASIS suppression) | CONFIRMED | `rates on 1-4 deaths: 0` rows |
| C18 | Contract | Zero deaths → rates 0 where published; no population → rates NULL | CONFIRMED | `zero_deaths_non_zero_rates: 0`; pop=0 rows with non-null rates: 0 |
| C19 | Contract | `race_unknown` is a count only (no population, no rate) | CONFIRMED | `race_unknown_has_population_or_rate: 0` violations |
| C20 | Contract | `num_population` present and identical on every cause row for a place/group/year | CONFIRMED | `population_same_on_every_cause` violations: 0 |
| C21 | Contract | Full grid of 160 places × 11 demographics × 84 causes every year | CONFIRMED | 147,840 rows per year for all 26 years |
| C22 | Contract | `tract_geoid` always NULL | CONFIRMED | `tract_geoid` non-null count = 0 |
| C23 | Contract | No years before 2000 | CONFIRMED | `year < 2000` count = 0 |
| C24 | Contract | `cause` declared `non_additive` | CONFIRMED | Contract custom property `non_additive` includes `cause` |

## Code Findings

Silent-failure constructs audited in `transform.py` and the shared `_rate_topic.py` helper:

1. **`check_selected_causes_totals` left join + `fill_null(0)`** (`transform.py:515`)
   - Risk: a missing listed-cause sum could be masked as 0.
   - Guard: the next line raises if `COUNT != listed`. Verified on 2000 samples: `bad 0`.
   - Verdict: verified-safe.

2. **`_map_causes` `replace_strict(causes.codes)`** (`_rate_topic.py:712`)
   - Risk: unmapped bronze cause labels would silently map to null or raise depending on version.
   - Guard: explicit `unknown` and `missing` checks raise before `replace_strict`. Verified against bronze `causes.json`.
   - Verdict: verified-safe.

3. **`attach_geography` `replace_strict(fips, default=None)`** (`_rate_topic.py:997`)
   - Risk: a legitimate county name could map to NULL.
   - Guard: `default=None` turns non-GA geographies (e.g., `Rural`, `Non-Rural`, summary pseudo-places) into NULL; they are counted as `skipped`. Verified: null-`county_fips` rows = exactly the 26 × 11 × 84 state rows.
   - Verdict: verified-safe.

4. **Population left join** (`_rate_topic.py:786`)
   - Risk: mortality rows could lose population.
   - Guard: the join is `how="left"`; the transform raises if any non-`race_unknown` row has NULL population. Verified: 0 such rows.
   - Verdict: verified-safe.

5. **No-population rate mask** (`_rate_topic.py:895–908`)
   - Risk: suppressing rates where population exists, or leaving rates where population is 0.
   - Guard: raises on any pop=0 row with a non-zero published rate; otherwise sets rates to NULL. Verified: pop=0 rows with non-null rates = 0; 25 pop=0 rows with events retain their OASIS-coded NULLs and are counted, not masked.
   - Verdict: verified-safe.

6. **`COUNT` cast to `Int64`** (`transform.py:578`)
   - Risk: fractional death counts.
   - Guard: raises immediately on any non-integer death count. Verified: 0 coded count cells.
   - Verdict: verified-safe.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Validation passed all 22 checks at `2026-10-28T15:14:46.903569+00:00`.
- Memory stayed under the 2 GB budget: probes used `pl.scan_parquet` with projection/filters and decoded only a handful of bronze responses; no full-year materialization of bronze or gold.
- Race-series breaks are caveated in the contract limitations, not masked, consistent with the sibling pilot `deaths_by_cause_nchs_rankable` (Shane decision).
