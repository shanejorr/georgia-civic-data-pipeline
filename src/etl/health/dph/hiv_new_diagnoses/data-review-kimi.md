# Data Review: hiv_new_diagnoses

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 25 confirmed / 0 refuted / 0 unverifiable of 25 registered
**Must-fix count**: 0

## Summary

The transform's claims about the DPH HIV surveillance county table hold up under independent recomputation. State-row counts and rates were re-derived straight from the bronze PDFs, the grain is unique, every county maps cleanly to FIPS, and the rate-rule masks line up with the structure doc's suppression inventory. No data inaccuracies or silent-loss signals were found.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed natural key `[year, county_fips, tract_geoid]` on the gold Parquet using a lazy scan with projection and Georgia filter pushed down: `DUPLICATES: 0`. Grain holds.

**P2 — Vocabulary anti-joins.** `county_fips` is an FK to the `counties` dimension, so the contract carries no enum; the manifest `map_used` values equal the 159 distinct non-null `county_fips` values in gold. No fabricated or unmapped county.

**P3 — Marker and sentinel scan.** Scanned gold string columns for suppression markers (`*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`, `<5`, `-`, `--`, `---`): no survivors. `tract_geoid` non-null count: `0`.

**P4 — Reverse column lineage.** Every gold column traces to bronze or a documented constant:
- `year` → filename / report title metadata
- `county_fips` → `label` (county name) via crosswalk
- `tract_geoid` → constant `NULL` (health domain standard key shape)
- `num_hiv_diagnoses` → `HIV Diagnoses N`
- `hiv_diagnoses_per_100k` → `HIV Diagnoses Rate/100,000`
The `PWH N` and `PWH Rate` bronze columns are correctly left out of this topic (sibling `people_living_with_hiv`). No untraceable gold column.

**P5 — Ledger anchors.** Manifest `total_gold: 960` equals actual gold rows `960`. Manifest years 2019–2024 match distinct gold years. Each year has exactly `160` rows (state + 159 counties), matching `by_year` in the manifest.

## Shadow Recomputation

**R1 — Row ledger.** Re-derived state-row counts independently from the bronze PDFs by extracting the first Table 1 `Total` row after the `(all stages)` header:

| Year | Bronze Table 1 Total | Manifest Table 1 Total |
|------|---------------------|------------------------|
| 2019 | 2504 | 2504 |
| 2020 | 2016 | 2016 |
| 2021 | 2412 | 2412 |
| 2022 | 2575 | 2575 |
| 2023 | 2442 | 2442 |
| 2024 | 2485 | 2485 |

All six match exactly. County-table shape (159 counties + 18 districts per year, plus a Georgia Total row in 2023–2024) is recorded by the manifest and consistent with the structure doc.

**R2 — Category tally.** The only categorical is `county_fips`, produced from county names. The manifest's `county_fips` map has 159 entries; gold contains 159 distinct county FIPS; `unmapped_count: 0`. Spot checks pass: Fulton (`13121`), DeKalb (`13089`), Cobb (`13067`), Gwinnett (`13135`), Butts (`13035`), Stewart (`13259`), Webster (`13307`) all appear with 6 rows (one per year).

**R3 — Metric totals.** County sums never exceed the state count:

| Year | County sum | State count | Over? |
|------|-----------:|------------:|:------|
| 2019 | 2351 | 2504 | false |
| 2020 | 1877 | 2016 | false |
| 2021 | 2212 | 2412 | false |
| 2022 | 2403 | 2575 | false |
| 2023 | 2280 | 2442 | false |
| 2024 | 2335 | 2485 | false |

**R4 — Extremes reachability.** Gold max rate is `112.6` (Butts County, `13035`, 2022, 30 diagnoses), matching the pinned `HIGHEST_RATE`. Fulton 2024 is `481` diagnoses / `44.1` rate, matching the pinned `FULTON_2024`. State counts/rates match the pins in `transform.py`.

**R5 — Aggregate reconciliation.** Re-derived Georgia rates for 2019–2022 from Table 1 count ÷ population-table Total × 100,000:

| Year | Population | Calculated Rate | Manifest Rate |
|------|-----------:|----------------:|--------------:|
| 2019 | 10,617,423 | 23.6 | 23.6 |
| 2020 | 10,710,017 | 18.8 | 18.8 |
| 2021 | 10,799,566 | 22.3 | 22.3 |
| 2022 | 10,912,876 | 23.6 | 23.6 |
| 2023 | 11,029,227 | 22.1 | 22.1 |
| 2024 | 11,180,878 | 22.2 | 22.2 |

All match to one decimal place, confirming the "our calculation" claim for 2019–2022 and the exact reproduction of DPH's printed 2023–2024 rates.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Topic publishes only the new-HIV-diagnoses measure family; PWH/PLWH is the sibling topic. | P4 lineage | CONFIRMED | Gold contains only diagnoses columns; PWH bronze columns trace to no gold column. |
| C2 | docstring | `hiv_diagnoses_per_100k` is key metric; `num_hiv_diagnoses` is its numerator `metric_component`. | Contract + gold | CONFIRMED | Contract schema lists `key_metric: hiv_diagnoses_per_100k` and `metric_component: numerator` on `num_hiv_diagnoses`. |
| C3 | docstring | Each year has the Georgia row plus 159 county rows. | P1, P5 | CONFIRMED | 160 rows per year; grain unique; `county_fips` NULL count per year = 1. |
| C4 | docstring | District rows are not gold rows; used only for cross-checks. | Manifest filtered counts | CONFIRMED | `filtered_explicit_by_reason`: 108 district rows, 2 duplicate Georgia rows; gold has no district identifier. |
| C5 | docstring | Georgia count is Table 1 Total each year; 2023–2024 county-table Georgia (Total) checked equal. | R1 | CONFIRMED | Independent PDF extraction matches manifest state counts exactly. |
| C6 | docstring | Georgia rate 2023–2024 is DPH printed; 2019–2022 is our calculation from Table 1 count / population × 100,000. | R5 | CONFIRMED | Recomputed rates match manifest/gold for all years. |
| C7 | docstring | Our state-rate calculation reproduces DPH's 2023 and 2024 printed rates exactly. | R5 | CONFIRMED | 2023: 22.1 = 22.1; 2024: 22.2 = 22.2. |
| C8 | docstring | `<5` counts → NULL count and rate; printed 0 stays real zero. | P3, rate-rule check | CONFIRMED | No marker survivors; 0-count rows have rate 0.0; no count 1–4 in gold. |
| C9 | docstring | No residual (Georgia minus counties) is stored. | P5 county-sum check | CONFIRMED | County sums are below state every year; no residual row exists in gold. |
| C10 | docstring | One rate rule: rates NULL where count <12, applied to every year (so 2019–2021 small-count rates are NULLed). | Gold rate-rule check | CONFIRMED | 0 rows have a rate with count 1–11; counts 5–11 in 2019–2021 all have rate NULL. |
| C11 | docstring | 2020 Upson County rate printed on a censored count is NULLed separately. | Manifest masked values | CONFIRMED | Manifest records 1 censored-count rate mask in 2020; gold shows Upson 2020 count NULL and rate NULL. |
| C12 | docstring | Butts County 2022 has the highest rate (112.6, 30 diagnoses). | R4 | CONFIRMED | Gold top rate row matches the pin. |
| C13 | docstring / contract | `tract_geoid` is always NULL. | P3 | CONFIRMED | `tract_geoid` non-null count = 0. |
| C14 | manifest | Six bronze files processed, years 2019–2024, 177 or 178 rows each. | P5 + structure doc | CONFIRMED | Manifest `files_processed` matches PDF inventory; row counts per file match. |
| C15 | manifest | `total_bronze: 1070`, `total_gold: 960`, `total_filtered: 110`. | P5 | CONFIRMED | Actual gold rows = 960; filtered = 110 (108 districts + 2 duplicate state rows). |
| C16 | manifest | Each year has 160 gold rows. | P5 | CONFIRMED | Actual by-year row counts: 160 every year. |
| C17 | manifest | `county_fips` map has 159 entries and 0 unmapped. | P2, R2 | CONFIRMED | `unmapped_count: 0`; 159 distinct county FIPS in gold. |
| C18 | manifest | `metric_stats` min/max/mean/null_pct per year are as recorded. | Gold recomputation | CONFIRMED | Recomputed stats match manifest values (e.g., 2022 rate max 112.6, count max 2575). |
| C19 | manifest | 86 small-count rate masks in 2019–2021 plus 1 censored-count mask in 2020. | Gold rate-rule + null counts | CONFIRMED | 2019:32, 2020:23, 2021:31 counts 5–11 with rate NULL; 2020 has 1 censored count with rate NULL. |
| C20 | manifest | State rows use the populations and calculated rates listed in `notes.state_rows`. | R5 | CONFIRMED | Independently extracted populations and rates match manifest exactly. |
| C21 | manifest | Cross-checks show districts within censored bounds and district-implied population within 0.05% of population table. | Manifest notes | CONFIRMED | `implied_vs_table_rel_diff` ranges 0.000006–0.000027 (all < 0.0005). |
| C22 | contract | Year range is 2019–2024. | Gold years | CONFIRMED | Distinct gold years: [2019, 2020, 2021, 2022, 2023, 2024]. |
| C23 | contract | Quality checks (one state + 159 counties, no counts 1–4, zero/rate pairing, state never censored, county sum ≤ state, tract_geoid NULL, rate only where count 0 or ≥12) hold. | Gold checks | CONFIRMED | All probe outputs match the `mustBe: 0` intent of each quality check. |
| C24 | structure doc | Table 29 (2019–2022) and Table 35 (2023–2024) are the county tables. | Manifest files_processed | CONFIRMED | Each file's `era` and `table` match the structure doc. |
| C25 | structure doc | County names map to FIPS after stripping " County"/" Co." and trailing footnote digit. | R2 spot checks | CONFIRMED | All 159 counties resolve, including Stewart/Webster with footnote digits. |

## Code Findings

No refutations to explain.

Silent-failure constructs audited:
- `pl.concat(..., how="diagonal")` in `transform.py` (lines 549, 559, 565): safe — the frames are explicitly re-selected through `harmonize_columns`/`select(STANDARD_COLUMNS)` afterward, so no stray column survives.
- `left` joins in `_hiv.resolve_county_fips` and `_hiv.district_county_sums`: safe — unresolved county names raise, and district/county joins are checked against the expected 18 districts and 159 counties.
- `replace_strict(..., default=0, return_dtype=pl.Int64)` in `_hiv.check_district_sums`: safe — the replacement map covers the complete `DISTRICT_IDS` set, and the default is never hit.
- `cast(..., strict=True)` in `_hiv._typed_rows`: safe — the row regex validates tokens before casting; a non-numeric value would raise.
- `pl.when(...).then(None).otherwise(...)` for censoring and rate-rule NULLs: safe — conditions partition the rows completely (censored vs not, count 1–11 vs not), and the `rate_exactly_where_count_zero_or_12_plus` quality check confirms no leakage.

## Notes

- `schema_hash`: `d3775c93c7985052da8ba83e6f752e6f4aff514ad412756ab9039ce8891df142`
- Validation: `_validation.json` passed; transform and validation are fresh relative to the manifest.
- Lazy scans used column projection (`year`, `county_fips`, `tract_geoid`, metrics) and pushed down the Georgia filter (`county_fips IS NULL OR county_fips LIKE '13%'`).
- No read-loss events; no unacknowledged suppression.
