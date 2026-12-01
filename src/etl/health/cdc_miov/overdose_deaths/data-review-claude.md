# Data Review: overdose_deaths

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a value-exact copy of CDC MIOV's `Drug_OD` calendar-year rows. All 954 gold rows were joined back to bronze (159 counties x 2019-2024): 0 mismatches in rate, interval, count or flag, 0 gold-only and 0 bronze-only keys. The suppression (`1-9` -> NULL count), the sentinel (`-999` -> NULL rate and interval), the left-out trailing 12 months (159 rows recorded as filtered), the crude-rate claim and the "estimate" wording all check out. v1 parity: N/A (health has no v1 baseline). One MEDIUM prose fix: `limitations` says MIOV counts "run slightly below OASIS's" because OASIS adds suicides and assaults. The OASIS bronze shows MIOV **above** OASIS in 59 of 370 published county-years (Fulton 2021: 263 vs 255), so the gap is not intent alone.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| rate_modeled | 2 | 2 (`0.000000000000000`, `1.000000000000000`) | 0 | PASS |

Full map review:

| bronze -> gold | correct? |
|---|---|
| `rate_m` `0.000000000000000` -> `false` | Yes. The Socrata column description is "Flag if rate is modeled". Every such row is an observed rate (count 0 or >=10, interval NULL). |
| `rate_m` `1.000000000000000` -> `true` | Yes. Every such row has `count_sup = 1-9` and a modeled rate or `-999` (contract check `count_withheld_exactly_when_rate_modeled` passes). |
| `intent` `Drug_OD` (single-intent topic: no gold column) | Yes. `_miov.INTENTS["Drug_OD"]` = "unintentional or undetermined drug overdose deaths", matching the bronze doc ("`Drug_OD` counts unintentional + undetermined overdoses only"). `map_intents(..., None, ...)` raises unless exactly this one intent remains. |

- 2a Completeness: both documented `rate_m` values were seen. The bronze doc's `intent` list has six values. The other five are recorded as filtered (`intent_of_another_miov_topic`, 5,565 = 6,678 - 1,113).
- 2c Contract cross-check: `rate_modeled` is boolean (no enum). Gold values `{False, True}` are both produced.
- 2d Unmapped: 0.
- 2e Asian/PI conflation: N/A. Gold has no `demographic` column (validator: "No demographic column (skipped)").
- 2f Demographic mutual exclusivity: N/A, same reason.

Row-count reconciliation (manifest `row_counts`):

| year | bronze (all intents) | filtered | gold | note |
|---|---|---|---|---|
| 2019-2024 (each) | 954 | 795 (5 other intents x 159) | 159 | 159 counties x 1 intent |
| 2026 | 954 | 954 (795 other intents + 159 Drug_OD TTM) | 0 | TTM rows recorded under the window's end year |
| total | 6,678 | 5,724 | 954 | `filtered_explicit_by_reason`: intent 5,565, `trailing_12_months_provisional_not_served` 159 |

- 3b: actual parquet rows = 954 (6 files, `year=2019..2024/counties.parquet`) = manifest `total_gold`. PASS.
- The TTM decision is recorded in three places. Manifest note `trailing_12_months_not_served`: window "April, 2025 to March, 2026", `data_as_of` 2026-10-13, 159 rows, 107 of them `1-9`. The `year` description: "CDC's provisional trailing 12 months (April 2025 to March 2026) are not included". `limitations`: "Not included: CDC's provisional trailing 12 months (April 2025 to March 2026), which CDC revises and rolls forward monthly; every row here is a calendar year." PASS.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| geoid | county_fips | MAPPED. All 159 bronze `name` values match the counties dim `county_name` for their `geoid`. |
| name | (counties dim `county_name`) | CORRECTLY EXCLUDED (dimension_attribute) |
| st_geoid, st_name | - | CORRECTLY EXCLUDED. Constant; the helper hard-checks `13` / `Georgia` on every row. |
| intent | - | CORRECTLY EXCLUDED. Single-intent topic, filtered to `Drug_OD`. |
| period | year | MAPPED. TTM left out, per the settled decision. |
| count_sup | num_deaths | MAPPED. `1-9` -> NULL. The "suppression flag" the bronze doc asks for is `rate_modeled`, true on exactly those rows. |
| rate | death_rate_per_100k | MAPPED. `-999` -> NULL; rounded to 0.1 (float noise only, 0 rows changed). |
| rate_m | rate_modeled | MAPPED (boolean, `exclude_from_grain`) |
| rate_m_ci | death_rate_per_100k_ci_lower / _ci_upper | MAPPED. Split on the hyphen; `-999` -> NULL. |
| data_as_of | - | CORRECTLY EXCLUDED. Pinned (2026-05-14) and quoted in `source` and `limitations`. |
| ttm_date_range | - | CORRECTLY EXCLUDED. TTM not served; the window is named in `year` and `limitations`. |
| - | tract_geoid | Health domain key shape, always NULL (check `county_rows_only`) |

No gold column lacks a bronze origin.

Contract prose fidelity: these were checked against the bronze doc, the Socrata metadata JSON and catalog entries F1/E1, and agree:
- years 2019-2024;
- "by county of residence" (metadata: "by county of residence");
- the Bayesian model "borrows strength from neighboring counties" (metadata: "taking into account information from neighboring areas");
- the crude rate (bronze doc; manifest `implied_population_consistency` 0 of 261 county-years disagree; Fulton 2024: 222 / 20.6 implies about 1.078 M residents, and All_Homicide 181 / 16.8 implies about 1.077 M);
- `1-9` and `-999` semantics, 61% modeled (584 / 954), "no rate on 30" (manifest `coverage`);
- the OASIS case definition and final calendar 2025 (E1).

The `year` description does not pair "N-year" with "overlap", and `source` names no "N-Year Estimates". `src/mcp/planning.py` `overlapping_period_years` therefore returns None: no ACS period wording. Modeled rates are called "estimate" in `limitations`, `usage`, the key-metric description and both interval descriptions. One contradiction was found: Fix 1.

## Value-Level Spot Checks

Every gold row was traced (scripted full join of the bronze `Drug_OD` calendar rows against gold on `(year, county_fips)`). 954 joined, 0 mismatches across all five value columns (`eq_missing`), 0 keys on one side only. Every stored rate and bound is an exact 1-decimal double. Quoted traces, extremes first (bronze file `miov_county_psx4-wq38_2026-10-24.csv`):

| trace | bronze line (quoted) | expected | gold | verdict |
|---|---|---|---|---|
| max rate | L4713 `"13081","Crisp County",...,"Drug_OD","2023","15","76.40000000000001","0.000000000000000",,` | rate 76.4, n 15, CI NULL, modeled false | 76.4 / NULL / NULL / 15 / false | MATCH |
| min rate, min count (99 zero rows) | L936 `"13023","Bleckley County",...,"Drug_OD","2019","0","0.000000000000000","0.000000000000000",,` | 0.0, n 0, false | 0.0 / NULL / NULL / 0 / false | MATCH |
| max count | L4647 `"13121","Fulton County",...,"Drug_OD","2023","302","28.00000000000000","0.000000000000000",,` | 28.0, 302 | 28.0 / 302 / false | MATCH |
| max CI lower | L2812 `"13011","Banks County",...,"Drug_OD","2021","1-9","38.60000000000000","1.000000000000000","23.0-64.8"` | 38.6, 23.0, 64.8, n NULL, true | 38.6 / 23.0 / 64.8 / NULL / true | MATCH |
| min CI lower | L874 `"13225","Peach County",...,"Drug_OD","2019","1-9","8.100000000000000","1.000000000000000","4.0-16.6"` | 8.1, 4.0, 16.6 | 8.1 / 4.0 / 16.6 / NULL / true | MATCH |
| max CI upper | L2719 `"13049","Charlton County",...,"Drug_OD","2021","1-9","38.00000000000000","1.000000000000000","21.1-68.2"` | 38.0, 21.1, 68.2 | 38.0 / 21.1 / 68.2 / NULL / true | MATCH |
| min CI upper | L1751 `"13185","Lowndes County",...,"Drug_OD","2020","1-9","8.300000000000001","1.000000000000000","5.2-13.3"` | 8.3 (noise rounded), 5.2, 13.3 | 8.3 / 5.2 / 13.3 / NULL / true | MATCH |
| `-999` sentinel | L804 `"13007","Baker County",...,"Drug_OD","2019","1-9","-999.0000000000000","1.000000000000000","-999"` | rate, CI, n NULL; true | NULL / NULL / NULL / NULL / true | MATCH |
| documented value | L5601 `"13121","Fulton County",...,"Drug_OD","2024","222","20.60000000000000","0.000000000000000",,` | 20.6, 222 | 20.6 / 222 / false | MATCH |
| ordinary observed, all years | Chatham L810/1753/2707/3661/4615/5569: 36/12.4, 66/22.4, 73/24.7, 85/28.2, 92/30.3, 64/21.1 | same | 2019-2024 identical | MATCH |
| ordinary modeled, all years | Appling L832...L5611: 11.3 (5.9-21.5), 18.4 (10.2-33.4), 22.9 (12.7-41.3), 19.6 (10.6-36.1), 28.1 (15.8-50.0), 22.3 (12.1-40.9), all `1-9` | same, n NULL | identical | MATCH |
| TTM excluded | L6555 `"13121",...,"Drug_OD","TTM","181","16.80000000000000",...,"April, 2025 to March, 2026"` | not in gold | gold years = 2019-2024 only | MATCH |

- 4c Sentinel year attribution: `year` comes from the bronze `period` value (a 4-digit year, checked against a regex), never from the file name. The year-bearing literals in transform.py are pins (`EXPECTED_SNAPSHOT`, `CALENDAR_YEARS`, `EXPECTED_CALENDAR_AS_OF`, `FULTON_2024`, `HIGHEST_RATE`), not attribution. TTM rows get the window's end year (2026) only for the filtered-row record. PASS.
- 4d Aggregate rows: N/A. No state row in bronze and none derived (contract: "no statewide row is published, and none is built here").
- 4e Dedup tie-break: N/A. One snapshot, one era; `(geoid, intent, period)` uniqueness is hard-checked on read.
- 4f Suppression semantics: both markers traced above (`1-9` -> NULL count, `rate_modeled` true; `-999` -> NULL rate and interval). Manifest `source_nulls`: `-999` 13/6/4/1/2/4 = 30, equal to the gold NULL-rate counts per year in `metric_stats`. PASS.

## Validation Cross-Read

- `_validation.json`: passed, 20 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (13 checks), `grain_uniqueness` (`year, county_fips, tract_geoid`) and `foreign_keys` (159 county keys resolve; no tract keys) all pass. No warnings to explain.
- Contract `schema_hash`: `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22`.
- 5b §4b masking audit: no `_null_*` helper and no `masked_values` section. Correct: `-999` is the publisher's "no modeled rate" sentinel, recorded per year in `source_nulls`, not a §4b impossible value. Every NULL has a `null_meaning`. The range guards are the auto `>= 0` checks plus the authored ones: `published_count_zero_or_at_least_10`, `zero_deaths_exactly_when_rate_zero` and `rate_inside_its_credible_interval`. PASS.
- 5c §15b coverage: the authored checks cover the real invariants: rate inside its interval (which implies lower <= upper), count withheld iff modeled, interval exactly on published modeled rates, counts never 1-9, zero iff rate 0, the full 159-county grid every year, the domain floor, county rows only. A single intent leaves no subset or partition invariant. PASS.
- 5d v1 parity: `docs/rebuild/v1-baseline.yaml` has 0 `health/` entries, so `N/A — no v1 baseline`.

## Cross-Era Consistency

- One era (single snapshot); no overlap years.
- Cross-year NULL sweep (3c): no FLAG or INVESTIGATE lines. No metric column is about 100% NULL in any year (`tract_geoid` is a key and NULL by design).
- Level continuity (3d), county means and sums by year, 2019 -> 2024: mean rate 10.8, 15.7, 21.8, 23.5, 21.0, 16.8. Published-count sum 967, 1,438, 2,016, 2,201, 2,086, 1,583. A balanced panel of the 31 counties published every year: 949, 1,321, 1,704, 1,884, 1,838, 1,411. The largest step is x1.49 (2019 -> 2020); it does not revert and tracks OASIS's Georgia totals for the same years (1,390, 1,907, 2,390, 2,678, 2,521, 1,990). No jump of more than 10x and no one-year spike. PASS.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| silent column drops | PASS | Exact-header check (`df.columns != SOURCE_COLUMNS` raises); always-filled columns NULL-checked |
| era routing | PASS | One layout; newest snapshot only (`superseded_snapshots_not_read: []`) |
| filter logic logged + justified | PASS | Other intents (5,565) and TTM (159) recorded with reasons; TTM note on the manifest |
| normalization map completeness | PASS | `rate_m` 0/1 is strict (anything else stops the run); single intent enforced |
| `strict=False` casts | PASS | `period` cast is non-strict but follows the `^\d{4}$|TTM` check and a NULL-year failure. The CI extract is guarded by the "neither 'lo-hi' nor -999" failure. Rate, flag and count casts are strict. |
| dedup keys + tie-break | PASS | A no-op by construction; collision guard in place |
| year extraction | PASS | From `period`; TTM end year only for filtered rows |
| §4b masks (5b) | N/A | None needed; sentinel NULLs recorded in `source_nulls` |
| shared helper edited concurrently | LOW (note) | `_miov.py` mtime moved past the manifest (04:55-04:56 local) while the sibling refactors `parse_values`. In-memory re-run of `build_gold` (nothing written): **identical** to gold, 954 rows (`DataFrame.equals` True). Contract prose also comes from the helper; see Notes. |
| contract prose: OASIS relation | MEDIUM | Fix 1 |

## Required Fixes

### Fix 1: `limitations` says MIOV counts run below OASIS because of intent; the OASIS bronze shows MIOV above OASIS in 16% of published county-years
- **Severity**: MEDIUM
- **Issue**: The served `limitations` reads: "Georgia DPH's OASIS drug overdose deaths also count drug suicides and assaults, so these run slightly below OASIS's (Fulton 2024: 222 here, 229 in OASIS)". OASIS's definition (E1: X40-X44, X60-X64, X85, Y10-Y14) is a superset of MIOV's unintentional + undetermined intents. Under that sentence a MIOV count could never exceed OASIS's. It does in 59 of the 370 county-years where both counts are published, and MIOV reports `1-9` deaths in 9 county-years where OASIS shows 0. So the two sources also differ in data vintage and processing, not only in intent. Data Talk grounds on this prefix, and as written it would wrongly tell a user that Fulton 2021's CDC count must be the lower one.
- **Evidence**: MIOV bronze L2739 `"13121","Fulton County",...,"Drug_OD","2021","263","24.80000000000000"` against OASIS bronze `dtt_mortalitydrugoverdoses/2021/mortalitydrugoverdoses_2021_drugoverdose_c01_none.json.gz` row `['Fulton', 'Drug Overdoses Without F-Codes'] {'Deaths': 255}`. MIOV L2792 Dougherty 2021 `"29"` against OASIS `{'Deaths': 21}`. Scripted comparison 2019-2024 over published MIOV counts: MIOV > OASIS 59, equal 155, MIOV < OASIS 156. MIOV higher per year: 3, 3, 18, 10, 16, 9. Fulton per year (MIOV vs OASIS): 143/142, 195/197, 263/255, 278/278, 302/308, 222/229. MIOV `1-9` where OASIS has 0 deaths: Morgan, Randolph, Seminole, Taliaferro 2019; Quitman 2020; Clinch, Terrell 2023; Berrien, Twiggs 2024. In aggregate MIOV is lower: the summed published counties run 1-8% below OASIS each year (2024: 1,583 vs 1,629).
- **Location**: `limitations_text()` in `src/etl/health/cdc_miov/overdose_deaths/transform.py` (the "so these run slightly below OASIS's" clause)
- **Suggested fix**: State the relation without implying a strict ordering. For example: "Georgia DPH's OASIS drug overdose deaths also count drug suicides and assaults, and the two sources process death records separately, so the counts differ: usually a little lower here (Fulton 2024: 222 here, 229 in OASIS) but not always (Fulton 2021: 263 here, 255 in OASIS). Never compare the two head to head or mix them in one series." Re-run the transform (it re-emits the contract and re-validates). The prose is outside `schema_hash`, so no version bump. Catalog F1 ("The gap is small...") is accurate as written. Flag Shane only if the wiki positioning repeats the "always below" reading.

## Notes

- Contract `schema_hash` `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22`, version 1.0.0. Validation 20/0/0.
- Freshness: transform mtime 2026-10-28T08:52:52Z, manifest 08:54:45Z, validation 08:54:45Z: FRESH. `read_loss` events: 0.
- Shared helper drift: the sibling `suicide_deaths` pipeline edited `src/etl/health/cdc_miov/_miov.py` after this gold was built (it was mid-refactor during the review, at one point with undefined names in the leftover tail of `_note_value_nulls`). The helper as of 04:56:25 local reproduces this gold exactly in memory. The fix loop should still re-run this transform after the sibling settles the helper, and confirm two things: the gold hash is unchanged, and the shared prose sentences (`SUPPRESSION_SENTENCE`, `MODEL_SENTENCE`, `CRUDE_SENTENCE`, `column_declarations`) still read correctly for overdose.
- `update_frequency: annual`, while the Socrata metadata says "Monthly". This is defensible: only the calendar-year rows are served, and those change once a year; the monthly TTM roll is explained in `limitations`. Not a contradiction.
- `source` cites "National Vital Statistics System death records". That is not stated in the bronze (the metadata JSON does not name NVSS), but nothing in bronze contradicts it.
- Example query `rate_modeled = 'False'` is emitter-generated (precedent: `financial_efficiency_star_rating`). It runs in DuckDB (67 rows for 2024, same as `NOT rate_modeled`).
- Every `year` value is a calendar year of death. No "N-year" or "overlap" wording, so Data Talk's ACS period handling does not fire.
