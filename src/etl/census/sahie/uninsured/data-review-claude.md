# Data Review: uninsured

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are correct. A separate bronze reader, written for this review and sharing no code with the transform, matched all 239,318 gold rows to bronze one to one (no unmatched rows on either side) with 0 mismatches in all 8 metric columns. All 29 category map entries are semantically right. The extreme rows, the county-to-state sums, and the sex and race partitions all reconcile. The three Required Fixes are wording in the served contract, plus one missing margin-pairing check: (1) the `demographic` description claims SAHIE's race groups have "the same definitions as census/acs/population_by_race", but SAHIE has no "some other race" group; (2) the `age_bracket` description puts `40_64` county rows at 2010, but they start in 2008; (3) the `num_insured_moe` description says it is "not equal to num_uninsured_moe", but on every all-incomes row it is, and no quality check ties any margin to its row. v1 parity: N/A (no v1 baseline for census topics).

## Manifest Verification

Preconditions: transform mtime 2026-10-28T03:59:47Z ≤ manifest `generated_at` 03:59:59Z ≤ validation `timestamp` 04:01:11Z (FRESH); `_validation.json` `passed: true` (22 pass / 0 fail / 0 warning); no `read_loss` section (0 events).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| demographic (RACECAT) | 8 | 0–7 | 0 | PASS |
| sex (SEXCAT) | 3 | 0–2 | 0 | PASS |
| age_bracket (AGECAT) | 7 | 0–6 | 0 | PASS |
| income_to_poverty (IPRCAT) | 6 | 0–5 | 0 | PASS |

Every code in the structure doc's Categorical Columns table shows up in `bronze_values_seen` (2a). `gold_values_produced` equals the contract `enum` for all four columns (2c). `unmapped_count` is 0 everywhere (2d). Each code's label is pinned against `download.CATEGORIES` before mapping (`check_category_pins`), and the manifest's `category_labels` note records the source label for every entry.

**Full map review (2b), using the source labels from the manifest:**

| Column | Bronze code → label | Gold | Correct? |
|---|---|---|---|
| demographic | 0 "All Races" | all | Yes |
| demographic | 1 "White alone, not Hispanic or Latino" | white | Yes |
| demographic | 2 "Black or African American alone, not Hispanic or Latino" | black | Yes |
| demographic | 3 "Hispanic or Latino (any race)" | hispanic | Yes |
| demographic | 4 "American Indian and Alaska Native alone, not Hispanic or Latino" | native_american | Yes (the platform's canonical AIAN key) |
| demographic | 5 "Asian alone, not Hispanic or Latino" | asian | Yes |
| demographic | 6 "Native Hawaiian and Other Pacific Islander alone, not Hispanic or Latino" | pacific_islander | Yes |
| demographic | 7 "Two or More Races, not Hispanic or Latino" | multiracial | Yes |
| sex | 0 "Both Sexes" / 1 "Male Only" / 2 "Female Only" | all / male / female | Yes |
| age_bracket | 0 "Under 65 years" | all | Yes, a deliberate choice: under 65 is SAHIE's whole universe, and the emitter's `find_sentinel` only treats `all` (or a sentinel token) as the total, so `under_65` would lose the total pin. The description, `short_description`, `limitations`, `usage` and label all say "under 65". |
| age_bracket | 1 "18 to 64 years" | 18_64 | Yes |
| age_bracket | 2 "40 to 64 years" | 40_64 | Yes |
| age_bracket | 3 "50 to 64 years" | 50_64 | Yes |
| age_bracket | 4 "Under 19 years" | under_19 | Yes (ages 0–18, per SAHIE) |
| age_bracket | 5 "21 to 64 years" | 21_64 | Yes |
| age_bracket | 6 "21 to 29 years" | 21_29 | Yes |
| income_to_poverty | 0 "All Incomes" | all | Yes |
| income_to_poverty | 1 "<= 200% of Poverty" | at_or_below_200_pct | Yes |
| income_to_poverty | 2 "<= 250% of Poverty" | at_or_below_250_pct | Yes |
| income_to_poverty | 3 "<= 138% of Poverty" | at_or_below_138_pct | Yes |
| income_to_poverty | 4 "<= 400% of Poverty" | at_or_below_400_pct | Yes |
| income_to_poverty | 5 "138% to 400% of Poverty" | 138_to_400_pct | Yes (= ≤400 − ≤138 within 1 person; quality check passes) |

**2e Asian/PI conflation (Risk 1): PASS, split convention.** The executed check printed: `Race buckets present: ['asian', 'black', 'hispanic', 'multiracial', 'native_american', 'pacific_islander', 'white']` / `SPLIT: separate pacific_islander bucket -> bare Asian is Asian-only`. Bronze labels code 5 "Asian alone, not Hispanic" and code 6 "Native Hawaiian and Other Pacific Islander alone, not Hispanic" separately, and has no combined bucket in any year.

**2f Mutual exclusivity (Risk 6): PASS, single convention.** No `asian_pacific_islander` rollup. From 2021 the 7 groups sum exactly to `all`: an independent check over all 378 state race cells found 0 population and 0 uninsured mismatches. In 2008–2020 only white, black and hispanic are published, and their sum is below `all` (the unpublished "All Other Races" remainder is 4.75% of the total in 2008 and 7.83% in 2020).

**Row-count reconciliation (3a):**

| Year(s) | Bronze rows | Filtered | Gold | Notes |
|---|---|---|---|---|
| 2006, 2007 | 3,326 each | 3,326 each | 0 | CPS-based series dropped whole (`cps_based_series_not_comparable`); 3,180 county + 146 state rows each, per the structure doc |
| 2008–2009 | 8,195 each | 0 | 8,195 | 7,950 county + 245 state |
| 2010–2011 | 10,580 each | 0 | 10,580 | 10,335 + 245 |
| 2012–2013 | 12,696 each | 0 | 12,696 | 12,402 + 294 |
| 2014–2020 | 15,630 each | 0 | 15,630 | 15,264 + 366 |
| 2021–2023 | 15,990 each | 0 | 15,990 | 15,264 + 726 |
| 2024 | 18,996 | 0 | 18,996 | 18,126 + 870 |
| **Total** | **245,970** | **6,652** | **239,318** | expansion factor 1.0 every served year |

Every per-year figure matches the structure doc's era table. 3b: the parquet row count (239,318) equals manifest `total_gold`; state rows = 7,178.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| YEAR (= `time`) | year | MAPPED (all 38 files have YEAR = time = filename year, checked independently) |
| GEOID (county files) | county_fips | MAPPED (NULL on state rows; state GEOID "13000" asserted) |
| RACECAT | demographic | MAPPED |
| SEXCAT | sex | MAPPED |
| AGECAT | age_bracket | MAPPED |
| IPRCAT | income_to_poverty | MAPPED |
| PCTUI_PT / PCTUI_MOE | uninsured_rate / uninsured_rate_moe | MAPPED (÷100) |
| NUI_PT / NUI_MOE | num_uninsured / num_uninsured_moe | MAPPED |
| NIPR_PT / NIPR_MOE | num_population / num_population_moe | MAPPED |
| NIC_PT / NIC_MOE | num_insured / num_insured_moe | MAPPED |
| PCTIC_PT / PCTIC_MOE | (none) | CORRECTLY EXCLUDED: asserted exactly 100 − PCTUI with a margin identical to PCTUI's on every 2008+ row (0 violations in the manifest note) |
| *_LB90 / *_UB90 (all 5 families) | (none) | CORRECTLY EXCLUDED: asserted = PT ∓ MOE exactly (0 violations) |
| NAME | (none) | CORRECTLY EXCLUDED: counties dimension |
| GEOCAT, *_DESC, time, state, county | (none) | CORRECTLY EXCLUDED: detail level / labels pinned to codes / API echo |
| (none) | district_code, tract_geoid | always NULL, the census key shape (quality checks) |

Nothing in gold is made up: every gold column traces to bronze. There is one rename map (`to_gold`) and one column signature for all years, so no conditional columns go unhandled. Column presence is checked both ways (`require_columns` plus a hard fail on unexpected columns).

**Contract prose fidelity:** all the year-range, universe, suppression ("no suppression and no NULL"), percentage-scale, era-coverage ("county 50_64 from 2010, 138_to_400_pct from 2012, 21_64 from 2014, 21_29 from 2024") and `not_in_gold` claims agree with the structure doc and gold, except three contradictions (Fixes 1–3).

## Value-Level Spot Checks

**Full reconciliation (independent code path,** `data/_scratch/sahie_review/full_compare.py`**: Python `json` reader, own code→value maps, full outer join on the 6-column natural key):** `bronze rows (2008+): 239318 gold rows: 239318` / `bronze-only: 0 gold-only: 0` / `{'rate': 0, 'rate_moe': 0, 'nui': 0, 'nui_moe': 0, 'nipr': 0, 'nipr_moe': 0, 'nic': 0, 'nic_moe': 0}`. **MATCH on every cell.**

**4a Extreme rows** (the global max and min of every metric; quoted bronze is NAME, GEOID, YEAR, AGECAT…RACE_DESC, NIPR_PT, NIPR_MOE, NUI_PT, NUI_MOE, NIC_PT, NIC_MOE, PCTUI_PT, PCTUI_MOE):

| Metric | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| uninsured_rate MAX | `sahie_2009_states.json`: 'Georgia','13000','2009','1','18 to 64 years','3','<= 138% of Poverty','1','Male Only','3','Hispanic or Latino (any race)','108823','5406','90223','5130','18600','2539','82.9','2.2' | 2009 state hispanic/male/18_64/at_or_below_138_pct: rate 0.829, moe 0.022, nui 90223±5130, nipr 108823±5406, nic 18600±2539 | MATCH |
| uninsured_rate MIN | `sahie_2023_counties.json`: 'Chattahoochee County, GA','13053','2023','4','Under 19 years','5','138% to 400% of Poverty','0','Both Sexes','0','All Races','998','69','26','11','972','68','2.6','1.1' | 13053 2023 under_19/138_to_400_pct: 0.026, 0.011, 26±11, 998±69, 972±68 | MATCH |
| uninsured_rate_moe MAX | `sahie_2024_counties.json`: 'Lanier County, GA','13173','2024','6','21 to 29 years','3','<= 138% of Poverty','1','Male Only',…,'176','37','67','31','109','39','38.1','16.5' | 0.381, 0.165, 67±31, 176±37, 109±39 | MATCH |
| uninsured_rate_moe MIN | `sahie_2008_states.json`: 'Georgia','13000','2008','0','Under 65 years','0','All Incomes',…,'8455594','0','1700333','25793','6755261','25793','20.1','0.3' | 2008 state total: 0.201, 0.003, 1700333±25793, 8455594±0 | MATCH |
| num_uninsured MAX | `sahie_2010_states.json`: state total '8435908','0','1848505','25325','6587403','25325','21.9','0.3' | 0.219, 1848505±25325 | MATCH |
| num_uninsured / num_uninsured_moe MIN | `sahie_2024_counties.json`: 'Taliaferro County, GA','13265','2024','6','21 to 29 years','5','138% to 400% of Poverty','2','Female Only',…,'26','4','3','1','23','4','11.5','5.1' | 0.115, 0.051, 3±1, 26±4, 23±4 | MATCH |
| num_uninsured_moe MAX | `sahie_2020_states.json`: state total '8775198','0','1343754','30380','7431444','30380','15.3','0.3' | 0.153, 1343754±30380 | MATCH |
| num_population / num_insured MAX | `sahie_2024_states.json`: state total '9088938','0','1270400','28295','7818538','28295','14.0','0.3' | 0.14, 1270400±28295, 9088938±0, 7818538±28295 | MATCH (equals the structure doc's 2024 headline) |
| num_population / num_insured MIN | `sahie_2024_counties.json`: Taliaferro 21_29 / <=138% / Male: '17','4','5','3','12','4','29.4','14.5' | 0.294, 0.145, 5±3, 17±4, 12±4 | MATCH |
| num_population_moe MAX | `sahie_2009_states.json`: 'Under 65 years','2','<= 250% of Poverty', both sexes, all races: '3897796','30874','1299198','23529','2598598','29839','33.3','0.5' | 0.333, 0.005, nipr 3897796±30874 | MATCH |
| num_population_moe MIN | `sahie_2008_counties.json`: 'Appling County, GA','13001','2008','1','18 to 64 years','0','All Incomes',…,'11131','0','3167','276','7964','276','28.5','2.5' | 0.285, 0.025, 3167±276, 11131±0 | MATCH |
| num_insured_moe MAX | `sahie_2020_states.json`: 'Under 65 years','4','<= 400% of Poverty': '5430665','27245','1106761','26007','4323904','33702','20.4','0.5' | nic 4323904±33702 | MATCH |
| num_insured_moe MIN | `sahie_2024_counties.json`: Taliaferro 21_29 / All Incomes / Female: '52','0','8','3','44','3','15.4','5.8' | 0.154, 0.058, 8±3, 52±0, 44±3 | MATCH |

**4b Ordinary traces, one per category era:**

| Era | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| 2008–09 | `sahie_2009_counties.json`: 'Fulton County, GA','13121','2009','2009','2','40 to 64 years','3','<= 138% of Poverty','2','Female Only','0','All Races','32152','2583','14055','2057','18097','2207','43.7','5.4' | 13121 female 40_64 ≤138%: 0.437, 0.054, 14055±2057, 32152±2583, 18097±2207 | MATCH |
| 2010–11 | `sahie_2011_counties.json`: 'Chatham County, GA','13051','2011','2011','3','50 to 64 years','4','<= 400% of Poverty','1','Male Only',…,'12389','551','3291','651','9098','739','26.6','5.1' | 0.266, 0.051, 3291±651, 12389±551, 9098±739 | MATCH |
| 2012–13 | `sahie_2013_states.json`: 'Georgia','13000','2013','2013','1','18 to 64 years','5','138% to 400% of Poverty','0','Both Sexes','3','Hispanic or Latino (any race)','244204','4531','131606','5033','112598','4726','53.9','1.8' | 0.539, 0.018, 131606±5033, 244204±4531, 112598±4726 | MATCH |
| 2014–20 | `sahie_2017_counties.json`: 'Richmond County, GA','13245','2017','2017','5','21 to 64 years','1','<= 200% of Poverty',…,'46321','1291','12087','1385','34234','1716','26.1','2.9' | 0.261, 0.029, 12087±1385, 46321±1291, 34234±1716 | MATCH |
| 2021–23 | `sahie_2022_states.json`: …'5','Asian alone, not Hispanic or Latino','429493','0','41959','3590','387534','3590','9.8','0.8' and '6','Native Hawaiian and Other Pacific Islander alone, not Hispanic or Latino','6948','0','1548','227','5400','227','22.3','3.3' | asian 0.098/0.008, 41959±3590, 429493±0; pacific_islander 0.223/0.033, 1548±227, 6948±0 | MATCH |
| 2024 | `sahie_2024_counties.json`: 'Appling County, GA','13001','2024','2024','4','Under 19 years','2','<= 250% of Poverty',…,'2827','127','284','98','2543','147','10.0','3.4'; `sahie_2024_states.json`: '6','21 to 29 years','0','All Incomes','1','Male Only','7','Two or More Races, not Hispanic or Latino','21223','0','4908','972','16315','972','23.1','4.6' | under_19: 0.1/0.034, 284±98, 2827±127; multiracial male 21_29: 0.231/0.046, 4908±972, 21223±0 | MATCH |

**4c Sentinel year attribution (Risk 3): N/A.** The transform contains no year-bearing strings. The only year literals are the thresholds `ACS_FIRST_YEAR = 2008` and `EXACT_ADDITIVITY_FROM_YEAR = 2013`. `year` comes from the filename and `check_identity` asserts it equals both YEAR and `time`. An independent check printed `files whose YEAR/time != filename year: []`.

**4d Aggregate reconciliation (Risk 4): PASS.** The aggregates come from bronze; nothing is derived. An independent sum of the 159 county rows against the state row matched in every cell published at both levels (`cells with n!=159: 0`, `county cells without state row: 0`): max |diff| was 0 for all three counts in 2013–2024, and 8/16/10 (population/uninsured/insured) in 2008 down to 10/8/13 in 2012. This matches the manifest note and stays inside the contract's 20-person tolerance. The sex partition is exact in 2010 (female 4,300,201 + male 4,135,707 = 8,435,908; uninsured 874,504 + 974,001 = 1,848,505). No published total falls below its parts: the nesting quality checks and the county-to-state check pass.

**4e Dedup tie-break (Risk 5): N/A.** There is one file per (year, level) and no overlap years. The transform raises if dedup removes any row.

**4f Suppression: N/A.** The structure doc reports zero nulls, empty strings or non-numeric cells. Casts are `strict=True`, and gold has 0 NULLs in every metric column.

**Rate vs counts in 2008–2012 (documented source property, not a defect):** 6,826 rows deviate by more than 0.0005. The deviations are symmetric (mean deviation from −0.000013 to 0.000032 by year; 48–52% positive) and sit in small cells: the median implied count error is 0.68 persons, and the worst case is 2011 county 13125 male 50_64 (published 0.359 vs 25/68 = 0.3676). The served-as-published policy and the stated bounds (`limitations` "up to 0.86 points"; manifest max 0.008647) are accurate.

## Validation Cross-Read

- `_validation.json`: passed. 22 pass / 0 fail / 0 warning, including `contract_parquet_schema` (34 files), `grain_uniqueness`, `contract_quality_sql` ("All 33 contract quality checks pass"), `foreign_keys` (counties 159/159; demographics 8/8; district and tract unpopulated), `percentage_scale`, and `null_rate_spikes`.
- Contract `schema_hash`: `1d8825bcb02efb02f19cbff7ac9ac8250d3d1e4e3bd0d06c39aa430899ffeb3f`; version 1.0.0.
- **§4b masking audit:** no `_null_*` helpers and no `record_masked` calls in `transform.py`. The manifest has no `masked_values` section. Nothing is impossible on its own scale (rates 0.026–0.829, rate margins 0.003–0.165, counts ≥ 3). PASS.
- **§15b coverage:** strong. It covers the sex, race and county partitions with era-split tolerances, both nesting axes, the 138–400 band difference, the component sum, rate-to-count pairing, the 0.1-point grid, the NIPR_MOE = 0 biconditional, shape and completeness, and the structural NULLs. Gap: no check ties any margin column to its row (Fix 3).
- **Orchestrator requirements:** `limitations` opens "People UNDER 65 only…" and says "Every figure is a Census Bureau model-based estimate, not a direct count". `usage` says "For the headline under-65 uninsured rate…" and "These are model-based estimates". Every published margin is kept as a `_moe` sibling (4). `age_bracket` and `income_to_poverty` are declared `non_additive`. `metric_component` numerator/denominator are on the published NUI/NIPR next to a proportion key metric (the normal pattern; no derived denominator). All PASS.
- **v1 parity (5d), verbatim:** `entry present: False` / `DIFFERS from v1 / v1: None / now: 01a63aa9b7f9dd71b7b0e0f5e850b7dfe7d67e649641945d19bf6e1e7481db57`. **N/A: no v1 baseline** (census postdates the baseline).

## Cross-Era Consistency

- **Overlap years:** none (one series per year; the 2006–2007 CPS years are dropped and their count is recorded).
- **3c cross-year NULL sweep:** no FLAG or INVESTIGATE lines. Every metric is non-NULL in every year; `county_fips` is NULL on exactly the 7,178 state rows.
- **3d continuity, state under-65 total:** rates 0.201 (2008), 0.212, 0.219, 0.217, 0.207, 0.212, 0.180 (2014, the ACA coverage year), 0.158, 0.149, 0.155, 0.159, 0.157, 0.153, 0.148, 0.136, 0.133, 0.140 (2024). These match the structure doc's 2008/2012/2014/2021/2024 figures. No >10x jump appears in any cell series. The largest single-year ratios (1.90 / 0.59) are tiny pacific_islander 50_64 cells (population 79 → 150 → 89 in 2021–2023), which is model noise in a group of under 250 people, not a scale or cumulative-publication shift.
- **County distribution:** 2008 min/median/max 0.121/0.221/0.373 and 2024 0.078/0.153/0.234, matching the structure doc exactly.
- **Category-era boundaries:** value coverage matches the era table. 40_64 is in counties from 2008, 50_64 in counties from 2010 (state from 2008), 138_to_400_pct from 2012, 21_64 from 2014, race codes 4–7 from 2021, and 21_29 in 2024.
- **Group-size level shifts at 2010 and 2020:** see Judgment Call 1.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` plus a hard fail on unexpected columns; dropped bounds and PCTIC proven redundant per file (manifest: 7 checks, 0 violations) |
| Era routing | PASS | Year-keyed (< 2008 dropped whole); category coverage is data-driven; full reconciliation 0 mismatches |
| Filter logic logged + justified | PASS | `record_filtered` 6,652 rows, reason `cps_based_series_not_comparable`, per the structure doc's ETL Consideration 2 and catalog H1 |
| Normalization map completeness | PASS | An import-time guard requires every map's codes to equal `download.CATEGORIES`; `replace_strict` with no default |
| `strict=False` casts | N/A | All casts are `strict=True` (a non-numeric cell hard-fails) |
| Dedup keys + tie-break | PASS | Collision guard; dedup is a documented no-op and raises if it removes rows |
| Year extraction | PASS | Filename year asserted = YEAR = `time` |
| §4b masks (5b) | N/A | No masks; nothing out of range |
| Contract prose | FLAG | Fixes 1–3 |

## Required Fixes

### Fix 1: `demographic` description claims SAHIE's race groups have the same definitions as population_by_race
- **Severity**: MEDIUM
- **Issue**: The served `demographic` description says the groups are "Mutually exclusive groups with the same definitions as census/acs/population_by_race". They are not. population_by_race (ACS B03002) has eight groups, including `other` (B03002_008, "Not Hispanic - Some other race alone"). SAHIE has seven and no "some other race" group, yet its seven sum exactly to `all`. So SAHIE puts "some other race" people inside one of the published race groups: its race categories come from the Census Bureau population estimates its model uses as controls. The Census SAHIE methodology lists exactly these eight categories (All Races, Hispanic, and six non-Hispanic groups) and says that before release year 2021 they were "White non-Hispanic, Black non-Hispanic, Hispanic, and All Other Races". The groups are close to population_by_race's but not identical, multiracial most of all. A grounded answer that treats them as interchangeable, for example computing a share from SAHIE counts over population_by_race counts or comparing the two topics' `multiracial` rows, would be wrong.
- **Evidence**: bronze-data-structure.md: RACECAT codes 0–7 with no "some other race" code, and "RACECAT 1–7 NIPR sums to the RACECAT 0 NIPR within rounding". Independent gold check: 378/378 state race cells in 2021+ sum exactly. `src/etl/census/acs/population_by_race/download.py`: `"B03002_008": "other",  # Not Hispanic - Some other race alone`. population_by_race 2024 state gold: `other` 63,369 (0.58% of the total), so its 7 non-other groups do not sum to `all`. The transform module docstring repeats the claim: "SAHIE's race codes are the B03002 definitions exactly".
- **Location**: `COLUMNS` entry `demographic` (`description`) in `transform.py`, plus the module docstring's "Race on `demographic`…" paragraph (code comment, not served).
- **Suggested fix**: Reword to say the groups split Hispanic origin the same way as population_by_race, but use the Census Bureau population estimates' race categories, which have no "some other race" group (those people are counted in a specific race). The groups are therefore close to, but not identical with, population_by_race's, which has an `other` group. Fix the docstring's "B03002 definitions exactly" to match. Prose only: `schema_hash` and `version` are unchanged. Re-run the transform to re-emit the contract.

### Fix 2: `age_bracket` description dates 40_64 county rows to 2010, but they start in 2008
- **Severity**: MEDIUM
- **Issue**: The served description lists "…21_29 (from 2024), 40_64 and 50_64 (county rows from 2010)". The parenthetical covers both bands, but 40_64 is published for all 159 counties from 2008. Only 50_64 begins at county level in 2010. Data Talk or MCP could tell a user that 2008–2009 county 40–64 estimates do not exist. `limitations` gets it right ("county 50_64 from 2010").
- **Evidence**: The structure doc's era table gives 2008–2009 counties as "7,950 (0,1,2,4 / 0–4)", i.e. AGECAT 2 = 40–64 is present. Manifest era label for `sahie_2008_counties.json`: `acs:AGECAT=0124/…`. Gold: 40_64 first county year 2008 (17 years); 50_64 first county year 2010; 2008 county 18_64 and under_19 cells are present for all 159 counties.
- **Location**: `COLUMNS` entry `age_bracket` (`description`) in `transform.py`.
- **Suggested fix**: "…21_29 (from 2024), 40_64, and 50_64 (county rows from 2010)", or state each band's start explicitly. Prose only; re-run the transform.

### Fix 3: `num_insured_moe` says it is "not equal to num_uninsured_moe" (it equals it on every all-incomes row), and no check ties any margin to its row
- **Severity**: LOW
- **Issue**: (a) The description says "its own published margin; not equal to num_uninsured_moe". On every `income_to_poverty = 'all'` row the two margins are equal (41,138 of 41,138 rows, including every headline total), because the group size there is fixed and insured = population − uninsured. (b) The quality list checks margins only for positivity and the 0.1-point grid. Nothing ties a margin to its estimate's row, so a swapped or mis-paired margin column would pass validation. No current defect: the independent reconciliation found 0 margin mismatches.
- **Evidence**: Executed. On all-incomes rows `num_uninsured_moe == num_insured_moe` held on 41,138/41,138 (and by coincidence on 648 of 198,180 other rows). On all-incomes rows, |uninsured_rate_moe − num_uninsured_moe / num_population| has a max of 0.0005 from 2013 (0 rows beyond 0.000501) and a max of 0.002454 in 2008–2012. Examples: 2008 state total 25793/25793; 2022 asian 3590/3590. The structure doc says the equality is "NOT generally true", which is right across all rows but not on the all-incomes rows.
- **Location**: `COLUMNS` entry `num_insured_moe` (`description`); `QUALITY_CHECKS` in `transform.py`.
- **Suggested fix**: Reword to: "equal to num_uninsured_moe on income_to_poverty 'all' rows, where the group size is fixed; generally different on income-range rows". Then author a quality check, `margins_paired_on_all_income_rows`: `SELECT COUNT(*) FROM {object} WHERE income_to_poverty = 'all' AND (num_uninsured_moe <> num_insured_moe OR (year >= 2013 AND ABS(uninsured_rate_moe - CAST(num_uninsured_moe AS DOUBLE) / num_population) > 0.000501))`, mustBe 0. This sits outside `schema_hash`, so no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: Group sizes shift at 2010 and 2020 because the population estimates moved to a new census base, and `limitations` does not say so
- **Severity if confirmed**: LOW
- **Suspicion**: `num_population` on all-incomes rows is the Census Bureau population estimate for the group. Its margin is 0 there, so its year-to-year changes look exact. SAHIE appears to use the population estimates current at release and not revise them later. The series then has level shifts when the estimates moved to the 2010 and 2020 Census bases, and a user reading race-group sizes across those years would see changes that come from the new base, not from population change. The rates are barely affected. 2020 is also built on the pandemic-disrupted 2020 ACS. The state hispanic rate dips 0.325 → 0.290 → 0.300 across 2019–2021, but I found no SAHIE-specific comparability caveat for 2020.
- **Evidence available**: State under-65 total population: 8,551,454 (2009) → 8,435,908 (2010), −1.35%; 8,832,257 (2019) → 8,775,198 (2020), −0.65%, then +1.2% in 2021. Black: 2,866,114 (2019) → 2,766,934 (2020), −3.5% (+0.9% the year before). White: 4,769,486 (2009) → 4,547,977 (2010), −4.6%. The unpublished "other races" remainder share: 0.0492 → 0.0546 (2010) and 0.0699 → 0.0783 (2020). Every other year moves smoothly.
- **Why uncertain**: I did not confirm the cause (which population-estimates vintage each SAHIE year used, and whether earlier years were revised) in SAHIE documentation. The shifts could partly be real. A Tavily search of census.gov found no SAHIE 2020 caveat.
- **Location**: `LIMITATIONS` in `transform.py`.
- **If confirmed, suggested fix**: Add a sentence to `limitations`: group sizes follow the Census population estimates in use for each year, which shift when they move to a new census base (2010, 2020). Compare group sizes across those years with care. The rates are far less affected.

## Notes

- `schema_hash` `1d8825bcb02efb02f19cbff7ac9ac8250d3d1e4e3bd0d06c39aa430899ffeb3f`; gold sha256 (approve-topic hash) `01a63aa9b7f9dd71b7b0e0f5e850b7dfe7d67e649641945d19bf6e1e7481db57`.
- Validation: 22 pass / 0 fail / 0 warning; 33 contract quality checks pass.
- All three fixes are served-prose or quality-check changes outside `schema_hash`: no version bump, and no gold values change.
- The review's own scripts (not inputs to anything) are in `data/_scratch/sahie_review/`: `full_compare.py`, `extremes.py`, `ordinary.py`.
- The `*_moe` columns use auto-derived labels ("Number Uninsured Moe"), as the sibling `health_insurance_by_citizenship` does. Cosmetic; not a finding.
- `value_coverage` is computed across levels, so it shows `50_64` from 2008 (state) although county rows start in 2010. That is how the platform builds `value_coverage`; `limitations` states the county start.
