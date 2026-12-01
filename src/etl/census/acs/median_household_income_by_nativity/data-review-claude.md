# Data Review: median_household_income_by_nativity

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

PASS. An independent re-derivation of gold straight from the ten `acs5subject_*` bronze JSON files matches all 590 gold rows on both metrics: 0 missing rows, 0 extra rows, 0 value mismatches. The `citizenship_status` map (C01-C05 to all/native/foreign_born/naturalized/noncitizen) is semantically correct against the Census `groups/S0501.json` labels for all five vintages. The 118 `all` rows also equal the served sibling `census/median_household_income` state/county `all` rows exactly, on both the median and the MOE (118/118). v1 parity: N/A, because there is no v1 baseline for the census domain. There are no required fixes and no judgment items; the non-blocking observations are under Notes.

## Manifest Verification

Preconditions: FRESH (transform mtime 2026-09-23T21:11:13Z < manifest `generated_at` 21:19:55Z <= validation `timestamp`; the validation was re-run at 21:38:30Z during this review, still `passed: true`, 22 pass / 0 fail / 0 warning). `read_loss` events: 0 (section absent; `raw_rows == parsed_rows` for all 10 files).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| citizenship_status | 5 | C01, C02, C03, C04, C05 | 0 | PASS |

**2a Completeness.** The structure doc documents the five S0501 column blocks C01-C05 (Era 1 column table). All five appear in `bronze_values_seen`. PASS.

**2b Correctness (every entry).** Each label below was verified against the live Census metadata (`https://api.census.gov/data/{v}/acs/acs5/subject/groups/S0501.json`, fetched 2026-09-23 for 2020, 2021, 2022, 2023 and 2024). Row 101 is the median-household-income row in every vintage.

| Bronze key | Census label (2024; 2020-2022 spell "Foreign born") | Gold value | Correct? |
|---|---|---|---|
| C01 | `Estimate!!Total!!INCOME IN THE PAST 12 MONTHS (IN 2024 INFLATION-ADJUSTED DOLLARS)!!Households!!Median Household income (dollars)` | `all` | YES |
| C02 | `Estimate!!Native!!…!!Households!!Median Household income (dollars)` | `native` | YES |
| C03 | `Estimate!!Foreign-born!!…!!Households!!Median Household income (dollars)` | `foreign_born` | YES |
| C04 | `Estimate!!Foreign-born; Naturalized citizen!!…!!Households!!Median Household income (dollars)` | `naturalized` | YES |
| C05 | `Estimate!!Foreign-born; Not a U.S. citizen!!…!!Households!!Median Household income (dollars)` | `noncitizen` | YES |

The `*M` siblings carry the identical `Margin of Error!!…` labels. The values give independent semantic support in every vintage: naturalized is above noncitizen at state level (2020: 74,374 vs 53,203; 2024: 95,116 vs 71,343). The 'all' column also equals the B19013 total in the sibling topic on every one of the 118 geography-years, which pins C01 as the total.

**2c Contract cross-check.** `gold_values_produced` = {all, foreign_born, native, naturalized, noncitizen} = the contract `enum` (5 values, `total_value: 'all'`). PASS.

**2d Unmapped.** `unmapped_count: 0`. PASS.

**2e Asian/PI conflation.** N/A. The script printed `SKIP: no demographic column`. Gold has no `demographic` column and no race axis.

**2f Mutual exclusivity.** PASS (a documented hierarchy, not the demographics FK). `citizenship_status` is a topic-specific categorical with no demographics FK. Its rollup-plus-split shape (all ⊃ native + foreign_born, foreign_born ⊃ naturalized + noncitizen) is the documented `_nativity.py` hierarchy. It is stated in the column description, `limitations`, and `usage` ("never sum or average medians across rows"). Medians are never summed, so the overlap cannot double-count.

**Row-count reconciliation (3a/3b).** The manifest's `bronze` counts geography rows while `gold` counts unpivoted rows, so its `filtered`/`expansion_factor` fields mix units. The meaningful arithmetic is in `row_flow_by_vintage` and `filtered_explicit`:

| Year | Bronze geos (1 state + 159 counties) | Unpublished dropped (all-JSON-null) | Published geos | × 5 statuses | Manifest gold | Parquet rows |
|---|---|---|---|---|---|---|
| 2020 | 160 | 137 | 23 | 115 | 115 | 115 |
| 2021 | 160 | 139 | 21 | 105 | 105 | 105 |
| 2022 | 160 | 136 | 24 | 120 | 120 | 120 |
| 2023 | 160 | 135 | 25 | 125 | 125 | 125 |
| 2024 | 160 | 135 | 25 | 125 | 125 | 125 |
| **Total** | 800 | **682** (= `total_filtered_explicit`) | 118 | 590 | 590 | **590** |

After the unpublished cut the expansion factor is exactly 5 in every year. The drop counts equal the structure doc's Null Counts (137/139/136/135/135). My independent scan confirmed 0 partially-NULL rows in any file. Actual parquet row count 590 = manifest `total_gold` 590. PASS.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (filename vintage) | `year` | MAPPED (pinned vintage loop, `pl.lit(vintage)`) |
| `state` + `county` | `county_fips` | MAPPED (county rows only; NULL on state row) |
| (no S0501 district files) | `district_code` | MAPPED as always-NULL (quality check `district_code_always_null`) |
| (no S0501 tract files) | `tract_geoid` | MAPPED as always-NULL (quality check `tract_geoid_always_null`) |
| S0501 column id C01-C05 | `citizenship_status` | MAPPED |
| `S0501_C0x_101E` | `median_household_income` | MAPPED (key metric) |
| `S0501_C0x_101M` | `median_household_income_moe` | MAPPED |
| `NAME` | — | CORRECTLY EXCLUDED (dimension attribute; the counties dim carries names) |
| `state` (alone) | — | CORRECTLY EXCLUDED (constant "13") |
| B06011 `acs5_*.json` (20 files) | — | CORRECTLY EXCLUDED (collected, not transformed, Shane 2026-09-23; `check_bronze_inventory` recognises and skips them by pinned name; manifest note `bronze_files_not_transformed.count: 20`) |

No gold column lacks a bronze origin. `require_columns` hard-fails on any missing pinned cell, so no rename-typo path exists.

**Contract prose fidelity.** I checked the served text against `bronze-data-structure.md` and found no contradictions. Specific claims I verified:
- **Coverage.** "20 to 24 of Georgia's 159 counties … (22 in 2020, 20 in 2021, 23 in 2022, 24 in 2023, 24 in 2024)" matches the doc's Null Counts.
- **Threshold wording.** The contract's "FOREIGN-BORN population threshold, not a total-population cut" is stronger than the doc's hedge ("the exact rule is not stated … matches the counties with the largest foreign-born populations"). Sibling gold confirms it empirically. Using `census/foreign_born_population`, the published counties separate cleanly on foreign-born count in every vintage: 2020 min published 7,059 vs max unpublished 6,966; 2024 7,101 vs 6,603. They do not separate on total population: unpublished Bibb (13021) has 156,578 in 2024, against a published minimum of 89,886.
- **Other claims.** Also consistent with the doc: the censoring codes 250001/2499, the universe (households by householder, per the "Households!!" labels), the one uncomputable cell (Coweta 2020 noncitizen), the served range $30,640-$169,491, and the MOE max $52,700.

## Value-Level Spot Checks

**Full reconciliation (supersedes sampling).** A scratch script re-read all 10 `acs5subject_*` files with `json`, not the transform's helpers. It dropped all-null geography rows, NULLed values <= -222222222, unpivoted C01-C05 (E to median, M to moe) and full-outer-joined on (year, county_fips, citizenship_status). Result: `gold rows 590 expected rows 590`, `rows only in expected / value lost: 0`, `rows only in gold: 0`, `value mismatches: 0`.

Extreme rows (4a). Bronze header for every county file: `["NAME","S0501_C01_101E","S0501_C01_101M","S0501_C02_101E","S0501_C02_101M","S0501_C03_101E","S0501_C03_101M","S0501_C04_101E","S0501_C04_101M","S0501_C05_101E","S0501_C05_101M","state","county"]`.

| Trace | Bronze (file, row) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global MAX median (2024, Forsyth 13117, naturalized) | `acs5subject_2024_counties_b1.json`: `["Forsyth County, Georgia","143784","2813","136250","3596","167940","8326","169491","14985","165847","12213","13","117"]` | C04 E=169491, M=14985 | naturalized 169491 / 14985; all 143784/2813; native 136250/3596; fb 167940/8326; noncitizen 165847/12213 | MATCH |
| Global MIN median (2020, Richmond 13245, noncitizen) | `acs5subject_2020_counties_b1.json`: `["Richmond County, Georgia","43882","1394","43916","1457","43133","8429","49444","11529","30640","13747","13","245"]` | C05 E=30640, M=13747 | noncitizen 30640 / 13747 (all 5 statuses match) | MATCH |
| Global MAX MOE (2021, Coweta 13077, noncitizen) | `acs5subject_2021_counties_b1.json`: `["Coweta County, Georgia","83486","2974","84536","3332","67220","20209","67256","17500","61923","52700","13","077"]` | C05 M=52700 | noncitizen 61923 / 52700 | MATCH |
| Global MIN MOE (2020, state, all) | `acs5subject_2020_states_b1.json`: `["Georgia","61224","306","60891","319","63891","1017","74374","1607","53203","1180","13"]` | C01 M=306, county_fips NULL | all 61224 / 306; native 60891/319; fb 63891/1017; naturalized 74374/1607; noncitizen 53203/1180 | MATCH |
| 2023 MIN median (Carroll 13045, noncitizen) | `acs5subject_2023_counties_b1.json`: `["Carroll County, Georgia","72327","3341","73431","3406","56942","12570","85236","20100","37314","19025","13","045"]` | C05 E=37314 | noncitizen 37314 / 19025 | MATCH |
| 2024 MAX MOE (Newton 13217, noncitizen) | `acs5subject_2024_counties_b1.json`: `["Newton County, Georgia","77179","4033","77014","3272","84474","28259","100278","42836","61750","43021","13","217"]` | C05 M=43021 | noncitizen 61750 / 43021 | MATCH |

Ordinary trace (4b, single era). `acs5subject_2022_counties_b1.json` Gwinnett: `["Gwinnett County, Georgia","82296","1577","88544","2043","72229","1858","81939","3797","61456","3263","13","135"]`. Gold 2022/13135: all 82296/1577, native 88544/2043, foreign_born 72229/1858, naturalized 81939/3797, noncitizen 61456/3263. MATCH.

**4c Sentinel year-attribution.** N/A. The only year literals in transform.py are in prose and docstrings (grep `20[0-2][0-9]`). `year` comes from the pinned `_acs.VINTAGES` loop via `pl.lit(vintage)`, never from a bronze string. The manifest's `files_processed` pairs each `acs5subject_{v}_*` file with year `v`.

**4d Aggregate-row reconciliation.** The state row comes from bronze and none is derived. Medians cannot be summed, so the feasibility screen for this topic is pooled-median bracketing within each geography. Manifest note `pooled_median_bracketing`: 118 groups, `all_outside_native_foreign_born: 0`, `foreign_born_outside_naturalized_noncitizen: 0`. The same checks are enforced as contract quality SQL (passing). The 2024 state `all` median (77,353) also lies inside the published county `all` range [53,625, 143,784]. No provable or systematic violation. PASS.

**4e Dedup tie-break.** N/A. One pinned pull per (vintage, level) means there are no overlap years. `assert_no_natural_key_collisions` runs before `deduplicate_by_levels`, and the full reconciliation shows no row lost or duplicated.

**4f Suppression semantics.**
- **Annotation sentinel.** Bronze `acs5subject_2020_counties_b1.json` Coweta: `["Coweta County, Georgia","79795","2303","80036","2726","78456","5454","80390","7997","-666666666","-222222222","13","077"]`. Gold 2020/13077 noncitizen = NULL / NULL (the other four statuses 79795/2303, 80036/2726, 78456/5454, 80390/7997 are served). This is the only sentinel in the 10 files; my scan found no other value <= -222222222 in any published row.
- **Unpublished (JSON null).** Bronze `acs5subject_2024_counties_b1.json` Appling: `["Appling County, Georgia",null,null,null,null,null,null,null,null,null,null,"13","001"]`. Gold has 0 rows for 13001 in any year (dropped, as documented).
- **Jam values and -333333333.** None occur. The served profile shows `jam_value_rows: 0` and `moe_null_beside_median_rows: 0`.

## Validation Cross-Read

- **Validation summary.** `_validation.json`: `passed: true`, 22 pass / 0 fail / 0 warning. `contract_parquet_schema` (10 files), `contract_quality_sql` (12 checks), `grain_uniqueness`, and `foreign_keys` all pass. The FK details: `county_fips -> counties: all 25 keys resolve`, with no populated district/tract keys. `null_rate_spikes`: pass.
- **schema_hash.** `4dccf9564728b0913a93a06945b6390880b9b13107a516d0be48e091a90b7750`.
- **§4b masking audit.**
  - `_acs.null_sentinels`: 2 events recorded in `masked_values`, `S0501_C05_101E` count 1 and `S0501_C05_101M` count 1, both years [2020]. The count matches my scan: exactly one sentinel pair. The handling is documented in both columns' `null_meaning` (Coweta 2020 named). A range guard keeps the mask enforceable at rest: `median_household_income_within_censoring_window` and `median_household_income_moe_non_negative`. PASS.
  - `_null_impossible_values`: zero hits, so no manifest event; an absent section means zero. The behaviour is documented in the `median_household_income` description ("A value outside that window is impossible and would be NULLed and recorded as a mask (none in 2020-2024)"), and the censoring-window check is the range guard. PASS.
- **§15b coverage judgment.** The authored checks cover every real cross-column invariant of this topic:
  - both hierarchy levels, as pooled-median bracketing (the only valid hierarchy check for medians);
  - the co-null rule in both directions (`moe_null_when_median_null` and `moe_null_iff_jam_value`);
  - the censoring window and a non-negative MOE;
  - the five-rows-per-geography shape with a non-null `all`;
  - one state row per year;
  - the always-NULL district and tract columns.

  No partition or `moe_sum` check applies, because medians are never summed. No missing invariant. PASS.
- **v1 parity (verbatim).**
  ```
  entry present: False
  DIFFERS from v1
    v1:  None
    now: 07cd6170d5d1b8d4a6b70387495a335658c966afea6134e795923d30b8f300db
  ```
  The key has no baseline entry because the baseline predates the census domain, so the verdict is **N/A — no v1 baseline**, not a real DIFFERS.

## Cross-Era Consistency

- **Single era** (vintages 2020-2024, row `_101` pinned per vintage). I confirmed the labels for all five vintages against the Census metadata; C03's spelling changes from "Foreign born" (2020-2022) to "Foreign-born" (2023-2024), which is cosmetic. There are no overlap years.
- **3c cross-year NULL sweep.** No FLAG or INVESTIGATE lines: no metric or categorical is ~100% NULL in any year. `district_code` and `tract_geoid` are 100% NULL by design and were excluded as geography keys.
- **3d year-over-year continuity.** Adjacent-vintage ratios of the state medians:

  | Status | 2021 | 2022 | 2023 | 2024 |
  |---|---|---|---|---|
  | all | 1.062 | 1.097 | 1.046 | 1.036 |
  | native | 1.061 | 1.094 | 1.044 | 1.034 |
  | foreign_born | 1.070 | 1.118 | 1.062 | 1.038 |
  | naturalized | 1.061 | 1.096 | 1.061 | 1.036 |
  | noncitizen | 1.078 | 1.138 | 1.050 | 1.041 |

  There are no >10x jumps and no reverting 1.5-2x level shifts. The median county ratios run 1.015-1.126. The widest single-county move is Coweta naturalized 2021 to 2022 (67,256 ±17,500 to 102,875 ±24,893, ratio 1.53). The two margins overlap, so this is small-sample noise with no reversion pattern, and it is bronze-faithful per the full reconciliation.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` hard-fails on any missing pinned `S0501_C0x_101{E,M}`; only `NAME` and the bare `state` are dropped, both intentionally |
| Era routing | PASS | Single era; the row is pinned per vintage, and I verified the labels for 2020-2024 against the Census `groups/S0501.json` |
| Filter logic logged and justified | PASS | `drop_unpublished` hard-fails on partial-NULL rows (0 found), logs each drop and records it per vintage (682 = 137+139+136+135+135), and asserts one state row |
| Normalization map completeness | PASS | 5/5 column blocks mapped; the module-level asserts tie the map to the downloader's `S0501_COLUMNS` and to the shared vocabulary |
| `strict=False` casts | PASS | The parse-loss guard in `cast_cells` hard-fails if any non-null string fails to parse; my scan confirmed every non-null cell is a numeric string |
| Dedup keys and tie-break | PASS | `DEDUP_KEYS` state [year, citizenship_status], county [year, county_fips, citizenship_status]; the collision guard runs first; the tie-break is moot |
| Year extraction | PASS | `pl.lit(vintage)` from the pinned loop and pinned filename |
| Sentinel/unpublished ordering | PASS | Unpublished cut on RAW cells, then sentinel NULLing, which keeps the Coweta 2020 row and NULLs only its C05 pair (traced above) |
| §4b masks (Step 5b) | PASS | Sentinel masks recorded, documented and range-guarded; the impossible-value helper is documented and guarded, with zero hits |

## Notes

- **schema_hash**: `4dccf9564728b0913a93a06945b6390880b9b13107a516d0be48e091a90b7750`. The gold SHA-256 (approve-topic algorithm) at review time is `07cd6170d5d1b8d4a6b70387495a335658c966afea6134e795923d30b8f300db`.
- **Validation**: 22 pass / 0 fail / 0 warning. `contract_quality_sql` covers 12 checks.
- **Scope**: per Shane's 2026-09-23 decision, the 20 B06011 `acs5_*.json` files were not reviewed as transform inputs. Dropping the JSON-null counties (135-139 per vintage) follows Shane's guidance; the drop is documented first in `limitations`.
- **Non-blocking observations** (not data inaccuracies, so no fix required):
  1. **Manifest `row_counts` mixes units.** `by_year.filtered` and `expansion_factor` (for example 2020: `filtered: 45`, `expansion_factor: 0.71875`) compare geography-row bronze counts with unpivoted gold rows. The authoritative arithmetic is `filtered_explicit` plus `row_flow_by_vintage`, which reconcile exactly (see the table above). This is generic manifest-writer behaviour for unpivoting topics.
  2. **Sentinel masks are keyed by bronze variable id.** `masked_values` uses `S0501_C05_101E` / `S0501_C05_101M` rather than the gold column names, because `null_sentinels` runs before the unpivot. The mapping is unambiguous (C05 is noncitizen; E is the median, M the MOE), and no code consumes `masked_values` by column name (grep: only `src/utils/transformers.py` writes it).
  3. **Internal docstring names the wrong sibling source.** The transform docstring and the bronze doc call the served sibling `median_household_income` topic "S1903-based", but its contract says B19013 / B19013B-I. This is not served text, and the sibling's `all` values equal this topic's C01 exactly (118/118, median and MOE), so it has no data consequence.
  4. **Jam-value wording differs across topics.** This topic describes 2499 as "$2,500 or less (bottom-coded; shown as '2,500-' by the Census)", which matches this topic's bronze doc and the Census display convention. The sibling `median_household_income` contract says "$2,499 or less". No 2499 value occurs in either topic's county/state data here.
  5. **Bracketing is exact only in theory for the Census method.** The pooled-median bracketing checks are exact for medians interpolated on a shared bin grid from the same weighted sample, which is the ACS method, and 0 of 118 groups violate them. If a future vintage ever tripped them, the transform would fail loudly rather than serve bad data.
