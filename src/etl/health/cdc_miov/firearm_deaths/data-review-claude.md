# Data Review: firearm_deaths

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is an exact copy of CDC MIOV's `FA_Deaths` calendar-year rows. I re-parsed all 954 bronze rows independently and joined them to gold on `(year, county_fips)`. The result: 0 mismatches in rate, either interval bound, count or flag, and 0 keys on one side only. The suppression handling (`1-9` -> NULL), the `-999` sentinel, the trailing 12 months left out (159 rows recorded as filtered), the crude-rate claim and CDC's intent definition all check out; the definition was verified verbatim against CDC's data dictionary. The firearm-subset figures quoted in `limitations` (172 / 85 / 87 / 65, excess 1 to 10, 6,603 vs 6,413) reproduce exactly. v1 parity: N/A, because health has no v1 baseline. There is one MEDIUM prose fix. `limitations` says "This total is more than firearm suicides plus firearm homicides", but it is equal in 107 of the 172 comparable county-years. Also, the published rates of the sibling topics' firearm subsets exceed this topic's rate in 2 county-years: Terrell 2023 (firearm homicide 47.0 vs 39.2 here) and Columbia 2019 (firearm suicide 7.4 vs 7.0 here). Both siblings document this separate-model-fit effect in their own `limitations`; this topic does not.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| rate_modeled | 2 | 2 (`0.000000000000000`, `1.000000000000000`) | 0 | PASS |

Full map review:

| bronze -> gold | correct? |
|---|---|
| `rate_m` `0.000000000000000` -> `false` | Yes. CDC's data dictionary (County sheet) says "Rate_M: Flag if rate is modeled; 1: Modeled, 0: Not modeled". All 357 such FA rows have count `0` or >= 10 and a NULL interval. |
| `rate_m` `1.000000000000000` -> `true` | Yes. All 597 such FA rows have `count_sup = 1-9`. The 554 with a modeled rate carry a `lo-hi` interval; the 43 with `-999` carry `-999` in both rate and interval. |
| `intent` `FA_Deaths` (single-intent topic, so no gold column) | Yes. `_miov.INTENTS["FA_Deaths"]` = "firearm deaths of any intent". CDC's `Injury_DataDictionary.xlsx` (County sheet, downloaded 2026-10-28 from the psx4-wq38 attachment) reads: "FA_Deaths: deaths from any type of firearm injury, including suicide, homicide, unintentional injury, legal intervention, and undetermined intent", which matches the contract word for word. `map_intents(..., None, ...)` raises unless exactly this one intent remains. |

- 2a Completeness: both documented `rate_m` values were seen. The bronze doc lists six `intent` values; the other five are recorded as filtered (`intent_of_another_miov_topic`, 5,565 = 6,678 - 1,113).
- 2c Contract cross-check: `rate_modeled` is boolean, with no enum. Gold produces both `{False, True}`.
- 2d Unmapped: 0.
- 2e Asian/PI conflation: N/A. Gold has no `demographic` column (validator: "No demographic column (skipped)").
- 2f Demographic mutual exclusivity: N/A, for the same reason.

Row-count reconciliation (manifest `row_counts`):

| year | bronze (all intents) | filtered | gold | note |
|---|---|---|---|---|
| 2019-2024 (each) | 954 | 795 (5 other intents x 159) | 159 | 159 counties x 1 intent |
| 2026 | 954 | 954 (795 other intents + 159 FA_Deaths TTM) | 0 | TTM rows recorded under the year the window ends |
| total | 6,678 | 5,724 | 954 | `filtered_explicit_by_reason`: intent 5,565, `trailing_12_months_provisional_not_served` 159 |

- 3b: the 6 files (`year=2019..2024/counties.parquet`) hold 954 rows, equal to manifest `total_gold`. PASS.
- Trailing 12 months (the settled domain decision, not a defect): manifest note `trailing_12_months_not_served` gives the window "June, 2025 to May, 2026", `data_as_of` 2026-10-13, 159 rows, 104 of them `1-9`. Bronze agrees: 159 FA TTM rows, one window label, 104 `1-9`. The `year` description and `limitations` both name the window ("June 2025 to May 2026"). PASS.
- Manifest `metric_stats` matches bronze per year. NULL rates are 5/9/8/7/4/10 (= bronze `-999`, 43 in total). NULL counts are 101/98/96/101/101/100 (= bronze `1-9`). Non-NULL interval counts are 96/89/88/94/97/90 (= `1-9` minus `-999`). Coverage `zero_deaths` is 17/13/18/8/15/14 (= bronze `0`).

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| geoid | county_fips | MAPPED. All 159 bronze `name` values match the counties dim `county_name` for their `geoid` (0 mismatches). |
| name | (counties dim `county_name`) | CORRECTLY EXCLUDED (dimension_attribute) |
| st_geoid, st_name | - | CORRECTLY EXCLUDED. Constant; the helper hard-checks `13` / `Georgia` on every row. |
| intent | - | CORRECTLY EXCLUDED. Single-intent topic, filtered to `FA_Deaths`. |
| period | year | MAPPED. TTM left out, per the shared decision. |
| count_sup | num_deaths | MAPPED. `1-9` -> NULL. The suppression flag the bronze doc asks for is `rate_modeled`, which is true on exactly those rows. |
| rate | death_rate_per_100k | MAPPED. `-999` -> NULL, rounded to 0.1 (float noise only; 0 rows changed). |
| rate_m | rate_modeled | MAPPED (boolean, `exclude_from_grain`) |
| rate_m_ci | death_rate_per_100k_ci_lower / _ci_upper | MAPPED. Split by regex; `-999` -> NULL. |
| data_as_of | - | CORRECTLY EXCLUDED. Pinned (2026-05-14) and quoted in `source` and `limitations`. |
| ttm_date_range | - | CORRECTLY EXCLUDED. TTM is not served; the window is named in `year` and `limitations`. |
| - | tract_geoid | Health domain key shape, always NULL (check `county_rows_only`) |

No gold column lacks a bronze origin.

I checked the contract prose against the bronze doc, the Socrata metadata JSON, CDC's data dictionary and catalog F1. The following agree:
- Years 2019-2024, and "Final annual data as of 2026-05-14" (bronze `data_as_of`).
- "By county of residence". The metadata description says "by county of residence", and its attribution says "based on ... National Vital Statistics System (NVSS) data", so the `source`/`purpose` NVSS claim holds.
- The Bayesian model "borrows strength from neighboring counties". The metadata says "taking into account information from neighboring areas".
- The intent list (data dictionary, quoted above).
- Crude rates. I checked independently for this topic's rows: 272 FA county-years with 10+ deaths, 852 pairs with another observed intent in the same county-year, and 0 pairs whose implied populations disagree. Example: Fulton 2024, FA 250 / 23.2 -> [1,075,269, 1,079,914], against FA_Homicide 148 / 13.7 -> [1,076,364, 1,084,249].
- `1-9` / `-999` semantics. "63% of county-years had 1-9 deaths" is 597 / 954, and "no rate on 43" is right.
- The cross-topic pointer. `suicide_deaths` and `homicide_deaths` both serve `method` with the enum `all`, `firearm`.
- The subset statistics in `limitations`. I re-derived them independently from bronze: 172 county-years with all three counts published, 85 of them all zero, 22 equal and nonzero, 65 above the sum, 0 below. The excess ranges from 1 to 10 (distribution 1:23, 2:16, 3:7, 4:4, 5:5, 6:3, 7:4, 8:1, 9:1, 10:1). The sums are 6,603 vs 6,413.

The `year` description does not pair "N-year" with "overlap", so Data Talk's ACS period wording does not fire. Modeled rates are called an "estimate" in `limitations`, `usage`, the key-metric description and both interval descriptions. I found one contradiction (Fix 1).

## Value-Level Spot Checks

Every gold row was traced through a scripted full join of the bronze `FA_Deaths` calendar rows against gold on `(year, county_fips)`. 954 rows joined, with 0 mismatches across all five value columns (`eq_missing`) and 0 keys on one side only. Every stored rate and bound is an exact 1-decimal double. The quoted traces below are from bronze file `miov_county_psx4-wq38_2026-10-24.csv`, extremes first:

| trace | bronze line (quoted) | expected | gold (rate / lo / hi / n / modeled) | verdict |
|---|---|---|---|---|
| max rate (the pinned "highest") | L3240 `"13163","Jefferson County",...,"FA_Deaths","2022","10","65.40000000000001","0.000000000000000",,` | 65.4, n 10, CI NULL, false | 65.4 / NULL / NULL / 10 / false | MATCH |
| 2nd rate | L3276 `"13321","Worth County",...,"FA_Deaths","2022","13","63.60000000000000","0.000000000000000",,` | 63.6, 13 | 63.6 / NULL / NULL / 13 / false | MATCH |
| min rate and min count (85 zero rows) | L327 `"13007","Baker County",...,"FA_Deaths","2019","0","0.000000000000000","0.000000000000000",,` | 0.0, n 0, false | 0.0 / NULL / NULL / 0 / false | MATCH |
| max count | L2262 `"13121","Fulton County",...,"FA_Deaths","2021","258","24.30000000000000","0.000000000000000",,` | 24.3, 258 | 24.3 / NULL / NULL / 258 / false | MATCH |
| max CI lower and max CI upper | L4265 `"13273","Terrell County",...,"FA_Deaths","2023","1-9","39.20000000000000","1.000000000000000","22.4-68.8"` | 39.2, 22.4, 68.8, n NULL, true | 39.2 / 22.4 / 68.8 / NULL / true | MATCH |
| min CI lower and min CI upper (float-noise string) | L1404 `"13013","Barrow County",...,"FA_Deaths","2020","1-9","9.699999999999999","1.000000000000000","6.1-15.5"` | 9.7, 6.1, 15.5 | 9.7 / 6.1 / 15.5 / NULL / true | MATCH |
| `-999` sentinel | L383 `"13083","Dade County",...,"FA_Deaths","2019","1-9","-999.0000000000000","1.000000000000000","-999"` | rate, CI and n all NULL; true | NULL / NULL / NULL / NULL / true | MATCH |
| documented value (Fulton 2024) | L5124 `"13121","Fulton County",...,"FA_Deaths","2024","250","23.20000000000000","0.000000000000000",,` | 23.2, 250 | 23.2 / NULL / NULL / 250 / false | MATCH |
| ordinary observed, all years (Chatham) | L333/1276/2230/3184/4138/5092: 61/21.1, 52/17.6, 54/18.3, 71/23.6, 57/18.8, 51/16.8 | same | 2019-2024 identical, CI NULL, false | MATCH |
| ordinary modeled, all years (Appling) | L355...L5134: 13.6 (7.8-23.7), 19.2 (11.0-33.5), 16.2 (9.2-28.6), 17.9 (10.2-31.5), 18.1 (10.3-31.6), all `1-9`; 2024 `"0","0.000000000000000","0.000000000000000",,` | same; 2024 a real zero | identical; 2024 0.0 / NULL / NULL / 0 / false | MATCH |
| TTM excluded | L6078 `"13121",...,"FA_Deaths","TTM","197","18.30000000000000",...,"June, 2025 to May, 2026"` | not in gold | gold years = 2019-2024 only | MATCH |

- 4c Sentinel year attribution: `year` comes from the bronze `period` value (checked against `^\d{4}$`), never from the file name. The year-bearing literals in transform.py are pins (`EXPECTED_SNAPSHOT`, `CALENDAR_YEARS`, `EXPECTED_CALENDAR_AS_OF`, `FULTON_2024`, `HIGHEST_RATE`), not attribution. PASS.
- 4d Aggregate rows: N/A. There is no state row in bronze and none is derived. The cross-intent analogue is the subset screen, which I ran independently from bronze (not trusting the manifest):
  - The total is below the sum of the subsets in 0 county-years.
  - A subset count exceeds the total in 0.
  - A subset count >= 10 sits under a withheld total in 0.
  - In 109 county-years one subset is withheld; in those the published total minus the published subset is always >= 1, which is consistent.
  - Where all three rates are observed (172), the total rate is never below the sum of the subset rates minus 0.1.
  - Modeled-rate inversions against the sibling topics: see Fix 1.
- 4e Dedup tie-break: N/A. One snapshot, one era, and `(geoid, intent, period)` uniqueness is hard-checked on read.
- 4f Suppression semantics: both markers are traced above (`1-9` -> NULL count with `rate_modeled` true; `-999` -> NULL rate and interval). Manifest `source_nulls` equals the bronze counts per year (above). PASS.
- In-memory rebuild: calling `build_gold()` with the current `_miov.py` (mtime 04:56 local, before the manifest; nothing written) reproduces gold exactly (`DataFrame.equals` True, 954 rows). The `limitations` it renders equals the contract text once `%%` is undoubled; the emitter undoubles `%%`.

## Validation Cross-Read

- `_validation.json` passed: 20 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (13 checks), `grain_uniqueness` (`year, county_fips, tract_geoid`) and `foreign_keys` (159 county keys resolve; no tract keys) all pass. There are no warnings to explain.
- Contract `schema_hash`: `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22` (version 1.0.0).
- 5b §4b masking audit: there is no `_null_*` helper and no `masked_values` section, which is correct. Published counts are 0 or 10-258, rates 0-65.4, and every modeled rate lies inside its interval, so nothing is impossible on its scale. `-999` is the publisher's sentinel, recorded per year in `source_nulls`. Every NULL has a `null_meaning`. The range guards are the auto `>= 0` checks plus the authored `published_count_zero_or_at_least_10`, `zero_deaths_exactly_when_rate_zero` and `rate_inside_its_credible_interval`. PASS.
- 5c §15b coverage: the shared checks cover the table's real invariants:
  - rate inside its interval (which implies lower <= upper);
  - count withheld iff modeled;
  - interval exactly on published modeled rates;
  - counts never 1-9;
  - zero iff rate 0;
  - the full 159-county grid each year;
  - the domain floor;
  - county rows only.

  A single intent leaves no in-table subset or partition. The cross-intent invariant (total >= firearm suicides + firearm homicides) spans three topics, so it cannot be one contract's `{object}` SQL. It is a hard stop on bronze instead (`compare_with_firearm_subsets`, six checks, all 0 here). PASS.
- 5d v1 parity: `docs/rebuild/v1-baseline.yaml` has 0 `health/` entries, so the result is `N/A — no v1 baseline`.

## Cross-Era Consistency

- One era (a single snapshot), so there are no overlap years.
- Cross-year NULL sweep (3c) printed no FLAG and no INVESTIGATE lines. No metric column is about 100% NULL in any year.
- Level continuity (3d), 2019 -> 2024:
  - Mean county rate: 16.0, 18.6, 18.7, 21.0, 18.3, 18.0.
  - Sum of published counts: 1,315, 1,532, 1,809, 1,798, 1,679, 1,599.
  - Balanced panel of the 32 counties published every year: 1,186, 1,323, 1,619, 1,558, 1,520, 1,420. The largest step is x1.22 (2020 -> 2021) and it does not revert.
  - The largest single-county step with 10+ deaths in both years is Columbia 2019 -> 2020 (11 -> 28), a small-count swing.

  No jump of 10x or more, and no one-year spike. PASS.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | Exact-header check (`df.columns != SOURCE_COLUMNS` raises); always-filled columns are NULL-checked |
| era routing | PASS | One layout; newest snapshot only (`superseded_snapshots_not_read: []`); snapshot, years and `data_as_of` pinned (`check_snapshot_pins`) |
| filter logic logged + justified | PASS | Other intents (5,565) and TTM (159) recorded with reasons; TTM note on the manifest |
| normalization map completeness | PASS | `rate_m` 0/1 is strict (anything else stops the run); single intent enforced |
| `strict=False` casts | PASS | The only one is the `period` -> Int32 cast in `_miov._add_years`, which follows the `^\d{4}$`/TTM check and a NULL-year hard stop. Rate, flag and count casts are strict; the CI extract is guarded by "neither 'lo-hi' nor -999". |
| dedup keys + tie-break | PASS | A no-op by construction; collision guard in place |
| year extraction | PASS | From `period`; the TTM end year is used only for the filtered-row record |
| §4b masks (5b) | N/A | None needed; sentinel NULLs recorded in `source_nulls` |
| cross-topic import | LOW (note) | `implied_population_check` is imported from `overdose_deaths/transform.py` (mtime 05:12 local, before this manifest). An edit there changes this run's checks, though not its gold. |
| contract prose: subset relation | MEDIUM | Fix 1 |

## Required Fixes

### Fix 1: `limitations` says the total "is more than" the firearm subsets, and is silent that sibling firearm-subset rates can exceed this topic's rate
- **Severity**: MEDIUM
- **Issue**: There are two problems in the same served passage.
  - **(a) The count wording.** `limitations` says "This total is more than firearm suicides plus firearm homicides". In 107 of the 172 county-years where all three counts are published, the total *equals* the sum (85 of them 0 = 0, 22 nonzero). The clause that follows is accurate ("never below their sum ... exceeds the sum in 65"), so the lead clause overstates it.
  - **(b) The rate level is not covered.** The key metric is the rate, and the topic sends users to `suicide_deaths` / `homicide_deaths` for the firearm subsets. In 2 county-years the subset rate served there exceeds this topic's total rate:
    - **Terrell 2023**, both modeled: firearm homicide 47.0 against 39.2 here.
    - **Columbia 2019**: a *modeled* firearm suicide rate of 7.4 against an *observed* total of 7.0 from 11 deaths. The modeled 7.4 is also above the most that 9 deaths could give in Columbia's population (about 5.7 per 100,000).

    The transform's subset checks compare only observed-vs-observed rates, so neither case is counted or pinned. Both siblings already tell users this effect exists in their own topic, and `homicide_deaths` pins its Terrell 2023 case. Read with the "more than" sentence, this topic's grounding would let Data Talk or an MCP client present "firearm homicides > all firearm deaths" with no explanation.
- **Evidence**:
  - Bronze L4265 `"13273","Terrell County",...,"FA_Deaths","2023","1-9","39.20000000000000","1.000000000000000","22.4-68.8"` against L4424 `"13273","Terrell County",...,"FA_Homicide","2023","1-9","47.00000000000000","1.000000000000000","21.3-103.7"`.
  - Bronze L334 `"13073","Columbia County",...,"FA_Deaths","2019","11","7.000000000000000","0.000000000000000",,` against L652 `"13073","Columbia County",...,"FA_Suicide","2019","1-9","7.400000000000000","1.000000000000000","4.8-11.4"`. Columbia's population from L175 (`All_Suicide` 2019 `"17","10.80000000000000"`) is 17 x 100,000 / 10.8, about 157,400, so 9 deaths would be at most 5.7.
  - Served gold matches: `suicide_deaths` (2019, 13073, firearm) = 7.4 / 4.8 / 11.4 / NULL / true; `homicide_deaths` (2023, 13273, firearm) = 47.0 / 21.3 / 103.7 / NULL / true; `firearm_deaths` = 7.0 (n 11, observed) and 39.2 (modeled).
  - Scripted sweep over all 954 county-years: a subset rate above the FA rate occurs in exactly these 2 (1 modeled-vs-modeled, 1 modeled subset vs observed total).
  - Count-level figures are from `compare_with_firearm_subsets` and were reproduced independently: equal 22 + zero 85 = 107 of 172.
- **Location**: `limitations_text()` in `src/etl/health/cdc_miov/firearm_deaths/transform.py` (and `compare_with_firearm_subsets()` / `_firearm_county_years()` if the cases are pinned)
- **Suggested fix**:
  1. Reword the lead clause to the definition, for example "This total covers more intents than firearm suicides plus firearm homicides: where all three counts are published ... it is never below their sum ...".
  2. Add one sentence after the subset figures, for example: "Modeled rates come from separate model fits, so a modeled firearm suicide or homicide rate in those topics can exceed this total's rate (here in 2 county-years: Terrell County 2023, firearm homicides 47.0 against 39.2; Columbia County 2019, firearm suicides 7.4, modeled from 1-9 deaths, against an observed 7.0 from 11)."
  3. Follow the `homicide_deaths` precedent: have `compare_with_firearm_subsets` count these inversions over every published rate (not only observed ones) into the manifest note and the sentence, so the figures cannot go stale.

  Re-run the transform, which re-emits the contract and re-validates. This is prose, outside `schema_hash`, so no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: shared `-999` wording says "CDC's model gave no estimate"; CDC's data dictionary calls it "Unstable Rate"
- **Severity if confirmed**: LOW
- **Suspicion**: The served `null_meaning` of the rate and both interval bounds, plus `MODEL_SENTENCE` in `limitations`, says that where `-999` appears "CDC's model gave no estimate". CDC's own dictionary labels the code differently, as an unstable rate. That suggests the rate was judged too unreliable to publish, which is not quite the same as no estimate existing.
- **Evidence available**: `Injury_DataDictionary.xlsx` (psx4-wq38 attachment, downloaded to scratch 2026-10-28), County sheet: "Rate | Rate of deaths per 100,000 people | -999: Unstable Rate" and "Rate_M_CI | ... | -999: Unstable Rate". The bronze doc says "`-999` ... modeled rate not available", and F1 says "a modeled rate is unavailable". Neither refutes the current wording. The transform docstring (decision 4) already notes the discrepancy and leaves it to the shared helper.
- **Why uncertain**: The dictionary is not in bronze. For a user, "unstable, not published" and "no estimate" lead to the same action (no rate). The prose lives in `_miov.py` and is served by all four MIOV topics, so a change is a domain-level edit, not this topic's.
- **Location**: `_NO_RATE`, `_NO_INTERVAL` and `MODEL_SENTENCE` in `src/etl/health/cdc_miov/_miov.py`
- **If confirmed, suggested fix**: Reword to "CDC flags the modeled rate as unstable and does not publish it (-999 in the source)" in the three shared strings, then re-run all four MIOV transforms. This is prose only, with no version bump.

### Judgment Call 2: the sibling contracts do not name firearm_deaths back
- **Severity if confirmed**: LOW
- **Suspicion**: This topic tells users that firearm suicides and homicides are also in `suicide_deaths` / `homicide_deaths`. The reverse pointer is missing: neither sibling contract mentions `firearm_deaths` (grep of `contracts/health/{suicide,homicide}_deaths.odcs.yaml` for "firearm_deaths" or "firearm death" returns nothing). A user starting from `suicide_deaths` `method='firearm'` is not told that the same deaths are inside `firearm_deaths`, so adding them across topics is not warned against from that side.
- **Evidence available**: The bronze doc's Measure-Family Assessment says "The sibling reports must cross-reference each other". This topic's `limitations`, `usage` and `num_deaths` description carry the pointer one way only.
- **Why uncertain**: The fix belongs in the sibling transforms. `homicide_deaths` is mid-pipeline right now and may add it, and `suicide_deaths` is already reviewed. Scope is Shane's call.
- **Location**: `limitations_text()` / `usage` in `src/etl/health/cdc_miov/suicide_deaths/transform.py` and `.../homicide_deaths/transform.py`
- **If confirmed, suggested fix**: Add one clause to each sibling's `method` description or `limitations`: "firearm suicides (homicides) are also counted in firearm_deaths (firearm deaths of every intent); never add figures across the MIOV topics." Re-run both transforms. This is prose only.

## Notes

- Contract `schema_hash` `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22`, version 1.0.0. Validation 20/0/0. Freshness: transform mtime 2026-10-28T09:46:24Z, manifest 09:46:33Z, validation 09:47:28Z: FRESH. `_miov.py` (08:56:25Z) and `overdose_deaths/transform.py` (09:12:26Z) both predate the manifest. `read_loss` events: 0.
- Shared `_miov.py`: a sibling pipeline (`homicide_deaths`) is running in this checkout. As of this review, the helper reproduces this gold exactly in memory. If the helper changes before approval, re-run this transform and confirm the gold hash and the shared prose.
- Modeled rates can sit above what 9 deaths would give. In 6 of the 60 FA modeled county-years whose population is recoverable from another intent's observed rate, the modeled rate implies more than 9 deaths (e.g. Whitfield 2021: modeled 12.0 against at most 8.7 for 9 deaths, population about 102,900 from `Drug_OD` 25 / 24.3). This is CDC's model shrinkage toward neighboring counties. The key-metric description already says a modeled rate is "an estimate ... not deaths / population", so it is not a contradiction; it is listed only for context on Fix 1's Columbia case.
- The manifest note key `firearm_deaths_equal_sum: 107` includes the 85 all-zero county-years. The served `limitations` computes "of the 87 with any firearm death" correctly from it.
- Data Talk truncates `limitations` at the last sentence before 500 characters (`src/datatalk/answerer.py` `_truncate_at_sentence`). For this contract the narrator gets the first two sentences (definition, overlap with the siblings, never add), so the subset figures and Fix 1's sentence reach MCP/REST in full but not the narrator's prefix. That is acceptable for a caveat, and consistent with the siblings.
- The example query `rate_modeled = 'False'` is emitter-generated, the same as in the sibling MIOV contracts.
- `update_frequency: annual` while the Socrata metadata says "Monthly". This is defensible, because only calendar-year rows are served and the monthly TTM roll is explained in `limitations`.
- Scratch: CDC's data dictionary was saved at `<scratchpad>/dd/Injury_DataDictionary.xlsx` (not bronze, and not used by the transform).
