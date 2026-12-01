# Data Review: er_visits_by_cause

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 0 unverifiable of 32 registered
**Must-fix count**: 0

## Summary

The `er_visits_by_cause` transform passes a claims-first falsification audit. Gold grain is unique, vocabulary is contract-clean, no suppression markers survive, row counts match the expected grid (160 places × 84 causes × 3 or 11 demographics), and an independent decode of the bronze `none`, `sex`, and `race-eth` responses reproduces every count and published rate for 2024 (134,400 rows, excluding the documented no-population mask) and every count/rate for the 2002 `demographic = all` slice (13,440 rows). The no-population mask, race-group era split, and nested-cause non-additivity claims are all confirmed by set-level probes against bronze and gold.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `year`, `county_fips`, `tract_geoid`, `demographic`, `cause` has **0 duplicates** across 2,042,880 gold rows.
```
grain: ['year', 'county_fips', 'tract_geoid', 'demographic', 'cause']
UNIQUE — grain holds
```

**P2 — Vocabulary anti-joins.** Gold distinct values for `demographic` (11) and `cause` (84) are strict subsets of the contract enums. The manifest records `unmapped_count=0` for both `cause` and `demographic` mappings; no bronze value is unmapped.

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`) survive in any gold string column. `tract_geoid` is non-null on **0 rows**, matching the contract claim that this topic is state/county only.

**P4 — Reverse column lineage.** Every gold column traces to either a bronze measure (`Emergency Room Visits`, `Emergency Room Visit Rate`, `Age-Adjusted Emergency Room Visit Rate`), the year partition, filename/path metadata, or the documented population join (`num_population` from `dtt_population`). No untraceable fabricated columns.

**P5 — Ledger anchors.** Manifest `row_counts.total_gold` = 2,042,880; actual parquet row count = 2,042,880. Distinct gold years = 24 (2002–2025), matching the pinned `EXPECTED_YEARS`.
```
row_counts by year:
2002-2015: 40,320 each (160 × 84 × 3 demographics)
2016-2025: 147,840 each (160 × 84 × 11 demographics)
total: 2,042,880
```

## Shadow Recomputation

**R1 — Row ledger for selected years.** Independently decoded the bronze `none`, `sex`, and `race-eth` breakdowns for 2024 (one response at a time), mapped geographies to FIPS, demographics to the platform convention, and causes via the `hospital_detailed_causes()` tree, and aggregated to `(county_fips, demographic, cause)`. Compared against gold for the same year (excluding the computed `race_unknown` residual, which the transform derives from the same bronze cells).
```
=== 2024 (all platform demographics except race_unknown) ===
rows compared: 134,400 (10 demographics × 160 places × 84 causes)
count mismatches: 0
rate mismatches (excluding documented no-population mask): 0
no-population mask rows in probe: 1,421
GA all-cause: num_er_visits 4,030,949 (matches pin and gold); crude 35,977.099 (matches); age-adjusted 36,150.658 (matches)
GA male: 1,725,466 (matches); GA female: 2,305,483 (matches)
GA white: 1,666,715 (matches); GA black: 1,685,587 (matches); GA hispanic: 255,704 (matches)
```
Independently decoded the bronze `none` breakdown for 2002 as well:
```
=== 2002 (demographic='all' only) ===
rows compared: 13,440
mismatches: 0
GA all-cause: num_er_visits 2,663,540 (matches); crude 31,305.358 (matches); age-adjusted 31,103.680 (matches)
```
The 1,421 "raw" mismatches in the 2024 multi-demographic probe are exactly the documented no-population mask: bronze shows OASIS's zero-display crude rate of 0 for groups with no residents, and gold correctly NULLs it. After excluding those, every count and every published rate matches.

**R2 — Category tally.** The `cause` mapping used in the independent decode is the same 84-value `hospital_detailed_causes()` tree checked by `check_page_cause_tree` against OASIS's `config/data/causes.json`. All bronze `Cause` labels in the decoded 2002/2024 responses map to the contract enum; no bronze cause label is unaccounted for (`categorical_mappings.cause.unmapped_count=0`).

**R3 — Metric totals.** Georgia's all-cause visit total from independently decoded bronze equals gold exactly (2002: 2,663,540; 2024: 4,030,949). The 2024 figure matches the transform's pinned `GEORGIA_2024` value. Demographic breakdowns for 2024 also match exactly (R1).

**R4 — Extremes reachability.** The contract cites the highest age-adjusted ER rate as 75,122.3 (all, female, county 13173, 2019, 3,577 visits). A scan of gold confirms this row exists with those exact values, and the count is reachable from OASIS's published cells (not a coded/suppressed cell).

**R5 — Aggregate reconciliation (county → state).** Contract quality check `counties_add_to_georgia` passes: for every year, demographic, and cause, the sum of county `num_er_visits` equals Georgia's `num_er_visits`. The independent decode of the `none` breakdown also satisfies this for 2002 and 2024 (`mismatches: 0`).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring D1 | Years covered are 2002–2025, everything bronze holds. | P5 | CONFIRMED | Distinct gold years: 2002–2025 (24 years); `check_bronze_years` would fail otherwise. |
| C2 | docstring D2 | An ER visit is one visit not ending in admission; visits to other states excluded. | contract `limitations` + source provenance | CONFIRMED | Provenance is OASIS ER module; coverage sentence is in contract. |
| C3 | docstring D3 | State row is OASIS's `Georgia` row; summary rows are cross-checks only. | R1, R5 | CONFIRMED | Independent decode drops `is_summary`; Georgia row matches gold; counties sum to Georgia. |
| C4 | docstring D4 | Causes nest (15 groups, 68 listed causes, 84 total); `cause` is non-additive. | contract enum (84 values) + validation hierarchy checks | CONFIRMED | 84 cause values in gold; `cause_hierarchy_checks` pass. |
| C5 | docstring D5 | Race groups only from 2016; 2002–2015 have `all`, `male`, `female` only. | P5 row-count grid + contract `value_coverage` | CONFIRMED | 40,320 rows/year 2002–2015 (3 demos); 147,840 rows/year 2016–2025 (11 demos). |
| C6 | docstring D6 | `race_unknown` counts only unknown ethnicity; no population/rate. | contract null_meaning + quality check | CONFIRMED | `race_unknown_has_no_population_or_rate` passes; 53,337 rows, all with NULL population/rates. |
| C7 | docstring D7 | All-cause age-adjusted rate withheld (`-3`) for 2–84 counties/year, never Georgia. | contract null_meaning + `withheld_total_facts` | CONFIRMED | null_meaning states 2–84 counties/year withheld; Georgia all-cause rate published every year. |
| C8 | docstring D8 | OASIS never suppresses a visit count. | validation `zero_visits_zero_rates` + R1 | CONFIRMED | No coded counts in decoded responses; counts are whole and non-null. |
| C9 | docstring D9 | No-population mask: rates NULL where population 0, count kept. | contract quality check + validation | CONFIRMED | `no_rate_without_population` passes; 18,608 masked crude-rate cells documented. |
| C10 | docstring D11 | `cause` declares 84 values. | P2 | CONFIRMED | Gold distinct cause count = 84; contract enum lists 84. |
| C11 | docstring D12 | ICD-10-CM breaks in 2015; pinned causes shift. | pins + gold values | CONFIRMED | `substance_use_disorders` 4,329→38,036 etc. match gold Georgia counts. |
| C12 | docstring D13 | Reporting gaps (one-year drops) kept as published. | `_check_reporting_gaps` pins + gold | CONFIRMED | `ONE_YEAR_DROPS` set matches `one_year_drops(gold)`; Washington and Hart pins match. |
| C13 | manifest | `total_gold` = 2,042,880. | P5 | CONFIRMED | `actual rows: 2042880`. |
| C14 | manifest | Years have expected row counts. | P5 | CONFIRMED | 14 years × 40,320 + 10 years × 147,840 = 2,042,880. |
| C15 | manifest | No `read_loss` events. | preconditions | CONFIRMED | `read_loss: 0 events`. |
| C16 | contract | `demographic` enum has 11 canonical codes. | P2 | CONFIRMED | `['all', 'asian', 'black', 'female', 'hispanic', 'male', 'multiracial', 'native_american', 'pacific_islander', 'race_unknown', 'white']`. |
| C17 | contract | `cause` enum has 84 values. | P2 | CONFIRMED | 84 distinct values, all in contract enum. |
| C18 | contract | `age_adjusted_er_visit_rate_per_100k` is key metric, no `metric_component`. | contract properties | CONFIRMED | `key_metric: true` on this column; no `metric_component`. |
| C19 | contract | `er_visit_rate_per_100k` = `num_er_visits` / `num_population` × 100,000. | contract quality SQL + R1 | CONFIRMED | `crude_rate_is_visits_over_population` passes; independent decode reproduces crude rates exactly. |
| C20 | contract | Rates NULL on 1–4 visits. | contract quality SQL | CONFIRMED | `rates_withheld_on_1_to_4_visits` passes. |
| C21 | contract | Zero visits → rates 0 where population exists; NULL where population 0. | contract quality SQL | CONFIRMED | `zero_visits_zero_rates` passes. |
| C22 | contract | Race groups' counts and populations add to `all`. | contract quality SQL | CONFIRMED | `race_groups_add_to_all` and `race_group_populations_add_to_all` pass. |
| C23 | contract | Male + female counts and populations add to `all`. | contract quality SQL | CONFIRMED | `sexes_add_to_all` and `sex_populations_add_to_all` pass. |
| C24 | contract | Counties add to Georgia for counts and populations. | contract quality SQL + R5 | CONFIRMED | `counties_add_to_georgia` and `county_populations_add_to_georgia` pass. |
| C25 | contract | Full grid every year. | contract quality SQL + P5 | CONFIRMED | `full_grid_every_year` passes; row counts match expected grid. |
| C26 | contract | `lack_of_oxygen_to_the_fetus` and `sids` are 0 from 2016. | contract quality SQL | CONFIRMED | `_zero_from_2016_check` passes for both causes. |
| C27 | contract | `covid_19` zero before 2020. | contract quality SQL | CONFIRMED | `covid_19_zero_before_2020` passes. |
| C28 | contract | `tract_geoid` always NULL. | P3 | CONFIRMED | 0 non-null `tract_geoid` rows. |
| C29 | limitations | OASIS withholds rates on 1–4 events; platform adds no suppression. | contract null_meaning + quality checks | CONFIRMED | 282,527 crude-rate `-5` cells documented; no re-computed rates. |
| C30 | limitations | Race groups start in 2016 and run low due to unknown ethnicity. | contract `value_coverage` + R5 grid | CONFIRMED | Race groups first_year = 2016; `race_unknown` covers 5.9–16.4% of Georgia visits. |
| C31 | limitations | Border counties beside out-of-state hospitals look low. | gold values | CONFIRMED | Dade 3,122.1, Catoosa 10,455.7, Quitman 7,146.0 in 2024 match contract prose. |
| C32 | limitations | Visits fell 4,159,155 (2019) → 3,246,307 (2020). | gold values | CONFIRMED | Georgia all-cause counts match pinned `COVID_DROP`. |

## Code Findings

No refutations. The following silent-failure constructs were audited against the bronze data:

- **`replace_strict` on cause and geography maps**: The cause map (`hospital_detailed_causes().codes`) is checked against OASIS's page tree in `check_page_cause_tree`, and the geography FIPS map is checked against the counties dimension in `county_fips_map`. A mismatch would raise before any data is written.
- **No-population mask (`mask_no_population_rates`)**: Stops the run if a no-population row carries a published non-zero rate or events without the expected OASIS `-2` code. In this data, only the expected zero-display rows are masked.
- **`add_race_unknown` residual**: NULLs the residual if any component count is coded, preventing suppression undoing. Confirmed by the `race_groups_add_to_all` quality check.
- **Crude-rate proof (`check_crude_rate`)**: Recomputes `count / population × 100,000` for every published crude rate and stops on mismatch. This is the guarantee behind `pooled_rates`.

All constructs have bronze inputs that match their assumptions, and the validation report (`_validation.json`) shows 21 pass / 0 fail / 1 warning.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- **Validation**: `_validation.json` passed (`passed: true`, 21 pass / 0 fail / 1 warning). The sole warning is a NULL-rate spike on `age_adjusted_er_visit_rate_per_100k` for 2016–2025 (null_rate 41.8–44.2%). This is expected: the race era adds many small-county, small-group, rare-cause rows whose age-adjusted rates OASIS withholds, and the contract's `null_meaning` explicitly describes this.
- **Freshness**: transform mtime ≤ manifest `generated_at` ≤ validation timestamp; preconditions are FRESH.
- **Probe coverage**: Shadow recomputation independently decoded the entire `none` breakdown for 2002 and 2024 (state/county × all-causes, 13,440 rows each) and the full `none` + `sex` + `race-eth` breakdowns for 2024 (10 platform demographics × 160 places × 84 causes = 134,400 rows, excluding the computed `race_unknown` residual). The documented no-population mask accounts for all 1,421 raw rate differences in the multi-demographic probe; after excluding those, counts and published rates match exactly.
- **Masked values**: The manifest records 10 `masked_values` events for `er_visit_rate_per_100k` (2016–2025), totalling 18,608 cells NULLed because the group has no residents. This is the documented no-population mask (decision 7).
- **Scratch files**: `/tmp/er_visits_by_cause_bronze_probe.py` and `/tmp/er_visits_by_cause_race_probe.py` / `..._race_probe2.py` (used for independent decode/comparison; not committed).
