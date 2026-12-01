# Data Review: homicide_deaths

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

PASS. I rebuilt all 1,908 gold rows independently from the bronze CSV: `All_Homicide` and `FA_Homicide`, periods 2019–2024, with `1-9` set to NULL, `-999` set to NULL, the interval split, the rate rounded to 0.1 and `rate_m` cast to a boolean. All five value columns match gold cell for cell: 0 mismatches, 0 rows only in gold, 0 rows only in the rebuild. The extreme rows and the prose values (Terrell 2023, Bibb 2022, Fulton 2022 and 2024, the 18 `-999` rows) trace to quoted bronze lines. v1 parity: N/A, since health has no v1 baseline. One finding is load-bearing, and the transform handles it correctly. In Terrell County 2023, the modeled firearm rate (47.0) is above the modeled all-homicide rate (45.5). The two come from separate CDC model fits, the firearm figure lies inside the all-homicide credible interval (21.0–98.8), and the run pins the case and documents it in `limitations`. Observed firearm rates never exceed observed all-homicide rates.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| method | 2 | All_Homicide, FA_Homicide | 0 | PASS |
| rate_modeled | 2 | `0.000000000000000`, `1.000000000000000` | 0 | PASS |

**method** (`map_used` from `intent`; metadata: "Indicator of interest (All_Homicide, All_Suicide, Drug_OD, FA_Deaths, FA_Homicide, FA_Suicide)"):

| bronze → gold | correct? |
|---------------|----------|
| `All_Homicide` → `all` | Yes. Every homicide, the total. Each published firearm count is ≤ the all count, no firearm count ≥10 sits beside a withheld all count, and an all count of 0 always means firearm 0 (0 violations each). |
| `FA_Homicide` → `firearm` | Yes. Firearm homicides, a subset of `all`. Bronze cross-check: FA_Homicide ≤ FA_Deaths, and FA_Homicide + FA_Suicide ≤ FA_Deaths, wherever all are published (0 violations). |

**rate_modeled** (metadata: "Flag if rate is modeled"):

| bronze → gold | correct? |
|---------------|----------|
| `0.000000000000000` → `false` | Yes. Always with a count of 0 or ≥10 and no interval (bronze pattern; contract check `count_withheld_exactly_when_rate_modeled` passes). |
| `1.000000000000000` → `true` | Yes. Always with `1-9` and an interval, or `-999` (e.g. Terrell 2023 below). |

- 2a: the structure doc lists six intents. This topic's two are both in `bronze_values_seen`. The other four leave as `intent_of_another_miov_topic` (4,452 = 4 × 1,113).
- 2c: `gold_values_produced` is [`all`, `firearm`], which equals the contract `enum`.
- 2d: `unmapped_count` is 0 for both columns.
- 2e (Asian/PI): N/A, no demographic column. The script printed `SKIP: no demographic column`.
- 2f (mutual exclusivity): N/A, no demographic column. `method` is a total plus one subset, declared `non_additive` for `num_deaths`.

**Row-count reconciliation** (manifest `row_counts`):

| year | bronze (all intents) | filtered | gold | note |
|------|------|------|------|------|
| 2019–2024 (each) | 954 | 636 | 318 | 636 = 4 other intents × 159; 318 = 159 counties × 2 methods |
| 2026 | 954 | 954 | 0 | TTM rows of all six intents, filed under the window's end year: 636 other-intent + 318 homicide (`trailing_12_months_provisional_not_served`) |
| **total** | 6,678 | 4,770 | 1,908 | 6,678 − 4,770 = 1,908 |

The expansion factor is 0.333 in every calendar year, the same in all six. Parquet row sum is 1,908, which equals `total_gold` (3b). `read_loss` is absent, so there were 0 events.

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| geoid | county_fips | MAPPED (all 159 resolve to the counties dimension) |
| name | (counties dimension `county_name`) | CORRECTLY EXCLUDED (dimension attribute) |
| st_geoid, st_name | — | CORRECTLY EXCLUDED (constant `13` / `Georgia`, checked on read) |
| intent | method | MAPPED |
| period | year | MAPPED (calendar years; TTM filtered) |
| count_sup | num_deaths | MAPPED (`1-9` → NULL) |
| rate | death_rate_per_100k | MAPPED (`-999` → NULL; key metric) |
| rate_m | rate_modeled | MAPPED (boolean, outside the grain) |
| rate_m_ci | death_rate_per_100k_ci_lower / _ci_upper | MAPPED (split; `-999` → NULL) |
| data_as_of | — | CORRECTLY EXCLUDED (provenance; manifest `snapshot.data_as_of_by_period`) |
| ttm_date_range | — | CORRECTLY EXCLUDED (TTM not served; the window is named in `year` and `limitations`) |
| — | tract_geoid | Domain key shape, always NULL (`county_rows_only` check) |

No gold column lacks a bronze source. The exact-header guard (`_check_snapshot_shape`) stops the run on any renamed or added column.

**Contract prose fidelity**: no contradictions with the structure doc or the metadata JSON.
- Years 2019–2024 and the TTM window "June 2025 to May 2026" (homicide intents) match.
- The suppression scheme (`1-9`, `-999` in rate and interval together) matches.
- "Crude" rates match.
- "By county of residence" matches the metadata: "death counts and death rates ... by county of residence".
- "Borrows strength from neighboring counties" matches the metadata: "taking into account information from neighboring areas".
- "61% of rows have 1 to 9 deaths (18 of them with no rate at all)" matches gold: 1,160 / 1,908 = 60.8%, and 18.
- The prose values were verified in bronze: Terrell, Bibb and Fulton (below).

## Value-Level Spot Checks

Independent full rebuild (scratch script, not the transform's code): 1,908 expected rows joined to gold on (year, county_fips, method), giving 1,908 matched, 0 gold-only and 0 expected-only. Mismatches: `death_rate_per_100k` 0, `_ci_lower` 0, `_ci_upper` 0, `num_deaths` 0, `rate_modeled` 0.

**Extreme rows (4a):**

| trace | bronze line (miov_county_psx4-wq38_2026-10-24.csv) | gold | verdict |
|-------|------|------|------|
| Global max rate and max CI bounds (Terrell 13273, 2023, firearm) | `"13273","Terrell County",...,"FA_Homicide","2023","1-9","47.00000000000000","1.000000000000000","21.3-103.7",...` | 47.0, 21.3, 103.7, num_deaths NULL, modeled true | MATCH |
| Its all-homicide row | `...,"All_Homicide","2023","1-9","45.50000000000000","1.000000000000000","21.0-98.8",...` | 45.5, 21.0, 98.8, NULL, true | MATCH (firearm 47.0 > all 45.5, inside 21.0–98.8: decision 7) |
| Highest observed rate (Bibb 13021, 2022, all) | `"13021","Bibb County",...,"All_Homicide","2022","59","37.80000000000000","0.000000000000000",,...` | 37.8, CI NULL, 59, false | MATCH |
| Max count (Fulton 13121, 2022, all) | `...,"All_Homicide","2022","205","19.10000000000000","0.000000000000000",,...` | 19.1, 205, false | MATCH |
| Fulton 2024 (prose pin) | `...,"All_Homicide","2024","181","16.80000000000000",...` / `"FA_Homicide","2024","148","13.70000000000000",...` | all 16.8 / 181; firearm 13.7 / 148 | MATCH |
| Min positive rate (Cherokee 13057, 2020, firearm) | `...,"FA_Homicide","2020","1-9","1.300000000000000","1.000000000000000","0.6-3.0",...` | 1.3, 0.6, 3.0, NULL, true | MATCH |
| Min CI lower (Forsyth 13117, 2020, firearm) | `...,"FA_Homicide","2020","1-9","1.300000000000000","1.000000000000000","0.5-3.0",...` | 1.3, 0.5, 3.0 | MATCH |
| Min published positive count (Clarke 13059, 2019, all) | `...,"All_Homicide","2019","10","7.800000000000000","0.000000000000000",,...`; firearm `"1-9","6.300000000000000","1.000000000000000","3.4-11.6"` | all 7.8 / 10 / false; firearm 6.3 / 3.4–11.6 / NULL / true | MATCH |
| Min rate 0 (Appling 13001, 2019/2024) | `"13001","Appling County",...,"All_Homicide","2019","0","0.000000000000000","0.000000000000000",,...` | 0.0, 0, false, CI NULL | MATCH |

**Ordinary entity (4b; one era)**: Chatham 13051.
- 2019 bronze: `"All_Homicide","2019","32","11.10000000000000","0.000000000000000",,` and `"FA_Homicide","2019","25","8.600000000000000",...`. Gold: `2019,13051,,all,11.1,,,32,false` and `firearm,8.6,,,25,false`. MATCH.
- 2022 bronze: `"All_Homicide","2022","45","14.90000000000000"`; `"FA_Homicide","2022","42","14.00000000000000"`. Gold: 14.9 / 45 and 14.0 / 42. MATCH.

**Float noise**: bronze Harris 2019 `"9.199999999999999"` and `"8.300000000000001"` become 9.2 and 8.3. Manifest `rate_float_noise_rounded.rows` is 0, as expected.

**4c Sentinel year-attribution**: N/A. Every year literal in transform.py is a prose pin (`FULTON_2024`, `HIGHEST_RATE`, ...); no year is parsed from a string. `year` comes from `period` (`_miov._add_years`). The full rebuild confirms gold `year` equals bronze `period` on all 1,908 rows. TTM rows take the window's end year (2026) only on the manifest's filtered count.

**4d Aggregate reconciliation**: N/A for derived rows. There is no state row: the county file has none, and the transform derives none. Feasibility screens instead:
- Firearm (child) vs all (parent): 0 rows where the published firearm count is above the all count, 0 where firearm is ≥10 and all is withheld, and 0 where all is 0 and firearm is not 0. The observed-rate ordering has 0 violations (`observed_firearm_rate_within_all_rate` passes).
- Against OASIS Georgia "Assault (Homicide)" totals 2019–2024 (839, 1,091, 1,200, 1,227, 1,058, 991; `dtt_mortality/*/mortality_*_garank_c*_none.json.gz`), every year is feasible. The MIOV published sum plus withheld × 1 to × 9 spans [690, 1,474], [885, 1,669], [1,025, 1,825], [1,018, 1,858], [895, 1,663], [797, 1,605].

**4e Dedup tie-break**: N/A. There is one snapshot, and `_check_snapshot_shape` stops on any repeated (geoid, intent, period).

**4f Suppression semantics**:
- `1-9`: Terrell 2023 traces to `num_deaths` NULL and `rate_modeled` true.
- `-999`: Effingham 13103 2019, bronze `"All_Homicide","2019","1-9","-999.0000000000000","1.000000000000000","-999"` (and the FA row the same). Gold has rate, ci_lower and ci_upper all NULL, count NULL and modeled true. Harris 13145 2022 is the same on both methods.
- No interval on observed rates: Bibb and Fulton trace to CI NULL.
- Gold's 18 NULL-rate rows (11 all, 7 firearm) equal bronze's 25 homicide `-999` rows minus the 7 on TTM.

## Validation Cross-Read

- `_validation.json`: passed, 20 pass / 0 fail / 0 warning (2026-10-28T09:43:16Z, after the manifest's 09:42:37Z; transform mtime 09:42:20Z, so FRESH). `contract_parquet_schema`, `contract_quality_sql` (16/16), `grain_uniqueness` and `foreign_keys` (county_fips: all 159 resolve; tract_geoid: none populated) all pass.
- Bronze freshness gate: `PASS: all 2 bronze file checksums match; no unanalyzed files`.
- `schema_hash`: `7b61e1b6a35b9331c12f31d0044ec02f4c0591bab9695378f9f8a62a2a8b34f0`. This is the same as `suicide_deaths`, as expected for an identical schema shape.
- **§4b masking audit**: there are no `_null_*` helpers and no `masked_values` section, so no masks. That is correct: counts are 0 or 10–205 and rates 0–47.0, and every modeled rate lies inside its interval. Nothing is impossible on its scale. The NULLs come only from source markers, counted per intent and year in the manifest's `source_nulls`; they match gold (1-9: 598 all / 562 firearm; -999: 11 / 7).
- **§15b coverage**: the 16 checks cover the topic's real invariants:
  - the rate lies inside its interval;
  - the count is withheld exactly when the rate is modeled;
  - an interval appears exactly on published modeled rates;
  - a published count is 0 or ≥10;
  - the rate is 0 exactly when the count is 0;
  - the full 318-row grid appears every year;
  - the year floor and county-only rows hold;
  - the subset count relations and the observed-rate ordering hold.

  I found no missing invariant. Modeled-rate ordering is correctly not asserted (Terrell 2023).
- **v1 parity** (verbatim): `entry present: False` / `DIFFERS from v1 / v1: None / now: c001ee42ee138e567dd6d55c428f4d4f391ce03e17c6c9c35f4183fae9cd5b37`. N/A: no v1 baseline for health.

## Cross-Era Consistency

- There is one era and one snapshot, so no years overlap.
- 3c cross-year NULL sweep: no FLAG or INVESTIGATE lines. The CI columns are 34–44% NULL every year (observed rates have no interval), and `num_deaths` 57–66% (the `1-9` share), with no year standing out.
- 3d year over year, mean rate (all): 2019 5.7, 2020 7.66, 2021 8.57, 2022 9.26, 2023 7.68, 2024 7.38. Firearm: 4.34, 6.01, 6.65, 7.32, 5.91, 5.53.
- The published-count sum for the 15 counties published in every year: 552, 712, 793, 773, 673, 652.
- There are no >10× jumps and no one-year shift that reverts the next year. The 2020–2022 rise and the 2023–2024 decline match OASIS's Georgia assault totals above.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | Exact-header guard; all 12 bronze columns accounted for. |
| Era routing | N/A | One layout (`miov_county_snapshot`). |
| Filter logic logged + justified | PASS | Two reasons on the manifest (4,452 other intents; 318 TTM), each with a per-year count. |
| Normalization map completeness | PASS | `METHOD_MAP` covers both homicide intents; `replace_strict`; unknown intents stop the run on read. |
| `strict=False` casts | PASS | `period` → Int32 (non-strict) is followed by a hard stop on a NULL year. The CI regex extract is guarded by "neither 'lo-hi' nor -999". Rate and flag are cast strictly, and count only after a digits check. |
| Dedup keys + tie-break | PASS | A no-op by construction (duplicate guard on read, `assert_no_natural_key_collisions`); `sort_col` is the key metric. |
| Year extraction | PASS | From `period`. Verified on all rows. |
| §4b masks (5b) | PASS | None needed; source-marker NULLs recorded in `source_nulls`. |
| Modeled firearm > all (decision 7) | PASS | One case (Terrell 2023), pinned in `FIREARM_ABOVE_ALL` (a re-pull that changes it stops the run) and stated in `limitations`. Not a §4b candidate: separate model fits, and the firearm figure lies inside the all-homicide interval. |

## Notes

- **Consistent with the siblings and domain conventions.** The suicide review's Fix 1 is already applied here: `limitations` says "this county dataset has no Georgia row ... CDC publishes Georgia's totals in its separate MIOV state dataset, data.cdc.gov fpsi-y8tj". TTM not served and no state row match `src/etl/health/CLAUDE.md` ("Injury deaths (CDC MIOV)"), so I don't raise them again.
- **Inherited source quirk, faithfully reproduced:**
  - In 9 county-years the all-homicide rate is `-999` (NULL) while the firearm rate is published. Example: Jefferson 13163 2021, bronze `"All_Homicide","2021","1-9","-999.0000000000000",...,"-999"` beside `"FA_Homicide","2021","1-9","8.600000000000000",...,"3.1-23.7"`.
  - In 5 county-years it is the reverse: 2023 13321 and 2024 13009, 13033, 13103, 13275.
  - `null_meaning` covers it.
- **Highest-rate prose.** The key metric's description names the highest value as the firearm estimate (47.0, "firearm homicides"). That is accurate. The highest all-method rate is 45.5 for the same county-year, which is what a `method='all'` query returns. Optional polish: name 45.5 too. It is not a contradiction.
- **OASIS cross-check** (`Assault (Homicide)`, OASIS DTT GA-rankable list) on the 356 published MIOV county-years 2019–2024: 278 agree exactly, 38 MIOV higher, 40 MIOV lower. Examples: Fulton 2019 145 vs 130 and 2024 181 vs 175; DeKalb 2022 154 vs 167; Clayton 2019 38 vs 44. The gaps run both ways, so they look like differences in how each source processes records, not intent. This supports `limitations`' "compare places within one source only". 233 of the 241 MIOV zeros are 0 in OASIS too.
- **Unverified "95%".** The metadata JSON calls `rate_m_ci` only "Credible interval for rate if rate is modeled". The 95% level comes from catalog F1 (`docs/health-data-sources.md`: "with a 95% credible interval"), not from the bronze files. The same holds for the sibling topics.
- `update_frequency: annual`, against the metadata's "Monthly": monthly applies to the TTM rows not served here. Calendar-year rows change once a year. This is consistent with `suicide_deaths` and `overdose_deaths`.
- Docstring bronze facts re-verified on gold:
  - 1,160 `1-9` rows (598 all, 562 firearm; 85–106 per intent-year);
  - 18 `-999` rows (11 / 7);
  - 537 zeros (241 / 296);
  - counts 10–205;
  - 8 county-years where every published homicide was by firearm.
