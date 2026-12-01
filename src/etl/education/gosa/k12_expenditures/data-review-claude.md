# Data Review: k12_expenditures

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (adds 2025 = school year 2024-25 from `revenues_and_expenditures_2025.csv`; publisher now GOEWS). The data is right: a full join of every 2025 expenditure bronze row to gold (35,695 school + 2,233 district + 11 state = 37,939) matches on both metrics with zero unmatched and zero value mismatches, and the 2011-2024 gold is byte-identical to the pre-refresh snapshot (42 of 42 partition files; snapshot hash `68558893…` equals the approved baseline in `topic-status.yaml`; 480,766 rows, 0 amount diffs, 0 per-pupil diffs), so the replaced 2024 bronze file changed nothing in gold. Every 2025 fact in the brief checks out against bronze (no DOE OTHER, no RESA district rows, 374 RESA-coded school rows / 34 entities, 29 + 3 charter changes, 203 x 11 + 3,245 x 11 + 11 = 37,939, per-pupil == amount on 3,375 of 18,228 nonzero school rows). The contract stays at `version: 1.0.0` with an unchanged `schema_hash` (`f87003f1…`), and the three new quality checks are true on gold and bronze, including the corrected claim that every school entity carries all 11 functions in every year (43,834 school entity-years in bronze, 0 partial).

One LOW Required Fix, contract prose only: the rewritten limitations say district rows are complete "through 2024". They are not. Talbot County (`730`) is absent from the 2018 file, and three charters have school rows but no district row in 2018-2019. v1 parity: **N/A, no v1 baseline** (the baseline carries only the retired `revenues_and_expenditures`). The new gold hash `2aec84b7…` differs from the approved baseline only because 2025 was added, so the topic needs `/approve-topic` again.

## Manifest Verification

Preconditions: transform mtime 2026-10-25T01:49:17Z ≤ manifest `generated_at` 01:49:50Z ≤ validation timestamp 01:55:17Z (FRESH); `_validation.json` `passed: true` (24 pass, 0 fail, 0 warning); no `read_loss` section (0 events). Bronze freshness: `check_bronze_freshness.py education gosa revenues_and_expenditures` → "PASS: all 15 bronze file checksums match; no unanalyzed files".

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `expenditure_function` | 11 | 11 | 0 | PASS |
| `detail_level` (Era 1 only; dropped at export) | 5 (incl. synthetic `DOE OTHER (INSTN_NUMBER=ALL)`) | 5 | 0 | PASS |

**`expenditure_function` (every entry):** Debt Services → `debt_services` ✓; General Administration → `general_administration` ✓; Instruction → `instruction` ✓; Instructional Support → `instructional_support` ✓; Maintenance and Operations → `maintenance_and_operations` ✓; Media → `media` ✓; Pupil Services → `pupil_services` ✓; Renovation and Capital Projects → `renovation_and_capital_projects` ✓; School Administration → `school_administration` ✓; School food Services (upstream lowercase typo) → `school_food_services` ✓; Transportation → `transportation` ✓. The 2025 file has the same 11 labels (bronze: `descriptions: ['Debt Services', … 'Transportation']`, 3,449 rows each). `gold_values_produced` equals the contract `enum` (11 values).

**`detail_level` (every entry):** State → state ✓; District → district ✓; School → school ✓; DOE OTHER (real INSTN_NUMBER) → school ✓ (option (a) in the bronze doc's ETL Considerations: matches where Era 2-4 placed the same entities); DOE OTHER (INSTN_NUMBER=ALL) → district ✓ (the 16 RESA rollups). 2025 has only State/District/School (bronze `DETAIL_LVL_DESC`: School 35,695, District 2,233, State 11 in the expenditure bucket). The manifest `reclassified` section has 2023 and 2024 events only (9,526 + 176 each), and no zero-row 2025 event, as the docstring says.

**2e Asian/PI:** N/A, no demographic column. **2f mutual exclusivity:** N/A.

**Row counts** (manifest; gold = bronze − revenue-family rows, 0 dedup removals in every year):

| Year | Era | Bronze | Filtered (revenue rows) | Gold | Schools / Districts / States |
|---|---|---|---|---|---|
| 2011 | era_2_4 | 40,187 | 1,236 | 38,951 | 36,685 / 2,255 / 11 |
| 2012 | era_3 | 38,973 | 1,254 | 37,719 | 35,420 / 2,288 / 11 |
| 2013 | era_3 | 28,541 | 1,272 | 27,269 | 24,937 / 2,321 / 11 |
| 2014 | era_3 | 28,375 | 1,260 | 27,115 | 24,805 / 2,299 / 11 |
| 2015 | era_2_4 | 28,391 | 1,254 | 27,137 | 24,838 / 2,288 / 11 |
| 2016 | era_2_4 | 28,538 | 1,302 | 27,236 | 24,849 / 2,376 / 11 |
| 2017 | era_2_4 | 40,221 | 1,314 | 38,907 | 36,498 / 2,398 / 11 |
| 2018 | era_2_4 | 28,605 | 1,314 | 27,291 | 24,882 / 2,398 / 11 |
| 2019 | era_2_4 | 40,757 | 1,344 | 39,413 | 36,949 / 2,453 / 11 |
| 2020 | era_2_4 | 39,143 | 1,380 | 37,763 | 35,233 / 2,519 / 11 |
| 2021 | era_2_4 | 39,283 | 1,410 | 37,873 | 35,288 / 2,574 / 11 |
| 2022 | era_2_4 | 39,350 | 1,422 | 37,928 | 35,321 / 2,596 / 11 |
| 2023 | era_1 | 39,473 | 1,446 | 38,027 | 35,376 / 2,640 / 11 |
| 2024 | era_1 | 39,631 | 1,494 | 38,137 | 35,398 / 2,728 / 11 |
| **2025** | **era_1** | **39,163** | **1,224** | **37,939** | **35,695 / 2,233 / 11** |

Total bronze 538,631 − 19,926 filtered = 518,705 = actual parquet rows (read via hive glob: `rows 518705`). The 2025 filtered count 1,224 equals the bronze doc's `K-12 Revenues (1,224)`. **Regression vs the pre-refresh snapshot:** row counts per year × detail level are identical for 2011-2024 (all 42 cells, diff 0). A full outer join on the natural keys found 480,766 matched rows, 0 old-only, 0 new-only, 0 amount diffs, 0 per-pupil diffs. All 42 partition files are byte-identical (sha256).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| SCHOOL_YEAR / LONG_SCHOOL_YEAR | `year` | MAPPED (parsed, cross-checked against the filename; 2025 file `2024-25` → 2025) |
| DISTRICT_CODE / SCHOOL_DSTRCT_CD | `district_code` | MAPPED (ALL → NULL; zfill(3); 7-char charter codes preserved) |
| SCHOOL_CODE / INSTN_NUMBER | `school_code` | MAPPED (ALL → NULL; zfill(4)) |
| Description / DESCRIPTION | `expenditure_function` | MAPPED |
| REV_EXP_VALUE | `expenditure_amount` | MAPPED |
| Dollars per FTE / DOLLARS_PER_FTE | `expenditure_per_pupil` | MAPPED |
| Revenues/Expenditures / REVENUES/EXPENDITURES | (bucket filter) | CORRECTLY EXCLUDED (it is the split; revenue rows go to `k12_revenues`) |
| DISTRICT_NAME / SCHOOL_DSTRCT_NM, SCHOOL_NAME / INSTN_NAME | — | CORRECTLY EXCLUDED (dimension attributes) |
| DETAIL_LVL_DESC | (detail_level → file split) | CORRECTLY EXCLUDED |
| GRADES_SERVED_DESC | — | CORRECTLY EXCLUDED (school metadata; 2025 adds literal `N/A`, no gold effect) |
| FTE_COUNT (2012-2014) | — | CORRECTLY EXCLUDED (verified redundant at run time) |
| #RPT_NAME | — | CORRECTLY EXCLUDED (constant, hard-stop guarded) |

No gold column lacks a bronze source. The 2025 file has the same 12 Era 1 column names, and `_require_columns` passed.

## Value-Level Spot Checks

**Full 2025 trace (strongest evidence):** every 2025 expenditure bronze row joined to gold on (district, institution, function) per detail level. Output: `school: bronze 35695 gold 35695 unmatched bronze 0 unmatched gold 0 value mismatches 0`; `district: bronze 2233 gold 2233 … 0 … 0 … 0`; `state: bronze 11 gold 11 … 0 … 0 … 0`. Gold geography nulling is correct (district rows: 0 NULL district codes and 0 non-NULL school codes; state rows: 0 non-NULL keys). Bronze cast-induced NULLs: 0 / 0.

**2025 extreme rows (4a):**
- `expenditure_amount` max: bronze `('State','ALL','All Column Values','ALL','All Column Values',…,'Instruction','15748311887.30','9026.89')` → gold `(2025, NULL, NULL, instruction, 15748311887.3, 9026.89)` MATCH (also the global max of all years).
- `expenditure_amount` min: bronze `('School','7830648','State Specialty Schools II- Excelsior Village Acad','0648','Excelsior Village Academies','KK,01,02,03','School Administration','-322180.34','-3661.14')` → gold `(2025,'7830648','0648',school_administration,-322180.34,-3661.14)` MATCH (one of the 3 new school-only charters).
- `expenditure_per_pupil` max: bronze `('School','667','Gwinnett County','8012','Transportation Facility','N/A','Transportation','150859690.87','150859690.87')` → gold `(2025,'667','8012',transportation,150859690.87,150859690.87)` MATCH (the per-pupil == amount artifact).
- `expenditure_per_pupil` min: bronze `('School','636','Columbia County','8013','Maintenance Facility','N/A','Transportation','-188471.08','-188471.08')` → gold MATCH.
- Global extremes from earlier years (unchanged gold): 2021 global min `('675','8014','Other Auxillary Facility','Instruction','-37959538.34','-37959538.34')` → gold `(2021,'675','8014',instruction,-37959538.34,-37959538.34)` MATCH.

**2025 targeted traces (each MATCH):**
- State: `Debt Services 8832814.67 / 5.06`, `Instruction 15748311887.30 / 9026.89`, `School food Services 17610191.96 / 10.09` → gold state rows identical.
- Standard district DeKalb `644`: bronze `('District','644','DeKalb County','ALL',…,'Instruction','933484202.79','9982.40')`, `Transportation 86169615.04 / 921.47`, `Debt Services 0.00 / 0.00` → gold `(2025,'644',NULL,instruction,933484202.79,9982.4)` etc.
- Traditional school with a true per-pupil value, Buford Elementary `764/0196` (grade span `PK,KK`): bronze `Instruction 6144672.17 / 14700.17`, `Media 111124.68 / 265.85`, `Debt Services 5952.69 / 14.24` → gold identical.
- Former DOE OTHER program under a RESA code, Cedarwood GNETS Program `880/6412` (First District RESA): bronze `('School','880','First District RESA','6412','Cedarwood GNETS Program','N/A','Instruction','217962.28','217962.28')`, `General Administration 12515.81 / 12515.81` → gold school rows identical. A RESA central office: Metro RESA `856/8010` `Instructional Support 5455964.06 / 5455964.06` → gold MATCH. No 2025 district row exists for `856` in bronze or gold.
- Charter with school rows but no 2025 district row, Georgia Cyber Academy `7820120`: bronze rows by level `[('School','0120','Georgia Cyber Academy (Virtual)',11)]` (no District rows); bronze `Instruction 88669558.38 / 8847.49` → gold `[('schools','0120',11)]`, `(2025,'7820120','0120',instruction,88669558.38,8847.49)` MATCH.
- Grade-span school with per-pupil == amount, Cass High School `608/0577` (`09,10,11,12`): bronze `Instruction 159948.64 / 159948.64` → gold `(2025,'608','0577',instruction,159948.64,159948.64)` MATCH (2024 gold: `150233.51 / 150233.51`). Other Bartow schools carry true values (e.g. `608/0101` instruction `6334016.72 / 9009.98`).

**One ordinary trace per earlier era (all MATCH):** Era 4 2011 Davidson Magnet `721/4562` Instruction `3598663.11 / 5033.1`; Era 3 2013 Pickens MS `712/0189` Instructional Support `9897.31 / 20.53` (FTE 482); Era 3 2012 3-digit code Howard HS bronze `('611','105',…,'5751295.96','5135.09','1120')` → gold `('611','0105',…)` (zfill); Era 2 2021 district Rome City `785` School Administration `3426770.77 / 536.35`; Era 1 2024 DOE OTHER real institution `644/6015` International Student Center `4191749.41` → gold school row; Era 1 2024 DOE OTHER `INSTN_NUMBER=ALL` Metro RESA `856` Instructional Support `4135342.97` → gold district row.

**4c sentinel year-attribution:** N/A. Year comes from the file's single `SCHOOL_YEAR` / `LONG_SCHOOL_YEAR` value, which must agree with the filename year (hard stop). The year literals in the transform are era bounds inside quality-check SQL, not parsing.

**4d aggregate reconciliation (aggregates come from bronze):**
- State vs district sums per function (gold): max |state − all-district sum| = 6e-8 (2011), 0.47 (2012), 0.0 (2013); max |state − standard-district sum| ≤ 2.4e-7 in every year 2014-2025. 2014 renovation_and_capital_projects all/state = 5.3127, excess 9,591,151.94 = the charter rows exactly (RESA 0.0). 2025 all/state: debt_services 1.3395 (excess 2,998,305.32, all charter), school_food_services 1.0782. This matches the new check and prose.
- 2025 school vs district (statewide by function): school/district − 1 from 0.0013 (transportation) to 0.5181 (debt_services); overall 0.01746. This matches "0.1-52% per function, 1.7% overall". School rows under codes with no 2025 district row: 693 rows, 63 entities, 45 codes (29 charters + 16 RESA codes). They sum to $440.6M (charters $383.2M, RESA-coded $57.4M), against an overall excess of $429.6M. The prose's "because" is correct.
- Impossibly-low screen 2025: 2 of 2,233 district rows fall below their largest school row (`639` and `649` general_administration). In both, the sum of school rows equals the district row exactly (a negative school row elsewhere). Not a violation.
- Within-district: 21 of the 203 districts with district rows differ from their school-row sum by more than $1 in some function in 2025, against 18 in 2024 and 12 in 2022-2023. This is source composition (e.g. `716` general_administration: school rows sum 0.00 vs district row 1,185,918.77), not a transform effect, and is covered by "treat each detail level as its own published series".

**4e dedup tie-break:** N/A. Each file is one year, and there are no `duplicate_rows_deduped` events.

**4f suppression semantics:** no suppression markers in any file (2025: 0 cast NULLs). The NULL per-pupil path traced: 2013 bronze `('7830410','0410','Atlanta Heights Charter School','K-12 Expenditures','Debt Services','0',None,None)` → gold `(2013,'7830410','0410',debt_services,0.0,NULL)`. 2013 has 286 NULL bronze per-FTE expenditure rows, 176 of them RESA district rows.

## Validation Cross-Read

`_validation.json`: passed, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (45 files), `grain_uniqueness`, `contract_quality_sql` ("All 9 contract quality checks pass") and `foreign_keys` ("district_code -> districts: all 257 keys resolve"; "school_code -> schools: all 3907 keys resolve", against the dimensions rebuilt today) all pass. Contract `schema_hash`: `f87003f1c86b66a23d9bbff2d9be52e9cc0d51ab3dc8843636c6532f81ebee6c`, unchanged from the pre-refresh contract. `version: 1.0.0`, unchanged.

**Contract diff vs the pre-refresh contract:** only prose (publisher GOEWS in `purpose`, tags, `source`, `source_url`; rewritten limitations and column descriptions), the year range (2011-2025, summary, `available_years` + 2025, example queries now on 2025), derived `value_coverage` (`last_year: 2025`, `rows: 47155` = 518,705 / 11), and quality-check prose ("15 bronze files") plus the three new checks. No column, type, enum, grain or FK change, so 1.0.0 is correct under the version policy.

**The three new quality checks, verified independently:**
- `school_entities_carry_all_11_functions`: bronze scan over all 15 files gives `bronze school entity-years: 43834 partial: 0`, and gold gives the same (43,834, 0). The old prose ("school rows may publish partial function sets") was wrong for the approved 2011-2024 data too. The correction is right.
- `state_equals_district_sum_by_era`: true (numbers in 4d). The SQL's standard-district filter (`LENGTH = 3 AND NOT BETWEEN '850' AND '888'`) matches the gold composition: no other 3-digit codes appear at district detail (180 standard districts every year except 179 in 2018).
- `per_pupil_verbatim_aggregate_rows_only_resa`: true. Non-RESA aggregate verbatim nonzero rows = 0 in all years. RESA district rows: nonzero rows all verbatim in 2011-2012 and 2015-2024 (e.g. 2024 91/91, 2011 67/67); 2013 and 2014 have 176/176 NULL; no RESA district rows in 2025.

**§4b masking audit:** no `_null_*` helpers, no `masked_values` section, `unit: currency` with negatives preserved. N/A. `strict=False` cast: 0 cast-induced NULLs in 2025, and `expenditure_amount_never_null` pins the amount column.

**§15b coverage judgment:** adequate. State completeness, district and school 11-function completeness, state/district era identity, the aggregate-row per-pupil artifact scope, amount never NULL, and per-pupil NULL years are all pinned. No obvious invariant is missing.

**v1 parity (verbatim):**
```
v1 entry present: False
DIFFERS from v1
  v1:  None
  now: 2aec84b7d267563c393e485bd4dde7ecb9959a0a718ef4e1f4ed79000fbb3864
```
N/A: no v1 baseline. The topic was minted in the 2026-07 §2a split; `docs/rebuild/v1-baseline.yaml` carries only `education/gosa/revenues_and_expenditures`. The approved baseline (`68558893…`) equals the pre-refresh snapshot hash exactly. The current hash differs only by the added 2025 partition (all 2011-2024 files byte-identical).

## Cross-Era Consistency

- **No overlap years.** One file per year; dedup removed 0 rows.
- **Cross-year NULL sweep (3c):** no flags. `expenditure_per_pupil` NULLs: 13 (2012), 286 (2013), 176 (2014), 0 elsewhere, 2025 included.
- **State-level continuity (3d):** state total by year rises smoothly. 2024 → 2025 is ×1.097 ($22.31B → $24.47B), and per-FTE sum ×1.096. No >10x jump and no revert-next-year level shift. Per function 2024 → 2025: instruction 1.095, pupil_services 1.159, instructional_support 1.152. renovation_and_capital_projects 0.371 ($36M → $13.4M) is a small, historically volatile series (prior swings 0.21-4.33x).
- **Era 1 within-era change, 2024 → 2025:** district entities 248 → 203 (RESA 16 → 0, charters 52 → 23, standard 180 → 180). School entities 3,218 → 3,245 (non-traditional 845 → 846: 8xxx 652 → 653, 6/7xxx 193 → 193). RESA-coded school rows 374 → 374. 856 of 2024's 866 real-institution DOE OTHER entities appear as 2025 `School` rows. The school slice stays comparable with 2023-2024.
- **Per-pupil artifact by year (gold, nonzero school rows with per-pupil == amount):** 2011 3,253 (90.9% on 6xxx-8xxx codes), 2012 3,116, 2017 3,116 (91.1%), 2019 3,203 (90.4%), 2020 3,062 (93.6%), 2021 3,018 (94.0%), 2022 3,050 (94.8%), 2023 3,140 (2023 bronze: 9,526/9,526 DOE OTHER rows verbatim + 151 School nonzero rows), 2024 18,747/18,747 (35,398/35,398 school rows incl. zeros), 2025 3,375/18,228 (93.96% on 6xxx-8xxx; 890 entities = 825 with grade span `N/A` + 65 with a grade span; 2,290 true-value entities; 0 entities mixed). 2013-2016 and 2018: 0, 0, 1, 42, 15. All match the served prose ("about 3,000 school rows a year, 90-95% … non-traditional").
- **Non-traditional school coverage:** 6xxx-8xxx entities 873, 819, 0, 0, 0, 0, 889, 0, 886, 841, 837, 847, 847, 845, 846 (2011-2025). School/state total 0.740, 0.750, 0.743, 0.801, 0.797 in 2013-2016 and 2018. This matches "~650 central-office/facility and ~200 program entities", "~2,260 entities" and "roughly 74-80%".
- **District-row coverage gaps outside 2025 (see Fix 1):** standard districts with district rows are 180 every year except 2018 (179). Talbot County `730` has 72 rows in 2017, 0 rows in the 2018 file (both buckets, all levels) and 83 in 2019. Charters with school rows but no district row: 2018 `7820618` (11 school rows, no district or revenue rows); 2019 `7830620` and `7830621` (11 school rows each, no district rows).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` per era; the 2025 file has the same 12 columns; full 2025 join shows 0 loss |
| Era routing | PASS | 2025 detected `era_1` (manifest); detail map covers its 3 levels; DOE OTHER split records nothing for 2025 |
| Filter logic | PASS | Only the revenue-bucket filter (1,224 rows in 2025 = bronze revenue count); unknown bucket values hard-stop |
| Normalization map completeness | PASS | 11/11 labels; 2025 introduces no new label |
| `strict=False` casts | PASS | 0 cast-induced NULLs in 2025 (and all years per manifest null counts) |
| Dedup keys + tie-break | PASS | Collision guard before dedup; 0 removals |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` `2024-25` → 2025 = filename year |
| §4b masks (5b) | N/A | None; negatives preserved |
| Contract prose vs source (Step 6) | FLAG (LOW) | "district rows [complete] through 2024" is false for 2018-2019 (Fix 1); all other new 2025 claims verified |

## Required Fixes

### Fix 1: Limitations claim district rows are complete through 2024; 2018 lacks Talbot County and 2018-2019 lack three charters' district rows
- **Severity**: LOW
- **Issue**: The rewritten served `limitations` say "(state rows are complete in every year, district rows through 2024; see the 2025 coverage change below)". This is false outside 2025. Talbot County (`730`, a standard district) is absent from the 2018 bronze file entirely, in both buckets and at every detail level, so gold 2018 has no Talbot rows, and the 2018 state row (= sum of the 179 published standard districts) excludes it. Three charters have school rows but no district row: `7820618` Coastal Plains Charter High School in 2018, and `7830620` International Charter Academy of Georgia and `7830621` SLAM Academy of Atlanta in 2019. The data is faithful to bronze. Only the served description overclaims. The impact is small (one district-year, three charter-years), but the sentence is a new grounding claim from this refresh, and the 2025 prose presents school-only charters as new when 2018-2019 already had them.
- **Evidence**: Bronze: `2017 rows for 730: 72`, `2018 rows for 730: 0 0`, `2019 rows for 730: 83`. 2018 school rows under codes with no district row: `('7820618', 'State Charter Schools- Coastal Plains Charter High School - Candler Campus', '0618', …)`, bronze `2018 7820618 [('K-12 Expenditures', False, 11)]` (school rows only, no revenue rows). 2019: `('7830620', … 'International Charter Academy of Georgia')`, `('7830621', … 'SLAM Academy of Atlanta')`, each `[('K-12 Expenditures', False, 11)]`. Gold standard districts with district rows: 180 in every year except 179 in 2018 (`std codes in 2017 missing this year: ['730']`).
- **Location**: `_emit_contract()` → `limitations` in `src/etl/education/gosa/k12_expenditures/transform.py` (and the matching docstring bullet "The 2025 file (2024-25) publishes fewer district entities"). Optionally the sibling `k12_revenues` limitations, since Talbot is missing from its 2018 revenue rows too.
- **Suggested fix**: Replace the parenthetical with an exact statement, e.g. "(state rows are complete in every year; district rows cover every entity with school rows except Talbot County (730), which is absent from the 2018 file entirely, so the 2018 state row excludes it too, three charters with school rows but no district row in 2018-2019 (7820618 in 2018; 7830620 and 7830621 in 2019), and the 2025 coverage change below)". Re-run the transform to re-emit the contract. Prose only: gold, `schema_hash` and version are unchanged.

## Notes

- `schema_hash` `f87003f1c86b66a23d9bbff2d9be52e9cc0d51ab3dc8843636c6532f81ebee6c` (unchanged); version 1.0.0; validation 24/0/0; 9 contract quality checks pass.
- The gold hash is now `2aec84b7d267563c393e485bd4dde7ecb9959a0a718ef4e1f4ed79000fbb3864`. `topic-status.yaml` still holds the pre-refresh baseline `68558893…`, so drift detection will flag the topic until `/approve-topic` re-captures it.
- Optional prose precision, not a contradiction: the "34 RESA programs (GNETS and others)" in the limitations and transform docstring are 16 RESA Central Offices (`8010`), 6 Other Auxiliary Facilities and 12 GNETS or academy programs. In 2023 and 2024 these 34 entities' school rows sum exactly to the 16 RESA district rollups (2023 $43,186,255.59 = $43,186,255.59; 2024 $48,330,833.42 = $48,330,833.42). Saying that a RESA's 2025 total is the sum of its school-detail rows ($57,384,114.36 statewide) would help grounded answers.
- Sibling consistency: the counts and scoping in `contracts/education/k12_revenues.odcs.yaml` agree with this contract (16 RESAs 2011-2024 only, 29 of 52 charters without 2025 district rows, 203 = 180 + 23 entities, RESA-only per-pupil artifact). The same 203 district codes carry revenue and expenditure rows in 2025 (symmetric difference empty). One difference that is the sibling's to fix: `k12_revenues` still says "State rows are published independently of district rows". Revenue gold shows the same era identity as here (max |state − all districts| 0.0 / 0.43 / 1.5e-8 in 2011-2013; max |state − standard districts| ≤ 7.5e-9 in 2014-2025).
- Cass High School (`608/0577`) shows only $159,948.64 instruction in 2025 ($150,233.51 in 2024), with per-pupil equal to the amount. This is small for a comprehensive high school, but it is verbatim bronze in both years and the contract already flags such rows. Not a transform issue.
- Scratch scripts for this review: `<scratchpad>/k12exp_review/`.
- Known environment issue, not a topic finding: `scripts/check_contracts.py` fails locally on every contract because the installed datacontract-cli predates apiVersion v3.2.0.
