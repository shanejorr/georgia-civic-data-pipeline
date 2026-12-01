# Data Review: h2a_worker_housing

**Date**: 2026-09-26
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is value-accurate. All four metrics of all 7 state rows and all 1,113 county cells (159 counties x 7 years, zeros included) were recomputed from the 14 bronze workbooks with an independent filter, status map, name-to-FIPS match and ZIP fallback, plus the manifest's 68 override deltas. Every cell matches exactly: beds, units, sites and num_applications. v1 parity: N/A (immigration domain, no v1 baseline). The fixes are all in served prose, not data. The `county_fips` column description says a DOL county is replaced only when impossible, blank or out-of-state, and leaves out the FY2026 Addendum B rule. Under that rule DOL's county is discarded for 862 sites (25,561 beds, 41% of FY2026 beds). A second, LOW fix corrects "a few" zero-unit sites to exactly one. There is also one LOW judgment call about a state-less FY2024 addendum row on a Georgia job order.

## Manifest Verification

Freshness: transform mtime 2026-09-26T04:01:40Z < manifest generated_at 04:35:52Z <= validation timestamp 04:35:53Z (FRESH). `_validation.json` passed: 22 pass / 0 fail / 0 warning. `read_loss`, `masked_values` sections absent (zero events); every workbook read declared == read (my own re-read: 14063/15191/16334/19212/19088/22299/20881/22716/22621/26998/24526/29689/20638/24200 rows, SHA-256 prefixes identical to the structure doc's checksum table for all 14 files).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `case_status_filter` (filter map, not a gold column) | 6 | 6 | 0 | PASS |

Full map review (`case_status_filter`: raw `CASE_STATUS` -> kept/dropped, through h2a_certifications' `CASE_STATUS_MAP` after stripping whitespace and the `Determination Issued - ` prefix):

| Bronze | Gold | Correct? |
|---|---|---|
| Determination Issued - Certification | kept | Yes: certified job order |
| Determination Issued - Certification (Expired) | kept | Yes: still certified; the validity period ended before DOL cut the file |
| Determination Issued - Partial Certification | kept | Yes: universe is "certified in full or in part" |
| Determination Issued - Partial Certification (Expired) | kept | Yes: same, expired validity |
| Determination Issued - Withdrawn | dropped | Yes: not a certified job order |
| Determination Issued - Denied | dropped | Yes: not a certified job order |

- 2a Completeness: all six documented values appear on Georgia sites. The only other raw national value is `'Determination Issued - Certification '` (trailing space, FY2025, 2 rows), which `status_expr` strips. Neither row lists Georgia housing, since it is absent from `bronze_values_seen`.
- 2c Contract cross-check: N/A. The filter map produces no gold column and the contract has no enum.
- 2d `unmapped_count` = 0.
- 2e Asian/PI conflation: N/A. There is no `demographic` column; the validator reports "No demographic column (skipped)".
- 2f Mutual exclusivity: N/A (no demographic).

Row-count reconciliation (bronze = main + addendum rows; explicit filters = main non-GA + addendum non-GA + duplicate cases + withdrawn/denied GA sites; kept sites aggregate to 1 state + 159 county rows):

| FY | Bronze (main + add) | Filtered explicit | Kept GA sites (= bronze - explicit) | Gold rows |
|---|---:|---:|---:|---:|
| 2020 | 29,254 (14,063 + 15,191) | 28,309 | 945 | 160 |
| 2021 | 35,546 (16,334 + 19,212) | 34,225 | 1,321 | 160 |
| 2022 | 41,387 (19,088 + 22,299) | 40,007 | 1,380 | 160 |
| 2023 | 43,597 (20,881 + 22,716) | 42,125 | 1,472 | 160 |
| 2024 | 49,619 (22,621 + 26,998) | 47,814 | 1,805 | 160 |
| 2025 | 54,215 (24,526 + 29,689) | 52,349 | 1,866 | 160 |
| 2026 | 44,838 (20,638 + 24,200) | 43,245 | 1,593 | 160 |

Filter reasons reconcile to bronze arithmetic:
- Main non-GA 133,345 = Σ(main rows − dups − GA primary sites).
- Addendum non-GA 154,322 = Σ(addendum rows − GA addendum rows).
- Withdrawn/denied GA sites 401 = 35+105+59+55+62+52+33.
- Duplicates 6.

Gold parquet rows = 1,120 = manifest `total_gold` (7 x 160). All 7 fiscal years expected by the structure doc are present.

Independent recompute (my own filter `HOUSING_STATE == 'GA'` / `PHYSICAL_LOCATION_STATE == 'GEORGIA'`, own status parse, Float64 cast of the raw strings) vs the pins and the gold state rows:

| FY | main all/cert | add all/cert | beds | units | sites | apps | gold state row |
|---|---|---|---:|---:|---:|---:|---|
| 2020 | 400/365 | 580/580 | 40,036 | 4,189 | 945 | 375 | MATCH |
| 2021 | 567/508 | 859/813 | 50,206 | 5,849 | 1,321 | 521 | MATCH |
| 2022 | 626/591 | 813/789 | 51,931 | 5,549 | 1,380 | 609 | MATCH |
| 2023 | 730/695 | 797/777 | 54,493 | 5,897 | 1,472 | 701 | MATCH |
| 2024 | 854/823 | 1,013/982 | 66,485 | 7,552 | 1,805 | 827 | MATCH |
| 2025 | 872/847 | 1,046/1,019 | 71,648 | 8,166 | 1,866 | 851 | MATCH |
| 2026 | 751/731 | 875/862 | 62,105 | 7,265 | 1,593 | 739 | MATCH |

Across all years, the Georgia rows show: no state-spelling variant (only `GA` / `GEORGIA`), 0 Georgia rows on a duplicated case number, 0 addendum orphans, and 0 blank, fractional or negative units or occupancy.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename `FY####` (asserted against `DECISION_DATE`) | `year` | MAPPED |
| `HOUSING_STATE` / `PHYSICAL_LOCATION_STATE` | (filter; NULL `county_fips` on state rows) | MAPPED |
| `HOUSING_COUNTY` / `PHYSICAL_LOCATION_COUNTY` (+ ZIP, city) | `county_fips` | MAPPED |
| `TOTAL_OCCUPANCY` | `num_housing_beds` (key metric) | MAPPED |
| `TOTAL_UNITS` | `num_housing_units` | MAPPED |
| (site rows) | `num_housing_sites` | MAPPED |
| `CASE_NUMBER` (distinct) | `num_applications` | MAPPED (id itself not in gold) |
| `CASE_STATUS` | not_in_gold (filter) | CORRECTLY EXCLUDED |
| `DECISION_DATE`, `RECEIVED_DATE` | not_in_gold | CORRECTLY EXCLUDED (FY window assertion, dedup tie-break) |
| `WORKSITE_STATE` | not_in_gold | CORRECTLY EXCLUDED (manifest facts only) |
| addresses, cities, ZIPs | not_in_gold | CORRECTLY EXCLUDED (county placement + repeat detection) |
| `TOTAL_HOUSING_RECORDS` | not_in_gold | CORRECTLY EXCLUDED (finding 6 confirmed: GA certified job orders 4,343 plus-1 / 186 equal / rest neither) |
| housing type, compliance/inspection flags | not_in_gold | CORRECTLY EXCLUDED (era-varying, deferred) |

Gold schema: `year` Int32, `county_fips` String, four Int64 metrics. No fabricated column. Addendum Era A aliases (`PHYSICAL_LOCATION_ADDRESS_1/_2`) resolve; the projection raises `MissingColumnError` on any absent required column.

Contract prose fidelity: contradictions found are in Fix 1 (`county_fips` description) and Fix 2 (`num_housing_units` description). Every numeric claim in `limitations` was re-derived and agrees with bronze/manifest:
- Dropped withdrawn/denied sites and beds per year.
- 624/18/13 blank-housing applications.
- 11 zero-bed sites and 1 zero-unit site with beds.
- Largest listing 420 beds in FY2024–FY2026.
- Repeated listings, FY2020–FY2025 exact. For FY2026 the transform reports 15 and my loose count 16 (see Notes).
- 173 sites / 6,769 beds / 102 job orders housed in GA with a first worksite elsewhere.
- 22 certified GA-worksite job orders with no GA housing, 13 of them blank.
- 360 DOL-blank sites / 12,455 beds.
- 1,203 ZIP-recovered sites / 37,483 beds, 738 of them in straddling ZIPs, minimum share 44%.
- 20 unplaced sites.
- 622/8,883 (7.0%) ZIP disagreement.
- FY2026 first Georgia decision 2025-11-03, also true across all statuses.

## Value-Level Spot Checks

Bronze row = Excel row (header = row 1). Each trace lists the kept sites my independent placement puts in the cell and sums them against the gold row.

Extreme rows first:

| Trace | Bronze evidence (excerpt) | Bronze sum (beds/units/sites/apps) | Gold | Verdict |
|---|---|---|---|---|
| Global max `num_housing_beds` county cell: FY2021 Colquitt 13071 | main r2204 H-300-21061-113716 Moultrie 31768 COLQUITT units "50" occ "100"; main r3657 H-300-20350-961631 Moultrie 31788 stated LOWNDES (certain-only override -> Colquitt) occ "15"; 144 sites, all DOL-named | 8,952 / 369 / 144 / 54 | 8,952 / 369 / 144 / 54 | MATCH |
| Global max `num_housing_sites` county cell: FY2025 Decatur 13087 | main r605/r606/r1282/r1330/r1377 Bainbridge 39819 county blank, units "11" occ "352" each (ZIP 39819 -> Decatur); 109 DOL-named + 55 ZIP-recovered | 8,498 / 577 / 164 / 53 | 8,498 / 577 / 164 / 53 | MATCH |
| Global max `num_housing_units` county cell: FY2025 Tift 13277 | main r1268 H-300-25195-171412 OMEGA 31775 county blank units "15" occ "420" (ZIP -> Tift); main r5843 Tifton 31793 TIFT units "70" occ "210"; 55 named + 8 ZIP | 4,516 / 1,051 / 63 / 31 | 4,516 / 1,051 / 63 / 31 | MATCH |
| Global max `num_applications` county cell: FY2023 Colquitt 13071 | main r701 H-300-23214-234416 Norman Park 31771 COLQUITT occ "236"; 137 named + 1 ZIP | 7,086 / 396 / 138 / 68 | 7,086 / 396 / 138 / 68 | MATCH |
| Min non-zero beds: FY2021 Monroe 13207 | main r6258 H-300-21134-315424 Forsyth 31029 MONROE units "1" occ "2" | 2 / 1 / 1 / 1 | 2 / 1 / 1 / 1 | MATCH |
| Min non-zero beds: FY2022 Monroe 13207 | main r3701 H-300-21342-752833 Forsyth 31029 MONROE units "1" occ "2" | 2 / 1 / 1 / 1 | 2 / 1 / 1 / 1 | MATCH |
| Min non-zero units/sites: FY2020 Camden 13039 | main r12039 H-300-19324-157983 WOODBINE 31569 CAMDEN units "1" occ "10" | 10 / 1 / 1 / 1 | 10 / 1 / 1 / 1 | MATCH |
| Global max of every metric = state rows (FY2025 71,648 beds / 8,166 units / 1,866 sites / 851 apps) | recomputed from bronze (table above) | = | = | MATCH |
| Global min (0) cells | all 1,113 county cells recomputed, including every zero cell (FY2020: 85 populated, 74 zero) | 0 mismatches | | MATCH |

Ordinary traces, one per era (main era / addendum era):

| Trace | Bronze evidence (excerpt) | Bronze sum | Gold | Verdict |
|---|---|---|---|---|
| FY2020 Toombs 13279 (era1_fy2020 / addendum era A) | main r212 H-300-20231-774615 Lyons 30436 TOOMBS units "4" occ "34"; addendum r1624 H-300-20219-755495 Lyons 30436 TOOMBS units "20" occ "200" | 2,118 / 257 / 78 / 23 | 2,118 / 257 / 78 / 23 | MATCH |
| FY2021 Ware 13299 (era2_fy2021 / era B) | main r3610 H-300-21022-029128 Millwood 31552 WARE occ "96"; includes the HAMPDEN (Massachusetts) Waycross 31501 row -> ZIP -> Ware | 1,822 / 113 / 43 / 20 | 1,822 / 113 / 43 / 20 | MATCH |
| FY2022 Tattnall 13267 (era3 / era B) | main r298 H-300-21253-576518 COBBTOWN 30420 TATTNALL occ "7"; addendum r42/r43 H-300-21223-515881 Cobbtown occ "18"/"25"; incl. the 0-unit/74-bed Cobbtown site | 3,309 / 329 / 76 / 43 | 3,309 / 329 / 76 / 43 | MATCH |
| FY2024 Crisp 13081 (era4 / era C) | addendum r19674 H-300-24098-862616 CORDELE 31015 CRISP units "80" occ "240"; r19697 H-300-24098-862848 same camp on another job order (counted once per job order, as documented) | 2,831 / 920 / 35 / 27 | 2,831 / 920 / 35 / 27 | MATCH |
| FY2026 Decatur 13087 (era5 / era C, copied county) | main r2328 H-300-25312-390982 Bainbridge 39819 "DECATUR COUNTY" occ "16" (DOL county used); addendum r2917 same case Bainbridge 39817 "DECATUR COUNTY" occ "20" (copied county blanked -> ZIP 39817 -> Decatur); 33 named + 46 ZIP | 4,503 / 367 / 79 / 39 | 4,503 / 367 / 79 / 39 | MATCH |

- 4c Sentinel year attribution: `year` comes from the filename token and is asserted by `check_decision_date_window`. Recomputed: 0 Georgia sites with a NULL `DECISION_DATE` and 0 decided outside their fiscal-year window. The FY2025 file's 3 national NULL decision dates are not Georgia. No year is parsed from a string. PASS.
- 4d Aggregate-row reconciliation: state and county rows are derived by summing sites, with no percentage averaging. State minus county sums are FY2022 (15, 1, 1), FY2025 (304, 39, 8) and FY2026 (216, 11, 11) for beds/units/sites, exactly the unplaced sites. Every other year is 0. The county sums of `num_applications` (459/640/735/824/1,017/1,024/934) equal my independent per-county distinct-case counts. PASS.
- 4e Dedup tie-break: fiscal-year files never overlap. The within-file duplicates (FY2020 4, FY2021 2) list ND/WY/NE/ID/UT/CO housing. No Georgia row is on a duplicated case, in the main file or the addendum. No kept Georgia job order appears in two fiscal years (0 cross-year repeats). N/A for Georgia values; the guard holds.
- 4f Suppression semantics: N/A. The topic is exempt (`exempt_topics` includes `h2a_worker_housing`), bronze has no markers, and every Georgia `TOTAL_UNITS`/`TOTAL_OCCUPANCY` string casts to a whole non-negative number.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema` (14 files), `contract_quality_sql` ("All 13 contract quality checks pass"), `grain_uniqueness` (`['year', 'county_fips']`) and `foreign_keys` ("county_fips -> counties: all 159 keys resolve") all pass.
- `schema_hash`: `5808dea8a31ed862d2ec6974d0524ab5d6e7bd8bd171243f19eb3b7cc96bb632`.
- §4b masking audit: no `_null_*` helper in transform.py (grep hits only `check_null_rate_spikes`) and no `masked_values` section. Nothing is masked; the zero-capacity sites are kept and listed on the manifest. PASS / N/A.
- §15b coverage: the authored checks cover the real invariants:
  - state totals pinned to bronze sums (all 4 metrics);
  - county-to-state reconciliation up to the pinned unplaced amounts;
  - county application sum pinned (the non-additive metric);
  - complete 1 + 159 grid;
  - contiguous years;
  - metrics never NULL;
  - sites >= applications;
  - empty-cell coherence.

  No obvious invariant is missing. PASS.
- v1 parity (verbatim):
  ```
  DIFFERS from v1
    v1:  None
    now: 174452fc1443f20af4a912ceac0a2c6e046980076c2a36013e9fdc42db20cacd
  baseline entry present: False
  ```
  N/A: no v1 baseline (the baseline predates the immigration domain).

## Cross-Era Consistency

- Overlap years: none. Each fiscal year is its own main + addendum pair. The FY2026 main and addendum are both Q3, as the pinned quarters require.
- Cross-year NULL sweep (3c): all four metric columns have 0 NULLs in every year (`OK ... max null share 0.0`). There is no era-localized NULL column.
- Year-over-year state levels (3d):

  | FY | Beds | YoY | Units | YoY | Sites | YoY | Apps | YoY |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|
  | 2020 | 40,036 | — | 4,189 | — | 945 | — | 375 | — |
  | 2021 | 50,206 | 1.254 | 5,849 | 1.396 | 1,321 | 1.398 | 521 | 1.389 |
  | 2022 | 51,931 | 1.034 | 5,549 | 0.949 | 1,380 | 1.045 | 609 | 1.169 |
  | 2023 | 54,493 | 1.049 | 5,897 | 1.063 | 1,472 | 1.067 | 701 | 1.151 |
  | 2024 | 66,485 | 1.220 | 7,552 | 1.281 | 1,805 | 1.226 | 827 | 1.180 |
  | 2025 | 71,648 | 1.078 | 8,166 | 1.081 | 1,866 | 1.034 | 851 | 1.029 |
  | 2026 (partial) | 62,105 | 0.867 | 7,265 | 0.890 | 1,593 | 0.854 | 739 | 0.868 |

  Beds per site stay between 36.8 and 42.4 and beds per unit between 8.55 and 9.56. There is no >10x jump and no single-year shift that reverts (no cumulative-publication signature). PASS.
- County-field era defect check: I measured the share of DOL-named counties impossible for the site ZIP, by year and source. The addendum runs 1.2–1.7% in FY2020–FY2025 and 17.7% in FY2026. The main file stays normal in FY2026 (1.5%). This confirms that only the FY2026 addendum county is defective and that blanking only that file is right.
- Null-state rows: the addendum has 98 null-state rows nationally and none has a Georgia ZIP. One has a Georgia-only county name on a Georgia job order (Judgment Call 1). The main file's null-state rows are all fully blank: the FY2020 624 and the one FY2026 row.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Explicit projections; required columns raise `MissingColumnError`; Era A address aliases resolve |
| Era routing | PASS | Eras are labels + guards (`_detect_era` raises on unknown headers); the same projected names in every era; all 7 years traced |
| Filter logic logged + justified | PASS | 4 `record_filtered` reasons reconcile exactly to bronze arithmetic (see Manifest Verification) |
| Normalization map completeness | PASS | `CASE_STATUS_MAP` via `replace_strict` covers all 6 values; the trailing-space variant is stripped first |
| `strict=False` casts | PASS | `parse_number_expr`/`parse_excel_date_expr` are lenient, but `parse_capacity` raises on NULL/fractional/negative and `_read_main` raises on unparsed non-null dates |
| Dedup keys + tie-break | PASS | Within-file only, guarded to never touch Georgia housing (main + addendum); 0 cross-year repeats among kept GA job orders |
| Year extraction | PASS | Filename token + decision-window assertion; 0 GA sites outside window |
| County placement (name -> FIPS, certain-only override, ZIP fallback) | PASS | Independent recompute of all 1,113 county cells: 0 mismatches; all 68 overrides inspected (city matches the new county, e.g. Dawson 39842 -> Terrell, Newton 39870 -> Baker, Cordele 31015 -> Crisp); placement counts equal `EXPECTED_COUNTY_PLACEMENT` |
| §4b masking (Step 5b) | N/A | No masks; nothing provably impossible |
| Addendum null-state rows | LOW (judgment) | No addendum counterpart to the main-file partial-state guard; one FY2024 row with a Georgia county name dropped (Judgment Call 1) |
| Served column descriptions | MEDIUM / LOW | Fix 1, Fix 2 |

## Required Fixes

### Fix 1: `county_fips` description omits the FY2026 Addendum B county rule
- **Severity**: MEDIUM
- **Issue**: The served `county_fips` column description says the county is DOL's housing county, replaced only when it is impossible for the ZIP, blank, or another state's county. That is wrong for FY2026 additional sites. The transform discards DOL's FY2026 Addendum B county, which is one value per job order copied onto every site, and places all 862 of those sites (25,561 beds) by the ZIP's dominant county. That is 41% of FY2026 beds. REST `/datasets`, MCP `describe_dataset` and Data Talk serve this description.
- **Evidence**: Contract `county_fips.description`: "DOL's housing county, replaced only where it is impossible for the housing ZIP code and the right county is certain; where DOL left it blank (FY2025's last quarter) or named another state's county, the county holding most of the housing ZIP's population." Bronze doc finding 10 contradicts it: "FY2026 Q3 Addendum B gives one county per job order, copied onto every site row ... It is not the site's county; the transform treats it as blank (ZIP fallback)." Manifest `county_placement.2026.blanked.job_order_county` = {"sites": 862, "beds": 25561, "recovered_sites": 851}. FY2026 Decatur trace: addendum r2917 "DECATUR COUNTY" was not used, and the site was placed via ZIP 39817.
- **Location**: `build_columns()` (the `county_fips` entry) in transform.py
- **Suggested fix**: Add the third case to the description, e.g. "...; where DOL left it blank (FY2025's last quarter), named another state's county, or — for FY2026's additional (Addendum B) sites — gave one county per job order rather than per site, the county holding most of the housing ZIP's population." Re-run the transform to re-emit the contract. This is prose only: no version bump and no gold change.

### Fix 2: `num_housing_units` description says "a few" zero-unit sites; bronze has exactly one
- **Severity**: LOW
- **Issue**: The served description overstates how many sites list beds with 0 units. The contract's own `limitations` and the bronze doc both give exactly one.
- **Evidence**: Contract `num_housing_units.description`: "A few sites list beds with 0 units (e.g. one barracks) and are kept as filed." Manifest `zero_capacity_sites` has exactly one row with 0 units and beds > 0: FY2022 H-300-22154-244293, main, Cobbtown, 13267, units 0, beds 74. `limitations` says "1 site lists 0 units with beds". The bronze doc says "one lists 0 units with beds (FY2022: 0 units / 74 beds, 'barrack style')".
- **Location**: `build_columns()` (the `num_housing_units` entry) in transform.py
- **Suggested fix**: Derive the count from `facts["zero_capacity_sites"]` (as `_capacity_prose` already does), e.g. "One site (FY2022, a barracks) lists beds with 0 units and is kept as filed." Re-run to re-emit the contract. This is prose only.

## NEEDS_JUDGMENT

### Judgment Call 1: FY2024 state-less addendum row on a Georgia job order is dropped without a guard or listing
- **Severity if confirmed**: LOW
- **Suspicion**: The transform guards the main file against state-less sites with other housing fields filled (`_blank_housing_facts` raises), but has no addendum counterpart. It drops every null-state addendum row under the aggregate filter reason "(PHYSICAL_LOCATION_STATE != 'GEORGIA', or blank)". One such row carries a Georgia-only county name and belongs to a certified Georgia job order.
- **Evidence available**: `H-2A_Addendum_B_Housing_FY2024_Q4.xlsx` r3022, H-300-23320-505559:
  - The addendum row has address/city/state/ZIP all NULL, `PHYSICAL_LOCATION_COUNTY` "IRWIN", `TOTAL_UNITS` "1", `TOTAL_OCCUPANCY` "4".
  - Its main-file record is "Determination Issued - Certification", `WORKSITE_STATE` GA / `WORKSITE_COUNTY` IRWIN, primary housing "992 Broxton Hwy", Fitzgerald, GA 31750, BEN HILL, units "1", occupancy "4", `TOTAL_HOUSING_RECORDS` "1".

  Of the 98 national null-state addendum rows, it is the only one with a Georgia county name; none has a Georgia ZIP. The structure doc checked only ZIPs ("98 addendum rows nationally have no state; none has a Georgia ZIP").
- **Why uncertain**: Its capacity is identical to the primary site's (1 unit / 4 beds), and `TOTAL_HOUSING_RECORDS` = 1. It may be an incomplete duplicate of the primary site, in which case dropping it is right. It may instead be a real second site in Irwin County, in which case FY2024 is short 1 site / 1 unit / 4 beds statewide and in Irwin. Either way the magnitude is 0.006% of FY2024 beds.
- **Location**: `_read_addendum()` / `_filter_state()` in transform.py
- **If confirmed, suggested fix**: Mirror the main-file guard. List (and pin) null-state addendum rows whose job order has Georgia primary housing or a Georgia first worksite, on the manifest and in `limitations`. Then decide explicitly whether to count this row (as a Georgia site placed by county name, Irwin 13155) or keep it excluded as a probable duplicate of the primary. In both cases the drop is disclosed rather than folded into the out-of-state filter count.

## Notes

- schema_hash `5808dea8a31ed862d2ec6974d0524ab5d6e7bd8bd171243f19eb3b7cc96bb632`; validation 22 pass / 0 fail / 0 warning; 13 contract quality checks pass; gold 1,120 rows (7 x (1 state + 159 county)).
- All 14 bronze files re-read one at a time with a column projection (`read_oflc_workbook`); SHA-256 matches the structure doc for every file.
- **Considered, not raised: the FY2026 addendum county rule.**
  - Of the 846 FY2026 Georgia addendum sites whose copied county and ZIP are both resolvable, the copied county is impossible for the ZIP on 17.7% and possible-but-different from the ZIP-dominant county on 7.0%. In FY2020–FY2025 the possible-but-different rate for per-site counties was 4.4–7.1%.
  - A hybrid rule (keep the copied county when it is possible for the ZIP) would move 59 sites / 1,327 beds (2.1% of FY2026 beds) between neighbouring counties.
  - Neither rule is provably better. The transform's documented choice (ignore the copied county, ZIP fallback for all) stands.
- **Considered, not raised: exact repeats.** They are counted as listed and disclosed, bounded at 0.6–2.2% of beds a year; the owner decided this in the structure doc. For FY2026 the transform reports 15 repeats and a loose normalization gives 16. The extra one is H-300-25364-515728, whose main-file ZIP "315333" is a six-digit typo that `normalize_zip5_expr` NULLs. That is conservative and immaterial.
- **Considered, not raised: the FY2021 Preston site.** It is main-file H-300-21012-008857: `HOUSING_STATE` "LA", Preston, 31824, WEBSTER, 3 beds. City, ZIP and county all point to Preston, Webster County, GA, but the state field decides membership. This is disclosed in `limitations` and immaterial.
- **Considered, not raised: the other non-Georgia-state rows with a Georgia ZIP.** They are correctly excluded. The NM/TX rows with city "Baxley" and ZIP 31510 carry New Mexico/Texas street addresses (e.g. "196 Uvas Valley Rd", DONA ANA; "402 S Olive", HOUSTON, TX). A structure-doc nit that is not served: 31510 is Alma's ZIP (Bacon County, dominant share 96.75%), not Baxley's.
- Asian/PI, demographic exclusivity, suppression, v1 parity and dedup-overlap checks do not apply (no demographic column; exempt topic; immigration domain; no overlapping fiscal-year files).
