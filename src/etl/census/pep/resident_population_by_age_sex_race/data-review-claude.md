# Data Review: resident_population_by_age_sex_race

**Date**: 2026-11-13
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are correct. A rebuild from bronze that does not use the transform's code matches all 1,048,320 published cell rows and 298,434 published-total rows: 0 missing and 0 value differences, in all three series. The only Required Fix is LOW and is limited to the manifest: the `age_bracket` map records two different code systems (county `AGEGRP` and state single-year `AGE`) under the same keys, so the manifest shows AGEGRP 18 → `15_19` even though gold maps it correctly to `85_plus`. One judgment call (LOW) asks whether to tell readers about a source-method step in under-5 counts at 2019→2020. v1 parity: N/A, since there is no v1 baseline for census.

## Manifest Verification

Preconditions: transform mtime 2026-11-13T20:13:00 ≤ manifest `generated_at` 20:13:23.97 ≤ validation timestamp 20:13:24.13 (FRESH). `_validation.json` `passed: true` (22 pass, 0 fail, 0 warning). `read_loss` has 0 events (the section is absent).

| Column | Map entries | Bronze values seen | Unmapped | Status |
|--------|-------------|--------------------|----------|--------|
| demographic | 26 (14 county columns + 12 state ORIGIN×RACE) | 26 | 0 | PASS |
| age_bracket | 86 shown (merged; see Fix 1) | 86 (`0`–`85`, AGEGRP and AGE codes mixed together) | 0 | PASS in gold / FLAG in manifest |
| sex | 16 (14 county columns + SEX `1`,`2`) | 16 | 0 | PASS |

**demographic** (each entry checked against the file-layout PDFs):

| Bronze | Gold | Correct? |
|--------|------|----------|
| NHWA_MALE / NHWA_FEMALE (Not Hispanic, White alone) | white | Yes |
| NHBA_* (Not Hispanic, Black alone) | black | Yes |
| NHIA_* (Not Hispanic, American Indian and Alaska Native alone) | native_american | Yes |
| NHAA_* (Not Hispanic, Asian alone) | asian | Yes |
| NHNA_* (Not Hispanic, Native Hawaiian and Other Pacific Islander alone) | pacific_islander | Yes |
| NHTOM_* (Not Hispanic, two or more races) | multiracial | Yes |
| H_* (Hispanic, any race) | hispanic | Yes |
| ORIGIN 1 RACE 1…6 (state: Not Hispanic × White, Black, AIAN, Asian, NHPI, Two or more) | white, black, native_american, asian, pacific_islander, multiracial | Yes (PDF RACE key: "1 = White Alone … 6 = Two or more races"; ORIGIN "1 = Not Hispanic") |
| ORIGIN 2 RACE 1…6 (state: Hispanic × any race) | hispanic (summed) | Yes (ORIGIN "2 = Hispanic") |

Not served, which is correct: WA_/BA_/…/TOM_ (race of any origin), *AC_ (alone or in combination), NH_ (Not Hispanic total) and HWA_…HNAC_ (Hispanic by race). Each one overlaps the seven groups.

**sex**: `*_MALE` → male, `*_FEMALE` → female (14 entries), and state SEX `1` → male, `2` → female. All correct (PDF: "1 = Male, 2 = Female"). SEX `0` (total) is used only for the published-total check.

**age_bracket** (checked from the code maps in `transform.py` and the layout PDFs, because the merged manifest map cannot be used for this; see Fix 1):

| Source | Bronze code → gold | Correct? |
|--------|--------------------|----------|
| `co-est00int-alldata-13.csv` AGEGRP | 0 (Age 0) → under_5, 1 (Age 1 to 4) → under_5, 2 (5-9) → 5_9 … 17 (80-84) → 80_84, 18 (85+) → 85_plus; 99 (Total) used as the check total | Yes (PDF: "99 = Total, 0 = Age 0, 1 = Age 1 to 4 years … 18 = Age 85 years and older") |
| `cc-est2020int` / `cc-est2025` AGEGRP | 1 (0-4) → under_5 … 18 (85+) → 85_plus; 0 used as the check total | Yes (PDF: "1 = Age 0 to 4 years … 18 = Age 85 years or older") |
| `st-est00int-alldata.csv` AGEGRP | 1 (0-4) → under_5 … 18 → 85_plus; 0 (Total) dropped | Yes (PDF: "0 = Total, 1 = Age 0 to 4 years …") |
| `sc-est2020int` / `sc-est2025` AGE | a → AGE_BRACKETS[min(a//5, 17)]: 0-4 → under_5 … 80-84 → 80_84, 85 (85+) → 85_plus | Yes (PDF: "AGE is single-year of age (0, 1, 2,… 84, 85+ years)") |

The AGEGRP sets are enforced in code: `county_cells` hard-fails unless each file's AGEGRP set equals the expected set exactly, so codes that are documented but never seen cannot slip through.

**2c contract cross-check**: `gold_values_produced` plus the derived `all` equals the contract enum for demographic (8), age_bracket (19) and sex (3). **2d**: unmapped_count is 0 in every column.

**2e Asian / Pacific Islander**: PASS (split convention). Script output: "Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'white'] / SPLIT: separate pacific_islander bucket". Bronze has NHAA and NHNA as separate columns, and RACE 4 and RACE 5 as separate codes, in every file (structure doc: "Asian alone (`NHAA`, RACE 4) and Native Hawaiian and Other Pacific Islander alone (`NHNA`, RACE 5) are separate in every file").

**2f Mutual exclusivity**: PASS (single convention). There is no `asian_pacific_islander` rollup, and the seven groups are disjoint (the `demographic_groups_sum_to_all` quality check passes exactly).

**Row-count reconciliation:**

| Years | Bronze recorded per year | Gold per year | Filtered (explicit) | Notes |
|-------|--------------------------|---------------|---------------------|-------|
| 2000-2009 | 3,273 (159 × 19 AGEGRP group rows + 252 state cells) | 72,960 | 9,540 in 2000 (YEAR 1, 12, 13 = 159 × 3 × 20) | AGEGRP 0 and 1 merge into under_5: 422,940 → 400,680 long rows (10 yrs × 159 × 14 × 19 → × 18) |
| 2010-2019 | 3,114 (159 × 18 + 252) | 72,960 | 6,042 in 2010 (YEAR 1, 12 = 159 × 2 × 19) | |
| 2020-2025 | 3,114 | 72,960 | 3,021 in 2020 (YEAR 1 = 159 × 19) | |

- Gold per year = 160 geographies × 456 (8 × 19 × 3) = 72,960. Cells = 160 × 252 = 40,320. Derived `all` rows = 32,640 per year, matching the manifest's `derived` entries.
- The expansion factor (22.29 vs 23.43) differs only because the 2000s county file has 19 age-group rows (age 0 and 1-4 are split). The "bronze" count mixes units: wide county rows plus long state cells. It reconciles and has no hidden loss.
- **3b**: summed gold parquet rows = 1,896,960, which equals the manifest `total_gold`.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| COUNTY (+ STATE) | county_fips | MAPPED (`13` + COUNTY; NULL on state rows) |
| YEAR (county) / POPESTIMATE{YYYY} (state) | year | MAPPED (pinned code maps, checked against the PDFs) |
| AGEGRP / AGE | age_bracket | MAPPED |
| `*_MALE` / `*_FEMALE` suffix, SEX | sex | MAPPED |
| NH{WA,BA,IA,AA,NA,TOM}_*, H_*; ORIGIN × RACE | demographic | MAPPED |
| TOT_*, served race-sex cells, POPESTIMATE{YYYY} | population | MAPPED (TOT_* used as the check total; it equals the rebuilt `all` rows) |
| CTYNAME | — | CORRECTLY EXCLUDED (counties dimension; FK resolves all 159) |
| SUMLEV, STATE, STNAME, REGION, DIVISION, NAME | — | CORRECTLY EXCLUDED (constant / Georgia selector) |
| WA_…TOM_, *AC_, NH_, HWA_…HNAC_ | — | CORRECTLY EXCLUDED (overlapping cuts) |
| ESTIMATESBASE*, CENSUS*POP, 2000s POPESTIMATE2010, dropped YEAR codes | — | CORRECTLY EXCLUDED (April 1 values; 2010 comes from the 2010s series) |

No gold column is invented. Every gold column traces to bronze. The topic deliberately has no `district_code` / `tract_geoid` columns (see Notes).

**Contract prose fidelity**: I found no contradictions. Checked against bronze: the year range (2000-2025), the series split (intercensal 2000-2019, Vintage 2025 for 2020 on), no suppression and real zeros ("Suppression Markers: None"), the 1997-standard race groups with no "some other race", separate Asian and NHPI, the claim that the seven groups add up to the total, and the not-served columns. The claim "The state and county totals equal resident_population's" was checked against local sibling gold: 4,160 (year, geography) rows, 0 missing, 0 differences.

## Value-Level Spot Checks

**Full independent rebuild** (scratch script that does not import the transform). It re-derives each county cell from the wide columns, re-derives each state cell from the single-year or AGEGRP rows, and compares both the cells and the published totals with gold:

```
county cells (independent rebuild): 1041768 bronze-derived rows, missing in gold 0, value mismatches 0
county published totals (TOT_*, total AGEGRP row): 293514 bronze-derived rows, missing in gold 0, value mismatches 0
state cells (independent rebuild): 6552 bronze-derived rows, missing in gold 0, value mismatches 0
state published SEX0/ORIGIN0/(2000s AGEGRP0) aggregates: 4920 bronze-derived rows, missing in gold 0, value mismatches 0
gold cell rows: 1048320  = county 1041768 + state 6552 -> 1048320
```

**4a Extreme rows** (the per-year max is always the state all/all/all row; the per-year min is 0):

| Trace | Bronze | Gold | Verdict |
|-------|--------|------|---------|
| Global max, 2025 state | `sc-est2025-alldata6.csv` GA SEX 0 ORIGIN 0 Σ POPESTIMATE2025 = 11,302,748; `cc-est2025-alldata-13.csv` YEAR 7 AGEGRP 0 Σ TOT_POP (159 counties) = 11,302,748 | 2025 state all/all/all = 11,302,748 | MATCH |
| 2010 state | `sc-est2020int-alldata6.csv` Σ POPESTIMATE2010 = 9,712,616; cc-est2020int YEAR 2 Σ TOT_POP = 9,712,616 | 9,712,616 | MATCH |
| 2000 state | `st-est00int-alldata.csv` SEX 0 ORIGIN 0 RACE 0 AGEGRP 0 POPESTIMATE2000 = 8,227,303; co-est00int YEAR 2 AGEGRP 99 Σ TOT_POP = 8,227,303 | 8,227,303 | MATCH |
| Min (0), Clay County 2025 | cc-est2025 COUNTY 061 YEAR 7: NHNA_MALE / NHNA_FEMALE = `0`,`0` at AGEGRP 0-5 | 13061 pacific_islander/10_14 male, female, all = 0, 0, 0 | MATCH (a real zero, not NULL) |
| Smallest county total | co-est00int Taliaferro (13265) AGEGRP 99 TOT_POP falls from 2,076 (YEAR 2) to 1,698 (YEAR 13) | 2019 13265 all/all/all = 1,552 (the minimum county total; it equals bronze through the rebuild) | MATCH |

There are 319,743 zero rows in all, mostly pacific_islander (163,618) and native_american (75,890) at county level. Only 1 is at state level (2013 pacific_islander/85_plus/male), and only 1 is white (2010 13249 white/85_plus/male). These are published model zeros; bronze has no markers.

**4b Ordinary traces (one entity per era, every served cell shown):**

| Era | Bronze row | Gold | Verdict |
|-----|-----------|------|---------|
| 2000s | `co-est00int-alldata-13.csv` Rabun (241) YEAR 9 (7/1/2007) AGEGRP 7 (30-34): TOT_POP 860, TOT_MALE 407, NHWA_FEMALE 374, NHBA_MALE 2, NHTOM_FEMALE 0, H_MALE 75 | 2007 13241 30_34: all/all 860, all/male 407, white/female 374, black/male 2, multiracial/female 0, hispanic/male 75 | MATCH |
| 2010s | `cc-est2020int-alldata-13.csv` Rabun YEAR 10 (7/1/2018) AGEGRP 6 (25-29): 771, 367, 340, 4, 7, 58 | 2018 13241 25_29: 771, 367, 340, 4, 7, 58 | MATCH |
| V2025 | `cc-est2025-alldata-13.csv` Bulloch (031) YEAR 7 (7/1/2025) AGEGRP 8 (35-39): 5073, 2451, 1527, 601, 83, 241 | 2025 13031 35_39: 5073, 2451, 1527, 601, 83, 241 | MATCH |
| 2000s state | `st-est00int-alldata.csv` SEX 2 ORIGIN 1 RACE 1 AGEGRP 18: POPESTIMATE2000 50,468, POPESTIMATE2009 61,129 | white/85_plus/female 2000 = 50,468; 2009 = 61,129 | MATCH |
| V2025 state, single years | `sc-est2025-alldata6.csv` SEX 2 ORIGIN 1 RACE 2 AGE 65..69 POPESTIMATE2025 = 21,425 + 20,717 + 19,955 + 19,602 + 18,444 = 100,143 | 2025 black/65_69/female = 100,143 | MATCH |
| V2025 85+ edge | SEX 1 ORIGIN 1 RACE 4 AGE 85 = 2,519 (AGE 84 = 496 goes to 80_84) | 2025 asian/85_plus/male = 2,519 | MATCH |
| 2000s under_5 merge | co-est00int Fulton (121) YEAR 6 (7/1/2004): AGEGRP 0 TOT_POP 12,345 / NHBA_FEMALE 2,552 / H_MALE 1,015; AGEGRP 1: 46,088 / 10,029 / 3,003 | 2004 13121 under_5: all/all 58,433, black/female 12,581, hispanic/male 4,018 | MATCH (exact sums) |

**4c Sentinel year attribution**: N/A for sentinels, since no year is parsed from strings. The years come from pinned code maps (`_codes(2, series)`), checked against the PDF YEAR keys: co-est00int "9 = 7/1/2007" → 2007, cc-est2020int "10 = 7/1/2018" → 2018, cc-est2025 "7 = 7/1/2025" → 2025. All three trace correctly above. As independent evidence, `counties_sum_to_state_every_cell` (county YEAR codes vs state POPESTIMATE{YYYY} columns) passes exactly for all 26 years. An off-by-one code map would break it.

**4d Aggregate rows**: the state rows come from the bronze state files, not from summing counties, and `counties_sum_to_state_every_cell` passes for every (year, race, age, sex) cell, totals included (26 × 456 = 11,856 cells, exact). The derived `all` rows are exact integer sums. Each run hard-fails unless they equal the published totals (`check_county_totals`, `check_state_totals`). The rebuild above confirms this independently (293,514 county and 4,920 state published-total rows, 0 differences). No percentages are averaged. In the 2000s state file, the dropped RACE 0 and AGEGRP 0 rows are exact published totals of the kept rows: "RACE0 vs sum RACE1-6 mismatches: 0 of 171"; "AGEGRP0 vs sum AGEGRP1-18 mismatches: 0 of 63".

**4e Dedup tie-break (overlap year 2010)**: the documented winner is the 2010s series, and gold uses it.

| Entity | 2000s file (7/1/2010) | 2010s file (7/1/2010) | Gold 2010 | Verdict |
|--------|----------------------|----------------------|-----------|---------|
| Fulton 13121 TOT_POP / NHWA_FEMALE / H_MALE (all ages) | 926,197 / 189,013 / 39,445 | 925,415 / 188,818 / 38,970 | 925,415 / 188,818 / 38,970 | MATCH (2010s won) |
| Talbot 13263 | 6,844 / 1,309 / 50 | 6,873 / 1,327 / 48 | 6,873 / 1,327 / 48 | MATCH |
| State | st-est00int POPESTIMATE2010 = 9,712,587 | sc-est2020int Σ = 9,712,616 | 9,712,616 | MATCH |

**4f Suppression**: N/A. Bronze has no suppression markers and no nulls (structure doc: "every count cell in every file is a non-negative integer"). Zeros pass through as 0. `population_never_null` passes.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. `contract_parquet_schema` (52 files), `contract_quality_sql` (12 checks), `grain_uniqueness`, `foreign_keys` (159 county keys and 8 demographic keys resolve), and geography nulling for counties and states all pass. There are no warnings to explain.
- `schema_hash`: `c4c95776512c5a9a5fb40a6df3ba3d4c5d3b32af4036a2ca737575c9e0bbb402`.
- **§4b masking audit**: N/A. `transform.py` has no `_null_*` helper and the manifest has no `masked_values` section. Neither is needed: every value is a non-negative integer, and every partition adds up exactly.
- **§15b coverage**: adequate. The contract enforces counties = state for every cell, three exact partitions (demographic, age_bracket and sex each sum to `all`), shape (456 combinations per geography-year, one state plus 159 counties per year), never-NULL, and non-negative. The other real invariants are enforced as hard-fails at run time: published totals equal the rebuilt totals, and the totals equal the sibling topic's. The second is cross-topic, so a single-object SQL check cannot express it. No obvious invariant is missing.
- **v1 parity** (verbatim): `v1 entry present: False` / `DIFFERS from v1 / v1: None / now: 9015ba836dc1a9b6a984656d80b43f0293a4120c0597e5de2c08adb44d354fc8`. The verdict is **N/A: no v1 baseline** (census is a new domain; there is no entry for `census/pep/resident_population_by_age_sex_race`).

## Cross-Era Consistency

- **Overlap year**: 2010, resolved to the 2010s series (4e).
- **Cross-year NULL sweep**: there are no FLAG or INVESTIGATE lines. Every year has `population` 100% non-NULL, and `county_fips` is NULL on exactly 456 state rows per year.
- **Year-over-year continuity** (state, every adjacent pair): there are no jumps over 10x and no one-year level shifts that revert. State totals grow 0.56% to 2.58% a year. 2009→2010 is +0.95% and 2019→2020 is +0.84%, both in line with neighboring years. The county total ratios run from 0.839 to 1.143 each year, with no outliers at the boundary years.
- **Seam steps by age** (2019→2020 change minus the average of the neighboring years' changes, state, all races): under_5 is +4.1 points. Every other age is within ±1.2 points. At 2009→2010 every all-race age is within ±1.4 points. The large seam values for single race groups occur only in tiny cells (for example, pacific_islander 80_84 with fewer than 40 people). The under-5 step comes from the source: see Judgment Call 1.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `require_columns` guards every column read in all six files. The AGEGRP and YEAR sets are checked both ways. |
| Era routing | PASS | `ERAS` pins each file's YEAR codes, total AGEGRP and age map. All of them were checked against the layout PDFs. The two module-level asserts tie the eras to `_population.SERVED_YEARS`. |
| Filter logic logged and justified | PASS | Dropped YEAR codes are recorded (`record_filtered` plus a note, 18,603 rows). The Georgia filter and the state aggregation are noted. The SEX 0, ORIGIN 0, RACE 0 and AGEGRP 0/99 rows are used only as check totals, which the docstring documents. |
| Normalization map completeness | PASS | All 14 county columns, the 12 state ORIGIN×RACE pairs, SEX 1/2, every AGEGRP code and AGE 0-85 are mapped. Unmapped counts are 0. |
| `strict=False` casts | PASS | None. `_to_int` uses `strict=True`, and the AGE cast is strict. |
| Dedup keys and tie-break | PASS | `assert_no_natural_key_collisions` runs before `deduplicate_by_levels`, and the dedup is a no-op by construction (the 2010 winner is verified in 4e). |
| Year extraction | PASS | The code maps and `POPESTIMATE{year}` columns are pinned. Cross-file year agreement is proven by the county = state check. |
| Manifest map fidelity (§2b surface) | LOW (Fix 1) | The merged `age_bracket` map conflates the AGEGRP and AGE code systems. Gold is unaffected. |
| §4b masks | N/A | There is no mask and none is needed. |

## Required Fixes

### Fix 1: Manifest `age_bracket` map conflates AGEGRP codes with single-year AGE codes
- **Severity**: LOW
- **Issue**: `record_categorical("age_bracket", ...)` is called with maps keyed by bare numeric strings from two different code systems: county and 2000s-state `AGEGRP` (1 = 0-4 … 18 = 85+) and 2010s/V2025 state single-year `AGE` (0 … 85). `TransformManifest.record_categorical` merges with `existing.map_used | map_dict` (later calls win), so the manifest keeps only the last map (single-year AGE). For half of the values it lists as seen, it records meanings that are wrong for AGEGRP. Gold is correct (the rebuild shows 0 differences), but the manifest, which the review's 100% map verification and the Codex review read, cannot be used to check the AGEGRP recodes.
- **Evidence**: The manifest `categorical_mappings.age_bracket.map_used` shows `"2": "under_5"` and `"18": "15_19"`. For AGEGRP these codes mean 5-9 and 85+ (PDF: "2 = Age 5 to 9 years … 18 = Age 85 years or older"), and gold maps them correctly to `5_9` and `85_plus` (for example, Bulloch AGEGRP 8 → `35_39` matched exactly, and Clay AGEGRP 18 → `85_plus` matched in the rebuild). `bronze_values_seen` is the union `0`..`85`, so the AGEGRP codes cannot be told apart from AGE codes.
- **Location**: `county_cells()` (the `record_categorical("age_bracket", ...)` call) and `state_cells()` (both the AGE and AGEGRP branches) in `transform.py`.
- **Suggested fix**: Give each code system its own keys in the recorded map and bronze series, for example `f"AGEGRP {code}"` for the county files and the 2000s state file, and `f"AGE {age}"` for the single-year state files (the same pattern the `demographic` map already uses with `"ORIGIN 1 RACE 1"`). The 2000s county file's AGEGRP keys can stay distinct by file if wanted (`"co-est00int AGEGRP 0"`), since AGEGRP 1 means 1-4 there but 0-4 elsewhere; both map to `under_5`, so this is optional. Re-run the transform. Gold bytes should not change.

## NEEDS_JUDGMENT

### Judgment Call 1: Under-5 counts step up at 2019→2020 because the source changes its base, not because of growth
- **Severity if confirmed**: LOW
- **Suspicion**: The state under-5 population falls every year from 2009 to 2019 (2018→2019: −1.14%), then rises +2.91% in 2020 (622,834 → 640,958) and flattens again (2020→2021: −1.24%). Every other all-race age group's 2019→2020 change is within ±1.2 points of its neighboring years. The Data Explorer and Data Talk would show the 2019→2020 under-5 rise as growth. No contract text warns about it. `limitations` says "never mix vintages", but this seam is the planned move from the intercensal series to Vintage 2025, not a mixing of vintages.
- **Evidence available**: Bronze. In the 2010s state file, ages 0-4 CENSUS2020POP = 614,906 (the 2020 Census count the intercensal series closes on). In the V2025 file, ages 0-4 ESTIMATESBASE2020 = 643,356 (+4.6%). For ages 5-9 the two bases nearly agree (680,059 vs 679,376). Gold reproduces bronze exactly, so this is not a transform defect.
- **Why uncertain**: The cause is very likely the Vintage 2020s "blended base", which adjusts the 2020 Census age distribution (my understanding is that demographic analysis is used for young children, whom the census undercounted). I have not confirmed this from a Census methodology document. Whether it is worth a served caveat is also an editorial choice. A contract `series_breaks` entry cannot be limited to one age group (the scope is per metric column), so declaring a 2020 break would cut every trend line in the topic, which looks like more than this needs.
- **Location**: `LIMITATIONS` in `transform.py` (or `_population.SERIES_LIMITATIONS` if the sibling should carry it too; the sibling's totals do not show the step).
- **If confirmed, suggested fix**: Add one sentence to `limitations`, for example: "The 2020-on estimates start from a base that revises the 2020 Census age counts, so the under-5 count steps up about 3% from 2019 to 2020 (a change in method, not growth); compare under-5 trends within one series." Prose only, so no version bump.

## Notes

- `schema_hash`: `c4c95776512c5a9a5fb40a6df3ba3d4c5d3b32af4036a2ca737575c9e0bbb402`. Gold sha256 (approval hash function): `9015ba836dc1a9b6a984656d80b43f0293a4120c0597e5de2c08adb44d354fc8`.
- Validation: 22 pass / 0 fail / 0 warning. 1,896,960 rows across 52 parquet files (26 years × counties and states).
- **Geography columns**: the topic deliberately omits `district_code` and `tract_geoid` (the transform docstring says so). The census domain guide still says non-ACS topics carry them as always-NULL columns. The validator's column-order and geography-nulling checks pass without them. This is not a data issue; the domain guide may need a line saying newer PEP topics drop them.
- **Bronze doc naming**: `bronze-data-structure.md` (ETL Considerations and Gold Schema Classification) gives the youngest group's gold name as `0_4`. Gold and the contract use `under_5`, matching the ACS `population_by_age` enum (`under_5`, `5_17`, …). Gold is right and the doc is stale. It is not served prose, so I have not listed it as a fix.
- Scratch rebuild scripts used for the traces are in the session scratchpad: `<scratchpad>/rebuild.py`, `trace1.py`, `trace2.py`.
