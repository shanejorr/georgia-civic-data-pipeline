# Data Review: hpsa_designations

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is accurate to bronze and to Shane's C1 layout: an independent re-implementation from the three HRSA CSVs, the 2010-to-2020 block relationship file and the P.L. 94-171 block populations reproduces all 12,879 gold rows on every column (share numerator, population, coverage status, three counts, score; 0 mismatches), and the latest-year primary care status counts are exactly Shane's 46 / 91 / 7 / 3 / 12. One LOW prose fix (the withdrawal-wave sentence in `limitations` is wrong for mental health) and two judgment calls: three HRSA designations carry a complete rural county's tract list under an urban designation (Hart dental 2000-2006 shows `whole_county`, share 1.0, on that basis), and Shane's documented example shares (Fulton 0.074, Chatham 0.215) are superseded by the 2026-10-28 relationship-file rule (gold 0.0949, 0.2701). v1 parity: N/A (health domain, no v1 baseline).

Departures from the binding decisions, all justified and documented: county-subdivision designations cannot be weighted (no block-to-CCD table in bronze; confirmed `BlockAssign_ST13_GA.zip` has no MCD/CCD member), so one cell (Camden, primary care, 2000) is NULL; block populations are used instead of the tracts dimension's `population_2020` (identical per tract, checked every run).

## Manifest Verification

Preconditions: transform mtime 2026-10-28T13:45:26Z < manifest `generated_at` 13:45:38Z <= validation 13:45:39Z (FRESH); `_validation.json` passed; no `read_loss` events (all reads complete).

| Column (internal) | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| discipline | 3 | 3 | 0 | PASS |
| designation_kind | 10 | 9 (`Indian Health Service, Tribal...` mapped, not present in Georgia) | 0 | PASS |
| component_type | 4 | 4 | 0 | PASS |

Full map review (every entry):

- `Primary Care` -> `primary_care`; `Dental Health` -> `dental`; `Mental Health` -> `mental_health`: correct (one per file, guard enforces).
- `Geographic HPSA` -> geographic: correct. `High Needs Geographic HPSA` -> geographic: correct (a geographic HPSA meeting added high-need criteria; whole population of the area).
- `HPSA Population` -> population: correct. In effect since 2000 its population types are only `Low Income Population HPSA` (286), `Low Income Migrant Farmworker Population HPSA` (4), `Low Income Migrant Seasonal Worker Population HPSA` (1), `Low Income Homeless Migrant Seasonal Worker Population HPSA` (1); the non-low-income `Other Population HPSA` (3) and `Migrant Farmworker Population HPSA` (1) are never in effect on a 2000+ as-of date, so the "low-income residents" status label and its prose hold. Every geographic designation carries `Geographic Population` (233).
- `Federally Qualified Health Center`, `... Look A Like`, `Rural Health Clinic`, `Correctional Facility`, `State Mental Hospital`, `Indian Health Service, Tribal Health, and Urban Indian Health Organizations`, `Other Facility` -> facility: correct.
- `Single County` -> county; `Census Tract` -> tract; `County Subdivision` -> county_subdivision: correct (geo ID lengths 5/11/10 enforced). `Unknown` -> facility: correct (guard: facility kind iff `Unknown` component with geography `POINT`).
- Gold `discipline` enum (3) and `coverage_status` enum (5) equal the contract enums.

Row-count reconciliation (one snapshot; gold is a synthetic year grid, so per-year bronze/gold ratios are not meaningful; the manifest's `row_derivation` note says so):

| Stage | Rows |
|---|---|
| Bronze component rows (PC 80,681 + DH 47,634 + MH 41,629) | 169,944 |
| Filtered: component county outside Georgia (79,740 + 47,040 + 41,169) | 167,949 |
| Filtered: withdrawn with no withdrawal date (8 + 6 + 7, all facilities) | 21 |
| Georgia component rows used (independently: PC 941, DH 594, MH 460, minus 21) | 1,974 |
| Georgia designations (Designated 397, Proposed For Withdrawal 131, Withdrawn 357) | 885 |
| Gold rows = 27 years x 3 disciplines x 159 counties | 12,879 |

Actual parquet row count 12,879 = manifest `total_gold`. The GA-county filter counts reconcile to the bronze doc's GA-primary counts (PC 947 - 9 + 3 = 941; DH 601 - 9 + 2 = 594; MH 472 - 12 + 0 = 460).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (derived from HPSA Designation Date / Withdrawn Date) | year | MAPPED (Dec 31 as-of; 2026 = build date 10/23/2026) |
| State and County Federal Information Processing Standard Code | county_fips | MAPPED |
| HPSA Geography Identification Number (tract) | tract_geoid | CORRECTLY EXCLUDED (county grain per C1; column always NULL) |
| HPSA Discipline Class | discipline | MAPPED |
| Designation Type + HPSA Component Type Description | coverage_status, num_*_designations | MAPPED (derived per C1) |
| HPSA Geography Identification Number + census blocks/relationship file | num_population_in_geographic_hpsa, num_population, pct_population_in_geographic_hpsa | MAPPED (our calculation per C1) |
| HPSA Score | max_hpsa_score | MAPPED (latest year only, per C1) |
| HPSA Status | (used to verify dates; PFW = designated) | CORRECTLY EXCLUDED |
| HPSA Designation Population | none | CORRECTLY EXCLUDED (C1: never summed by county) |
| HPSA FTE, HPSA Shortage, Formal Ratio, % below poverty, served/underserved/resident populations, rural/metro, PC MCTA Score | none | CORRECTLY EXCLUDED (designation-grain attributes; C1 county layout supersedes the bronze doc's provisional classification) |
| Names, addresses, coordinates, code duplicates, build date | none | CORRECTLY EXCLUDED |

No gold column lacks a bronze source. Contract prose checked against the three bronze docs: no contradiction on year range, suppression (none), scale (proportion 0-1), score scale (HRSA's 0-25/0-26; Georgia observed 0-24/0-26 per bronze doc), or exclusions. One inaccuracy against gold itself (Fix 1).

## Value-Level Spot Checks

Whole-grid check first: an independent re-implementation (own reader, own vintage rule, own (2010 tract x 2020 block) land-share atoms, own union) compared to gold on all 12,879 keys: population 0, numerator 0, status 0, geographic/population/facility counts 0/0/0, score 0 mismatches. Atoms sum to 10,711,908 (233,787 pieces); vintage counts 36 designations as 2010 (35 by a 2010-only code, 1 all-both ended 2017), 2 as 2020; no code in neither vintage.

Extreme rows (traced to bronze):

1. Score max 22, Dooly (13093) primary care 2026. Bronze PC: `1136892424 | Dooly County | High Needs Geographic HPSA | 22 | Proposed For Withdrawal | 09/06/2011 | Single County | 13093`; also `1137631875 | LI-Dooly County | HPSA Population | 21 | Designated | 03/11/2026`, `1133634350 | Dooly State Prison | Correctional Facility`, and `113999134A | Unadilla Health Care Center | FQHC | Withdrawn | (blank withdrawn date)` (dropped). Expected whole_county, 11,208/11,208, score 22 (whole-county geographic tier), counts 1/1/1. Gold: whole_county, 1.0, 22.0, 1/1/1. MATCH.
2. Score min 6. Lee (13177) PC 2026: `1134609420 | Lee County | Geographic HPSA | 6 | Designated | 05/30/1978 | Single County` + Lee State Prison. Gold whole_county, 6.0, nf 1. MATCH. Effingham (13103) PC 2026: `1138271739 | North Effingham County | Geographic HPSA | 6 | Proposed For Withdrawal | 09/20/2013 | Census Tract`, codes 13103030100, 030202, 030203, 030204 (2010 tracts). 2020 residents by 2010 tract (block file land shares): 3,510 + 6,359 + 9,713 + 4,585 = 24,167; county 64,769 -> 0.373126. Gold 24,167 / 64,769 = 0.373126, part_of_county, score 6.0. MATCH.
3. Facility count max 9, DeKalb (13089) mental health 2010. Bronze has 10 facility designations in effect on 2010-12-31, one of them `7139991332 | Emory | FQHC | Withdrawn | (blank)`, dropped as undated. Gold nf 9, facilities_only. MATCH.
4. Geographic count max 3, Fulton (13121) PC 2000: `1139991304 Atlanta/Southside` (20 tracts, 04/06/1978-11/03/2011), `113999133B Palmetto` (6 tracts, 12/08/2000-11/03/2011), `1135675675 West Atlanta` (38 tracts, 11/01/1979-01/02/2024), plus `1139340193 USP - Atlanta` (Correctional, 1994). Gold ng 3, nf 1, 231,447 / 1,066,710 = 0.216973 (independently reproduced). MATCH.
5. Smallest partial share, Fulton MH 2000: `7139991303 South Central Fulton | Geographic HPSA | 07/08/1981 | 11/03/2011 | Census Tract` x 18. Gold 50,484 / 1,066,710 = 0.047327, part_of_county. MATCH.
6. Largest partial share, Dougherty (13095) PC 2014-2016: `1139991322 East Albany` (9 tracts) and `1139991323 South Albany` (6 tracts, all valid in both vintages, ended 06/26/2017, read as 2010), both High Needs Geographic. Gold 43,072 / 85,790 = 0.502063; in 2016 status whole_county_low_income because `1135588967 LI-Dougherty County | Single County | 12/16/2016` outranks part_of_county (status order per C1; manifest note `low_income_status_with_geographic_tracts` lists this one row). MATCH.
7. Population max/min: Fulton 1,066,710, Taliaferro 1,559 (2020 Census); every year x discipline sums to 10,711,908. MATCH.

Ordinary traces:

8. Fulton PC 2026 (Shane's example): bronze lists 10 designations in effect: `1138980861 West Atlanta | High Needs Geographic | PFW` (38 tracts), three low-income tract designations (`1136253273`, `1132395327`, `1134803752`, all PFW, scores 19/20/16), five FQHCs and USP - Atlanta. Gold ng 1, np 3, nf 6 (= Shane's "10, six of them facility"), 101,255 / 1,066,710 = 0.094923, score 20. MATCH. Fulton is the county with the most PC designations in 2026 (DeKalb next with 7).
9. Shane's example shares reproduced from bronze by the pre-2026-10-28 method: 74 geographic tract components in effect (PC), 60 of them 2020 GEOIDs; summing those tracts' `population_2020` gives Fulton 79,343 / 1,066,710 = 0.0744, Chatham 63,473 / 295,291 = 0.2150, Effingham 8,095 / 64,769 = 0.125. The gold's 0.0949 / 0.2701 / 0.3731 come from also counting the 14 2010-only components through the relationship file (Judgment Call 2).
10. Cross-state: `101999012B | Henry/Clay (AL/GA) | Geographic HPSA | AL | 06/01/2006 | 08/16/2011 | Single County | 13061` counts for Clay County 2006-2010 (reproduced in the whole-grid check). The four HI-primary designations with Georgia FIPS (`1159991501/2` DeKalb tract 13089980000; `6159991501/2` Newton) were withdrawn 1979-1990: no gold effect.
11. Hart County (13147) dental 2000-2006: whole_county, 25,828 / 25,828, from 5 tracts of `6139991312 West Atlanta` (see Judgment Call 1). Reproduced; source validity questioned.

4c Sentinel year attribution: year comes from designation/withdrawal dates against Dec 31 as-of dates (2026: the build date), not from a string; reproduced independently. PASS.
4d Aggregate rows: county rows derived by union of covered (2020 block x 2010 tract) pieces; no state row (pool with `pooled_rates`). Union reproduced independently; pooled 2026 Georgia shares (PC 7.94%, dental 4.18%, MH 41.34%) match the contract text. PASS.
4e Dedup tie-break: N/A (one snapshot, one grid cell per key; collision guard + grain check pass).
4f Suppression: N/A (HRSA suppresses nothing; zeros real; `zero_is_real: true`).

## Validation Cross-Read

`_validation.json`: 20 pass, 0 fail, 0 warning; `contract_parquet_schema`, `contract_quality_sql` (21 checks), `grain_uniqueness`, `foreign_keys` (159 county keys resolve; tract_geoid unpopulated) all pass. schema_hash `f57f989fc8472c3d0e6613ba714d8a8a7932601543b7f8596ca53800d21f3fa2`.

§4b masking audit: no `_null_*` helpers and no masks; no `masked_values` section (none needed: shares built from whole-number populations, scores checked whole and within 0-26 at read). Score range guard present (`value_min` 0, `value_max` 26). PASS.

§15b coverage: the authored checks cover share = covered / population with co-NULL, the single pinned NULL cell, whole_county => share 1, status-to-count implications, positive share needs a geographic designation, covered <= population, one population per county summing to 10,711,908, complete 27 x 3 x 159 grid, score latest-year-only and present exactly for scored statuses, tract_geoid NULL, counts non-NULL. No obvious invariant missing. PASS.

v1 parity: `N/A — no v1 baseline` (`docs/rebuild/v1-baseline.yaml` has no hpsa entry; health post-dates v1).

## Cross-Era Consistency

Single era (2026-10-23 build). Cross-year NULL sweep: `FLAG max_hpsa_score: ~100% NULL only in [2000 ... 2025]` is the C1 decision (scores current only), documented in `null_meaning` and the score_latest_year_only check. No other column NULL beyond the pinned Camden 2000 PC cell.

Year-over-year (pooled Georgia share, %): PC 13.74 -> 7.18 (2010 -> 2011; 8 geographic withdrawals 2011-11), 11.02 -> 7.94 (2023 -> 2024; 12 withdrawals 2024-01); dental 7.92 -> 2.41 (2011-11, 6 withdrawals), 4.73 -> 4.18 (2024-01, 4); MH 40.65 -> 38.28 (2011), 45.19 -> 35.73 (2017 -> 2018; 5 geographic withdrawals 2018-07), 38.85 -> 38.85 (2024: the 3 January 2024 withdrawals had successors designated in 2021). No >10x jump and no one-year spike that reverts. Facility counts jump 2002 -> 2003 (PC 7 -> 32, dental 9 -> 30, MH 1 -> 22; 80 facility designations start in 2003), as the prose says.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Header pinned exactly (65/66 columns); used columns checked non-NULL |
| Era routing | N/A | One snapshot; build date pinned (`10/23/2026` on every row) |
| Filter logic logged + justified | PASS | Outside-Georgia components and undated withdrawals recorded per discipline with notes; counts reconcile |
| Normalization map completeness | PASS | All bronze-doc vocabularies covered; unmapped stops the run |
| `strict=False` casts | PASS | None; dates/scores/areas cast strictly |
| Dedup keys + tie-break | PASS | No-op by construction; collision guard |
| Year extraction | PASS | Dates -> as-of rule; status-vs-dates check reproduces HRSA's current list |
| Tract vintage per designation | PASS | Matches relationship bronze doc rule; pins hold (PC 9/194/56/256/1, DH 4/96/20/158/1, MH 1/48/12/48/0) |
| §4b masks | PASS | None needed |
| Source geocoding of tract components | NEEDS_JUDGMENT | Judgment Call 1 |
| `limitations` withdrawal-wave sentence | LOW | Fix 1 |

## Required Fixes

### Fix 1: Withdrawal-wave sentence in `limitations` is wrong for mental health
- **Severity**: LOW
- **Issue**: `limitations` says "shares fall in years HRSA withdrew many designations at once (November 2011, January 2024)". True for primary care and dental, but mental health's share does not fall in 2024, and its largest drop (2018) is not named, so MCP/REST readers get a wrong statement for one discipline.
- **Evidence**: manifest `documented_figures.georgia_pooled_pct_by_year.mental_health`: 2017 45.19, 2018 35.73; 2023 38.85, 2024 38.85. Bronze MH geographic withdrawals: 5 dated 2018-07 (e.g. `7139991311 Georgia Mountains Service Area`, `7139991309 Chattahoochee-Flint`, `7139991323 Hinesville`, 07/02/2018) and 3 dated 2024-01 whose catchments have 2021 successors (`7133448219` -> `7136327953`, `7138438451` -> `7137425181`, `7138369640` -> `7138957778`); whole_county count 109 in both 2023 and 2024.
- **Location**: `LIMITATIONS` in transform.py (the sentence after "Facility designation counts jump in 2003").
- **Suggested fix**: Make it discipline-specific, e.g. "shares fall in years HRSA withdrew many designations at once: primary care and dental in November 2011 and January 2024, mental health in November 2011 and July 2018." Prose only (outside `schema_hash`); re-run the transform to re-emit the contract.

## NEEDS_JUDGMENT

### Judgment Call 1: Three designations carry a whole rural county's tracts under an urban designation (Hart dental 2000-2006 = whole_county)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: HRSA's file attaches a complete rural county's tract list to three urban-named tract designations; at least two are clearly strays, and the third drives 7 gold rows.
- **Evidence available**:
  - `6139991312 | West Atlanta | Geographic HPSA | 08/03/1994 | 01/22/2007` (dental): 27 Fulton tracts (23 ... 88) plus Hart County `13147960100`-`13147960500`, component names `9601`-`9605`, i.e. all 5 of Hart's 2010 tracts. The Hart rows carry `Metropolitan` (designation-level) and `Rural`, and Hart County lies roughly 100 miles from west Atlanta. Gold: Hart dental 2000-2006 `whole_county`, 25,828 / 25,828 = 1.0, ng 1 (the transform's `fully_covered_by_parts` rule exists for this case only), and Georgia's pooled dental share 2000-2006 includes these 25,828 residents (+0.24 points). Hart has no other dental designation in effect 1986-2013 (`613147 Hart` withdrawn 01/29/1985; `6133427009 LI - Hart County` from 07/01/2014).
  - `113999133J | Low Income - Stone Mountain/Clarkson | HPSA Population | 05/16/2001 | 11/03/2011` (PC): DeKalb tract 221 plus Turner `13287970200`, `13287970300`, both of Turner's tracts. Turner has its own `1135933130 LI - Turner County | Single County | 05/02/2001`. Gold effect: Turner PC 2001-2010 `num_population_designations` 2 (status unchanged).
  - `1139991375 | Low Income - Central Muscogee | HPSA Population | 03/14/1995 | 11/03/2011` (PC): Muscogee tracts 18-34 plus Dodge `13091960100`-`13091960600`, all 6 of Dodge's tracts. Dodge has `1135458032 LI-Dodge County | Single County | 12/30/1994`. Gold effect: Dodge PC 2000-2010 np 2 (status unchanged).
  - Apart from the adjacent Richmond/Columbia pair, these are the only tract designations in effect since 2000 that span more than one county; every other multi-county designation is a set of whole counties (mental health catchments, Stewart/Webster, Glascock/Warren, Henry AL/Clay GA).
- **Why uncertain**: The pattern (a whole county's tract list stuck onto an unrelated designation, two weeks to three months after that county's own whole-county designation) looks like an HRSA data-migration artifact. But it could also be the last trace of a real Hart dental designation lost from the file, in which case Hart's coverage is real and only the designation it hangs on is wrong. HRSA does not document it.
- **Location**: `read_discipline` / `covered_atoms` / `county_flags` in transform.py; `_shortage.fully_covered_by_parts`.
- **If confirmed, suggested fix**: Pin the 13 stray components (DH `6139991312` x 5 Hart codes, PC `113999133J` x 2 Turner codes, PC `1139991375` x 6 Dodge codes) as an HRSA geocoding error: drop them in `read_discipline`, record them as filtered with a reason, stop the run if the set changes, and name them in `limitations`. Hart dental 2000-2006 becomes `none`, 0 (and the `fully_covered_by_parts` case disappears from the docstrings); Turner and Dodge np drop to 1. If Shane keeps them as served, at least add a `limitations` sentence that these components look misplaced.

### Judgment Call 2: Shane's documented example shares are superseded by the relationship-file rule
- **Severity if confirmed**: LOW
- **Suspicion**: `src/etl/health/CLAUDE.md` ("Fulton 0.074, Chatham 0.215"), docs C1 ("Fulton 0.074, Chatham 0.215"; "7.4% of its residents") and the HPSA bronze doc quote shares that the gold no longer produces (Fulton PC 2026 0.0949, Chatham 0.2701; Effingham 0.3731 vs 0.125 under the old method).
- **Evidence available**: Spot check 9: those figures come from the 60 2020-GEOID components alone (the 14 2010-only components dropped). The 2026-10-28 decision (read 2010 tracts through the relationship files, per designation) adds them back, giving the pinned gold figures.
- **Why uncertain**: The gold follows Shane's later decision; whether to update the docs, and the "7.4%" Fulton sentence in C1, is Shane's call.
- **Location**: `src/etl/health/CLAUDE.md` "Shortage areas"; `docs/health-data-sources.md` C1; `data/bronze/health/hrsa/hpsa_designations/bronze-data-structure.md` "Gold layout".
- **If confirmed, suggested fix**: Update the three docs to the gold's figures (Fulton 0.095, Chatham 0.270) and note that the old figures left out 2010-tract components. No transform change. If public copy quotes the Fulton figure, flag the wiki positioning note.

## Notes

- schema_hash `f57f989fc8472c3d0e6613ba714d8a8a7932601543b7f8596ca53800d21f3fa2`; contract version 1.0.0; validation 20/0/0, 21 quality checks pass.
- Risk hypotheses: 1 Asian/PI conflation N/A (no demographic column); 2 column-rename NULL era: PASS (only the by-design score NULLs); 3 sentinel year: PASS (date-derived, reproduced); 4 derived aggregation: PASS (union reproduced, no state row); 5 dedup tie-break: N/A; 6 demographic exclusivity: N/A; 7 semantic mapping: PASS (every entry reviewed).
- Every partial share in 2026 (PC Chatham, Effingham, Fulton; MH Fulton) rests on 2010-tract designations proposed for withdrawal, as `limitations` says; that caveat sits after Data Talk's 500-character cut (the cut keeps "our calculation" and "not a count of designations").
- The `whole_county_low_income` status can carry a positive share where geographic tract designations coexist (one row: Dougherty PC 2016, 0.502); consistent with C1's status order and recorded in the manifest.
- HRSA re-coded old designations to 2010 tracts: designations withdrawn in 2005-2008 list 2010-only codes (e.g. `6139991335`, ended 2006-11-06, 6 2010-only codes), so the transform's "appears to have re-coded" inference holds; years before 2010 therefore use HRSA's re-coded lists, which `limitations` covers ("past years use today's lists").
- Review scripts (independent recomputation, traces) are in the session scratchpad; no repo file was changed.
