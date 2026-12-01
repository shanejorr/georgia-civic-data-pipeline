# Data Review: child_immunization_coverage

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are exact. An independent re-parse of all 8 bronze reports, using the DT `columnDefs` names rather than the shared `_immunization.py` parser and my own county-name-to-FIPS match, rebuilds 14,320 expected rows. They match gold 14,320 for 14,320 on every key, `pct_up_to_date`, `num_children` and `population_mismatch_flag`, with 0 mismatches and 0 orphans on either side. Every table sum and count-weighted rollup reconciles within rounding.

Two pieces of served contract prose are refuted by the publisher's own data, so the status is NEEDS FIXES:
- A limitations parenthetical says the unknown race and unknown ethnicity groups "are well below the rest", but Hispanic children were lower than unknown ethnicity in 2018-2022, and Pacific Islander children were lower than unknown race in 2019.
- The insurance prose says `any_public_insurance` contains every `multiple_insurance_types` child. DPH's sibling adolescent report, which uses the same classification and does publish counts, shows that this is false in every year.

v1 parity: N/A (health has no v1 baseline). One judgment item (cross-year cohort comparability) is load-bearing for trend answers.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T05:23:02Z, before the manifest's `generated_at` 05:23:09Z; validation 05:29:16Z, so the artifacts are FRESH. `passed: true`. `read_loss`: 0 events (section absent).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| vaccine | 20 (10 table headers + 10 chart labels) | 20 | 0 | PASS |
| race | 7 | 7 | 0 | PASS |
| ethnicity | 3 | 3 | 0 | PASS |
| age_bracket | 2 | 2 | 0 | PASS |
| insurance_type | 7 | 7 | 0 | PASS |
| population_mismatch_flag | 2 | 2 | 0 | PASS |
| county_fips | 159 | 159 | 0 | PASS |

**2a Completeness.** Every value in the structure doc's Categorical Columns table appears in `bronze_values_seen`: Race 7, Ethnicity 3, Age 2, Insurance Type 7, Flag `"*"`/`""`, and 159 counties. UNKNOWN is filtered before mapping and recorded. District is not mapped (it is dropped, by design).

**2b Correctness (every entry).**

| Bronze | Gold | Correct? |
|---|---|---|
| `7-Vaccine Series` / `7-Vaccine Series (DTaP, IPV, MMR, Hib, HepB, Varicella, PCV)` | seven_vaccine_series | Yes. Methods text: "4 doses DTaP, 3 doses IPV, 1 dose MMR, 3 doses HiB, 3 doses HepB, 1 dose varicella, and 4 doses PCV" |
| `DTaP` / `Diphtheria, Tetanus, & acellular Pertussus (DTaP)` | dtap | Yes |
| `IPV` / `Poliovirus (IPV)` | ipv | Yes |
| `MMR` / `Measles, Mumps, Rubella (MMR)` | mmr | Yes |
| `HiB` / `Haemophilus influenzae type b (Hib)` | hib | Yes |
| `HepB` / `Hepatitis B (HepB)` | hepb | Yes |
| `Var` / `Varicella` | varicella | Yes |
| `PCV` / `Pneumococcal conjugate vaccine (PCV)` | pcv | Yes |
| `HepA` / `Hepatitis A (HepA)` | hepa | Yes |
| `Rota` / `Rotavirus` | rotavirus | Yes |
| White | white | Yes (any ethnicity: topic-specific column, not the demographics axis) |
| Black or African-American | black | Yes |
| Asian | asian | Yes (split pair; NHPI published separately) |
| American Indian or Alaska Native | native_american | Yes |
| Native Hawaiian or Other Pacific Islander | pacific_islander | Yes |
| Other Race | other | Yes |
| Unknown (race) | unknown | Yes |
| Hispanic or Latino | hispanic | Yes |
| Not Hispanic or Latino | not_hispanic | Yes |
| Unknown (ethnicity) | unknown | Yes |
| 19 through 24 months | 19_24_months | Yes |
| 25 through 35 months | 25_35_months | Yes |
| Only Private | only_private | Yes |
| Only Public | only_public | Yes |
| Multiple Insurance Types | multiple_insurance_types | Yes (the code is right; the prose about it is Fix 2) |
| Only Insured without Vaccine Coverage | only_insured_without_vaccine_coverage | Yes |
| Uninsured | uninsured | Yes |
| Unknown (insurance) | unknown | Yes |
| Any Public Insurance | any_public_insurance | Yes |
| `*` | true | Yes. DPH: "If there is an asterisk (*) in the flag column, the number of children assigned to the county based on GRITS is at least 20% different than the number of expected children" |
| `""` | false | Yes |
| 159 county names | county_fips | Yes. My independent match (dimension `county_name` uppercased, spaces removed) gives the identical FIPS for all 159, including DEKALB→13089, MCDUFFIE→13189, MCINTOSH→13191, MACON→13193, BEN HILL→13017 and JEFF DAVIS→13161 |

The chart bars are mapped by label, not by position. My parse confirms that each chart `x` value equals its `text` label: `abs(v/100 - pct(text)) < 1e-9` holds for all 80 bars.

**2c Contract cross-check.** `gold_values_produced` plus the transform-added `all` equals each contract `enum`. `vaccine` has 10 values in the enum and no total.

**2d Unmapped.** 0 for every column.

**2e Asian/PI (Risk 1).** PASS, split convention. The bronze doc lists "Native Hawaiian or Other Pacific Islander" as its own Race value: "published as the split pair ... no combined bucket". The gold has no `demographic` column (the skill script prints `SKIP: no demographic column`). I adapted the script to the topic's `race` column, which outputs: `num_children: year=2025 total=286826 race_sum=286826 ratio=1.0000 -> SPLIT (pacific_islander present; ratio 1.0 = exhaustive incl. other/unknown)`.

**2f Mutual exclusivity (Risk 6).** PASS, single convention. No rollup sits beside its split keys. Race, ethnicity and age each partition N exactly in every year (independent sums below). `any_public_insurance` overlaps by DPH's design and is declared `non_additive` with `values`.

**Row counts.**

| Year | Bronze obs | Filtered (district 190 + UNKNOWN 10) | Gold | Factor |
|---|---|---|---|---|
| 2018-2025 (each) | 1,990 | 200 | 1,790 | 0.8995 |
| Total | 15,920 | 1,600 | 14,320 | — |

Bronze observations per year are 10 chart bars + (7+3+2+7+19+160) table rows × 10 vaccines = 1,990. Gold per year is (1 + 7 + 3 + 2 + 7) state groups × 10 + 159 counties × 10 = 1,790. The parquet row count is 14,320, equal to `total_gold`. The factor is identical across years, and there is one era.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (file name / report year) | year | MAPPED (cross-asserted against the chart title, every caption and the methods text) |
| County | county_fips | MAPPED (UNKNOWN filtered and recorded) |
| District | — | CORRECTLY EXCLUDED (planned counties-dim attribute; district rows have no geography key, per health CLAUDE.md) |
| Race | race | MAPPED. The structure doc proposed `demographic`; see Judgment Call 2 |
| Ethnicity | ethnicity | MAPPED. The structure doc proposed `demographic`; see Judgment Call 2 |
| Age | age_bracket | MAPPED. The structure doc proposed `age_group`; renamed to the census precedent, vocabulary check passes |
| Insurance Type | insurance_type | MAPPED |
| 7-Vaccine Series … Rota (10 headers) | vaccine + pct_up_to_date | MAPPED (unpivot) |
| Total by County/Race/Ethnicity/Age; chart "N = …" | num_children | MAPPED (NULL on insurance rows: the source has no count column) |
| Total by District | — | CORRECTLY EXCLUDED (with the district rows) |
| Flag | population_mismatch_flag | MAPPED (county rows; NULL on state rows) |
| — | tract_geoid | Structural always-NULL health key column (not fabricated) |

**Contract prose fidelity.** I found 2 contradictions, Fixes 1 and 2. Verified agreements:
- 44-48% UNKNOWN share (manifest shares 0.4435-0.4813).
- 52-88 flagged counties a year (independent count: 70, 58, 52, 54, 74, 71, 69, 88).
- Smallest county cohort of 20 (2025 WEBSTER).
- 25-35 months is "about four in five children" (79.7-80.4% every year).
- Percents to 0.1 point (all 15,920 percent cells match `\d{1,3}\.\d%`).
- Year span 2018-2025, no suppression, split Asian/NHPI.
- "no two-or-more-races group".
- The flag's "that year's population data in DPH's OASIS". The 2018 note reads "based on 2018 population data from DPH's Online Analytical Statistical Information System (OASIS)".
- The birth window and the 36-month rule (the methods text for every year is asserted by `_check_methods`; 2018 reads "born between February 01, 2015 and May 31, 2017").

## Value-Level Spot Checks

**Full reconciliation (stronger than sampling).** My independent parse of every widget gives `gold rows 14320 expected rows 14320 / only in expected: 0 / only in gold: 0 / pct mismatches 0 count mismatches 0 flag mismatches 0`.

**4a Extreme rows.**
- Global min `pct_up_to_date` 0.339 (2018, state, insurance `unknown`, seven_vaccine_series). Bronze 2018 insurance row: `['Unknown', '33.9%', '53.5%', ...]`. 33.9/100 = 0.339. MATCH. This agrees with DPH's own 2018 key finding, "children with unknown insurance coverage (33.9%)".
- Global max 1.0 (21 county rows). Bronze 2019 BAKER: `['District 8-2 Albany', 'BAKER', '57', '', '89.5%', '89.5%', '100.0%', '98.2%', '96.5%', '100.0%', '98.2%', '100.0%', '86.0%', '75.4%']`. Gold 13007/2019 has ipv, hepb and pcv at 1.0 with n 57 and flag false. MATCH: the column order (IPV third, HepB sixth, PCV eighth) is preserved.
- Min `num_children` 20 (2025 WEBSTER). Bronze: `['District 7 Columbus', 'WEBSTER', '20', '*', '70.0%', '70.0%', '100.0%', '90.0%', '80.0%', '100.0%', '90.0%', '95.0%', '80.0%', '80.0%']`. Gold 13307/2025 has dtap 0.7, hepa 0.8, ipv 1.0, hepb 1.0, n 20 and flag true. MATCH.
- Max `num_children` = state N. The 2018 chart title reads "N = 417,692", and the gold state rows have 417,692. MATCH.

**4b Ordinary traces (single era, one per table).**
- 2018 chart: bronze `68.6%, 78.4%, 90.3%, 87.4%, 84.7%, 88.6%, 87.1%, 89.2%, 64.4%, 68.1%` and N 417,692. Gold state rows: 0.686, 0.784, 0.903, 0.874, 0.847, 0.886, 0.871, 0.892, 0.644, 0.681. MATCH.
- 2018 FULTON: `'18,172', '', '64.9%', '72.7%', '88.1%', '83.1%', '81.0%', '88.0%', '85.0%', '87.8%', '59.4%', '65.2%'`. Gold 13121: 0.649 … 0.652, n 18172, flag false. MATCH.
- 2025 CATOOSA (the structure doc sample): `'425', '*', '62.4%' … '60.7%'`. Gold 13047: 0.624 … 0.607, n 425, flag true. MATCH.
- 2021 race NHPI: `'372', '68.3%', '75.5%', '87.6%', '86.6%', '82.0%', '87.9%', '84.7%', '87.9%', '61.3%', '68.0%'`. Gold `pacific_islander`: 0.683 … 0.68, n 372. MATCH.
- 2022 ethnicity Hispanic: `'32,905', '63.6%', '78.9%', ...`. Gold `hispanic`: 0.636, 0.789, …, n 32905. MATCH.
- 2020 age 19-24: `'76,367', '62.8%', ..., '37.7%', '73.5%'`. Gold `19_24_months`: 0.628 … 0.377, 0.735, n 76367. MATCH.
- 2023 insurance Any Public: `'76.1%', '80.2%', ...`. Gold `any_public_insurance`: 0.761, 0.802, …, n NULL. MATCH.
- 2025 UNKNOWN county (`'134,283', '', '77.7%' ...`) is absent from gold county rows, as designed.

**4c Sentinel year attribution (Risk 3).** PASS. Gold `year` is the pinned file-name year (downloader `YEARS = range(2018, 2026)`). It is cross-asserted against the chart title (`Georgia {year}, N = …`), all six captions and the methods text "aged 19 through 35 months old in {year}". No string-embedded years are parsed.

**4d Aggregate reconciliation (Risk 4).** Aggregates come from bronze, not derivation. I recomputed independently from the raw widgets:
- Every year, the race, ethnicity, age, district and county (with UNKNOWN) counts each sum exactly to N.
- Each district's counties sum exactly to the district count.
- The count-weighted coverage of each table reproduces the chart within 0.085 points or less, and the counties reproduce their district within 0.086 points or less. For example, the 2025 line reads: `Race: sum==N maxdiff=0.051pt | Ethnicity ... 0.067pt | Age ... 0.085pt | District ... 0.053pt | County ... 0.056pt | district=sum(counties): True district pct maxdiff 0.086pt`.

No `.mean()` over percentages is used.

**4e Dedup tie-break (Risk 5).** N/A. There is one report per year and no overlap years. The 1:1 full join above shows no duplicate keys.

**4f Suppression.** N/A. The bronze has no markers: all 15,920 percent cells and all count cells parse, and the flag only takes `""` or `"*"`. Gold NULLs are structural only: `num_children` on the 70 insurance rows a year (no count column in the source), and the flag on the 200 state rows a year.

## Validation Cross-Read

`_validation.json`: 22 pass, 0 fail, 0 warning. `contract_parquet_schema`, `contract_quality_sql` (25 of 25), `grain_uniqueness` and `foreign_keys` (county_fips: all 159 resolve; tract_geoid: none populated) all pass. `schema_hash`: `1bd00e38c1bfd5d7d182def197c1c51a92a85e3e30799bed1cf6f52793c06ceb`.

**5b §4b masking audit.** N/A. There are no `_null_*` helpers and no `masked_values` section. Casts are strict (`percent_to_proportion` and `count_from_display` default to `strict=True`), so a non-numeric cell stops the run. 100.0% in counties of 20-60 children is extreme but conceivable, and is documented in the `pct_up_to_date` description and the limitations.

**5c §15b coverage.** Adequate. The authored checks cover:
- ten vaccine rows per group, with one count across them;
- one breakdown per row, with counties at totals;
- NULL counts exactly on the insurance rows;
- the race, ethnicity and age partitions summing to the state total;
- count-weighted coverage reproducing the state total;
- county counts below the state total;
- 159 counties every year;
- the series never above its components;
- the flag shape.

One authored check rests on a false premise (Fix 2). Minor gap, not required: no contract check pins the 7 insurance groups per year. The transform's label-set assertion enforces it at build time.

**5d v1 parity.** `N/A — no v1 baseline`. `grep -c "health/" docs/rebuild/v1-baseline.yaml` returns `0`.

## Cross-Era Consistency

There is a single era (pinned identical headers 2018-2025), and a diff of the 2018 and 2025 methods text shows only the dates, N, key-findings numbers and the population-data year changing. No year falls in more than one report.

The cross-year NULL sweep finds no flagged column. `num_children` is 3.91% NULL every year, the flag 11.17%, and `tract_geoid` 100% by design.

State year-over-year continuity is smooth. The series runs 0.686 → 0.711 → 0.708 → 0.719 → 0.737 → 0.753 → 0.758 → 0.752. No vaccine moves more than 2.5 points a year and there are no scale jumps. The state N falls every year (417,692 → 286,826, ratios 0.90-0.96), and the county-row sum falls similarly. The size of that decline relative to births is Judgment Call 1.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Exact header lists per table (`EXPECTED_HEADERS`), section set and chart set pinned; a change raises |
| Era routing | N/A | One template; headers pinned |
| Filter logic logged and justified | PASS | `record_filtered` for district rows (1,520) and UNKNOWN (80), with logger lines; bronze = gold + filtered every year |
| Normalization map completeness | PASS | `replace_strict` plus label-set equality per table, against the structure doc's value lists |
| `strict=False` casts | PASS | None (strict in `_immunization.py`) |
| Dedup keys and tie-break | PASS | No-op by construction; grain unique |
| Year extraction | PASS | File-name year triple-checked against the chart title, captions and methods text |
| §4b masks (5b) | N/A | None needed |
| Shared parser `_immunization.py` | PASS | Section anchoring on `class="section level1"` divs is correct. Headers from `<th>` agree with the DT `columnDefs` names in every table (independent parse matched 100%) |
| `_any_public_outside_parts` hard cross-check | LOW | Premise ("any public holds every multiple child") is false per DPH's adolescent counts; currently passes. See Fix 2 |
| Hardcoded year prose | LOW (latent) | "All eight reports (2018-2025)", the `source` "report years 2018-2025", `county_fips` "44-48%" and `num_children` "286,826 in 2025" are literals; correct now, stale on the next report year. Not a required fix |

## Required Fixes

### Fix 1: Limitations claim about the unknown race and unknown ethnicity groups is contradicted by bronze
- **Severity**: MEDIUM
- **Issue**: `limitations` (served via REST, MCP `describe_dataset` and Data Talk) says "coverage is understated where records are sparse (the unknown race and unknown ethnicity groups are well below the rest)". For ethnicity this is false in 5 of 8 years: Hispanic children were below unknown ethnicity in 2018-2022. For race it is false in 2019, when Pacific Islander children were below unknown race.
- **Evidence**:
  - DPH's own 2018 key findings: "Coverage for the complete 7-vaccine series was lowest among children of unknown race by race (50.8%); Hispanic or Latino children by ethnicity (51.4%)".
  - Gold `seven_vaccine_series`, Hispanic vs unknown ethnicity: 2018 0.514 vs 0.573; 2019 0.526 vs 0.658; 2020 0.535 vs 0.657; 2021 0.573 vs 0.659; 2022 0.636 vs 0.668.
  - Race 2019: `pacific_islander` 0.623 vs `unknown` 0.634.
  - What does hold every year: both unknown groups are below the statewide figure. Unknown race 0.508/0.634/0.643/0.647/0.649/0.653/0.674/0.676 vs all 0.686/0.711/0.708/0.719/0.737/0.753/0.758/0.752; unknown ethnicity 0.573/0.658/0.657/0.659/0.668/0.685/0.682/0.668.
- **Location**: `limitations_text()` in transform.py
- **Suggested fix**: Replace the parenthetical with a statement the data supports. For example: "(on the 7-vaccine series the unknown race and unknown ethnicity groups are below the statewide figure in every year)". Alternatively, drop the parenthetical. Do not call them the lowest groups.

### Fix 2: Insurance prose says any_public_insurance contains every multiple_insurance_types child; DPH's counts show it does not
- **Severity**: MEDIUM
- **Issue**: Three places assert that `any_public_insurance` "contains every only_public child and every multiple_insurance_types child":
  - the `insurance_type` column description: "which contains every only_public and multiple_insurance_types child";
  - the `NON_ADDITIVE` reason;
  - the `any_public_insurance_between_its_parts` quality-check description: "holds the only_public and multiple_insurance_types children, so ... its coverage lies between theirs".

  The child report publishes no insurance counts. DPH's adolescent report uses the same GRITS classification and the same definition note, and it does publish counts. In every year those counts show Any Public smaller than Only Public + Multiple, so a large share of the "Multiple Insurance Types" group has no publicly covered dose. DPH's definition text ("some doses ... private ... some by public") is therefore not literally how the category is built. The sibling contract already states this, so the two sibling contracts now give contradictory accounts of the same DPH category.
- **Evidence**: Adolescent bronze insurance tables (`Total by Insurance Type`). Any Public vs Only Public + Multiple:

  | Year | Any Public | Only Public + Multiple |
  |---|---|---|
  | 2018 | 526,947 | 616,234 (222,088 + 394,146) |
  | 2019 | 559,872 | 651,301 |
  | 2020 | 587,893 | 680,641 |
  | 2021 | 609,000 | 701,362 |
  | 2022 | 618,792 | 711,026 |
  | 2023 | 615,214 | 706,294 |
  | 2024 | 604,378 | 691,265 |
  | 2025 | 568,456 | 647,358 |

  So at least 78,902 to 92,748 "multiple" adolescents a year have no public dose. The six other types sum exactly to N (2025: 1,014,890). The sibling contract prose reads: "any_public_insurance is smaller than only_public plus multiple_insurance_types every year, so some adolescents with multiple types had no publicly covered dose".
- **Location**: `COLUMNS` (insurance_type `description`), `NON_ADDITIVE[1]["reason"]`, `QUALITY_CHECKS` `any_public_insurance_between_its_parts` description, and the matching hard cross-check `_any_public_outside_parts()` together with the module docstring's design point 3.
- **Suggested fix**:
  1. Reword to: "any_public_insurance (at least one dose covered by public insurance) contains every only_public child and overlaps multiple_insurance_types; in DPH's adolescent report, which publishes counts, it is smaller than only_public plus multiple_insurance_types every year, so some children with multiple types had no publicly covered dose; never add it to the others".
  2. Keep the `non_additive` `values` scope as it is (still correct).
  3. Rewrite the between-its-parts check description as an observed pattern ("held in every report 2018-2025") rather than a structural consequence. Alternatively, drop the check and the hard cross-check, because a future report could legitimately break it.

## NEEDS_JUDGMENT

### Judgment Call 1: The cohort's size relative to births falls steadily across report years, so coverage trends may not be like-for-like
- **Severity if confirmed**: MEDIUM
- **Suspicion**: DPH's cohort N, the GRITS records with a birthday in the 28-month window, shrinks against Georgia resident births in that same window, every year. Older report years hold about 37% more records than births; 2025 holds about 2% fewer. That could come from older cohorts accumulating registry records over time (for example, children who moved to Georgia after age 3, if the reports were generated from a recent registry; the bronze doc notes "The reports are regenerated in place on S3"), or from changes in cleaning. Either way, each year's denominator is made of different children. The headline trend (68.6% → 75.2%) and some subgroup trends (Hispanic 51.4% → 76.0%) may partly reflect record composition rather than vaccination. The contract says "All eight reports (2018-2025) use one method", which is true of the text, but it does not warn that the cohorts are not comparable in this way.
- **Evidence available**: OASIS resident births (`data/bronze/health/oasis/dtt_birth/{year}/birth_{year}_none.json.gz`, Georgia row) are 2015 131,333; 2016 129,940; 2017 129,158; 2022 126,001; 2023 125,005; 2024 126,304. Births in each window (11/12 of the first year + the middle year + 5/12 of the last year) against N:

  | Report year | Births in window | N | N ÷ births |
  |---|---|---|---|
  | 2018 | 304,144 | 417,692 | 1.373 |
  | 2019 | 300,791 | 393,260 | 1.307 |
  | 2020 | 297,050 | 376,815 | 1.269 |
  | 2021 | 292,788 | 361,297 | 1.234 |
  | 2022 | 289,763 | 343,087 | 1.184 |
  | 2023 | 288,652 | 329,662 | 1.142 |
  | 2024 | 291,726 | 317,724 | 1.089 |
  | 2025 | 293,133 | 286,826 | 0.978 |

  Children with a Georgia county, as a share of births, fall from 0.733 to 0.520.
- **Why uncertain**: DPH does not say when each report was generated or why the record counts differ, and in-migration of children is real. The cause cannot be proven from the bronze, only the pattern.
- **Location**: `limitations_text()` and `YEAR_MEANING` in transform.py
- **If confirmed, suggested fix**: Add a limitations sentence. For example: "The cohort count falls from 1.37 times the Georgia births of its birth window (2018) to 0.98 times (2025), every year lower; older reports hold more registry records per birth, so changes across years partly reflect which records each cohort holds. Compare years with care." This is prose only: no schema change and no version bump.

### Judgment Call 2: Statewide breakdowns depart from the health domain's demographics conventions
- **Severity if confirmed**: LOW
- **Suspicion**: health CLAUDE.md says that the `demographic` column carries race in the platform convention (Hispanic of any race, other groups non-Hispanic), that "OASIS's own race groups (which include Hispanic people) stay in bronze", and that "Age and education are cut as breakdowns everywhere". This topic does differently:
  - It serves DPH's any-ethnicity race groups and ethnicity as topic-specific `race` / `ethnicity` columns, with no `demographic` FK.
  - It keeps a statewide age band (`age_bracket`).
  - The structure doc's classification proposed `demographic` and `age_group`.
- **Evidence available**:
  - DPH publishes race and ethnicity as two uncrossed one-way tables, each summing to N (verified every year), so the platform's crossed convention cannot be built.
  - The transform documents its reasons in the module docstring, point 2, and gives the census `race_iteration` precedent.
  - The docs scope the age cut to OASIS: "OASIS age breakdowns are otherwise cut".
  - Here the age band is a sub-range of the cohort's own age window and is analytically important (2025 HepA: 41.0% at 19-24 months vs the 69.3% state figure).
  - Also, "Each race group includes Hispanic children" (race description and limitations) is an inference. Both tables partition N, so race groups are of any ethnicity, but DPH never states that every group contains Hispanic children.
- **Why uncertain**: The domain guide's wording ("everywhere", "stay in bronze") is written for OASIS. Whether it binds a non-OASIS source with no crossed table is a policy call.
- **Location**: module docstring design points 2-3; `COLUMNS` race, ethnicity and age_bracket; health CLAUDE.md "Demographics".
- **If confirmed, suggested fix**: Recommended: keep the transform as is, and add a one-line DPH-immunization exception to health CLAUDE.md "Demographics". Optionally soften "Each race group includes Hispanic children" to "race groups are of any ethnicity (DPH does not exclude Hispanic children from them)". If Shane rules the OASIS rule binding, drop the race and ethnicity rows, or the age rows, and their columns. That would be a breaking schema change; the topic is unapproved, so it would stay at 1.0.0.

## Notes

- schema_hash `1bd00e38c1bfd5d7d182def197c1c51a92a85e3e30799bed1cf6f52793c06ceb`. Validation: 22 pass / 0 fail / 0 warning; 25/25 contract quality SQL checks pass.
- The independent reconciliation script parsed the DT `columnDefs` names, not the shared parser's `<th>` headers, so it also cross-checks `_immunization.py`. The shared parser is used unchanged and was not modified.
- The UNKNOWN county's coverage is above the state figure in 2025 (series 77.7% vs 75.2%), so the excluded no-address children are not a low-coverage group. This is relevant context for Fix 1's "understated where records are sparse" phrasing.
- No data value was found wrong. Both fixes and both judgment calls are served prose or policy.
