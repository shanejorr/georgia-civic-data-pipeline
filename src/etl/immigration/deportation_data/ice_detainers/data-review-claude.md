# Data Review: ice_detainers

**Date**: 2026-09-06 (re-review after the key-metric change, the third dedup rule, and the Irwin County limitations note)
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Every gold value I recomputed from the four FOUO workbooks (Georgia rows, `State == 'GEORGIA'`) matches: the five state annual totals (881 / 3,715 / 5,505 / 12,237 / 10,900 detainers; 93 declined and 19,148 honored in the window), all 47 monthly `all`-cells, every demographic / criminality / ice_program / citizenship breakdown (0 mismatches across 185 cells), five deep cross-cells, and the Gwinnett, DeKalb, Cobb, Fulton, Tift, Echols and Irwin county rows in every year. The dedup chain reproduces exactly (34,887 → 34,225 → 33,720 → 33,238, per-year drops 55/160/206/291/937 = the manifest's `filtered_explicit`), and county-published + state-only + withheld people sums to the state total in every year. The three post-review changes landed correctly: the contract has exactly one `key_metric` (`num_detainers`), no `metric_component` markers, and the schema-object pointer; the superseded rows carry no declined/honored outcome (structurally impossible — the lift reason is one column, and the 482 rows carry only the superseding label); `limitations` names the Irwin County Detention Center as state-only. v1 parity: N/A (no baseline entry). Two served-prose fixes remain: the contract describes every counted row as a 48-hour hold request while 20.5% of counted Georgia rows are I-247G advance-notification requests, and the `num_detainers_honored` description still lists "superseded" among the outcomes inside `num_detainers`.

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Status |
|--------|-------------|--------------------|----------|--------|
| `demographic` | 3 | 3 (`Male`, `Female`, `Unknown`) | 0 | PASS |
| `criminality` | 4 | 3 | 0 | PASS |
| `ice_program` | 27 (shared) | 11 | 0 | PASS |
| `citizenship_country` | 145 (effective per-value map) | 145 | 0 | PASS |
| `detention_facility_county` | 219 | 219 | 0 | PASS |
| `city_county` | 31 | 31 | 0 | PASS |

**2a Completeness.** Every value the structure doc lists for `Detainer Prepared Criminality` (3), `Gender` (3) and `TOD Final Program` (14) is in the map; Georgia saw 11 of the 14 programs (no `Law Enforcement Area Response Units`, `Violent Criminal Alien Section`, `Joint Criminal Alien Response Team`) — a Georgia-distribution fact, not a routing gap (all four workbooks contribute rows; see the file → calendar-year cross-tab below). `border_patrol` is in the shared vocabulary with 0 Georgia rows in every year, as the contract description says.

**2b Correctness — every entry:**

`demographic`: `Male` → `male` ✓, `Female` → `female` ✓, `Unknown` → `all` (recorded as `all`; contributes to the total only; 1,963 counted rows = 5.9%) ✓ — matches the domain rule (no gender-unknown key in the demographics dimension).

`criminality`: `1 Convicted Criminal` → `convicted_criminal` ✓, `2 Pending Criminal Charges` → `pending_criminal_charges` ✓, `3 Other Immigration Violator` → `other_immigration_violator` ✓, `3 Other` → `other_immigration_violator` ✓ (not seen in Georgia).

`ice_program` (Georgia-seen entries): `ERO Criminal Alien Program` → `criminal_alien_program` ✓; `287G Program` → `287g_program` ✓ and `287g Task Force` → `287g_task_force` ✓ (kept distinct, per the domain doc); `Fugitive Operations` → `fugitive_operations` ✓; `Alternatives to Detention` → `alternatives_to_detention` ✓; `Detained Docket Control` / `Non-Detained Docket Control` → `docket_control` ✓; `Detention and Deportation`, `Mobile Criminal Alien Team`, `Juvenile`, `ERO Criminal Prosecutions` → `other` ✓ (34 rows in 2025 in total). The 16 unseen shared entries are the sub_topic vocabulary and are semantically right for the detainers source.

`citizenship_country` (23 named-country entries): `MEXICO`→`mexico`, `GUATEMALA`→`guatemala`, `HONDURAS`→`honduras`, `VENEZUELA`→`venezuela`, `EL SALVADOR`→`el_salvador`, `COLOMBIA`→`colombia`, `NICARAGUA`→`nicaragua`, `CUBA`→`cuba`, `HAITI`→`haiti`, `BRAZIL`→`brazil`, `PERU`→`peru`, `INDIA`→`india`, `ECUADOR`→`ecuador`, `DOMINICAN REPUBLIC`→`dominican_republic`, `JAMAICA`→`jamaica`, `CHINA, PEOPLES REPUBLIC OF`→`china`, `NIGERIA`→`nigeria`, `SENEGAL`→`senegal`, `RUSSIA`→`russia`, `VIETNAM`→`vietnam`, `KOREA`→`south_korea` and `SOUTH KOREA`→`south_korea` (both ICE spellings of the ROK; no `NORTH KOREA` label appears in Georgia), `MAURITANIA`→`mauritania` — all ✓. `UNKNOWN` → `unknown` ✓ (the only unknown-type label seen). All 121 remaining labels → `other`, scanned individually; the ones worth naming: `GEORGIA` (the country) → `other` ✓ (not confused with the state), `TAIWAN` and `HONG KONG` → `other` ✓ (not folded into `china`), `USSR`, `PALESTINE BORN BEFORE 1948`, `DEM REP OF THE CONGO` / `CONGO` → `other` ✓. `other` is 421 of 12,237 (3.4%) in 2025. Gold enum = 22 named + `other` + `unknown` (+ `all`) — matches the shared vocabulary exactly.

`detention_facility_county` (219 entries, the receiving jail's county). Verified in three groups, each against the bronze `City`:

- *State-only (25 entries, 2,918 counted detainers)*: `GEORGIA DEPT OF CORRECTIO` (1,502), `USM N DIST GEORGIA` (427), `ATLANTA U.S. PEN.` (322), `JESUP FED.CORR.INST.` (223), `US MARSHALS, N.DIST.GA` (94), `GEORGIA DIAG & CLASS STATE PRISON` (84), `US MARSHALS, MIDDLE DIST.GA` (74), `US MARSHALS, S.DIST.GA` (48), `IRWIN COUNTY DETENTION CENTER` (32, city OCILLA — private federal-contract facility, correctly overridden despite its county token), `ATLANTA DIST. HOLD RM` (28), `ROBERT A DEYTON DETENTION FAC` (26, LOVEJOY — USMS/ICE contract), `STEWART DETENTION CENTER` (17, LUMPKIN — ICE contract), `FOLKSTON D RAY ICE PROCESSING CTR` (13), `MCRAE CORRECTIONAL FACILITY, CCA` (5), `COFFEE CORRECTIONAL FACILITY` (5, NICHOLLS — GDC contract prison), `MCRAE WOMEN?S FACILITY - 287(G)` (4), `JENKINS CORRECTIONAL FACILITY` (3, MILLEN — GDC contract prison), `NYAP DULUTH GA` (2), `GEORGIA STATE PRTL PST 10` (2, AMERICUS — state patrol post), `GALHOUN STATE PRISON` (2, sic), `FOLKSTON ANNEX IPC`, `LIRS-BCS ATLANTA TFC (GA)`, `NATIONAL YOUTH ADVOC PRG - GA`, `SAVANNAH HOLD ROOM`, `LIRS - CHRIS 180 ATLANTA TFC` (1 each). All are statewide, federal, ICE, federal-contract or ORR entities — ✓ under the documented rule.
- *Override / spelling fixes (3)*: `BROOKHAVEN PD` → DeKalb ✓ (city misfiled as ATLANTA); `CLARK COUNTY JAIL` → Clarke ✓ (city ATHENS); `TRUETLEN COUNTY SHERIFF` → Treutlen ✓ (city SOPERTON).
- *City tier (31 facilities, no county token)*: `ACWORTH POLICE DEPT.`→Cobb, `ALPHARETTA POLICE DEPT`→Fulton, `ATLANTA CITY DET CTR`→Fulton, `ATLANTA PRETRIAL DETN CTR`→Fulton, `BYRON POLICE DEPT`→Peach, `CEDARTOWN POLICE DEPARTMENT`→Polk, `CHAMBLEE POLICE DEPT`→DeKalb, `CLAXTON POLICE DEPT`→Evans, `COLLEGE PARK POLICE DEPARTMENT`→Fulton, `COLUMBUS POLICE DEPARTMENT`→Muscogee, `CSC SO.FULTON MUNIC.JAIL`→Fulton (UNION CITY), `DORAVILLE CITY JAIL`→DeKalb, `DOUGLAS POLICE DEPARTMENT`→Coffee (city DOUGLAS, 7 rows — correctly *not* Douglas County; `DOUGLAS COUNTY SHERIFF`/DOUGLASVILLE → Douglas, 346 rows), `EAST POINT POLICE DEPT`→Fulton, `EATONTON POLICE DEPARTMENT`→Putnam, `EMERSON PD`→Bartow, `FAIRBURN POLICE DEPT`→Fulton, `FOREST PK CITY JAIL`→Clayton, `GROVETOWN POL DEPT`→Columbia, `HOLLY SPRINGS POLICE DEPARTMENT`→Cherokee (city recorded as CANTON; Holly Springs is in Cherokee — ✓), `KENNESAW CITY JAIL`→Cobb, `LILBURN PD`→Gwinnett, `MARIETTA POLICE DEPT`→Cobb, `N FULTON C J ALPHARETTA`→Fulton, `PEACHTREE CITY POLICE DEPT`→Fayette, `POOLER POLICE DEPARTMENT`→Chatham, `QUITMAN POLICE DEPARTMENT`→Brooks (city QUITMAN; `QUITMAN COUNTY SHERIFF`/GEORGETOWN → Quitman — both ✓), `ROME POLICE DEPT`→Floyd, `ROSWELL CITY JAIL`→Fulton, `SANDY SPRINGS PD`→Fulton, `SMYRNA CITY JAIL`→Cobb, `TURNER COUNT SHERIFF`→Turner (typo defeats the token; city ASHBURN resolves it), `VILLA RICA POLICE DEPARTMENT`→Carroll, `WEST POINT POLICE DEPARTMENT`→Troup, `WOODSTOCK POL DEPT`→Cherokee. All ✓.
- *County-token tier (160 facilities)*: `<NAME> COUNTY|CO ...` → Name. Checked every one; the cases where the city would mislead all resolve to the token, correctly: `MONROE COUNTY JAIL`/FORSYTH → Monroe, `MACON COUNTY SHERIFF`/OGLETHORPE → Macon, `BIBB COUNTY SHERIFF`/MACON → Bibb, `MORGAN COUNTY DET. CENTER`/MADISON → Morgan, `CALHOUN COUNTY SHERIFF`/MORGAN → Calhoun, `CLAY COUNTY SHERIFF`/FORT GAINES → Clay, `JONES COUNTY SHERIFF/JAIL`/GRAY → Jones, `MITCHELL COUNTY JUS.CENTER`/CAMILLA → Mitchell, `ATHENS-CLARKE CO. JAIL` → Clarke, `CHEROKEE CO JAIL GA` → Cherokee, `PAULDING CO GEORGIA` → Paulding, `ROCKDALE COUNTY GA. JAIL` → Rockdale, `HALL CO JAIL` + `HALL COUNTY JAIL` → Hall, `TELFAIR COUNTY JAIL` + `TELFAIR COUNTY SHERIFF` → Telfair, `GLYNN COUNTY DETENTION CENTER` + `GLYNN COUNTY POLICE DEPT` → Glynn, `STEWART COUNTY SHERIFF` → Stewart (distinct from the state-only detention center). No facility lacks both a token and a mapped city (0 `unmapped_city`), and no hand-authored county name fails the dimension lookup.

`city_county` (31 entries): the effective slice of `CITY_TO_COUNTY` — the same 31 placements as the city tier above, all ✓.

**2c Contract cross-check.** `gold_values_produced` ⊆ contract enum for every categorical (`demographic` 3 = 3; `criminality` 3 + all; `ice_program` 7 produced of 8 + all — `border_patrol` zero-filled; `citizenship_country` 24 of 24 + all). ✓

**2d Unmapped.** 0 for all six maps. ✓

**2e Asian/PI conflation.** N/A — `demographic` is ICE's gender determination only (`all`/`female`/`male`); no race buckets, no `pct_asian` column.

**2f Mutual exclusivity.** PASS — single convention (`female`, `male` in the `gender` category; `Unknown` → total only). The contract check `state_gender_parts_within_total` enforces `male + female ≤ all`.

**Row-count reconciliation** (Georgia rows; calendar year from `Detainer Prepared Date`, zero unparseable, min 2022-10-01, max 2026-08-06 — nothing outside the coverage window, matching the manifest's absence of coverage-filter events):

| Year | GA bronze rows | − exact dup | − `Duplicate` | − `Superseding` | Counted | Manifest `filtered_explicit` | Gold rows (state + county) |
|------|---------------:|------------:|--------------:|----------------:|--------:|-----------------------------:|---------------------------:|
| 2022 | 936 | 1 | 13 | 41 | **881** | 55 ✓ | 10,800 + 159 = 10,959 ✓ |
| 2023 | 3,875 | 8 | 53 | 99 | **3,715** | 160 ✓ | 35,100 + 159 = 35,259 ✓ |
| 2024 | 5,711 | 7 | 63 | 136 | **5,505** | 206 ✓ | 35,259 ✓ |
| 2025 | 12,528 | 35 | 133 | 123 | **12,237** | 291 ✓ | 35,259 ✓ |
| 2026 | 11,837 | 611 | 243 | 83 | **10,900** | 937 ✓ | 24,300 + 159 = 24,459 ✓ |
| Total | 34,887 | 662 | 505 | 482 | **33,238** | 1,649 ✓ | 141,195 ✓ |

Gold row counts are the full cross product 13 × 3 × 4 × 9 × 25 = 35,100 state rows per full year (4 month tokens in 2022, 9 in 2026) plus 159 county rows per year; total 141,195 = manifest `total_gold` = parquet row count. The 662 exact-duplicate groups are all within a single workbook (656 pairs + 3 triples; none cross-file). File → calendar-year cross-tab of counted events: FY2023 → 881 (2022) + 2,677 (2023); FY2024 → 1,038 + 3,943; FY2025 → 1,562 + 8,848; FY2026 → 3,389 + 10,900 — year comes from the event date, not the file label.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| `Detainer Prepared Date` | `year`, `month` | MAPPED |
| `State` | (Georgia filter) | MAPPED |
| `Detention Facility` + `City` | `county_fips` | MAPPED (3-tier lookup; 91.2% placed, 2,918 state-only) |
| `Detainer Lift Reason` | `num_detainers_declined`, `num_detainers_honored`; `Duplicate` / `Superseding` exclusions | MAPPED |
| (row count) | `num_detainers`; `detainer_decline_rate` = declined / detainers | MAPPED |
| `Detainer Prepared Criminality` | `criminality` | MAPPED |
| `TOD Final Program` | `ice_program` | MAPPED |
| `Citizenship Country` | `citizenship_country` | MAPPED |
| `Gender` | `demographic` | MAPPED |
| `Detainer Type`, `Detainer Prepared Threat Level`, `Birth Year`, `AOR`, `Processing Disposition` | — | CORRECTLY EXCLUDED (deferred under the domain's categorical budget; bronze kept). See Fix 1 on `Detainer Type`. |
| `Detention Facility Code`, `Alien File Number`, `Anonymized Unique Identifier`, `Felon`, `Apprehension *`, `Sentence *`, `MSC *`, `Entry *`, case-lifecycle columns, the Yes/No flag family, `Birth Country` | — | CORRECTLY EXCLUDED (reasons in the structure doc hold; PII columns dropped after the header lift and never used except in the 44-column exact dedup) |

No gold column lacks a bronze source. The structure doc's Gold Schema Classification still names `detainer_decline_rate` as the key metric with `metric_component` counts — stale relative to change 1 (documentation only, not served; noted in Notes).

**Contract prose fidelity (contradictions only):**

- `purpose` (served) says "A detainer asks a jail to hold someone up to 48 hours past release so ICE can take custody", and every metric description speaks of "detainers"; the bronze `Detainer Type` values show 6,805 of the 33,238 counted Georgia rows (20.5%) are `I247G - Request for Advance Notification of Release`, a notification request that does not ask for a hold. → Fix 1.
- `num_detainers_honored` description: "other outcomes (released before ICE arrived, prosecutorial discretion, **superseded**, still outstanding) are not broken out" — superseded rows are now excluded from `num_detainers` entirely (change 2), so they are not an outcome inside it. → Fix 2.
- Everything else checked agrees with the bronze: coverage window and partial years; 740,601 vs ~610K; the three dedup rules; 91.2% / 2,918 state-only (recomputed: 30,320 placed of 33,238); 32% outstanding (10,627 / 33,238 = 31.97%; 27.1% nationally); 93 declines; 159 × 5 grid; Irwin County Detention Center state-only (32 detainers, OCILLA; and no `IRWIN COUNTY SHERIFF` facility exists in the Georgia rows, so every Irwin county cell is NULL — the sentence stays accurate); `border_patrol` has no Georgia detainers; the decline rate "publishes in a handful of county-years" (5 cells).

## Value-Level Spot Checks

All bronze figures below are recomputed from the Georgia rows of the four workbooks after the three dedup rules (`ga_events`, 33,238 rows), with declined = `Detainer Lift Reason == 'Detainer Declined by LEA'` and honored = `'Booked into Detention'`.

**4a Extreme rows.**

| Metric | Extreme | Gold cell | Bronze recompute | Verdict |
|--------|---------|-----------|------------------|---------|
| `num_detainers` global max | 2025 state `all` | 12,237 | 12,237 (12,528 raw − 35 − 133 − 123) | MATCH |
| `num_detainers` monthly max | 2026-06 state `all` | 1,669 / 4 declined / 1,002 honored | 1,669 / 4 / 1,002 | MATCH |
| `num_detainers` county max | Gwinnett (13135) 2026 | 1,444 | 1,444 (Gwinnett County Jail + Lilburn PD) | MATCH |
| `num_detainers_declined` max | 2025 state `all` | 33 | 33 | MATCH |
| `num_detainers_declined` monthly max | 2025-12 | 12 | 12 (Clayton 5, Gwinnett 3, Baldwin/DeKalb/Barrow/Franklin 1 each) | MATCH |
| `num_detainers_honored` max | 2025 state `all` | 7,578 | 7,578 | MATCH |
| `detainer_decline_rate` max = 1.0 | 36 state cells, all with `num_detainers = 1` | e.g. (2022, 11, male, convicted_criminal, criminal_alien_program, jamaica) = 1 / 1 / 0 / 1.0 | bronze: one row, `2022-11-22`, `Male`, `1 Convicted Criminal`, `ERO Criminal Alien Program`, `JAMAICA`, `Detainer Declined by LEA`, `CLAYTON COUNTY JAIL`; the (2022, 11, all, all, all, jamaica) cell = 3 / 1 / 2 / 0.333 matches the three Jamaica rows | MATCH |
| `num_detainers` min = 0 | e.g. (2023, all, male, other_immigration_violator, fugitive_operations, all) | 0 / 0 / 0 / NULL | 0 rows | MATCH (zero-filled grid, rate NULL) |

**4b Ordinary traces (one era).**

- State annual totals, all five years, all three counts: MATCH (table in Summary).
- All 47 monthly `all`-cells (2022-10 … 2026-08): 0 mismatches; e.g. 2022-10 = 326 / 1 / 167, 2025-01 = 709 / 0 / 400, 2026-08 = 256 / 0 / 75 (6-day partial month).
- Demographic (10 cells), criminality (15), ice_program (40), citizenship (120) annual state cells: 0 mismatches; e.g. 2025 female = 998 / 3 / 586, male = 10,473 / 29 / 6,639 (766 `Unknown` in the `all` only); 2025 `287g_program` = 1,038 / 0 / 606 vs `287g_task_force` = 131 / 4 / 96; 2025 mexico = 5,224 / 9 / 3,159.
- Deep cross-cells: (2025, 06, female, convicted_criminal, criminal_alien_program, mexico) = 2 / 0 / 2 ✓; (2026, 01, male, pending_criminal_charges, 287g_program, guatemala) = 7 / 0 / 7 ✓; (2022, 11, all, all, docket_control, honduras) = 0 ✓; (2024, all, female, all, all, unknown) = 1 / 0 / 0 ✓.
- County rows (hand-built from facility names, independent of the transform's resolver):

| County | Year | Gold det / dec / hon / rate | Bronze det / dec / hon | Verdict |
|--------|------|-----------------------------|------------------------|---------|
| Gwinnett 13135 | 2022 | 158 / NULL / 51 / NULL | 158 / 3 / 51 | MATCH (declined 3 → withheld, rate co-nulled) |
| Gwinnett | 2023–2025 | 736 / 5 / 318 / .00679; 936 / 6 / 528; 1,355 / 6 / 749 | same | MATCH (Gwinnett jail 2025: 1,379 raw − 3 − 6 − 18 = 1,352 + Lilburn PD 3) |
| Gwinnett | 2026 | 1,444 / NULL / 805 | 1,444 / 3 / 805 | MATCH |
| DeKalb 13089 | 2022–2026 | 47 / 145 / 389 / 1,020 / 839 detainers; honored 19 / 52 / 167 / 638 / 434; declined NULL every year | same; declined 1 / 0 / 1 / 3 / 2 | MATCH |
| Cobb 13067 | 2022–2026 | 59 / 294 / 427 / 620 / 668; honored 22 / 130 / 234 / 372 / 359; declined NULL | same; declined 1 / 1 / 2 / 0 / 0 | MATCH |
| Fulton 13121 | 2025 | 489 / 5 / 176 / .01023 | 489 / 5 / 176 | MATCH |
| Tift 13277 | 2022 | 5 / NULL / NULL | 5 / 0 / 2 | MATCH (honored 2 → withheld) |
| Echols 13101 | 2023–2026 | NULL everywhere | 1 / 2 / 2 / 1 | MATCH (all below 5) |
| Irwin 13155 | all | NULL everywhere | no sheriff facility in the source | MATCH |

**4c Sentinel year-attribution (Risk 3).** `FILE_RE` extracts the workbook's FY label for provenance only (`record_file` / `record_read_loss`); gold `year`/`month` come from `Detainer Prepared Date`. The FY2023 workbook contributes 881 rows to calendar 2022 and none to 2024 — PASS.

**4d Aggregate-row reconciliation (Risk 4).** State rollup vs county sum, per year: county published + state-only + withheld (county-year cells < 5) = state total: 2022 588 + 171 + 122 = 881 ✓; 2023 2,980 + 620 + 115 = 3,715 ✓; 2024 4,799 + 619 + 87 = 5,505 ✓; 2025 11,241 + 933 + 63 = 12,237 ✓; 2026 10,263 + 575 + 62 = 10,900 ✓. Withheld people total 449 = manifest. Every county-year cell ≥ 5 equals gold (0 disagreements). No `.mean()` on a percentage anywhere; the rate is recomputed from the aggregated counts.

**4e Dedup tie-break (Risk 5).** N/A — one era; both grids are complete cross products, so no natural key can repeat (`assert_no_natural_key_collisions` runs first). The 44-column exact dedup keeps the first of identical rows, which are indistinguishable by construction.

**4f Suppression semantics.** The source has no suppression markers; the platform's own county rule is the only masking. Traced: Gwinnett 2022 declined 3 → NULL with `detainer_decline_rate` NULL (dependents rule); Tift 2022 honored 2 → NULL while `num_detainers` = 5 stays; Echols 1–2/yr → NULL on a present grid row; Irwin 0 → NULL (zero withheld). No county count 0–4 survives in any column (min published = 5); no county row carries a non-`all` categorical; no state count is NULL.

## Validation Cross-Read

`_validation.json` 2026-09-06T16:24:11Z: **passed**, 22 pass / 0 fail / 0 warning — `contract_parquet_schema`, `contract_quality_sql` (26 checks), `grain_uniqueness`, `foreign_keys` (159 county + 3 demographic keys resolve), `geography_nulling`, `disclosure_control` (counties, min cell 5, 3 count columns) all pass. Freshness: transform mtime 16:14:24Z < manifest 16:14:46Z < validation 16:24:11Z (`_shared.py` 16:12:09Z). No `read_loss` section (Excel has no parse loss; the 740,601 national rows were accounted for per file).

`schema_hash`: `e6b9bc90b72b5d354d478cae4b5dcf4a2e9e1544744cd862e08f5f7338711b8f`, `version` 1.0.0.

**Change 1 (key metric).** Exactly one property carries `key_metric: true` (`num_detainers`); no property carries `metric_component`; the schema-object custom property `key_metric: num_detainers` is present; `key_metric_grain_contributor` is set on `month`, `demographic`, `criminality`, `ice_program`, `citizenship_country`. Title ("ICE Detainers Issued to Georgia Jails"), summary, `num_detainers` description ("The headline metric"), the `detainer_decline_rate` description ("not the key metric") and the module docstring all treat the count as the headline. ✓

**§4b masking audit.** No `_null_*` helper exists in `transform.py`; gold uses only `Detainer Prepared Date`, whose Georgia values all parse and all fall in-window, so the corrupt date columns the structure doc lists never reach gold and no mask is invented. The `masked_values` section records the disclosure masks — `num_detainers` 368, `num_detainers_declined` 790, `num_detainers_honored` 442 — and each equals the NULL count in the county rows exactly; reasons state the rule and the people withheld (449 of 30,320 = 1.48%; 64 of 91 declines; 436 of 17,778 honored). `null_meaning` is set on every county-suppressible column and the rate; unit range guards (`count ≥ 0`, `proportion [0,1]`) keep the masks enforceable. "0 complementary" is correct: no year has exactly one NULL county cell (rule 4 never fires), and `den − declined` is never in [1, 5) (rule 2 never fires). Entries carry no `years` list although `record_masked` accepts one — cosmetic.

**§15b coverage judgment.** The authored checks cover the topic's real invariants: declined ≤ detainers, honored ≤ detainers, declined + honored ≤ detainers, rate ≡ declined / detainers, rate co-null, month vocabulary, county rows annual-only, state counts complete, male + female ≤ all, month / criminality / ice_program / citizenship parts sum to `all`, county grid complete (159/year), county counts never 0, county rollup ≤ state total. Adequate; the only unauthored variant is `county_rollup_within_state_total` for `num_detainers_honored`/`_declined` (same argument holds; LOW, optional).

**v1 parity:** `N/A — no v1 baseline` (script output: `DIFFERS from v1 / v1: None`; `entry present in v1 baseline: False`).

## Cross-Era Consistency

One era (four identical-layout workbooks). No overlap-year dedup. Cross-year NULL sweep (3c): clean — no column is ≥95% NULL in a subset of years. Level continuity (3d): the monthly state series runs 275–326/month through 2023, 345–579 in 2024, jumps 709 → 981 at Jan → Feb 2025 (1.4x; the enforcement surge), peaks at 1,669 (June 2026), and ends at 256 for the 6-day August 2026 partial month; no zero months, no >10x steps, no revert-next-year shift. `detainer_decline_rate` at the state annual level stays in 0.002–0.009 — the Dec-2025 spike to 12 declines is real (Clayton County Jail 5 that month).

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Explicit `select(SOURCE_COLUMNS + ['_event_date'])` after dedup; PII columns dropped there and never read. |
| Era routing | PASS / N/A | One era; `read_fouo_workbook` verifies row 4 is a header and raises otherwise; the four column sets are identical. |
| Filter logic logged + justified | PASS | Three dedup rules and the coverage filter are `record_filtered` per year with reasons; totals verified above. |
| Normalization map completeness | PASS | All 14 documented `TOD Final Program` labels, 3 criminality, 3 gender labels in the maps; lift-reason literals match the structure doc's spellings exactly; citizenship uses the effective map so `other` is auditable. |
| `strict=False` casts | PASS | Only `parse_datetime` (two ISO patterns, NULL on failure); 0 unparsed Georgia dates, and a NULL would be recorded as a coverage drop. |
| Dedup keys + tie-break | PASS | 44-column exact dedup keeps identical rows once; grids are complete cross products so `deduplicate_by_levels` is a documented formality. |
| Year extraction | PASS | Calendar year/month from `Detainer Prepared Date`; FY label provenance-only. |
| Superseded exclusion (change 2) | NEEDS_JUDGMENT (LOW) | See Judgment Call 1 — sound in intent and correctly implemented; the "replacement carries the outcome" rationale is verified for ~70% of the 482 rows. |
| §4b masking (5b) | PASS | Disclosure masks recorded and reconciled; no value masks needed. |

## Required Fixes

### Fix 1: Contract prose treats every counted row as a 48-hour hold request; a fifth are I-247G notification requests
- **Severity**: MEDIUM
- **Issue**: The served `purpose` defines the counted event as "A detainer asks a jail to hold someone up to 48 hours past release so ICE can take custody", and `limitations` / the `num_detainers` description never qualify it. `Detainer Type` was not promoted (categorical budget), so nothing in the contract tells a reader that a large share of "detainers" are advance-notification requests that ask the jail only for notice of release, not a hold. Data Talk / MCP would ground "how many times did ICE ask Gwinnett's jail to hold someone" on a count that includes them.
- **Evidence**: Counted Georgia events by bronze `Detainer Type`: `I247A - Immigration Detainer - Immigration Detainer - Notice of Action` 15,872 (47.8%), `I247A - … (as of May 2025)` 10,560 (31.8%), **`I247G - Request for Advance Notification of Release` 6,805 (20.5%)**, `I247D` 1. Structure doc: "`I247G - Request for Advance Notification of Release` (137,576)" nationally. Note that 2,149 of the Georgia I-247G rows still ended `Booked into Detention` and 3,409 are outstanding, so they are real enforcement requests and belong in the count — the fix is prose, not data.
- **Location**: `main()` `description=` kwarg (purpose), `_limitations()`, and the `num_detainers` entry in `CONTRACT_COLUMNS` in `transform.py`.
- **Suggested fix**: In `purpose`, say "A detainer asks a jail to hold someone up to 48 hours past release so ICE can take custody, or (Form I-247G) to notify ICE before release". Add one sentence to `limitations`: "`num_detainers` counts every I-247 form ICE prepared, including I-247G requests for advance notification of release (20% of Georgia rows), which ask the jail for notice rather than a hold; `Detainer Type` is not broken out." Optionally mirror the clause in the `num_detainers` description. Prose only — no `schema_hash` change. (If the split is wanted later, `detainer_type` as a two-value categorical — `detainer` / `notification_request`, the two I-247A labels collapsed — is the analytically loaded field; it would need to displace one of the three current categoricals under the budget.)

### Fix 2: `num_detainers_honored` description still lists "superseded" as an outcome inside `num_detainers`
- **Severity**: LOW
- **Issue**: After change 2, rows with lift reason `Superseding - New Form Issued` are excluded from `num_detainers` (482 rows), but the honored column's served description says the counts "do not sum to num_detainers because other outcomes (released before ICE arrived, prosecutorial discretion, superseded, still outstanding) are not broken out" — naming superseded as a residual category that is no longer in the denominator, contradicting `limitations` and the `num_detainers` description on the same contract.
- **Evidence**: Contract `num_detainers_honored.description` (quoted above) vs `limitations`: "detainers marked `Superseding - New Form Issued` … are excluded so one request is not counted twice"; manifest `filtered_explicit_by_reason` records 482 such rows dropped; the residual outcomes actually inside `num_detainers` are NULL (10,627), `No longer in State, Local, or Federal Custody` (1,913), `Prosecutorial Discretion` (853), and the smaller lift reasons.
- **Location**: `CONTRACT_COLUMNS`, `num_detainers_honored` entry, in `transform.py`.
- **Suggested fix**: Replace "superseded" in that list with "no longer in local custody" (the largest real residual), e.g. "(released before ICE arrived, no longer in local custody, prosecutorial discretion, still outstanding)". Prose only.

## NEEDS_JUDGMENT

### Judgment Call 1: The superseded exclusion is correct as implemented, but its stated rationale holds for about 70% of the rows
- **Severity if confirmed**: LOW
- **Suspicion**: Change 2 excludes 482 `Superseding - New Form Issued` rows on the reasoning that "the replacement form carries the outcome". That is verifiable only through the anonymized identifier, and it holds for most but not all rows.
- **Evidence available**: Structurally, no superseded row carries a declined/honored outcome (the lift reason is one column; the 482 rows carry only the superseding label), so the outcome counts (93 / 19,148) are unaffected and only `num_detainers` moved. Of the 482, 442 have an anonymized id; 379 (86%) have a later or same-day non-superseded Georgia row for the same person, 298 of those at the same facility; 270 of the 379 replacements come within 7 days (134 same day), but 58 come more than 90 days later (20 more than a year), and 63 id-bearing rows plus 40 id-less rows have no visible Georgia replacement. 261 of the 482 are I-247G notification requests replaced by I-247A detainers (an upgrade of the ask, consistent with the rationale). For comparison the `Duplicate` rule, already accepted, has a visible sibling for only 219 of 487 id-bearing rows. Worst case the exclusion removes ~120 genuinely distinct Georgia requests (0.4% of 33,238).
- **Why uncertain**: A replacement issued to another state, or to an id-less record, is invisible in the Georgia frame; whether a same-person detainer 100+ days later is "the replacement" or a new episode is ICE's labelling, not something the data can settle.
- **Location**: `dedup_events()` (`LIFT_SUPERSEDED`), `_limitations()`, and the `num_detainers` description in `transform.py`.
- **If confirmed, suggested fix**: Keep the rule (recommended — it is ICE's own flag, it is symmetric with the `Duplicate` rule, and the effect is well under 1%); optionally soften the served sentence from "which carries the outcome" to "which normally carries the outcome", and record the 86% match rate in the transform docstring so the next reviewer does not re-derive it.

### Judgment Call 2: County cells publish an un-honored remainder of 1–4, which bounds the withheld declined count
- **Severity if confirmed**: LOW
- **Suspicion**: The complement rule (`_shared.suppress_county_cells` rule 2) protects only declared rates, so it fires for `num_detainers_declined` inside `num_detainers` but not for `num_detainers_honored`. Where both `num_detainers` and `num_detainers_honored` are published and differ by 1–4, a reader learns that 1–4 detainers at that jail were *not* booked into ICE detention, and since declined ⊂ not-honored, that the withheld declined count is at most that remainder.
- **Evidence available**: 75 county-year cells, e.g. Habersham 2022 = 7 detainers / 5 honored, Whitfield 2022 = 37 / 34, Colquitt 2023 = 10 / 7 (declined NULL in each). The not-honored bucket is heterogeneous (32% of detainers are outstanding; others left custody or got prosecutorial discretion), so no specific outcome is revealed and no person is identifiable; the leak is a tighter upper bound on a count already published as "fewer than five, including zero".
- **Why uncertain**: Whether "at most N declined" is a disclosure the domain rule means to prevent is a policy question; the settled rule text scopes complements to rates, and registering honored as a `derived` numerator would blank roughly 75 more honored cells, mostly in small counties the rule is designed to keep.
- **Location**: `main()` call to `suppress_county_cells(derived={...})` in `transform.py`; rule 2 in `_shared.py`.
- **If confirmed, suggested fix**: No change recommended. If the stricter reading is wanted, add `"_honored_rate": ("num_detainers_honored", "num_detainers")` to `derived` (with a throwaway rate column dropped before export) or extend rule 2 to every count-in-count pair, and re-measure the honored cells lost.

## Notes

- `schema_hash` `e6b9bc90b72b5d354d478cae4b5dcf4a2e9e1544744cd862e08f5f7338711b8f`; validation 22 pass / 0 fail / 0 warning; 26 contract quality checks.
- Change 3 confirmed: `limitations` names the Irwin County Detention Center as a private federal-contract facility placed in state rows only; the manifest records `IRWIN COUNTY DETENTION CENTER → state_only` (32 detainers, city OCILLA), and no sheriff-run Irwin facility appears in the Georgia rows, so all Irwin county cells are NULL.
- Requested confirmations: county grid 159 × 5 = 795 rows in every year ✓; no county count in [0, 5) in any column (min published 5) ✓; citizenship vocabulary 22 named countries + `other` + `unknown` ✓; window totals 33,238 / 93 / 19,148 ✓.
- `transform.py` line 1207 comment ("Dedup (exact rows, then ICE's own Duplicate flag)") predates the third rule — cosmetic; the docstring and `dedup_events` docstring are current.
- `bronze-data-structure.md` Gold Schema Classification still lists `detainer_decline_rate` as **Key metric** and the counts as `metric_component` — stale documentation after change 1 (not served; update when the doc is next touched).
- State grain publishes complete counts including one-person cells (36 cells with rate 1.0 all have `num_detainers = 1`), by the settled domain rule ("state counts stay complete"); the county grain is where disclosure control applies. Recorded, not a finding.
- One Georgia row is dated 2026-08-06 although the FY2026 banner states the window as 10/01/2025 – 08/05/2026; it is inside the release's advertised coverage end (2026-08-06) and is kept. 46 rows are dated 2026-08-05.
- Reviewed with the other reviewers running concurrently: workbooks were read one at a time and reduced to Georgia rows before the next was opened; no file other than this report was written in the repository.
