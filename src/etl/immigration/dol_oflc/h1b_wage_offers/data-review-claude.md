# Data Review: h1b_wage_offers

**Date**: 2026-09-26
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

I rebuilt the topic from the bronze without using the transform's code: my own quarter-union dedup, DOL's certified-position rule, the `Year`-unit filter, the §4b tests and a position-weighted median. The result matches all 49 state rows exactly (median, N and LCAs) and all 795 county cells in FY2021-FY2024 and FY2026, once the sibling's recorded county moves are applied. The workbook-to-cache projection was also checked against 3 raw workbooks, with 0 wage-field mismatches. There is one real data defect. Six LCAs at a single Eatonton factory address (Cosmo Cabinets, 110 Industrial Blvd, ZIP 31024) were moved from Putnam to Jones County. The move rests on a Census Geocoder point 17 km outside Putnam, even though ZIP 31024's population lives 100% in Putnam. Every Jones County H-1B wage cell in gold comes from this error, and three Putnam cells are wrongly empty. This is the only one of the 7,322 address overrides whose new county holds none of the worksite ZIP's population. There is also one small contradiction in the column prose, and one judgment call on the ~10x-prevailing-wage offers. v1 parity: N/A (no v1 baseline).

## Manifest Verification

Preconditions: FRESH. The transform mtime is 2026-09-26T03:51:33Z; the manifest was generated 03:56:40Z and validated 03:56:40.4Z. The sibling `h1b_lca_positions/transform.py` (03:21Z), `_wage_shared.py` (03:43Z), `_oflc_shared.py` and `_grid.py` are all older than the manifest. `_validation.json` shows `passed: true`. `read_loss` has 0 events (the section is absent). The manifest has no `masked_values` section; the §4b exclusion is a filter before aggregation, recorded under `filtered_explicit_by_reason` and `notes.wage_selection`.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| occupation_group | 622 | 622 (identical key set) | 0 | PASS |

`case_status` and `visa_class` are used only as filters or not at all. They were moved to `notes.sibling_categoricals_not_published`, correctly, because they are not gold columns.

**Full map review: occupation_group (622 entries).** Every entry was checked programmatically against the documented rule:
- `software_developers` = 15-1252 plus the 2010 codes 15-1132 and 15-1133.
- `other_computer_mathematical` = rest of major group 15.
- `architecture_engineering` = 17.
- `management_business_finance` = 11 and 13.
- `education_health` = 25, 29 and 31.
- `other` = everything else.

617 entries follow the rule on their leading `NN-NNNN`, including the `.00.00` and `.0` suffix variants and all nine software-developer spellings: `15-1132`, `15-1132.00`, `15-1132.00.00`, `15-1133`, `15-1133.00`, `15-1133.00.00`, `15-1252`, `15-1252.00`, and the repaired `12-1252`. The remaining entries are the sibling's `SOC_CODE_REPAIRS`, each semantically correct:

| Raw code | Gold value | Correct? | Evidence |
|---|---|---|---|
| `44501` | management_business_finance | Yes | Bronze FY2022 Q3 `SOC_TITLE` = "Marketing Managers" on all 3 certified LCAs (I-200-22103-063873, I-200-22137-179240, I-200-22166-284055), which is 11-2021. |
| `2608503` | management_business_finance | Yes | Repair to 11-9041, Architectural and Engineering Managers (major group 11). |
| `409743` | management_business_finance | Yes | Repair to 11-3021, Computer and Information Systems Managers. |
| `12-1252` | software_developers | Yes | Major group 12 does not exist; title "Software Developers" means 15-1252. |
| `15-12299.09` | other_computer_mathematical | Yes | O*NET 15-1299.09, IT Project Managers, with a doubled digit. |
| `518210` | other | Yes | A NAICS code (Data Processing, Hosting); occupation unknown, so `other`. |

No `15-1256` (the combined OEWS developer/QA code) appears in Georgia bronze. QA testers go to `other_computer_mathematical` in both vintages (2010 15-1199.01, 2018 15-1253), so the split is consistent.

- **2c.** `gold_values_produced` (6 parts) plus the `all` total equals the contract's 7-value enum. PASS.
- **2d.** `unmapped_count` = 0. PASS.
- **2e.** Asian/Pacific Islander: N/A. The topic has no `demographic` column; the validator reports "No demographic column (skipped)".
- **2f.** Mutual exclusivity: N/A, same reason.

**Row-count reconciliation.** Manifest `bronze` = national quarter-union rows. Every year, bronze equals the explicit filters (non-Georgia, duplicate CASE_NUMBER, no certified position, other pay unit, §4b) plus the applications in the median, exactly:

| FY | Bronze union rows | Filtered explicit | Apps in median (= gold 'all' LCAs) | Gold rows |
|---|---|---|---|---|
| 2020 | 577,334 | 559,290 | 18,044 | 166 |
| 2021 | 826,305 | 809,581 | 16,724 | 166 |
| 2022 | 626,084 | 605,174 | 20,910 | 166 |
| 2023 | 644,607 | 625,634 | 18,973 | 166 |
| 2024 | 561,037 | 540,910 | 20,127 | 166 |
| 2025 | 596,552 | 576,726 | 19,826 | 166 |
| 2026 | 437,496 | 423,980 | 13,516 | 166 |

- Each year has 166 gold rows: 7 state rows plus 159 county rows. The parquet row count is 1,162, equal to manifest `total_gold`.
- My independent derivation gives the same Georgia certified positions every year: 24,849 / 26,770 / 31,395 / 25,259 / 25,706 / 26,301 / 17,316. These equal the sibling's pinned DOL totals.
- It also gives the same other-unit exclusions, identical to `EXPECTED_EXCLUDED`: 976/1,724, 983/1,916, 1,334/2,577, 985/1,707, 1,179/2,177, 1,315/2,320, 964/1,513.
- The one §4b exclusion matches: FY2021 I-200-21207-482801, $240,000 against its own $264,181 annual prevailing wage.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Fiscal year (filename; decision date asserted in window) | `year` | MAPPED |
| Sibling county placement (first worksite) | `county_fips` | MAPPED |
| `SOC_CODE`, through the sibling's groups | `occupation_group` | MAPPED |
| `WAGE_RATE_OF_PAY_FROM` where `WAGE_UNIT_OF_PAY = 'Year'` | `median_annual_wage_offer` | MAPPED (position-weighted median, rounded to cents) |
| `TOTAL_WORKER_POSITIONS` on certified rows | `num_positions_with_wage` | MAPPED |
| `CASE_NUMBER`, distinct | `num_applications_with_wage` | MAPPED |
| `PREVAILING_WAGE`, `PW_UNIT_OF_PAY` | (§4b test only) | CORRECTLY EXCLUDED |
| `WAGE_RATE_OF_PAY_TO`, `PW_WAGE_LEVEL`, `PW_OTHER_SOURCE`, LCA_Worksites wages | none | CORRECTLY EXCLUDED (structure doc: "not read") |
| Every other column | none | CORRECTLY EXCLUDED (sibling doc) |

No fabricated columns. Contract prose was audited against the structure doc for contradictions:
- Year range and FY2026 partial window (decisions through June 30, 2026): agree.
- No suppression: agree.
- 7-9% other-unit share (measured 6.9%-8.8%): agrees.
- 152 LCAs at $500k or more, maximum $1,713,000, and 15 at about ten times prevailing wage: all reproduced.
- FY2025 unplaced LCAs, 11 positions on 11 LCAs: reproduced.
- One contradiction: the `num_positions_with_wage` description (Fix 2).

## Value-Level Spot Checks

**Raw workbooks (DuckDB `read_xlsx(all_varchar=true, stop_at_empty=true)`, Georgia filter, 3 workbooks):** FY2020 Q1 (`layout_96_h-1b_dependent`, 3,949 GA rows), FY2022 Q3 (`layout_96_h_1b_dependent`, 9,380), FY2024 Q4 (`layout_97_employer_fein`, 4,796). Joined on CASE_NUMBER to the sibling's cached projection `*.2bd5a0ceba.parquet` (the current `PROJECTION_TAG`). Rows matched one-to-one, with 0 mismatches in `WAGE_RATE_OF_PAY_FROM`, `WAGE_UNIT_OF_PAY`, `PREVAILING_WAGE`, `PW_UNIT_OF_PAY`, `TOTAL_WORKER_POSITIONS` and `CASE_STATUS`.

**Extreme-row traces (manifest per-year county min/max, all traced to bronze):**

| Gold cell | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|
| FY2024 Ware (13299) max $680,000, N3/A3 | FY2024 Q4: I-200-24176-141585 (Certified - Withdrawn, in-year) and I-200-24183-165743 (Certified), both "Cardiologists", `1921 Alice Street`, Waycross, `WAGE_RATE_OF_PAY_FROM`=680000 `Year`, PW 239200; plus FY2024 Q2 I-200-24038-699600, 294840 `Year` | median of {294,840; 680,000; 680,000} = 680,000 | 680000.0 / 3 / 3 | MATCH (extreme but plausible: physicians) |
| FY2022 Bulloch (13031) min $23,046, N13/A4 | FY2022 Q3 I-200-22102-062494: "Medical and Clinical Laboratory Technologists", `FULL_TIME_POSITION`=Y, `TOTAL_WORKER_POSITIONS`=10, 23046 `Year`, PW 23046 Level I; plus 85512, 95000, 95000 (1 position each) | 10 of 13 positions at 23,046, so the median is 23,046 | 23046.0 / 13 / 4 | MATCH (low, but equal to DOL's own Level I PW; kept as conceivable) |
| FY2025 Wayne (13305) max $450,000 | FY2025 Q2 I-200-25078-788320, SOC 29-1229, 450000 `Year`, PW 239200, 1 position | 450,000 | 450000.0 / 1 / 1 | MATCH |
| FY2026 Lowndes (13185) max $236,196, N18/A18 | FY2026 Q3, 18 one-position LCAs; sorted 9th = 122,075 (I-200-26071-698840), 10th = 350,317 (I-200-26096-759317) | even count: (122,075 + 350,317) / 2 = 236,196 | 236196.0 / 18 / 18 | MATCH (confirms the mean-of-middle-two rule) |
| FY2020 Terrell (13273) min $43,490 | FY2020 Q3 I-200-20161-639767, 25-2053, 43490 `Year` = PW | 43,490 | 43490.0 / 1 / 1 | MATCH |
| FY2023 Camden (13039) min $37,523 | FY2023 Q2 I-200-23016-704931, 29-2011, 37523 `Year` = PW | 37,523 | 37523.0 / 1 / 1 | MATCH |
| FY2025 Chattahoochee (13053) min $45,950 | FY2025 Q2 I-200-25030-653505 / -653549, 45950 `Year` (DOL county CHATTAHOOCHEE for both; -653549 has ZIP 31901, Muscogee) | gold 1 LCA (the sibling rule moved one) | 45950.0 / 1 / 1 | MATCH to the sibling's placement |
| FY2020 Putnam (13237) max $350,000, N1/A1 | FY2020 Q2 I-200-20062-367042, 29-1069, 350000 `Year`; also FY2020 Q1 I-200-19318-145925, `110 Industrial Boulevard`, Eatonton, PUTNAM, 31024, 120000 `Year`, which the sibling moved to Jones | Putnam should hold both LCAs: median 235,000, N2 | 350000.0 / 1 / 1 | **MISMATCH, Fix 1** |

**Global state extremes:**
- Highest kept offer: $1,713,000 (FY2025 I-200-25135-982329, PW 149,760).
- Lowest kept offer: $15,080 (FY2023, equal to its PW).
- Both are inside the published range because the median is robust to them.
- All 49 state cells (7 years x 6 groups + 'all') were recomputed independently from bronze and are **identical to gold to the cent**, including FY2020 `management_business_finance` 100270.5, FY2023 `architecture_engineering` 91143.98 and FY2026 `other` 72938.83.

**Ordinary traces, one per era:**
- `layout_96_h-1b_dependent`: FY2020 Q1 I-200-19318-145925, 120000 `Year`, 1 position, lands in the FY2020 Jones row (120000.0/1/1). Traced exactly; wrong county per Fix 1.
- `layout_96_h_1b_dependent`: the Bulloch trace above.
- `layout_97_employer_fein`: the Ware trace above.
- `layout_98_lawfirm_fein`: the Lowndes FY2026 trace above.

**County grid, broad check:** I applied the manifest's per-LCA moves (`sibling_address_placement.overrides`, 7,322, plus `sibling_county_overrides.overrides`, 112) to my DOL-county re-derivation. Every county cell (median, N and LCAs) then matches: 159/159 in each of FY2021, 2022, 2023, 2024 and 2026. FY2020 matches 157/159 and FY2025 94/159; the remaining cells differ only because of blank-county fills (3 FY2020 rows, 3,673 FY2025 Q4 rows), which the manifest records only in aggregate.

**4c Sentinel year-attribution:** N/A. The year comes from the filename; the kept Georgia decision dates fall inside each FY window (FY2020 2019-10-01 to 2020-09-30 ... FY2026 2025-10-01 to 2026-06-30).

**4d Aggregate rows (derived):** PASS.
- The `all` median is computed from the pooled positions (`cube_aggregate`), not from part medians; my pooled recomputation matches all 7 years.
- The parts' N and LCAs sum to `all` (quality check).
- The county sums reconcile to state minus unplaced (FY2025: 23,981 − 23,970 = 11 positions; 19,826 − 19,815 = 11 LCAs).
- No `.mean()` of medians anywhere.

**4e Dedup tie-break:** PASS.
- Overlap years FY2021, FY2023 and FY2025 have 7,029, 3,626 and 59 Georgia cases with more than one row.
- Across all of them, 0 cases differ in `WAGE_RATE_OF_PAY_FROM` and 0 in `WAGE_UNIT_OF_PAY`, so no tie-break can change a wage. The manifest agrees (`repeats_differing_in_wage_columns` = 0 every year).
- Traced: FY2021 I-200-20289-878887 has Q1 `Certified` 44126 and Q2/Q3 `Certified - Withdrawn` 44210, all at 116834 `Year`. The kept row is Q3 (latest date, then later file), and it counts as certified because ORIGINAL_CERT_DATE 44126 falls inside FY2021.
- Traced: FY2025 I-200-24351-545776 has Q1 `Certified` and Q2 `Certified - Withdrawn`, both 150000; the kept row is Q2.

**4f Suppression:** N/A. The topic is exempt (listed in `exempt_topics`; rows are LCAs, not people). The only NULLs are medians where N = 0; validator and quality check `wage_null_exactly_when_no_positions` pass.

## Validation Cross-Read

- **5a.** `_validation.json`: 22 pass / 0 fail / 0 warning. `contract_parquet_schema` (14 files), `contract_quality_sql` (14 checks), `grain_uniqueness` and `foreign_keys` (159 county keys resolve) all pass. `schema_hash` = `381e247ee62c271e32f9c062fff0d104a21752501190dc656bbe7d5374844c65`.
- **5b §4b masking audit.** The transform has no `_null_*` helper. The two §4b tests (offer below $15,080; offer below the LCA's own annual PW) exclude the LCA before aggregation. The exclusion is recorded on the manifest (`filtered_explicit_by_reason`: 1; `notes.wage_selection.masked_rows`: FY2021 $240,000, 1 position), pinned in `EXPECTED_EXCLUDED`, and documented in the contract `limitations`. A range guard is present (`wage_within_plausible_range` [15,080, 2,000,000]). Offers whose PW is stated in another unit are not tested: 17 kept annual offers, 0 of which fall below PW annualized at 2,080 hours / 52 weeks / 12 months, so nothing is missed. PASS. The column description omits the exclusion; see Fix 2.
- **5c §15b coverage.** The quality list covers the real invariants: complete grids, no year gaps, counts never NULL, median NULL iff N = 0, apps ≤ N, parts sum to `all`, `all` median between the part medians, county reconciliation to state minus unplaced, and the Georgia row pinned per year. The cross-topic invariant (N + excluded = sibling positions certified) cannot be written against one object; it is asserted at runtime (`reconcile_to_sibling`, `assert_state_pins`). PASS.
- **5d v1 parity** (verbatim):

```
DIFFERS from v1
  v1:  None
  now: a40ca059dce858928fe1d8a6f95a35d4550b19c6551ea0cd957f8f5f2980ab04
```

N/A: no v1 baseline (immigration postdates it).

## Cross-Era Consistency

- **Overlap years** (cumulative FY2021 and FY2023 extracts, FY2025 re-determinations): the dedup is wage-neutral (see 4e).
- **Era boundaries:**
  - The six header layouts resolve wage columns by name; bronze equals cache in 3 workbooks spanning 3 layouts.
  - SOC vintage switches during FY2022 (2010 to 2018 codes), and both vintages map to the same groups.
- **3c cross-year NULL sweep:** no FLAG and no INVESTIGATE lines. The median's NULL share (35-45% a year) is entirely county cells with N = 0.
- **3d year-over-year continuity** (state medians, all 7 cells, every adjacent pair):
  - Ratios run 0.952-1.163. The largest is `other_computer_mathematical` FY2021 to FY2022 at 1.163 ($78,388 to $91,166), within the SOC-vintage switch year.
  - No jump of 10x or more, and no 1.5-2x shift that reverts the next year.
  - Georgia N: 23,125, 24,853, 28,818, 23,552, 23,529, 23,981, then 15,803 for the partial FY2026, which is documented.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | All `STANDARD_COLUMNS` present; the wage columns go through `extra_columns` and are aggregated away. |
| Era routing | PASS | Columns resolve by name (a missing or ambiguous one stops the run); bronze equals cache on 3 workbooks / 3 layouts. |
| Filter logic logged and justified | PASS | Every exclusion is in `filtered_explicit_by_reason` and pinned per year; bronze = filtered + kept LCAs exactly, every year. |
| Normalization map completeness | PASS | 622/622 SOC codes mapped, 0 unmapped, 5 repairs verified. |
| `strict=False` casts | PASS | An in-unit wage that fails to parse stops the run; 0 NULL PWs among kept annual offers. |
| Dedup keys and tie-break | PASS | Latest DECISION_DATE, then later file; 0 wage differences among Georgia duplicates. |
| Year extraction | PASS | Filename FY; decision dates inside every window. |
| County placement (shared, from sibling) | FLAG | The geocoder moved the Eatonton factory's LCAs 17 km into Jones (Fix 1). |
| §4b masks | PASS | Recorded, pinned and documented; description gap is Fix 2. |
| ~10x-PW offers preserved | JUDGMENT | Judgment Call 1. |

## Required Fixes

### Fix 1: Eatonton factory LCAs placed in Jones County by a wrong geocode
- **Severity**: MEDIUM
- **Issue**: The shared address rule replaced DOL's `PUTNAM` with Jones (13169) for all 6 LCAs at `110 Industrial Blvd, Eatonton, GA 31024` (5 certified positions, all in this topic's median). The only corroboration was the geocoded point lying ≥500 m from Putnam, and here the point is 17,004 m away. The address is the Cosmo Cabinets factory in Eatonton, Putnam County. The published effect on this topic's county rows (8 wrong cells):
  - **Jones rows that should be empty:** Jones FY2020 $120,000 (N1), FY2023 $80,000 (N1), FY2025 $77,272 (N2) and FY2026 $110,000 (N1). All four should be N = 0 / NULL; every Jones H-1B wage row with data comes from this factory.
  - **Putnam FY2020:** published as $350,000 on 1 LCA; should be $235,000 on 2 LCAs.
  - **Putnam rows that are wrongly empty:** FY2023, FY2025 and FY2026 are NULL; they should be $80,000 (N1), $77,272 (N2) and $110,000 (N1).
  - The sibling `h1b_lca_positions`' Putnam/Jones county counts are off by the same LCAs.
- **Evidence**:
  - Bronze FY2020 Q1 I-200-19318-145925: `WORKSITE_ADDRESS1`=`110 Industrial Boulevard`, `WORKSITE_CITY`=`Eatonton`, `WORKSITE_COUNTY`=`PUTNAM`, `WORKSITE_POSTAL_CODE`=`31024`, 120000 `Year`.
  - Geocoder bronze (`census_geocoder_worksites.csv` line 2162): `110 INDUSTRIAL BLVD|EATONTON|31024 ... Match,Exact,"110 INDUSTRIAL BLVD, EATONTON, GA, 31024","-83.531407442383,33.020014876357" ... 13,169`. That point is near Gray, Jones County, not Eatonton.
  - Manifest override record: `"stated_county_zip_share": 1.0, "distance_to_dol_county_m": 17004, "corroborated_by": "distance_from_dol_county"`. DOL's county holds 100% of ZIP 31024's 2020 population.
  - The employer's own site and listings give "Factory Address 110 Industrial Blvd., Eatonton, GA 31024" (cosmocabinets.com, Waze, MapQuest).
  - A screen of all 7,322 address overrides found this address as the **only** one whose new county holds <0.1% of the worksite ZIP's population. Affected LCAs: I-200-19318-145925 (FY2020), I-200-22364-666019 (FY2023), I-200-25147-021102 and I-200-25147-021538 (FY2025), I-200-25322-418976 (FY2026, withdrawn, 0 positions) and I-200-25329-438225 (FY2026).
- **Location**: `src/etl/immigration/dol_oflc/_oflc_shared.py` `ADDRESS_GEOCODE_EXCLUSIONS`, consumed by `h1b_lca_positions.place_by_address` through `prepare_applications`. Pins: `h1b_lca_positions` `EXPECTED_ADDRESS_PLACEMENT`, and the placement counts in both contracts' `county_fips` prose (7,322 overrides becomes 7,316).
- **Suggested fix**:
  1. Add `("110 Industrial Blvd", "31024"): "the employer's factory address (Cosmo Cabinets) in Eatonton, Putnam; ZIP 31024 is 100% Putnam; the geocoder's point is 17.0 km inside Jones"`. `street_core` folds `Boulevard`/`Blvd`/`Blvd.` to the same key, so one entry covers all six rows.
  2. Update the sibling's pins.
  3. Re-run `h1b_lca_positions` (approved; its gold changes, so re-approve), then this transform.
  4. Consider requiring, for distance-only corroboration, that the new county hold some of the worksite ZIP's population. Evidence from the screen: that single condition isolates this error across all 7,322 overrides.

### Fix 2: `num_positions_with_wage` description omits the §4b exclusion
- **Severity**: MEDIUM
- **Issue**: The served column description says N "Equals h1b_lca_positions' num_positions_certified minus the positions on LCAs paid per hour, month, week or two weeks." For FY2021 (the `all` state row, the `education_health` row and the masked LCA's county cell) this is off by the §4b-excluded position.
- **Evidence**:
  - The structure doc's Georgia profile row: `| FY2021 | 26,770 | 983 / 1,916 | 1 / 1 | 24,853 | ...`. 26,770 − 1,916 = 24,854 ≠ 24,853 in gold.
  - Manifest `wage_selection.masked_rows`: `[{'fiscal_year': 2021, 'wage': 240000.0, 'positions': 1}]`.
- **Location**: `build_columns()` in `transform.py`, the `N_COL` description.
- **Suggested fix**: Append "... and the positions whose annual offer is impossible for a certified LCA (below $15,080 or below the LCA's own annual prevailing wage; 1 position, FY2021), see limitations".

## NEEDS_JUDGMENT

### Judgment Call 1: Offers about ten times their own prevailing wage are kept, and they do move a few medians
- **Severity if confirmed**: LOW
- **Suspicion**: Several of the 15 preserved ≥$500k offers at ≥9.5x their own annual PW look like typed extra digits:
  - FY2024 I-200-24263-350990 ("Information Technology Project Managers", Level II): offer 803,710 = **exactly 10 x** its PW 80,371.
  - FY2025 I-200-25068-760367 (elementary school teacher, Brooks County): 531,643 against PW 53,053, the digits of 53,164.3.
  - FY2020 I-200-20148-605338: 931,000 against PW 92,872.

  The contract says "a median is not moved by them", but excluding the 15 changes three published cells:
  - FY2020 state `all`: $87,194.00 becomes $87,185.50.
  - FY2025 state `education_health`: $74,240 becomes $73,886.
  - FY2025 Brooks County (13027): $53,790 becomes $53,053. It is a 4-LCA cell: 53,053; 54,527; 531,643; 53,053.
- **Evidence available**: bronze FY2024 Q4 row quoted above (`WAGE_RATE_OF_PAY_FROM`=803710, `PREVAILING_WAGE`=80371, `PW_WAGE_LEVEL`=II, `FULL_TIME_POSITION`=Y); the 15-row list reproduced independently (matching `extreme_offers.about_ten_times_prevailing_wage`); my re-computation with and without them.
- **Why uncertain**: Under §4b an offer above the prevailing wage is legal, and no single row is strictly impossible. The transform documented the preserve decision. The effects are small (≤0.5% on state cells, 1.4% on one county cell).
- **Location**: `prepare_wage_applications` / `extreme_offers` and `build_limitations` in `transform.py`.
- **If confirmed, suggested fix**: Either (a) add a third §4b mask for an annual offer that is ≥$500,000 **and** ≥9.5x the LCA's own annual PW (pinned in `EXPECTED_EXCLUDED`, recorded, and described in limitations), or (b) keep them and replace "a median is not moved by them" with the measured effect: "they move at most three published medians, by $8.50 (FY2020 Georgia), $354 (FY2025 education and health) and $737 (Brooks County FY2025)".

## Notes

- **Schema and validation:** `schema_hash` `381e247ee62c271e32f9c062fff0d104a21752501190dc656bbe7d5374844c65`. Validation 22 pass / 0 fail / 0 warning; 14/14 contract quality checks.
- **Independent re-derivation** (scratchpad only; nothing in the repo was touched): the cache projection was read lazily with a Georgia case semi-join (about 600 MB peak RSS). The DuckDB workbook reads ran one at a time (2 GB limit, 2 threads, about 140 MB RSS).
- **Part-time positions with an annual wage exist but are negligible:**
  - Certified Georgia `Year` LCAs with `FULL_TIME_POSITION`=N: 4 of 4,468 (FY2024 Q4), 2 of 3,678 (FY2020 Q1) and 0 of 8,204 (FY2022 Q3). All are at full-time-level salaries of $92k-$186k, at or above an annual PW.
  - The transform docstring's "a part-time position states an hourly rate" is therefore not strictly true, but it is not served prose and the effect is nil.
- **Mislabeled other-unit amounts:** 152 other-unit certified LCAs (194 positions over 7 years; for example `Hour` with $158,775) carry annual-size amounts. They are excluded, not recovered, which matches the documented "excluded, not converted" choice and affects well under 1% of positions a year.
- **Position weighting:** 95.6-97.5% of kept LCAs are for one position, and the largest is 150 positions, so no single LCA dominates a state median. The LCA-weighted medians differ by $0-$4,897 (for example FY2022 $99,100 against the published $94,203). That is inherent to the documented position-weighted design, not a defect.
- **Cosmetic, not a data issue:** the `wage_null_exactly_when_no_positions` quality-check description reads "has a an annual wage offer in dollars" (from the `wage_label` interpolation in `_wage_shared.wage_quality_checks`).
