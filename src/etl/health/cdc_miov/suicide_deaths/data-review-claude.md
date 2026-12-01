# Data Review: suicide_deaths

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The values are right. An independent re-parse of the bronze snapshot matches gold on all 1,908 rows and all five value columns, with 0 mismatches. Every extreme row traces back to its bronze line, and the counts pass a feasibility screen against CDC's own MIOV state totals (all 12 method-years feasible). v1 parity: N/A, because the health domain has no v1 baseline.

One served-prose fix is needed (MEDIUM). `limitations` says "no Georgia total is published". CDC's MIOV State dataset (`data.cdc.gov fpsi-y8tj`) does publish Georgia's suicide and firearm-suicide totals for 2019–2024. Two scope decisions go to Shane: the trailing 12 months are left out, and no Georgia row is taken from that state dataset.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T08:56:48Z ≤ manifest `generated_at` 08:56:54Z ≤ validation `timestamp` 08:58:09Z (FRESH). `_validation.json` `passed: true` (20 pass, 0 fail, 0 warning). The manifest has no `read_loss` section (0 events). Bronze checksums re-hashed: CSV `8e319472…c20d` and JSON `0e1c7eed…8c1c`, both identical to `bronze-data-structure.md`.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| method | 2 | All_Suicide, FA_Suicide | 0 | PASS |
| rate_modeled | 2 | `0.000000000000000`, `1.000000000000000` | 0 | PASS |

Full map review:

- `method`: `All_Suicide` → `all`. Correct: every suicide, the total.
- `method`: `FA_Suicide` → `firearm`. Correct: firearm suicides, a subset of `all`, as the structure doc's family 2 says: "All_Suicide ⊇ FA_Suicide".
  - Subset verified on gold: firearm count > all count on 0 county-years. Firearm rate > all rate on 0 county-years, of any flag combination.
- `rate_modeled`: `0.000000000000000` → False. Correct: an observed rate. Every one has a count of 0 or ≥10 (quality check `count_withheld_exactly_when_rate_modeled` passes).
- `rate_modeled`: `1.000000000000000` → True. Correct: a modeled rate, with the count `1-9`.

Other mapping checks:

- **2a completeness:** the structure doc lists 6 intents. This topic is the two suicide intents. The other four (4,452 rows) are recorded as filtered `intent_of_another_miov_topic`. Both documented `rate_m` values were seen.
- **2c contract cross-check:** the `method` enum `['all','firearm']` equals `gold_values_produced`. `rate_modeled` is a boolean with no enum, declared `column_role: categorical` with `exclude_from_grain`. This matches the DPH `population_mismatch_flag` precedent (`contracts/health/child_immunization_coverage.odcs.yaml`).
- **2d unmapped:** 0 everywhere.
- **2e Asian/PI conflation:** N/A. There is no `demographic` column; the gold columns are `year, county_fips, tract_geoid, method, …`, and the script prints `SKIP: no demographic column`.
- **2f mutual exclusivity:** N/A, no demographic column.

Row-count reconciliation (manifest `row_counts`, re-derived):

| year | bronze (all intents) | gold | filtered: other intents | filtered: TTM | check |
|---|---|---|---|---|---|
| 2019–2024 (each) | 954 | 318 | 636 | 0 | 954 = 318 + 636 |
| 2026 (TTM rows, recorded under the window's end year) | 954 | 0 | 636 | 318 | 954 = 0 + 954 |
| total | 6,678 | 1,908 | 4,452 | 318 | 6,678 = 1,908 + 4,770 |

The expansion factor is a constant 0.3333: 2 of 6 intents, 159 counties each. The parquet row count (3b) is 1,908 across `year=2019..2024/counties.parquet`, which equals the manifest's `total_gold`. All structure-doc years (2019–2024) are present.

## Column Coverage

| bronze column | gold column | verdict |
|---|---|---|
| geoid | county_fips | MAPPED (159 keys resolve to the counties dim) |
| name | — | CORRECTLY EXCLUDED (dimension attribute `county_name`) |
| st_geoid, st_name | — | CORRECTLY EXCLUDED (constant `13`/`Georgia`; checked on every row at read) |
| intent | method | MAPPED (the 2 suicide intents) |
| period | year | MAPPED (calendar years; `TTM` left out, see Judgment Call 1) |
| count_sup | num_deaths | MAPPED (`1-9` → NULL). The structure doc's suggested extra "suppression flag" is folded into `rate_modeled`: withheld ⇔ modeled, checked in transform and contract. |
| rate | death_rate_per_100k | MAPPED (`-999` → NULL) |
| rate_m | rate_modeled | MAPPED |
| rate_m_ci | death_rate_per_100k_ci_lower / _ci_upper | MAPPED (split; `-999` → NULL) |
| data_as_of | — | CORRECTLY EXCLUDED (in the manifest `snapshot` note) |
| ttm_date_range | — | CORRECTLY EXCLUDED (TTM not served; the window is named in `limitations` and the `year` description) |

No gold column is fabricated; `tract_geoid` is the domain's always-NULL key slot. Contract prose fidelity against `bronze-data-structure.md` finds no contradiction:

- year range 2019–2024.
- suppression `1-9` and `-999`.
- the crude rate per 100k.
- no demographics.
- no state row in this dataset.

One claim is contradicted by an external CDC source, not by the bronze doc (Fix 1).

**The crude-rate claim is verified, not assumed.** The structure doc and F1 *infer* "crude" from a single Fulton row. I tested it across all intents. For every county-year with two or more observed intents (261), the population each intent implies (count / rate × 100,000, with ±0.05 rounding) overlaps the others: 0 of 261 are disjoint. Age-adjusted rates for suicide, homicide and overdose would not share one denominator. Fulton 2024 implies about 1.079–1.080 million residents from all six intents.

## Value-Level Spot Checks

**Full reconciliation first.** I re-parsed all 1,908 bronze suicide rows independently, using regex CI split, `1-9`→NULL and `-999`→NULL, and joined them to gold on (year, county_fips, method). The join had 0 unmatched rows on either side. Each value column had 0 mismatches: `death_rate_per_100k` 0, `ci_lower` 0, `ci_upper` 0, `num_deaths` 0, `rate_modeled` 0.

**4a extreme traces.** Each case below gives the bronze lines verbatim (from `miov_county_psx4-wq38_2026-10-24.csv`) and then the gold row.

- **Global max rate, 2022 (53.8):** Worth 13321.
  - Bronze: `"13321","Worth County","13","Georgia","All_Suicide","2022","11","53.80000000000000","0.000000000000000",,…` and `…"FA_Suicide","2022","11","53.80000000000000","0.000000000000000",,…`
  - Gold: all → rate 53.8, n 11, observed; firearm → rate 53.8, n 11, observed. MATCH. The contract's "11 deaths, all by firearm" is true.
  - OASIS 2024-pull bronze independently gives Worth 2022 suicide 11 deaths and crude 54.0.
- **Per-year max rates:** all MATCH.
  - 2019: Monroe 13207 `"All_Suicide","2019","12","43.50000000000000","0.000…"` → 43.5 / 12. Firearm `"11","39.90000000000000"` → 39.9 / 11.
  - 2020: White 13311 `"13","46.30000000000000"` → 46.3 / 13. Firearm `"1-9","19.30000000000000","1.000…","11.7-31.9"` → 19.3, CI 11.7–31.9, n NULL, modeled.
  - 2021: Lee 13177 `"13","39.10000000000000"` → 39.1 / 13.
  - 2023: Fannin 13111 `"10","38.50000000000000"` → 38.5 / 10.
  - 2024: Gilmer 13123 `"13","39.60000000000000"` → 39.6 / 13.
- **Min rate and min count (0):** Bacon 13005, 2019, `"FA_Suicide","2019","0","0.000000000000000","0.000000000000000",,` → rate 0.0, n 0, observed. MATCH. The same county's all-suicide row is `"1-9","15.90000000000000","1.000…","10.5-24.1"` → 15.9, CI 10.5–24.1, n NULL. MATCH.
- **Max count (163):** Fulton 13121, 2023, `"All_Suicide","2023","163","15.10000000000000"` → 163 / 15.1. Firearm `"103","9.500000000000000"` → 103 / 9.5. MATCH.
- **CI extremes:**
  - Max lower bound 16.9: Union 13291, 2020, `"1-9","24.70000000000000","1.000…","16.9-36.2"` → 24.7, 16.9–36.2. MATCH.
  - Max upper bound 38.1: Rabun 13241, 2020, `"16.5-38.1"` → 25.1, 16.5–38.1; and McIntosh 13191, 2021, `"14.8-38.1"` → 23.7, 14.8–38.1. MATCH.
  - Min bounds: Clarke 13059, 2020, firearm `"1-9","6.500000000000000","1.000…","4.1-10.4"` → 6.5, 4.1–10.4. MATCH. Same county, all-suicide: `"10","7.800000000000000"` → 7.8 / 10, observed.

**4b ordinary traces.** There is one era, so the traces span its years and county sizes; all MATCH.

- Fulton 2024: `"All_Suicide","2024","157","14.50000000000000"` → 157 / 14.5. `"FA_Suicide","2024","95","8.800000000000001"` → 95 / 8.8, with float noise rounded.
- DeKalb 13089, 2019: `"94","12.40000000000000"` → 94 / 12.4; firearm `"58","7.600000000000000"` → 58 / 7.6.
- Gwinnett 13135, 2022: `"125","12.80000000000000"` → 125 / 12.8; firearm `"70","7.200000000000000"` → 70 / 7.2.
- Baldwin 13009, 2021, modeled: `"1-9","18.10000000000000","1.000…","12.2-26.8"` → 18.1, 12.2–26.8. Firearm `"13.60000000000000"`, `"8.2-22.5"` → 13.6, 8.2–22.5.

**4c sentinel year-attribution:** PASS. Year-bearing parsing exists in two places:

- `period` → `year`, cast after a 4-digit-or-`TTM` regex check.
- the TTM window end year (2026), used only to record the TTM rows as filtered.

The Fulton 2024 trace shows period `"2024"` → year 2024, and no TTM row reaches gold.

**4d aggregate reconciliation:** the transform derives no aggregate row. For an external feasibility screen, I fetched Georgia's rows from CDC's MIOV State dataset (`fpsi-y8tj`; read-only, one paced request). In every year and method, the state total lies inside [county published sum + 1·withheld, published sum + 9·withheld]:

| method | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|
| all: state / feasible range | 1585 / 1332–2068 | 1491 / 1218–2018 | 1676 / 1402–2186 | 1624 / 1371–2123 | 1670 / 1347–2163 | 1648 / 1352–2168 |
| firearm: state / feasible range | 955 / 715–1523 | 939 / 647–1527 | 1115 / 887–1647 | 1050 / 828–1652 | 1116 / 849–1705 | 1112 / 874–1690 |

The implied mean withheld count is 3.2–4.2, plausible for `1-9`. All 12 method-years are feasible, so the screen finds no swap or garbling.

**4e dedup tie-break:** N/A. There is one snapshot, and the duplicate (geoid, intent, period) check at read passed; `deduplicate_by_levels` is a no-op.

**4f suppression semantics:** each marker type traced; all MATCH.

- `1-9`: Bacon 2019 all → `num_deaths` NULL, `rate_modeled` True, rate and CI published.
- `-999`: Atkinson 13003, 2019, `"All_Suicide","2019","1-9","-999.0000000000000","1.000000000000000","-999"` → rate, CI and count all NULL, modeled True. The same holds for its firearm row.
- Observed with no interval (empty `rate_m_ci`): Fulton 2024 → CI NULL.

## Validation Cross-Read

`_validation.json`: passed. 20 pass, 0 fail, 0 warning, including `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness`, `foreign_keys` ("county_fips -> counties: all 159 keys resolve") and `null_rate_spikes`. `schema_hash` `7b61e1b6a35b9331c12f31d0044ec02f4c0591bab9695378f9f8a62a2a8b34f0`.

**5b §4b masking audit:** PASS. There is no `_null_*` helper and no §4b mask. Every NULL comes from a source marker, and each is accounted for:

- **On the manifest (`source_nulls`):** per intent and year, `1-9` → 1,206 counts; `-999` → 114 rates and intervals; observed rows → 702 NULL intervals.
- **In the contract:** each NULL has a column `null_meaning`.
- **By range guards:** `rate_per_population` non-negative checks, plus `published_count_zero_or_at_least_10`.

**5c §15b coverage:** PASS. The authored checks cover the real invariants:

- the rate inside its CI.
- count withheld ⇔ modeled.
- CI exactly on published modeled rates; an observed rate never NULL.
- a count of 0 or ≥10.
- 0 deaths ⇔ rate 0.
- the 318-row grid each year.
- county rows only.
- the firearm ⊆ all counts (both published, a 10+ firearm count implies a published total, 0 total → 0 firearm).
- observed firearm rate ≤ observed all rate.

I see no missing obvious invariant.

**5d v1 parity:** N/A. There is no v1 baseline: `docs/rebuild/v1-baseline.yaml` has 0 `health/` entries.

Transform-time design decisions, evaluated rather than taken as given:

- **TTM left out:** sound on grain and year semantics. The window is not a calendar year, it is provisional and replaced monthly, and as a no-total `period_type` it would hijack no-year defaults. It is recorded as filtered (318) with the window named in `limitations` and `year`. It does give up a stated reason for the source (Judgment Call 1).
- **`method` `non_additive` for `num_deaths`:** correct. `firearm` ⊂ `all`, and the declaration names the right count. Rates are never summed in any case. This is consistent with the cancer `stage` (`all`/`late`) precedent.
- **No `metric_component` / `pooled_rates`:** correct. No population is published (a derived one is barred); modeled rates are not count ÷ population; and NULL counts sit on 63% of rows. This is consistent with the cancer and age-adjusted precedents in `src/etl/health/CLAUDE.md`.
- **County rows only:** correct for this dataset, since a sum of counties would need withheld counts. The reasoning "MIOV publishes none" holds only for `psx4-wq38`, though: Fix 1 and Judgment Call 2.

## Cross-Era Consistency

There is one era (a single snapshot), so there are no overlap years.

- **Cross-year NULL sweep (3c):** no column is ~100% NULL in any year. The sweep printed no FLAG or INVESTIGATE line. `tract_geoid` is excluded as a key and is NULL by design.
- **Level continuity (3d):**
  - Mean rate, all: 14.9, 15.7, 16.0, 15.0, 15.3 (2019–2023). Firearm: 9.5–10.3.
  - Published-count sums, all: 1,240, 1,118, 1,304, 1,277, 1,245, 1,250. Firearm: 614, 537, 792, 725, 742, 772.
  - Balanced panel of the 29 counties published every year (all): 1,032, 911, 1,100, 1,045, 1,100, 1,069.
  - The largest step is 0.88× (2019→2020), and it tracks CDC's state totals (1,585 → 1,491). There is no jump above 10× and no reverting spike. PASS.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | exact-header check (`_check_snapshot_shape`) stops on any rename or addition |
| era routing | N/A | one layout, one snapshot |
| filter logic logged + justified | PASS | 4,452 other-intent + 318 TTM rows, both recorded with reasons; bronze = gold + filtered per year |
| normalization map completeness | PASS | both intents and both `rate_m` strings mapped; `replace_strict` on intent |
| `strict=False` casts | PASS | only `period`→Int32, guarded before by the year/TTM regex and after by the null-year check; CI extract guarded by the format check; count cast strict |
| dedup keys + tie-break | PASS (no-op) | duplicate key check at read; `sort_col` = key metric would keep a published rate |
| year extraction | PASS | calendar `period`; TTM end year only for filtered accounting |
| §4b masks (5b) | PASS | none needed; source NULLs recorded in `source_nulls` |
| float-noise rounding | PASS | 0 rates changed (`rate_float_noise_rounded.rows` 0); larger deviations stop the run |
| docstring count | LOW (note) | module docstring item 4 says the `-999` rows are "132 county-years here". Gold has 114: 132 includes the 18 TTM rows not served. `limitations` (computed) correctly says 114. Not served. |

## Required Fixes

### Fix 1: `limitations` says no Georgia total is published; CDC's MIOV State dataset publishes one
- **Severity**: MEDIUM
- **Issue**: `limitations` (served to REST, MCP `describe_dataset` and Data Talk) states "and no Georgia total is published (a sum of counties with a withheld count is an undercount)". That is true of this county dataset only. CDC publishes Georgia's suicide and firearm-suicide totals in the MIOV State dataset. Data Talk asked for Georgia's suicide deaths would ground an answer that the figure does not exist. The column descriptions are already correctly qualified ("in this dataset"), and so is the sibling `overdose_deaths` ("in this table"). Only this sentence is not.
- **Evidence**: The contract `limitations` contains: "'firearm' suicides are a subset of 'all' (never add the two), and no Georgia total is published (a sum of counties with a withheld count is an undercount)." CDC's catalog (`data.cdc.gov/api/catalog/v1`) lists `fpsi-y8tj | Mapping Injury, Overdose, and Violence - State`. Its Georgia rows read `{"geoid":"13","name":"Georgia","intent":"All_Suicide","period":"2024","count_sup":"1648","rate":"14.90000000000000","data_as_of":"2026-06-22…"}` and `{"…FA_Suicide","period":"2024","count_sup":"1112","rate":"10.10000000000000"…}`, with 2019–2023 also present.
- **Location**: `limitations_text()` in `src/etl/health/cdc_miov/suicide_deaths/transform.py`
- **Suggested fix**: qualify the clause, for example: "…and this county dataset has no Georgia row: a sum of counties with a withheld count is an undercount (CDC publishes state totals in its separate MIOV state dataset, data.cdc.gov fpsi-y8tj, which is not part of this table)." Then re-run the transform. Prose only: no `schema_hash` or `version` change. If Judgment Call 2 adds a state row instead, rewrite the sentence to match.

## NEEDS_JUDGMENT

### Judgment Call 1: Trailing 12 months left out drops the catalog's stated "very current" reason for MIOV
- **Severity if confirmed**: LOW
- **Suspicion**: Omitting the provisional TTM rows is sound for this topic's grain. But `docs/health-data-sources.md` F1 lists "It is very current (the trailing 12 months end May 2026)" as one of three reasons to include MIOV. With the TTM rows out, the served data ends in 2024, which OASIS (calendar 2025) already beats on currency.
- **Evidence available**:
  - Manifest `trailing_12_months_not_served`: window "June, 2025 to May, 2026"; All_Suicide 159 rows (108 `1-9`), FA_Suicide 159 rows (114 `1-9`).
  - The `_miov` docstring says serving them later "would be an additive change here".
  - The CDC State dataset shows Georgia TTM All_Suicide 1,639 / 14.9.
- **Why uncertain**: this is a product-scope choice, not a data error, and it is shared with `overdose_deaths`. One decision covers both.
- **Location**: `_miov.drop_trailing_window` (shared); the topic's `limitations` / `year` prose
- **If confirmed, suggested fix**: decide once for the four MIOV topics. Either accept the omission and update F1's "Why include", or serve TTM in a separate provisional sibling topic. A `period_type` categorical in this topic would have no total.

### Judgment Call 2: A Georgia row is available from CDC's MIOV State dataset
- **Severity if confirmed**: LOW
- **Suspicion**: the "county rows only, no state row" decision rests on "MIOV publishes none". That holds for `psx4-wq38`, but CDC's MIOV State dataset `fpsi-y8tj` publishes the Georgia totals directly. Those totals are what most state-level questions ask for, and serving them would not undo any suppression: CDC publishes them, and 92–110 counties are withheld each year, so no single cell is revealed.
- **Evidence available**: Georgia All_Suicide 2019–2024 is 1585, 1491, 1676, 1624, 1670, 1648 and FA_Suicide 955, 939, 1115, 1050, 1116, 1112. All 12 are feasible against the county rows (table in 4d).
- **Why uncertain**: adding the row needs a new shared bronze directory and pull, and its `data_as_of` (2026-06-22) differs from the county file's (2026-05-14). It is a scope expansion, not an error in what is served.
- **Location**: the `_miov` shared reader (a new state source); `topic-status.yaml` `bronze:` list; the `county_rows_only` and `full_county_grid_every_year` quality checks
- **If confirmed, suggested fix**: pull `fpsi-y8tj` Georgia rows into `health/cdc_miov/miov_state`, add them as `states` detail rows (both geography keys NULL), and adjust the county-only checks and prose. Otherwise apply Fix 1 only.

## Notes

- `schema_hash`: `7b61e1b6a35b9331c12f31d0044ec02f4c0591bab9695378f9f8a62a2a8b34f0`. Contract `version` 1.0.0. Validation: 20 pass / 0 fail / 0 warning.
- **Independent cross-check with OASIS** (`data/bronze/health/oasis/dtt_mortality/*/…garank_c*_none.json.gz`, Intentional Self-Harm):
  - MIOV and OASIS agree closely but not exactly: Gwinnett 2022 125 vs 125; Worth 2022 11 vs 11; DeKalb 2019 94 vs 96; Fulton 2024 157 vs 152; Fulton 2023 163 vs 147.
  - Georgia: CDC state 1,648 vs OASIS 1,635 (2024).
  - This supports the contract's "compare places within one source only", which makes no directional claim, so there is nothing to fix.
- **Inherited quirk:** in 54 county-years the all-suicide rate is `-999` (NULL) while the firearm rate is published. Example: Appling 2021, `"All_Suicide","2021","1-9","-999.0000000000000",…,"-999"` alongside `"FA_Suicide","2021","1-9","11.50000000000000",…,"6.7-19.8"`. CDC's separate model fits produce this; the gold reproduces it faithfully, and `null_meaning` covers it. A one-line mention in `limitations` would be optional polish.
- **Unverified "95%":** the metadata JSON calls `rate_m_ci` only a "Credible interval for rate if rate is modeled". The "95%" level comes from the structure doc and catalog F1, not the bronze files. It is not contradicted, but I could not confirm it from bronze.
- **Modeled-rate comparison:** `firearm_vs_all_suicide_rates` (manifest) has 0 firearm rates above the all rate in every flag combination. I re-verified this on gold, so the `limitations` sentence "none exceeds it in this release" holds.
