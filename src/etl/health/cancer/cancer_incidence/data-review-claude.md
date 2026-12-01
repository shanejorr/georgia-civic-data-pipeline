# Data Review: cancer_incidence

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful copy of bronze. An independent re-parse of all 606 exports (plain `csv`, no `_scp` import) matched every one of the 96,960 gold rows. No cell differs in any of the 8 metric columns outside the documented childhood_under_20 mask, and the mask hits exactly the 110 published 515 cells. Every transform decision listed for review holds against bronze and the standards: year = 2023 with `year_meaning`, the race codes, the sex/stage/site grain, no `metric_component`, the CI and AAPC handling, the late-stage share, the dropped columns and the 515 mask (a live re-fetch on 2026-10-28 still shows the copy). The fixes are one MEDIUM (two cross-column invariants the contract asserts in prose but does not enforce) and one LOW (a wrong county name in the transform docstring's extreme-value record). One judgment call remains: whether to keep the 515 trend. v1 parity: N/A, because this is a health topic and has no v1 baseline.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T06:44:53Z ≤ manifest `generated_at` 06:44:55Z ≤ validation 06:45:57Z (FRESH). `_validation.json` `passed: true` (22 pass, 0 fail, 0 warning; "All 26 contract quality checks pass"). `read_loss` section absent (0 events).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| cancer_site | 23 | 23 | 0 | PASS |
| demographic | 6 | 6 | 0 | PASS |
| sex | 3 | 3 | 0 | PASS |
| stage | 2 | 2 | 0 | PASS |

`gold_values_produced` equals the contract `enum` for all four columns (2c). The bronze labels are the files' title lines. An independent tabulation of title line vs file-name code across all 606 files gives a 1:1 pairing for every code (for example c055 → "Breast (All Stages^)" ×6 and "Breast (Late Stage^)" ×6, r48 → "Asian/Pacific Islander Non-Hispanic" ×101), so each label stands for its form code.

**cancer_site (2b, every entry)**
| Bronze | Gold | Correct? |
|---|---|---|
| All Cancer Sites | all | Yes: the total (code 001) |
| Bladder | bladder | Yes (invasive + in situ, per the rate footnote) |
| Brain & ONS | brain_and_other_nervous_system | Yes (ONS = other nervous system) |
| Breast | breast_female | Yes: code 055, which the form calls "Breast (Female)"; female rows only |
| Breast (in situ) | breast_female_in_situ | Yes: code 400, "Breast (Female in situ)" |
| Cervix | cervix | Yes |
| Childhood (Ages <15, All Sites) | childhood_under_15 | Yes: code 516, age 016 |
| Childhood (Ages <20, All Sites) | childhood_under_20 | Yes: code 515, age 015 |
| Colon & Rectum | colon_and_rectum | Yes |
| Esophagus | esophagus | Yes |
| Kidney & Renal Pelvis | kidney_and_renal_pelvis | Yes |
| Leukemia | leukemia | Yes |
| Liver & Bile Duct | liver_and_bile_duct | Yes |
| Lung & Bronchus | lung_and_bronchus | Yes |
| Melanoma of the Skin | melanoma_of_the_skin | Yes |
| Non-Hodgkin Lymphoma | non_hodgkin_lymphoma | Yes |
| Oral Cavity & Pharynx | oral_cavity_and_pharynx | Yes |
| Ovary | ovary | Yes |
| Pancreas | pancreas | Yes |
| Prostate | prostate | Yes |
| Stomach | stomach | Yes |
| Thyroid | thyroid | Yes |
| Uterus (Corpus & Uterus, NOS) | uterus | Yes |

**demographic**
| Bronze | Gold | Correct? |
|---|---|---|
| All Races (includes Hispanic) | all | Yes |
| White Non-Hispanic | white | Yes (non-Hispanic, stated in the column description) |
| Black Non-Hispanic | black | Yes |
| American Indian/Alaska Native Non-Hispanic | native_american | Yes (the platform's canonical AIAN key; dimension label "Native American") |
| Asian/Pacific Islander Non-Hispanic | asian_pacific_islander | Yes: an explicit combined label, never `asian` (§5b) |
| Hispanic (any race) | hispanic | Yes: any race, so the five groups are mutually exclusive |

**sex**: Both Sexes → all, Male → male, Female → female. All correct.
**stage**: "All Stages^" → all, "Late Stage^" → late. Correct. The footnote reads "Late Stage is defined as cases determined to be regional or distant".

**2e Asian/PI conflation (Risk 1): PASS, combined convention.** Gold emits `asian_pacific_islander` from bronze's explicit "Asian/Pacific Islander Non-Hispanic" label, and no file anywhere carries an NHPI split (grep of the structure doc found only the combined `48` bucket). The skill's math test was run as positive evidence. It needed one change: the other grain columns are pinned to their totals (sex/site/stage = `all`), because the unmodified script would sum across sites. Result: `avg_annual_cases: year=2023 total=58637 race_sum=58241 ratio=0.9932`. The five groups cover 99.3% of all, which is the expected near-exhaustive coverage of a combined Asian/PI bucket; other and unknown races make up the rest. The script prints "CONFLATED" for this ratio, but the combined key is already the correct gold value.

**2f Mutual exclusivity (Risk 6): PASS, single convention.** No `asian` or `pacific_islander` row sits beside `asian_pacific_islander`.

**Row counts (3a/3b)**
| Year | Bronze | Filtered | Gold | Expansion |
|---|---|---|---|---|
| 2023 | 97,566 (606 files × 161) | 606 `us_comparator_row` | 96,960 | 0.99379 (= 160/161) |

Parquet: `counties.parquet` 96,354 + `states.parquet` 606 = 96,960, which equals manifest `total_gold`. The 606 combinations × (1 state + 159 counties) are exactly what the structure doc describes. There is one window, so every file has the same year.

## Column Coverage

| Bronze column | Gold column | Verdict |
|---|---|---|
| (file `c` / title site label) | cancer_site | MAPPED |
| (file `r` / subtitle race) | demographic | MAPPED |
| (file `s` / subtitle sex) | sex | MAPPED |
| (file `a`) | — | CORRECTLY EXCLUDED (implied by the site: the childhood sites only at 016/015, the rest at 001) |
| (file `st` / title stage) | stage | MAPPED |
| (title window "2019-2023") | year = 2023 | MAPPED (end year + `year_meaning`) |
| County | — | CORRECTLY EXCLUDED (dimension name; `check_geography` matches FIPS↔name against the counties dimension) |
| FIPS | county_fips (NULL on 13000) | MAPPED; US `00000` dropped |
| 2023 Rural-Urban Continuum Codes | — | CORRECTLY EXCLUDED (constant per county: 85 Rural / 74 Urban, manifest note) |
| Age-Adjusted Incidence Rate | age_adjusted_incidence_rate_per_100k | MAPPED (key metric) |
| Lower/Upper 95% CI (rate, positions 4–5) | ..._ci_lower / ..._ci_upper | MAPPED |
| CI*Rank, Lower/Upper CI (CI*Rank) | — | CORRECTLY EXCLUDED (the rank-note footnote says CI*Rank rates use 19 age groups, while SEER-area rates use 20; N/A on 99 county rows that show a rate) |
| Average Annual Count | avg_annual_cases | MAPPED |
| Recent Trend | — | CORRECTLY EXCLUDED: derivable. Recomputed from the AAPC CI in my own parse: **0 disagreements** over all all-stage rows |
| Recent 5-Year Trend (AAPC) + CI (positions 11–13) | recent_trend_aapc, _ci_lower, _ci_upper | MAPPED (/100) |
| Percent of Cases with Late Stage | pct_of_all_stage_cases | MAPPED (/100) |

No fabricated columns. Headers are pinned by position for both eras, so the duplicated CI header names cannot be swapped.

**Contract prose fidelity** (checked against the structure doc and the files' footnotes; only contradictions count): none found.
- Window 2019–2023: matches every title.
- Suppression (<16 records, `*`, "3 or fewer"): matches the suppression footnote, quoted in the structure doc.
- Rate definition ("cases per 100,000 population per year", age-adjusted to 2000 US standard): matches the [rate note].
- Invasive only except bladder: matches.
- Trend label rule (rising/stable/falling by CI): matches the "Trend" footnote.
- Different malignancy standard and county trend spans: match the [recent trend note].
- SEER November 2025 submission: matches footnote (7).
- Combined Asian/PI: matches.
- `not_in_gold` claims: match.
- The "99.3%" claim in the `demographic` description is verified (58,241 / 58,637).
- The late-stage share's denominator is all cases including unknown stage. Georgia lung: late 4,633 / all 6,916 = 0.6699, published 67.0, gold 0.67. If unknown stage were left out of the denominator, the share would be higher.

## Value-Level Spot Checks

All bronze lines below are quoted from `data/bronze/health/cancer/cancer_incidence/`.

**Full reconciliation (stronger than sampling).** An independent parser read all 606 files and joined them to gold on (county_fips, demographic, sex, cancer_site, stage). Result: 0 unmatched rows on either side. Mismatches outside 515 were 0 for every column: rate, rate CI low/high, avg_annual_cases, pct_of_all_stage_cases (/100), recent_trend_aapc and its CI (/100). For 515, gold rate/count are non-null on 0 rows (bronze: 110), and 515 trend/pct mismatches are 0.

**4a Extreme rows (global max and min of every metric)**
| Metric | Bronze (file: line) | Expected | Gold | Verdict |
|---|---|---|---|---|
| rate MAX | `incd_c001_r28_s1_a001_st999.csv: "Terrell County(7)",13273,Urban,1039.1 ,817.6, 1300,...,23,stable,-1.1 ,-3.1, 0.8` | 1039.1 / 817.6 / 1300 / 23 / -0.011 | 1039.1, ci_lower 817.6 (also the ci_lower MAX) | MATCH |
| rate MIN / ci_upper MIN | `incd_c053_r28_s0_a001_st211.csv: "Georgia(7)",13000,N/A,0.4 ,0.3, 0.5,...,12,42.2` | 0.4 / 0.3 / 0.5 / 12 / 0.422 | state row 0.4, ci_upper 0.5 | MATCH |
| ci_lower MIN | `incd_c053_r28_s2_a001_st211.csv: "Georgia(7)",13000,N/A,0.4 ,0.2, 0.5,...,7,40.7` | 0.2 | 0.2 | MATCH |
| ci_upper MAX | `incd_c001_r05_s1_a001_st999.csv: "Gilmer County(7)",13123,Rural,892.6 ,137.5, 2411,19 , 1 , 47,4,*,*,*,*` | 892.6 / 137.5 / 2411 / 4, trend NULL | (13123, hispanic, male, all, all, 892.6, 137.5, 2411.0, 4, NULL, NULL…) | MATCH |
| cases MAX | `incd_c001_r00_s0_a001_st999.csv: "Georgia(7)",13000,N/A,473.1 ,471.4, 474.9,...,58637,stable,0.0 ,-0.1, 0.1` | 58,637 | 58,637 | MATCH |
| cases MIN | `incd_c086_r00_s0_a001_st999.csv: "Appling County(7)",13001,Rural,13.8 ,7.9, 22.7,94 , 5 , 107,3,*,*,*,*` | 3 | 3 | MATCH |
| pct MAX | `incd_c040_r00_s0_a001_st211.csv: "Crisp County(7)",13081,Rural,13.1 ,7.6, 21.5,14 , 1 , 93,4,100.0` (all-stage file: `13.1 ,7.6, 21.5,...,4`) | 1.0. Late = all for a ~20-case pancreas county: conceivable, preserved | 1.0 | MATCH |
| pct MIN | `incd_c053_r07_s0_a001_st211.csv: "Columbia County(7)",13073,Urban,2.9 ,1.7, 4.6,30 , 14 , 30,4,5.1` | 0.051 (4/71 = 0.056, within rounding) | 0.051 | MATCH |
| AAPC MAX / CI upper MAX | `incd_c020_r28_s2_a001_st999.csv: "Liberty County(7)",13179,Urban,43.2 ,27.7, 63.9,17 , 3 , 43,5,rising,57.3 ,2.9, 111.6` | 0.573 / 0.029 / 1.116 | 0.573, 1.116 | MATCH |
| AAPC MIN / CI lower MIN | `incd_c047_r00_s2_a001_st999.csv: "Pierce County(7)",13229,Rural,40.6 ,26.5, 60.2,120 , 22 , 135,5,falling,-49.7 ,-74.5, -1.7` | -0.497 / -0.745 | -0.497, -0.745 | MATCH |
| AAPC CI lower MAX | `incd_c055_r00_s2_a001_st999.csv: "Clinch County(7)",13065,Rural,108.9 ,67.9, 166.6,132 , 2 , 153,5,rising,43.0 ,17.0, 82.7` | 0.17 | 0.17 | MATCH |
| AAPC CI upper MIN | `incd_c053_r07_s2_a001_st999.csv: "Butts County(7)",13035,Urban,28.3 ,15.4, 48.2,56 , 3 , 82,3,falling,-38.4 ,-56.5, -20.2` | -0.202 | -0.202 | MATCH |

**4b Ordinary traces (one per era, plus race/sex-specific)**
- All-stage era: `incd_c047_r00_s0_a001_st999.csv: "Heard County(7)",13149,Urban,102.2 ,81.1, 127.7,1 , 1 , 61,17,stable,0.0 ,-1.9, 2.0` → gold (13149, all, all, lung_and_bronchus, all, 102.2, 81.1, 127.7, 17, NULL, 0.0, -0.019, 0.02). MATCH.
- Late-stage era: `incd_c047_r00_s0_a001_st211.csv: "Georgia(7)",13000,N/A,36.1 ,35.6, 36.6,N/A , N/A , N/A,4633,67.0` → gold state row (36.1, 35.6, 36.6, 4633, 0.67, trend NULL). MATCH.
- Fulton, Black women, breast: `incd_c055_r28_s2_a001_st999.csv: ...13121,Urban,140.3 ,134, 146.9,41 , 24 , 61,383,rising,0.6 ,0.3, 0.9` and late `...58.4 ,54.3, 62.7,16 , 7 , 28,159,41.4` → gold (140.3, 134.0, 146.9, 383, NULL, 0.006, 0.003, 0.009) and (58.4, 54.3, 62.7, 159, 0.414). MATCH.
- DeKalb API, all sites: `incd_c001_r48_s0_a001_st999.csv: ...13089,Urban,279.2 ,257.1, 302.8,...,122,stable,-0.4 ,-1.0, 0.5` → gold (279.2, 257.1, 302.8, 122, NULL, -0.004, -0.01, 0.005). MATCH.
- Gwinnett Hispanic men, prostate late: `incd_c066_r05_s1_a001_st211.csv: ...13135,Urban,27.5 ,20.3, 36.3,3 , 3 , 6,15,25.0` → gold (27.5, 20.3, 36.3, 15, 0.25). MATCH.

**4c Sentinel year attribution (Risk 3): PASS.** The year comes from the pinned `WINDOW = (2019, 2023)`, checked against every file's title. An independent scan found 0 of 606 titles without "2019-2023", and gold `year` = 2023 on every row. File names carry no year.

**4d Aggregate reconciliation (Risk 4): PASS.** The state row is published by the source (FIPS 13000), not derived. County-grain variant over the 5 combinations where all 159 counties publish a count, sum of counties − state:
- all/all/all/all: 58,634 − 58,637 = −3
- white/male: −2
- all/female: +3
- all/male: +6
- white/all: +6

All are within rounding (≤ 80), with no swaps. Across all combinations, a state count below the max county count occurs 0 times, and a NULL state with a published county occurs 0 times. Sex additivity (male + female = all ± 1) is enforced by the contract and passes.

**4e Dedup tie-break (Risk 5): N/A.** One window, no overlap years. Every file is a unique combination, the collision guard ran, and grain uniqueness passes.

**4f Suppression semantics: PASS.**
- `*` rate + `3 or fewer`: `incd_c047_r00_s0_a001_st999.csv: "Glascock County(7)",13125,Rural,* ,*, *,* , * , *,3 or fewer,*,*,*,*` → every metric NULL.
- `*` late share: `incd_c047_r00_s0_a001_st211.csv: "Wheeler County(7)",13309,Rural,* ,*, *,* , * , *,3 or fewer,*` → every metric NULL.
- Trend `*` beside a published rate: Gilmer Hispanic men above → rate 892.6 kept, AAPC NULL.
- Marker inventory from the manifest: rate `*` 81,753 + 110 masked = gold rate NULL 81,863. AAPC: 55,062 all-stage cells − 47,255 `*` − 342 US = 7,465 = gold non-null. Late share: 42,504 − 37,636 − 264 US = 4,604 = gold non-null.

**§4b mask verification (515 vs 516, independent).** Comparing 2,880 Georgia/county cells of the 515 files with the matching 516 cells: rate, lo, hi and count differ in 0 of 2,880 (110 non-null in each). AAPC differs in 81. The 515 trend is published 84 times against 62 for 516, and 22 times where 516's is suppressed. The US rows differ, e.g. all/all: 515 18.4 and 15,199 cases against 516 16.4 and 9,945. Georgia: `incd_c515_r00_s0_a015_st999.csv: "Georgia(7)",13000,N/A,15.9 ,15.1, 16.7,N/A , N/A , N/A,329,stable,-1.3 ,-3.8, 0.0` against `incd_c516_r00_s0_a016_st999.csv: "Georgia(7)",13000,N/A,15.9 ,15.1, 16.7,...,329,falling,-2.4 ,-5.6, -0.6`. Implied population: 329 / 15.9 per 100k ≈ 2.07M, which is Georgia's under-15 population; the US 516 figures imply ≈ 60.6M, the US under-15 population. So 516 is right and 515 copies it.

Further evidence: inside each 515 file, CI*Rank disagrees with its own copied rates (all races: Floyd has the highest copied rate, 26.8, but rank 3; in 516 Floyd is rank 1). The rank was computed from the real under-20 figures.

A scan for duplicated rate/count blocks across all 606 files finds only the 15 non-empty 515/516 pairs plus 2 coincidences, both Georgia-only rows whose CIs differ: Hispanic women's esophagus all-stage vs bladder late-stage (CI 0.7–1.9 vs 0.7–2), and AIAN men's NHL vs AIAN women's breast in situ (11.4–34.9 vs 11.7–34.3). No other copy anomaly.

A live re-fetch on 2026-10-28 of `cancer=515&race=00&sex=0&age=015&stage=999` (saved to `data/_scratch/review_cancer_incidence/repull/`, never to bronze) has a data block **identical to bronze**. The copy is the publisher's current output, not a download error, so the mask's stop-if-fixed guard will not trip.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (26/26), `grain_uniqueness`, `foreign_keys` (159 counties, 6 demographics, no tract keys), `geography_nulling` (counties + states), `percentage_scale` and `null_rate_spikes` all pass.
- `schema_hash`: `a5d6e0dc244871457abfe02453b01f73718cc7b210004273dac77fbb75d22c8c`.
- **§4b masking audit (`null_childhood_under_20`): PASS.** It is recorded in manifest `masked_values` for all four columns (110 each; reason given; years [2023]), and the 110 matches the bronze non-null count of 515 cells. It is documented in each masked column's `description` (MASK_DESCRIPTION) and `null_meaning`. It is enforced by the authored check `childhood_under_20_figures_masked`, and the run stops if 515 stops matching 516 (`check_childhood_copy`). The validator's range checks (`>= 0` rate/count, `[0,1]` share) and `published_count_at_least_3` / `rate_inside_its_95_ci` keep impossible values out.
- **§15b coverage:** 16 authored checks cover completeness (160 rows per combination), co-null blocks, CI containment, the stage subset and share-vs-counts, sex additivity, county ≤ state, sex-specific and staged-site structure, and the mask. **Missing:** the race-group partition (five groups ≤ `all`) and the site subset (named sites ≤ `all` sites). The contract's prose asserts both, but neither is enforced. See Fix 1.
- **v1 parity (5d):** `docs/rebuild/v1-baseline.yaml` has no entry: `v1 entry: None`. **N/A, no v1 baseline** (health domain).
- Data Talk overlap detection: the `year` description matches `planning._OVERLAP` and `_N_YEAR` (`True <re.Match ... '5-year'>`), so `overlapping_period_years` = 5 and trend tests are refused, as the docstring claims.

## Cross-Era Consistency

- Eras are column-layout variants of one window (all-stage 342 files, late-stage 264 files), not time eras. Routing is checked two ways: the header signature and the stage code in the file name. My parse routed by file code alone and matched every cell.
- Overlap years: none (single year). Year-over-year continuity (3d): N/A.
- Cross-year NULL sweep (3c): no era-localized NULL column (single year). `pct_of_all_stage_cases` is 95.3% NULL. That is structural, not a rename bug: NULL on all 54,720 all-stage rows by design and suppressed on 37,636 late-stage rows (4,604 published = the bronze non-marker count). The trend columns are 92.3% NULL (late rows plus `*`).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every header cell pinned by position (`header_mismatches`); 14/11 names per era |
| Era routing | PASS | Signature plus file stage code must agree; independent parse by stage code matches 100% |
| Filter logic | PASS | Only the 606 US rows dropped, `record_filtered("us_comparator_row")`, US name checked |
| Normalization map completeness | PASS | 23/6/3/2 labels, all seen; titles pinned against file codes |
| `strict=False` casts | PASS | `parse_number` masks the listed markers then casts `strict=True` (a new marker stops the run) |
| Dedup keys + tie-break | PASS | No-op by construction; collision guard before; grain uniqueness passes |
| Year extraction | PASS | Pinned window checked against every title |
| §4b masks (5b) | PASS | Recorded, documented, enforced (above) |
| Docstring record of preserved extremes | LOW | Names Taliaferro County for FIPS 13273, which is Terrell County (Fix 2) |

## Required Fixes

### Fix 1: Author the race-partition and site-subset quality checks
- **Severity**: MEDIUM
- **Issue**: Two cross-column invariants that the served contract states in prose are not enforced. The `demographic` description says the five race groups are mutually exclusive and add up to less than `all` ("the groups' counts are 99.3% of all"). The `non_additive` reason for `cancer_site` says "'all' (all cancer sites) contains the named invasive sites". A future release with a swapped race or site file, or a publisher error like the 515 copy, could break either, and no check would fail. The transform already authors the sibling invariants (male + female = all, county ≤ state, late ≤ all-stage), so these two are the obvious missing ones (§15b).
- **Evidence**: Both hold on current gold. DuckDB over the gold, executed:
  - Race partition: `race groups rows, max(sum-all): [(5566, 1)]`, `race-within-all violations: [(0,)]`.
  - Site subset: `site-within-all violations: [(0,)]`.
  - Polars cross-check: `race group count > all: 0`, `race published where all suppressed: 0`, `named site count > all-site count: 0`, `named site published where all-site suppressed: 0`.
- **Location**: `QUALITY_CHECKS` in `transform.py`
- **Suggested fix**: Add two checks, then re-run the transform:
  - `race_groups_within_all_races`: `SELECT COUNT(*) FROM (SELECT year, county_fips, sex, cancer_site, stage, MAX(CASE WHEN demographic = 'all' THEN avg_annual_cases END) AS c_all, SUM(CASE WHEN demographic <> 'all' THEN avg_annual_cases END) AS c_groups, COUNT(CASE WHEN demographic <> 'all' THEN avg_annual_cases END) AS n_groups FROM {object} GROUP BY year, county_fips, sex, cancer_site, stage) WHERE n_groups > 0 AND (c_all IS NULL OR c_groups > c_all + 3)`. The tolerance of 3 covers six counts each rounded by up to 0.5; the observed maximum excess is 1.
  - `named_sites_within_all_sites`: `SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, sex, MAX(CASE WHEN cancer_site = 'all' THEN avg_annual_cases END) AS c_all, MAX(CASE WHEN cancer_site NOT IN ('all', 'breast_female_in_situ') THEN avg_annual_cases END) AS c_site FROM {object} WHERE stage = 'all' GROUP BY year, county_fips, demographic, sex) WHERE c_site IS NOT NULL AND (c_all IS NULL OR c_site > c_all)`. Breast in situ is excluded because it is not in `all`; bladder (with in situ) passes at zero tolerance.

### Fix 2: Correct the county named for the 1,039.1 maximum rate in the docstring
- **Severity**: LOW
- **Issue**: The transform's §4b record of preserved extreme values names the wrong county. Gold and the contract are unaffected.
- **Evidence**: `transform.py` lines 124-125 say "1,039.1 per 100,000 (all sites, Black men, Taliaferro County, 23 cases a year)". Bronze `incd_c001_r28_s1_a001_st999.csv: "Terrell County(7)",13273,Urban,1039.1 ,817.6, 1300,...,23`, and the counties dimension maps 13273 to Terrell. Taliaferro is 13265. The second example, Oconee 978.5 (`"Oconee County(7)",13219,Urban,978.5 ,285.7, 2138.5,...,3`), is correct.
- **Location**: module docstring, "§4b mask" paragraph
- **Suggested fix**: Replace "Taliaferro County" with "Terrell County".

## NEEDS_JUDGMENT

### Judgment Call 1: Keep the childhood_under_20 trend while its rate and count are masked?
- **Severity if confirmed**: LOW
- **Suspicion**: The 515 export is demonstrably faulty in its rate/CI/count block, and the transform still publishes that export's trend columns (84 non-null AAPC rows). The structure doc said "Do not publish 515 from this pull without checking with NCI or a re-pull", and the catalog (B2) says "Treat 515 incidence as suspect". The transform kept the 515 rows (2,880, with the key metric NULL on every one) and the trend.
- **Evidence available**: The case that the 515 trend is genuine:
  - It differs from 516 in 81 of 84 cells.
  - It is published 22 times where 516's is suppressed, which fits more cases among under-20s.
  - The 515 files' CI*Rank disagrees with their own copied rates (Floyd: highest rate, rank 3), so the non-rate blocks came from real under-20 data.
  - The US rows differ normally.
  - The re-pull is now done: the live export on 2026-10-28 is identical to bronze.

  Side effects of keeping the rows: `cancer_site` value_coverage omits childhood_under_20 (no non-NULL key metric), and a Data Explorer chart for that site would be empty.
- **Why uncertain**: Nothing independent confirms the 515 trend values, and NCI has not been asked. §4b favours NULLing the bad cells and keeping the rows, which is what the transform does.
- **Location**: `null_childhood_under_20` / `MASKED_COLUMNS`
- **If confirmed, suggested fix**: Options:
  - (a) Keep as is and report the anomaly to NCI. Recommended: standards-compliant, and the evidence favours the trend.
  - (b) Add the three trend columns to `MASKED_COLUMNS`, so 515 carries no figures at all, and update the prose.
  - (c) Drop the 515 rows entirely, removing the value from the enum. This deviates from "row preserved".

## Notes

- schema_hash `a5d6e0dc244871457abfe02453b01f73718cc7b210004273dac77fbb75d22c8c`; validation 22/0/0; 26 quality SQL checks pass.
- Decisions verified as asked:
  - year = 2023 (end year, ACS convention) + `year_meaning`, triggering Data Talk's 5-year overlap detection.
  - Race codes and mutually exclusive groups (Hispanic of any race + non-Hispanic races, API combined).
  - `sex` as its own grain column, crossed with race (precedent: `census/uninsured`).
  - `stage` all/late with `non_additive`; `cancer_site` with 23 values and `non_additive`.
  - Key metric with no `metric_component` (health domain decision for age-adjusted rates).
  - CI bounds kept.
  - AAPC as a signed fraction with no `unit` (the standards let an unclassifiable column omit the unit). The fraction is percent / 100, consistent with §4.
  - Late share `pct_of_all_stage_cases` (denominator = all cases including unknown stage, verified).
  - US row, CI*Rank, rural-urban and the trend label dropped.
  - The 515 mask.
- Serving prerequisite (platform, not this transform): health `CLAUDE.md` says to fix Data Talk's multi-year windows before any pooled topic is served. `answerer._period_line` still says "each year is a 5-year survey estimate", which is wrong wording for registry data. `year_meaning` also rides each result.
- Cosmetic: AAPC and share values carry float noise from /100 (e.g. -0.49700000000000005). This is common on the platform and not a data error.
- Scratch artifacts (not bronze or gold): `data/_scratch/review_cancer_incidence/bronze_flat.parquet` (independent parse), `data/_scratch/review_cancer_incidence/repull/c515_r00_s0.csv` (live re-fetch).
