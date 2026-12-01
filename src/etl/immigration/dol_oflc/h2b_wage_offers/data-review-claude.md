# Data Review: h2b_wage_offers

**Date**: 2026-09-26
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are right. An independent re-read of the seven bronze workbooks (a separate fastexcel projection, a Georgia filter and a from-scratch position-weighted average) reproduces **all 49 state rows and all 1,113 county rows** to the cent: every `avg_hourly_wage_offer`, `num_positions_with_wage` and `num_applications_with_wage`. The only county differences from a naive DOL-county placement are the 68 address overrides and the 3 ZIP-recovered blank counties that `h2b_certifications` documents. Positions averaged plus positions excluded equal the sibling's gold `num_positions_certified` in every (year, county) cell (difference Σ = 209 = the other-unit positions exactly).

There are two required fixes, neither a value error:
- a LOW prose-scope issue: the `county_fips` description quotes the sibling's all-status placement counts;
- a MEDIUM §15b gap: no invariant ties county wages to the state wage.

One judgment item: the partial-year FY2026 average runs high because of the season, by an amount that can be measured. v1 parity: N/A (no v1 baseline for immigration).

## Manifest Verification

Preconditions: transform mtime 2026-09-26T03:49:36Z ≤ manifest `generated_at` 03:50:21Z ≤ `_validation.json` 03:55:38Z → FRESH. `passed: true` (22 pass / 0 fail / 0 warning). No `read_loss` section, so 0 events. `scripts/check_bronze_freshness.py immigration dol_oflc h2b_wage_offers` → `PASS: all 9 bronze file checksums match; no unanalyzed files`.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| soc_occupation | 137 | 137 | 0 | PASS |

The sibling's `case_status` / `cap_status` / `nature_of_need` records are correctly moved to the note `sibling_categoricals_not_published` (`demote_unpublished_categoricals`). They are not gold columns here. `case_status` is used only as the certified filter (via `_certified > 0`).

**soc_occupation, full map review.**

The five named entries are semantically correct against SOC 2018:

| Bronze code | Gold value | Correct? |
|---|---|---|
| `37-3011.00` | `landscaping_groundskeeping_workers` (Landscaping and Groundskeeping Workers) | Yes |
| `45-4011.00` | `forest_conservation_workers` (Forest and Conservation Workers) | Yes |
| `51-3022.00` | `meat_poultry_fish_cutters_trimmers` (Meat, Poultry, and Fish Cutters and Trimmers) | Yes |
| `37-2012.00` | `maids_housekeeping_cleaners` (Maids and Housekeeping Cleaners) | Yes |
| `53-7064.00` | `hand_packers_packagers` (Packers and Packagers, Hand) | Yes |

All other 132 codes map to `other`. I checked the list for near-misses of the five and found none mis-routed:
- No variant spelling of a named code exists (`37-3011`, `45-4011` and so on appear only with `.00`).
- Neighbouring codes correctly go to `other`: `37-3012` Pesticide Handlers, `37-3013` Tree Trimmers, `37-1012` landscaping supervisors, `37-2011` Janitors, `51-3021` Butchers, `51-3092` Food Batchmakers, `53-7061/7062/7065`, `45-2091/2092.xx` (farmworkers).
- Repairs: `4 7-2061.00` → 47-2061 (`other`). The bare major group `23` → `other`.
- Non-`.00` forms that normalize and route to `other`: `35-2014`, `47-2061`, `47-2111`, `47-3000`.

2c: `gold_values_produced` plus the synthetic total `all` equals the contract enum (7 values). 2d: unmapped 0.

**2e Asian/PI conflation: N/A.** There is no `demographic` column; the validator reports `No demographic column (skipped)`. **2f mutual exclusivity: N/A** for the same reason.

**Row-count reconciliation** (bronze = national workbook rows; gold = 7 state rows plus 159 county rows = 166 a year):

| FY | Bronze | Outside GA | GA rows | No certified position | Other pay unit | Apps averaged | Gold rows |
|---|---|---|---|---|---|---|---|
| 2020 | 9,401 | 9,241 | 160 | 20 | 5 | 135 | 166 |
| 2021 | 9,798 | 9,626 | 172 | 29 | 0 | 143 | 166 |
| 2022 | 14,401 | 14,102 | 299 | 67 | 0 | 232 | 166 |
| 2023 | 15,501 | 15,206 | 295 | 78 | 1 | 216 | 166 |
| 2024 | 17,674 | 17,336 | 338 | 90 | 1 | 247 | 166 |
| 2025 | 17,553 | 17,223 | 330 | 87 | 2 | 241 | 166 |
| 2026 | 17,075 | 16,747 | 328 | 91 | 0 | 237 | 166 |

My independent read gives the same counts:
- National rows equal the declared sheet heights.
- `WORKSITE_STATE` in any Georgia spelling equals exact `GA` in every file (160 / 172 / 299 / 295 / 338 / 330 / 328).
- The manifest's `filtered_explicit_by_reason` agrees: outside GA 99,481; no certified position 462; other unit 9; total 99,952.
- Parquet rows: 1,162 in 14 files, equal to manifest `total_gold`.

The `filtered` vs `filtered_explicit` gap is the aggregation, not a loss. The topic aggregates applications into a fixed grid, so expansion factors (~0.01) are not meaningful.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (sibling fiscal year, from filename, asserted on `DECISION_DATE`) | `year` | MAPPED |
| (sibling county placement: `WORKSITE_COUNTY` + address/ZIP rules) | `county_fips` | MAPPED |
| `SOC_CODE` (via the sibling map) | `soc_occupation` | MAPPED |
| `BASIC_WAGE_RATE_FROM` where `PER = 'Hour'` | `avg_hourly_wage_offer` | MAPPED |
| `TOTAL_WORKERS_CERTIFIED` (Σ over averaged apps) | `num_positions_with_wage` | MAPPED |
| `CASE_NUMBER` (distinct count) | `num_applications_with_wage` | MAPPED |
| `BASIC_WAGE_RATE_TO` | none | CORRECTLY EXCLUDED (read only for the range caveat) |
| `PER` | none | CORRECTLY EXCLUDED (filter only) |
| `OVERTIME_RATE_*`, `ADDITIONAL_WAGE_CONDITIONS`, `DEDUCTIONS_FROM_PAY`, all others | none | CORRECTLY EXCLUDED (not projected) |

Nothing is fabricated: every gold column traces to bronze. The wage columns are required, not optional, in `READ_COLUMNS`, so a renamed wage header would raise `MissingColumnError` instead of reading as NULL.

**Contract prose fidelity.** I checked the served prose against the bronze docs and my own measurements, and all of the following match:
- Year range and FY2026 Q3 partial window (decisions through 2026-06-30; the earliest Georgia decision in my read is 2025-11-04).
- No suppression.
- Unit exclusions (9 applications, 209 positions; 4 genuine weekly at $342.00–$393.20 with 105 positions; 5 hourly slips at $8.50–$18.33 with 104 positions).
- "34% of the averaged positions … were offered a range" (my measure: 12,963 / 37,661 = 0.3442).
- The range bottoms and tops quoted: landscaping $15.54–$20.62 and forestry $11.51–$25.06, both reproduced.
- Returned-certification positions per year (all 75 returned apps are hourly, so the figures apply to this table as stated).
- "Every application has a county": the sibling's two unplaceable FY2022 applications are both `denied` with 0 certified, so neither is in this table.

The one scope mismatch is in `county_fips` (Fix 1).

## Value-Level Spot Checks

Extreme rows first. Bronze values are quoted from my independent Georgia extract; "placed" is the sibling's county.

1. **Global max `avg_hourly_wage_offer` = 27.92** (FY2022, county 13123 Gilmer, N = 2, apps = 1).
   - Bronze: `H-2B_Disclosure_Data_FY2022_Q4.xlsx`, `H-400-22188-337095`, `Determination Issued - Certification`, `WORKSITE_COUNTY = GILMER`, Ellijay, `SOC_CODE = 53-3032.00` "Truck Driver", `TOTAL_WORKERS_CERTIFIED = 2`, `BASIC_WAGE_RATE_FROM = 27.92`, `TO = 27.92`, `PER = Hour`.
   - Expected 27.92 × 2 / 2 = 27.92. **MATCH.**
2. **Global min = 8.63** (FY2021, county 13027 Brooks, N = 55, apps = 1).
   - Bronze: `H-400-20277-856806`, Certification, `BROOKS`, Quitman, `39-3091.00` "Amusement & Recreation Attendant - Traveling …", certified 55, `FROM = 8.63`, `TO = 12.2`, `Hour`.
   - **MATCH.** This is the bottom of a range (the documented understatement).
3. **Individual-offer extremes** match the manifest's `kept_wage_range`:
   - Max: `H-400-22001-798160` (FY2022, Cobb, `41-1012.00` "Sales Rep Trainer/Supervisor", 6 positions, `FROM = 37.99`, `TO` blank, `Hour`).
   - Min: `H-400-22278-512651` (FY2023, Brooks, `39-3091.00`, 55 positions, `FROM = 8.59`, `TO = 12.14`, `Hour`).
   - Both lie inside [$7.25, $100], so none needs a mask.
4. **State min 9.97** (FY2022 `forest_conservation_workers`, N 897 / 15 apps). Independent average = 9.974916 → 9.97. **MATCH.**
   - Low forestry bottoms come from tree-planter ranges, for example `H-400-21274-620375`: `45-4011.00` "Tree Planters", 35 positions, `FROM = 8.8`, `TO = 22.25`, `Hour`.
5. **State max 18.12** (FY2026 landscaping, N 4,034 / 123 apps). Independent 18.118275 → 18.12. **MATCH.**
6. **Max count** `num_positions_with_wage` = 6,270 (FY2025 state `all`). Independent Σ = 6,270 over 241 distinct `CASE_NUMBER`s; average 16.764029 → 16.76. **MATCH.**
7. **Zero cells.**
   - FY2020 `hand_packers_packagers`: bronze FY2020 has no `53-7064` row at all.
   - FY2026 `meat_poultry_fish_cutters_trimmers`: the only `51-3022` row is `H-400-26112-824187`, `Determination Issued - Denied`, `TOTAL_WORKERS_CERTIFIED` blank, `PER = Piece Rate`.
   - Gold shows N = 0, apps = 0 and a NULL wage in both. **MATCH.**
8. **ZIP-recovered blank counties** (FY2025, `WORKSITE_COUNTY` blank):

   | Case | Worksite | Placed county | Positions | `FROM` |
   |---|---|---|---|---|
   | `H-400-25233-257953` | Colquitt 39837 | 13201 Miller | 30 | 17.53 |
   | `H-400-25233-257856` | Poulan 31781 | 13321 Worth | 8 | 18.19 |
   | `H-400-25184-149310` | Homerville 31634 | 13065 Clinch | 10 | 19.13 |

   - Gold Miller = 17.53 (N 30) and Worth = 18.19 (N 8).
   - Gold Clinch = 14.73 (N 70, 2 apps) = (60 × 14 [`H-400-24365-576433`, `CLINCH`, `FROM = 14`] + 10 × 19.13) / 70 = 14.733. **MATCH.**

**Ordinary traces, one per era.**
- **Era 1** (FY2022, Glynn 13127): 11 apps, for example `H-400-22003-802284` `37-2012.00` 79 positions at 14 and `H-400-22003-802302` `35-3031.00` 74 positions at 9.65. Recomputed 12.6576 / 244 / 11; gold 12.66 / 244 / 11. **MATCH.**
- **Era 2** (FY2024, Glynn): 15 apps, for example `H-400-24002-605586` `37-2012.00` 67 positions at 15 (TO 22.5). Recomputed 14.5745 / 240 / 15; gold 14.57 / 240 / 15. **MATCH.**
- **Era 3** (FY2025, Hall 13139): 12 apps, for example `H-400-25185-154055` `51-3022.00` 150 positions at 17.03. Recomputed 17.6575 / 384 / 12; gold 17.66 / 384 / 12. **MATCH.**
  - One app, `H-400-24336-508308`, is Dahlonega 30533 with DOL county `HALL`. It is correctly kept in Hall: the Census geocoder bronze row puts `6882 OLD WHELCHEL ROAD|DAHLONEGA|30533` in state 13, county 139.
- **Era 4** (FY2026, Glynn): 22 apps; `WORKSITE_COUNTY` reads `GLYNN COUNTY` (the Q3 suffix) and resolves correctly. Recomputed 16.2291 / 267 / 22; gold 16.23 / 267 / 22. **MATCH.**

**Full-table reconciliation.**
- State: 49/49 rows match (|Δwage| = 0 after rounding; N and apps exact).
- County: 1,113/1,113 rows match once my DOL-county plus address-override placement adds the 3 ZIP recoveries above.

**4c Sentinel year-attribution: N/A.** No year-bearing string is parsed in this transform; the only literals are pins and prose. `year` comes from the sibling's filename token, asserted against `DECISION_DATE`. Independently, 0 Georgia rows in any file have a decision date outside that file's fiscal-year window. Georgia windows run 2019-10-07 to 2020-09-30 for FY2020 and 2025-11-04 to 2026-06-26 for FY2026.

**4d Aggregate reconciliation.** Every aggregate is derived.
- The occupation parts sum to `all` in N and apps, and the `all` wage equals the position-weighted parts to within 1 cent (contract checks, passing).
- County N plus unplaced (0) equals state N (contract check, passing).
- County wages against the state wage are not in the contract (Fix 2), but they hold today. Per year, |state `all` − Σ(county avg × N)/ΣN| is 0.0017, 0.0033, 0.0031, 0.0005, 0.0025, 0.0052 and 0.0005 (FY2020–FY2026).
- No `.mean()` of averages is used: `wage_aggs` takes `mean()` over the position-expanded rows, which is correctly position-weighted.

**4e Dedup tie-break: N/A.** There is one workbook per fiscal year. Independently, Georgia has 0 duplicate `CASE_NUMBER`s within a fiscal year and 0 cases appearing in more than one fiscal year.

**4f Suppression: N/A.** The topic is disclosure-exempt (`exempt_topics` includes `h2b_wage_offers`). Every certified hourly `BASIC_WAGE_RATE_FROM` is a plain number: 0 strings with `$`, `,`, text, or more than 2 decimals, and 0 NULL.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (14/14), `grain_uniqueness`, `foreign_keys` (`county_fips -> counties: all 159 keys resolve`) and `geography_nulling` all pass.
- `schema_hash`: `8b5afc879434274beaea3d7b1593c89f65726a21d0c5af1f8af62c1ce270a009`.
- **§4b masking audit.** There is no `_null_*` helper. The §4b rule is an exclusion (an hourly offer below $7.25), implemented in `_wage_shared.select_wage_applications`:
  - It is pinned per year in `EXPECTED_EXCLUDED` as 0 masked everywhere, and hard-fails on drift.
  - It is recorded on the manifest (`wage_selection.masks`: 0; `masked_rows`: []). No `masked_values` section exists, which is consistent with zero events.
  - It is documented in `limitations` ("would be excluded as impossible; none exists").
  - It is guarded by `wage_within_plausible_range` [7.25, 100].
  - The other-unit exclusion is recorded (`record_filtered`, 9 rows) and pinned. Audit PASS.
- **§15b coverage.** Present: complete grids, county rows `all`, no year gaps, counts never NULL, wage NULL iff N = 0 with 1 ≤ apps ≤ N, plausible wage range, occupation N/apps partition, `all` wage consistent with the parts, county N/apps reconciled to state, and the Georgia row pinned.
  - Missing: the county-to-state consistency of the key metric (Fix 2).
  - The cross-topic identity (N + excluded = `h2b_certifications` positions certified) cannot be contract SQL, but it is asserted in-run (`reconcile_to_sibling`, `assert_state_pins`). I also confirmed it independently at county grain against the sibling's gold.
- **v1 parity** (the Step 5d script's lookup): `v1 entry: None`; `immigration keys in baseline: []`. Result: **N/A — no v1 baseline**.

## Cross-Era Consistency

- **Overlap years:** none. There is one file per fiscal year; the eras are header layouts (FY2020–FY2023, FY2024, FY2025, FY2026 Q3). The wage fields carry the same names in every era, and `PER` shows the same vocabulary in each file.
- **Cross-year NULL sweep (3c):** no column flagged. The wage NULL rate is 58–73% per year (sparse county grid), never ≥ 95%.
- **Year-over-year level (3d).**
  - State `all` averages: $13.05 → 13.29 → 13.85 → 14.85 → 15.59 → 16.76 → 17.82. These are smooth steps of +$0.24 to +$1.17 with no >10x jump and no revert.
  - N: 3,843 / 3,745 / 5,870 / 5,684 / 6,256 / 6,270 / 5,993. The FY2021→FY2022 ×1.57 step is sustained, not reverting, and mirrors the sibling's certified totals, which are pinned to DOL's national PDFs.
  - The occupation-level FY2025→FY2026 jump in forestry ($14.16 → $17.36, N 673 → 108) is partial-year composition: Georgia forestry certifications cluster in July–September (FY2025: 449 in 2025-08 and 106 in 2025-09), which lies outside the Q3 file. See Judgment Call 1.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `prepare_applications` returns an explicit select. The wage columns are required in `READ_COLUMNS`, so a missing header raises. |
| Era routing | PASS | The wage fields share names across all 4 eras. Era detection and cap-column routing are the sibling's and are asserted. |
| Filter logic logged + justified | PASS | No certified position: 462. Other pay unit: 9 (pinned). §4b: 0 (pinned). All three are in `filtered_explicit_by_reason`. |
| Normalization map completeness | PASS | `soc_occupation` is 137/137. `PER` in Georgia bronze is `Hour` / `Week` / `Bi-Weekly` / `Month` / `Year` / `Piece Rate` / NULL, with no `Hour` spelling variant. NULL and non-`Hour` units on certified rows are excluded and pinned. |
| `strict=False` casts | PASS | `_parse_wage` is non-strict, but a certified `Hour` row with an unparseable or blank wage stops the run. The `offered_ranges` TO cast is non-strict and feeds prose only; 0 non-NULL TO values fail to parse (independent check). |
| Dedup keys + tie-break | N/A | `CASE_NUMBER` uniqueness is asserted in the sibling. `deduplicate_by_levels` runs on complete grids and removes nothing. |
| Year extraction | PASS | Fiscal year from the filename, with `DECISION_DATE` asserted inside the window: 0 outside, independently checked. |
| §4b masking (5b) | PASS | See the Validation Cross-Read. |
| County placement inheritance | PASS | Every (year, county) difference between the sibling's `num_positions_certified` and this N equals the other-unit positions (Brooks 55; Fulton 40 and 15; Hall 10; Richmond 10; Jefferson 60; Coweta 3; Greene 16; Σ 209). |

## Required Fixes

### Fix 1: `county_fips` description quotes h2b_certifications' all-status placement counts, not this table's
- **Severity**: LOW
- **Issue**: The served `county_fips` description reads as if these counts describe the applications in this table: "the address's county replaces DOL's (88 applications); it also fills 4 counties DOL left blank … replaced by the ZIP's county only when certain … (1 application); 8 applications that fail the test keep DOL's county". They are `h2b_certifications`' totals over every Georgia application of every status, most of which are not in this wage table. It also leaves out how the blank counties that are in this table were actually placed. REST `/datasets`, MCP `describe_dataset` and Data Talk serve this text, so a question such as "how many wage-offer applications had their county corrected?" would be answered with 88.
- **Evidence**: Checked against this table's 1,451 averaged applications, using the case lists in the manifest notes `sibling_address_placement.overrides` and `sibling_county_overrides.{overrides,known_conflicts}`:
  - 68 of the 88 address overrides are in this table (2,410 positions).
  - 0 of the 4 address-filled blanks are in this table. All 4 have `positions_certified: 0` (`placed_by_year_county`).
  - 0 of the 1 ZIP override is in this table (`H-400-24275-378226`, `positions_certified: 0`).
  - 6 of the 8 known conflicts are in this table.
  - The 3 FY2025 blank-county applications that are in this table (48 positions: `H-400-25233-257953` → Miller, `H-400-25233-257856` → Worth, `H-400-25184-149310` → Clinch) were placed by the ZIP population-dominant recovery, which the column description does not mention.
- **Location**: `build_columns()` in `transform.py`, which calls `address_column_prose(facts["address_placement"])` and `county_override_column_prose(facts["county_overrides"])` with the sibling's facts. `h2a_wage_offers` and `h1b_wage_offers` use the same pattern.
- **Suggested fix**: Pick one:
  - Recount the placement facts over the kept applications, for example by filtering the overrides and known-conflict case lists to `kept[CASE_COL]` and adding the ZIP-recovered count, then pass those to the prose helpers.
  - Or attribute the numbers explicitly: "Across all h2b_certifications applications (every status): …; in this table: 68 replaced, 3 blank counties from the ZIP's population-dominant county."

### Fix 2: No quality check ties the county wage averages to the state average
- **Severity**: MEDIUM
- **Issue**: The contract enforces that county N and apps reconcile to the state row, and that the state `all` wage is consistent with its occupation parts. It does not enforce the same composition rule for the key metric at county grain. Every certified hourly position is placed (0 unplaced in every year, pinned by `county_positions_reconcile_to_state`), so the position-weighted mean of the county averages must equal the state `all` average within rounding. A county-path bug in `build_wage_gold` (the county aggregation runs separately from the state cube) would therefore go unenforced. That bug could be a wrong wage column, a mis-joined weight, or a stale `positions` frame. Under §15b, a missing obvious invariant is MEDIUM.
- **Evidence**: The invariant holds today. Per year, |state `all` − Σ(county avg × N)/ΣN| is 0.0017 / 0.0033 / 0.0031 / 0.0005 / 0.0025 / 0.0052 / 0.0005 (FY2020–FY2026), all within the 0.0101 tolerance the parts check already uses. It is simply not authored.
- **Location**: `_wage_shared.wage_quality_checks()` (shared, so it also benefits `h2a_wage_offers` and `h1b_wage_offers`), called from `build_quality_checks()`.
- **Suggested fix**: Add `county_wage_consistent_with_state` with the check `ABS(state_all_w − SUM(county w·n)/SUM(county n)) > 0.0101 → count`, joined to the existing `gaps` VALUES list. Apply it only to years whose unplaced N is 0; where unplaced > 0 the check has no exact form and should skip the year.

## NEEDS_JUDGMENT

### Judgment Call 1: The FY2026 partial-year average is seasonally biased upward, not just incomplete
- **Severity if confirmed**: MEDIUM
- **Suspicion**: For a count, a partial year is visibly small. For an average it looks like a complete value, but the FY2026 Q3 window (decisions 2025-11-03 to 2026-06-30) systematically leaves out the lower-paid seasonal certifications decided in October and July–September, forestry above all. So $17.82 is likely above what the full FY2026 will show. The Data Explorer draws FY2026 on the same line, and Data Talk may narrate "+$1.06 (6.3%) in FY2026". The current caveat is generic: "FY2026 is PARTIAL … do not compare it with complete years."
- **Evidence available**: Restricting each complete year to the same Nov 3 – Jun 30 window overstates its full-year average every year:

  | FY | Full year | Nov 3 – Jun 30 window | Overstatement |
  |---|---|---|---|
  | 2020 | $13.05 | $13.50 | +$0.45 |
  | 2021 | $13.29 | $14.05 | +$0.76 |
  | 2022 | $13.85 | $14.53 | +$0.68 |
  | 2023 | $14.85 | $15.51 | +$0.66 |
  | 2024 | $15.59 | $16.15 | +$0.56 |
  | 2025 | $16.76 | $17.13 | +$0.37 |

  Forestry (`45-4011`) certified positions by decision month: FY2024 had 416 in 2024-08; FY2025 had 449 in 2025-08 and 106 in 2025-09. In FY2026, forestry N is 108, against 673 in FY2025.
- **Why uncertain**: This is a presentation and policy choice, not a value error: the FY2026 figures are exactly right for the decisions DOL has published. The generic caveat arguably covers it, and the same question applies to `h2a_wage_offers` (seasonal agriculture) and the other wage topics. Options:
  - (a) Add a directional sentence to `limitations` and the `year` description (recommended).
  - (b) Withhold the partial year from the wage topics until the Q4 file arrives.
  - (c) Leave it as is.
- **Location**: `build_limitations()` and `build_columns()` (the `year` description) in `transform.py`.
- **If confirmed, suggested fix**: Option (a). Add, measured in-run and not hard-coded: "The FY2026 average covers decisions from November 3 to June 30 only; the July–September decisions still to come are mostly lower-paid seasonal jobs (forestry tree-planting above all), so it runs high. Over FY2020–FY2025 the same window ran $0.37–$0.76 above the full-year average."

## Notes

- `schema_hash` `8b5afc879434274beaea3d7b1593c89f65726a21d0c5af1f8af62c1ce270a009`. Validation: 22 pass / 0 fail / 0 warning; 14/14 contract quality checks pass.
- **Returned certifications** (documented in `limitations`, not a finding): all 75 Georgia returned certifications are hourly, and 58 of them (1,834 positions) have a same-employer, same-SOC non-returned certification in the same fiscal year. So the N does include re-filed jobs twice, as the contract states. The effect on the average is small: excluding returned applications moves the Georgia average by at most $0.12 (FY2020 $13.05 → $12.93; FY2026 $17.82 → $17.79).
- **Transform docstring nit** (not served): "BASIC_WAGE_RATE_TO tops a range on about 60% of Georgia applications." Measured on the averaged applications, TO is present on 57% but exceeds FROM on only 27% of applications (34% of positions). The bronze doc and contract correctly say 34% of positions.
- **Cosmetic** (quality-check description): `wage_null_exactly_when_no_positions` reads "has a an hourly wage offer in dollars". The shared template adds "a" before `wage_label`, which already starts with "an".
- **Method**: I re-read bronze with a separate fastexcel projection, one workbook at a time; peak RSS was 423 MB. I kept Georgia by `WORKSITE_STATE`, weighted by `TOTAL_WORKERS_CERTIFIED`, and applied county placement from DOL `WORKSITE_COUNTY` plus the sibling's listed address and ZIP overrides, with the counties dimension for names.
