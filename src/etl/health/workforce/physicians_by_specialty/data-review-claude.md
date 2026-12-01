# Data Review: physicians_by_specialty

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are right: all 5,088 PDF county cells (2006–2017) and all 3,816 zip county rows (2020–2024) match bronze when re-derived independently, and every county count and population for 2020 and 2024 (2 × 1,272 cells) matches the board's own published rate-and-rank reports exactly, including the core-specialty label mapping and the zero-filled cells. The one Required Fix is in the served text: the contract says `num_population` is "not a Census figure", but the 2022 and 2024 denominators sum exactly to the Census Bureau's July 1, 2022 and July 1, 2023 Georgia estimates, the 2013 and 2017 ones match Census estimates too, and the 2024 denominator is the 2023 estimate. v1 parity: N/A (health domain, no v1 baseline). There are three LOW judgment items: physician demographics left out of gold, GENERAL PRACTICE mapped to `all` only, and county or specialty discontinuities in the board's own figures.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T06:05:43Z ≤ manifest `generated_at` 06:05:53Z ≤ validation `timestamp` 06:06:54Z (FRESH); `_validation.json` `passed: true` (22 pass / 0 fail / 0 warning); the manifest has no `read_loss` section, so zero read-loss events (2013: 159 candidate lines, 159 parsed; other PDFs 160/160; zip members read with no loss).

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| specialty | 190 | 190 | 0 | PASS |
| county_fips | 321 | 321 | 0 | PASS |

**2a Completeness (specialty).** The structure doc lists 180 zip labels (the "Full list" in Era Z) plus 10 PDF column labels (Family Practice, Internal Medicine, Pediatrics, OB/GYN, General Surgery, TOTAL ALL SPEC., Family Medicine, Emergency Medicine, Psychiatry, All Physicians). Executed comparison: `documented not seen: []`, `seen not documented: []`.

**2b Correctness (specialty), every entry:**

| Bronze → gold | Correct? |
|---|---|
| Family Practice (2006, 2008 PDF) → family_medicine | Yes. It is the same column, renamed Family Medicine from 2013. The board's 2010 profile p. 6 row "Family/General Practice" gives 26.24 (2006) and 26.47 (2008) per 100,000, which is 2,391/9,109,209 and 2,524/9,533,761 |
| Family Medicine (2013–2017 PDF) → family_medicine | Yes |
| Internal Medicine (PDF) → internal_medicine | Yes |
| Pediatrics (PDF) → pediatrics | Yes |
| OB/GYN (PDF) → obstetrics_gynecology | Yes |
| General Surgery (PDF) → general_surgery | Yes |
| Emergency Medicine (2013–2017 PDF) → emergency_medicine | Yes |
| Psychiatry (2017 PDF) → psychiatry | Yes |
| TOTAL ALL SPEC. (2006, 2008) → all | Yes. The 2010 profile's "State Total" rates 202 (2006) and 200 (2008) equal 18,422/9,109,209 = 202.2 and 19,046/9,533,761 = 199.8 |
| All Physicians (2017) → all | Yes |
| FAMILY MEDICINE → family_medicine | Yes. Board 2020 report FM 3,176 and 2024 report 3,348 both reproduced |
| FAMILY PRACTICE → family_medicine | Yes, the specialty's former name (2 physicians, 2022 only: Richmond 1, Catoosa 1) |
| INTERNAL MEDICINE → internal_medicine | Yes (2020: 4,059; 2024: 4,399; both match the board) |
| PEDIATRICS → pediatrics | Yes (2,048 / 2,035 match the board) |
| OBSTETRICS AND GYNECOLOGY → obstetrics_gynecology | Yes (1,363 / 1,239 match the board) |
| SURGERY → general_surgery | Yes. "SURGERY" is general surgery: 788 (2020) and 735 (2024) equal the board's General Surgery figures, and no other label reproduces them |
| EMERGENCY MEDICINE → emergency_medicine | Yes (1,453 / 1,595 match the board) |
| PSYCHIATRY → psychiatry | Yes (1,075 / 1,005 match the board; CHILD AND ADOLESCENT PSYCHIATRY, 99 in 2020, is outside the board's figure) |
| Not Applicable → all | Yes. The no-physician marker carries count 0 and is the county's only row in its cycle (2020: 9 counties incl. CHATTAHOOCHEE, ECHOLS, TALIAFERRO; 2024: 10) |
| GENERAL PRACTICE → all | Defensible but see Judgment Call 2 (3 physicians, 2022) |
| UNKNOWN, OTHER, RESIDENT → all | Yes. These are not a specialty (UNKNOWN 0 / 2,195 / 1,860 in 2020 / 2022 / 2024; OTHER 184 / 127 / 118; RESIDENT 1 in 2022) |
| Subspecialty labels nearest a core value → all: CHILD AND ADOLESCENT PSYCHIATRY, CHILD PSYCHIATRY, ADDICTION PSYCHIATRY, FORENSIC PSYCHIATRY, GERIATRIC PSYCHIATRY, PSYCHOSOMATIC MEDICINE; all 27 PEDIATRIC * labels, CHILD ABUSE PEDIATRICS, DEVELOPMENTAL AND BEHAVIORAL PEDIATRICS, NEONATAL-PERINATAL MEDICINE, ADOLESCENT MEDICINE, CHILD NEUROLOGY; GYNECOLOGIC ONCOLOGY, MATERNAL AND FETAL MEDICINE, REPRODUCTIVE ENDOCRINOLOGY/INFERTILITY, FEMALE PELVIC MEDICINE AND RECONSTRUCTIVE SURGERY; INTERNAL MEDICINE - CRITICAL CARE, HOSPITALIST, GERIATRIC MEDICINE; every *SURGERY label other than SURGERY; PEDIATRIC EMERGENCY MEDICINE | Yes. The board's own 2020 and 2024 reports count only the single labels: its county figures equal ours cell for cell (1,272 cells per report, 0 mismatches), which could not hold if any of these were folded in |
| The remaining labels → all: ABDOMINAL RADIOLOGY; ADULT CARDIOTHORACIC ANESTHESIOLOGY; ADULT RECONSTRUCTIVE ORTHOPAEDICS; ADVANCED HEART FAILURE AND TRANSPLANT CARDIOLOGY; AEROSPACE MEDICINE; ALLERGY, ASTHMA, IMMUNOLOGY; ANATOMIC & CLINICAL PATHOLOGY; ANESTHESIOLOGY; ANESTHESIOLOGY CRITICAL CARE MEDICINE; BIOCHEMICAL GENETICS; BLOOD  BANKING/TRANSFUSION MEDICINE; BRAIN INJURY MEDICINE; CARDIOLOGY; CARDIOVASCULAR DISEASE; CARDIOVASCULAR DISEASE/CARDIOLOGY; CHEMICAL PATHOLOGY; CLINICAL CARDIAC ELECTROPHYSIOLOGY; CLINICAL INFORMATICS; CLINICAL NEUROPHYSIOLOGY; CLINICAL PHARMACOLOGY; CRITICAL CARE MEDICINE; CYTOPATHOLOGY; DERMATOLOGY; DERMATOPATHOLOGY; DIAGNOSTIC RADIOLOGY; ENDOCRINOLOGY/DIABETES; EPIDEMIOLOGY; EPILEPSY; FOOT AND ANKLE ORTHOPAEDICS; FORENSIC PATHOLOGY; GASTROENTEROLOGY; HEAD AND NECK; HEMATOLOGY; HEMATOLOGY AND ONCOLOGY; HOSPICE AND PALLIATIVE MEDICINE; INFECTIOUS DISEASE; INTERVENTIONAL CARDIOLOGY; INTERVENTIONAL RADIOLOGY; LEGAL MEDICINE; MEDICAL BIOCHEMICAL GENETICS; MEDICAL GENETICS; MEDICAL TOXICOLOGY; MOLECULAR GENETIC PATHOLOGY; MUSCULOSKELETAL ONCOLOGY; MUSCULOSKELETAL RADIOLOGY; NEPHROLOGY; NEUROLOGY; NEUROMUSCULAR MEDICINE; NEUROMUSKULOSKELETAL MEDICINE; NEUROPATHOLOGY; NEURORADIOLOGY; NEUROSURGERY CRITICAL CARE; NEUROTOLOGY; NUCLEAR CARDIOLOGY; NUCLEAR MEDICINE; NUCLEAR RADIOLOGY; NUTRITION; OCCUPATIONAL MEDICINE; ONCOLOGY; OPHTHALMOLOGY; ORTHOPEDIC SPINE; ORTHOPEDIC SPORTS MEDICINE; ORTHOPEDIC TRAUMA; ORTHOPEDICS; OTOLARYNGOLOGY; OTOLOGY; OTORHINOLARYNGOLOGY ENT; PAIN MANAGEMENT; PAIN MEDICINE; PATHOLOGICAL HEMATOLOGY; PATHOLOGY; PATHOLOGY-ANATOMIC AND CLINICAL; PHYSICAL MEDICINE AND REHABILITATION; PREVENTIVE MEDICINE; PROCEDURAL DERMATOLOGY; PUBLIC HEALTH; PUBLIC HEALTH AND GENERAL PREVENTIVE MED; PULMONARY CRITICAL CARE; PULMONARY DISEASE AND CRITICAL CARE MEDICINE; PULMONARY DISEASES; RADIATION ONCOLOGY; RADIOLOGY; RADIOLOGY - DIAGNOSTIC; REHABILITATIVE NEUROMUSCULAR MEDICINE; RHEUMATOLOGY; SLEEP MEDICINE; SPINAL CORD INJURY MEDICINE; SPORTS MEDICINE; SURGICAL CRITICAL CARE; THERAPEUTIC RADIOLOGY; TRANSFUSION MEDICINE; TRANSPLANT HEPATOLOGY; UNDERSEA AND HYPERBARIC MEDICINE; UROLOGY; VASCULAR AND INTERVENTIONAL RADIOLOGY; VASCULAR NEUROLOGY; VASCULAR RADIOLOGY (plus the surgical subspecialty labels listed in the row above) | Yes. None is a core specialty under the board's definition; they count in `all` only, and the zip `all` per county equals the summary's published all-physician rate × population (diff 0.0 in 2022/2024, ≤ 0.0498 against the rounded 2020 rate) |

**2b Correctness (county_fips).** All 321 name→FIPS entries (159 title-case, 159 capitals, plus "Dekalb", "Mcduffie", "Mcintosh") were checked against the counties dimension after normalizing: `entries 321 mismatches []`. Spot values: DeKalb/Dekalb/DEKALB → 13089, McDuffie/Mcduffie/MCDUFFIE → 13189, McIntosh/Mcintosh/MCINTOSH → 13191, Ben Hill → 13017, Jeff Davis → 13161.

**2c Contract cross-check.** specialty `gold_values_produced` = {all, emergency_medicine, family_medicine, general_surgery, internal_medicine, obstetrics_gynecology, pediatrics, psychiatry}, which equals the contract enum (8 values). county_fips produces 159 FIPS, all resolving (FK check: "county_fips -> counties: all 159 keys resolve").

**2d Unmapped.** 0 for both columns.

**2e Asian/PI conflation.** N/A. There is no `demographic` column (`SKIP: no demographic column`); the zip's combined "Asian/Pacific Islander" race bucket stays in bronze.

**2f Mutual exclusivity.** N/A, no demographic column. The specialty values do not overlap: each physician has one primary specialty, and `all` is the only total.

**Row-count reconciliation:**

| Year | Bronze rows | Gold rows | Expansion | Explanation |
|---|---:|---:|---:|---|
| 2006 | 160 | 960 | 6.0 | 159 counties + GEORGIA row → 160 places × 6 specialties (5 core + all) |
| 2008 | 160 | 960 | 6.0 | same layout |
| 2013 | 159 | 960 | 6.04 | no printed state row (state row derived) → 160 × 6 (6 core, no all) |
| 2015 | 160 | 960 | 6.0 | 159 + Totals → 160 × 6 |
| 2017 | 160 | 1,280 | 8.0 | 160 × 8 (7 core + all) |
| 2020 | 13,803 | 1,280 | 0.09 | zip physician-group cells summed to 160 × 8; 448 core cells zero-filled |
| 2022 | 8,716 | 1,280 | 0.15 | same; 449 zero-filled |
| 2024 | 16,584 | 1,280 | 0.08 | same; 461 zero-filled |

The PDF-year expansion factors are consistent within each layout. In zip years bronze minus gold is aggregation, not loss (manifest note `zip_aggregation`). 3b: the 16 parquet files hold 8,960 rows, equal to the manifest `total_gold` of 8,960 (= 4 × 960 + 4 × 1,280). Every year the structure doc lists (2006, 2008, 2013, 2015, 2017, 2020, 2022, 2024) is present.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| PDF title / file-name year | year | MAPPED (pinned per edition; title regex asserts the year) |
| County / County Name | county_fips | MAPPED |
| GEORGIA / Totals row | state row (county_fips NULL) | MAPPED (recomputed from counties; asserted equal to every printed total; 2006 pediatrics `####` pinned) |
| Specialty column groups | specialty | MAPPED |
| # / # of Physicians | num_physicians | MAPPED |
| Population / {year} Population | num_population | MAPPED |
| Rate / Rate per 100,000 | physicians_per_100k | MAPPED (recomputed; every printed rate checked to ±0.05, 2 pinned board inconsistencies) |
| Rank | none | CORRECTLY EXCLUDED (derived ordering) |
| 2010 profile tables | none | CORRECTLY EXCLUDED (no county grain) |
| survey_period | year | MAPPED (end year of the cycle) |
| county_name (zip) | county_fips | MAPPED |
| specialty (zip) | specialty | MAPPED (core labels + all) |
| physician_count | num_physicians | MAPPED |
| estimated_population | num_population | MAPPED |
| physician_rate_per_100K_resident | none | CORRECTLY EXCLUDED (reproduced by the recomputed rate) |
| total_hours_worked | none | CORRECTLY EXCLUDED (structure doc: "fact_metric (optional) or not_in_gold"; missing 2021–22) |
| census_population | none | CORRECTLY EXCLUDED |
| pcsa, msa | none | CORRECTLY EXCLUDED (county attributes) |
| race, gender, age_group | none | EXCLUDED, against the structure doc's classification (fact_key / fact_categorical): see Judgment Call 1 |
| accept_medicaid, new_medicaid, accept_medicare, new_medicare | none | EXCLUDED (structure doc allows "or not_in_gold"); Judgment Call 1 |

No gold column lacks a bronze source (no fabrication). The rename maps are pinned per edition (`PdfEdition.columns`). The printed header order in each PDF was read from `pdftotext -layout` and matches the pinned order: 2006/2008 "Family Practice / Internal Medicine / Pediatrics / OB/GYN / General Surgery / TOTAL ALL SPEC."; 2013/2015 adds "Emergency Medicine" after General Surgery; 2017 adds "Psychiatry" and "All Physicians". This matters because the transform's header check tests label presence, not order. A swapped order would still pass the printed-total check, but it would fail the per-cell rate check whenever the swapped columns differ.

**Contract prose fidelity.** Checked against the structure doc: coverage years, no suppression, rate per 100,000 (no percent scale), no demographic convention, and the not_in_gold claims. None of these contradicts the bronze doc. The population-source claim is refuted by external primary evidence: see Fix 1.

## Value-Level Spot Checks

**Full-population checks (independent re-derivation):**
- PDFs: an independent `pdftotext -layout` parse of all five county tables, compared with gold on (year, county_fips, specialty): `cells checked 5088 mismatches 0`. State sums equal the structure doc's statistics (2006 FP 2,391 / IM 2,471 / Peds 1,548 / OBGYN 1,027 / GS 699 / all 18,422; 2013 2,726 / 2,867 / 1,680 / 1,296 / 680 / EM 1,043; 2017 all 22,030). Zero-count counties per specialty equal the structure doc's (2006 8/28/65/69/67; 2017 FM 11, IM 37, Peds 63, OBGYN 75, GS 78, EM 54, psychiatry 84, all 8).
- Zip: an independent re-aggregation of `physician_individual.csv` (sum per period × county, plus the core labels) joined to `physician_summary.csv` `estimated_population`: `count/pop mismatches: 0`, `raw cells missing from gold: 0`, and the 1,358 gold rows absent from the raw aggregation are all zero-filled core cells (448/449/461 by year, matching the manifest), each with the correct county population.
- Board's own reports (fetched to `data/_scratch/` for this review, not bronze): "Physicians by Specialty by County, 2020" and "2023-2024 Physician Rate and Rank by Georgia County". Every county's population and 8 counts compared with gold: `2020 cells compared 1272 count/pop mismatches 0 … max |gold rate - printed rate| 0.0499`, and the same for 2024. The 2024 report's "State of Georgia 11,029,227 3348 … 4399 … 2035 … 1239 … 735 … 1595 … 1005 … 27954" equals the gold 2024 state rows.
- 2010 profile cross-check (p. 4, MSA + non-MSA 2008): FM 1,960 + 564 = 2,524, IM 2,149 + 351 = 2,500, Peds 1,424 + 159 = 1,583, OB/GYN 907 + 134 = 1,041, GS 606 + 124 = 730, all equal to the gold 2008 state rows.

**4a Extreme-row traces:**

| Metric / extreme | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| num_physicians max, county (2006) | 2006 PDF `Fulton 934,242 233 24.9 81 544 58.2 3 291 31.1 4 247 26.4 2 115 12.3 17 3,894` | 2006/13121/all: 3,894, pop 934,242 | MATCH |
| num_physicians max overall (2024 state) | board 2024 report `State of Georgia 11,029,227 … 27954 253.5`; zip period sum 27,954 | 2024/state/all: 27,954, pop 11,029,227, 253.45 | MATCH |
| num_population min (2020) | summary `2019-2020 TALIAFERRO … 1562.0 1387.0` | 2020/13265/all: pop 1,387, physicians 0 | MATCH |
| num_population min (2008) | 2008 PDF `Taliaferro 1,848 2 108.2 1 … 2` | 2008/13265/all: 2, pop 1,848, 108.23 | MATCH |
| num_population max county (2008) | 2008 PDF `Fulton 990,790 224 22.6 … 3,846` | 2008/13121/all: 3,846, pop 990,790 | MATCH |
| physicians_per_100k max (2024) | summary `2023-2024 CHATTAHOOCHEE … 1062.2329984990185 10551.0 8661.0`; 70 individual rows sum 92; board 2024 `Chattahoochee 8,661 … 92 1062.2` | 2024/13053/all: 92 / 8,661 = 1,062.233 | MATCH (Judgment Call 3) |
| physicians_per_100k max (2006) | `Richmond 196,944 97 49.3 18 … 1,289` | 2006/13245/all: 1,289 / 196,944 = 654.50 | MATCH |
| physicians_per_100k max (2017) | `Decatur 26,716 19 71.1 4 … 170 636.3 1` | 2017/13087/all: 170 / 26,716 = 636.32 | MATCH |
| physicians_per_100k max (2013) | `Ben Hill 17,515 7 40.0 28 15 85.6 1 …` | 2013/13017/internal_medicine: 15, 85.64 | MATCH |
| physicians_per_100k max (2015) | `Union 22,267 21 94.3 1 …` | 2015/13291/family_medicine: 21, 94.31 | MATCH |
| physicians_per_100k max (2022) | summary `2021-2022 RICHMOND … 786.3917924893535 … 206640.0` | 2022/13245/all: 1,625 / 206,640 = 786.39 | MATCH |
| min of every metric (0) | e.g. 2006 `Atkinson 7,970 1 12.5 123 1 12.5 83 0 0 82 0 0 80 0 0 72 3` (GS 0) | 2006/13003/general_surgery: 0, 0.0 | MATCH |

**4b Ordinary traces (one entity per era, Bibb 13021):**
- P1 2008: `Bibb 154,891 74 47.8 21 73 47.1 8 38 24.5 9 35 22.6 8 27 17.4 8 621` → gold pop 154,891; FM 74, IM 73, Peds 38, OBGYN 35, GS 27, all 621. MATCH.
- P3 2015: `Bibb 153,721 68 44.2 17 98 63.8 4 38 24.7 7 43 28.0 5 24 15.6 7 22 14.3 26` → gold FM 68, IM 98, Peds 38, OBGYN 43, GS 24, EM 22, pop 153,721. MATCH.
- P4 2017: `Bibb 152,862 72 47.1 15 89 58.2 8 42 27.5 8 43 28.1 5 24 15.7 8 25 16.4 21 30 19.6 8 654 427.8 4` → gold FM 72, IM 89, Peds 42, OBGYN 43, GS 24, EM 25, Psych 30, all 654. MATCH.
- Z 2022: 289 BIBB rows in 2021-2022, sum 827.0; core labels EM 49, FM 78, IM 121, OBGYN 36, PEDS 47, PSYCH 25, SURGERY 20; summary `2021-2022 BIBB … 529.4595926938417 152737.0 156197.0` → gold all 827, FM 78, IM 121, Peds 47, OBGYN 36, GS 20, EM 49, Psych 25, pop 156,197; 827/156,197 × 1e5 = 529.4596. MATCH.

**4c Sentinel year attribution.** The only year-bearing logic is the pinned `PdfEdition.year` (asserted against the title, e.g. 2017 "PHYSICIANS BY SPECIALTY BY COUNTY, GEORGIA 2017" → year 2017) and `SURVEY_PERIOD_YEAR` ("2019-2020" → 2020). The latter is confirmed by the board labeling those exact figures "Physicians by Specialty by County, 2020". PASS.

**4d Aggregate rows.** State rows are derived by summing counts and population, and the rate is the sum ratio; there is no `.mean()`. Gold state rows equal the printed totals: 2006 `GEORGIA 9,109,209 2,391 2,471 #### 1,027 699 18,422` (gold pediatrics 1,548 = county sum), 2008 `GEORGIA 9,533,761 2,524 2,500 1,583 1,041 730 19,046`, 2015 `Totals 2860 3060 1740 1314 648 1128`, 2017 `Totals 10,429,379 2,895 3,185 1,848 1,304 646 1,226 1,093 22,030`, 2024 board `State of Georgia 11,029,227 … 27954`. The contract check `counties_sum_to_state_row` passes. PASS.

**4e Dedup tie-break.** N/A: the PDF years (2006–2017) and zip cycles (2020–2024) do not overlap. The zip's 17 duplicate-key groups (34 rows) are summed, which is correct. For example, 2019-2020 FULTON INTERNAL MEDICINE has two rows identical on all 11 categoricals (`Asian/Pacific Islander 50 - 64 Male … Y` with counts 1.0 and 3.0); the county × specialty sum including both is 893, and the board's 2020 report prints Fulton internal medicine `893`. Dropping either row would miss it.

**4f Suppression / blanks.** The board suppresses nothing. The three pinned blank counts trace correctly:
- 2013 `Murray 39,267 6 15.3 126 4 10.2 99 0.0 98 …` → 2013/13213/pediatrics 0.
- 2015 `Jenkins 8,957 3 33.5 44 0.0 125 …` → 2015/13165/internal_medicine 0.
- 2015 `Jones 28,494 4 14.0 127 0.0 125 …` → 2015/13169/internal_medicine 0.

The 2015 Totals IM 3,060 equals the county sum only with these at 0. Printed-rate inconsistencies:
- 2006 `Barrow 59,437 14 21.9 95 6 10.1 …`: gold keeps 14 (23.55). The other four Barrow rates reproduce on 59,437, and the printed GEORGIA FP total 2,391 includes the 14.
- 2013 `Union 21,566 16 74.2 2 2 9.3 106 1 0.0 98 …`: gold keeps 1 (4.64). There is no printed total for 2013. The rank is derived from the rate, so this is count vs rate, and keeping the count follows the Barrow precedent, where the printed total confirmed the count. Both are documented in `limitations`. PASS.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema` (16 files), `contract_quality_sql` ("All 15 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` all pass. There are no warnings to explain.

Contract `schema_hash`: `a1067a05febc7668ff50c80a0a85b940e756742ea7cdaaf18889d06717e7424b`.

**§4b masking audit.** There are no `_null_*` helpers and no masks: grep finds only `fill_null(0)` for the three pinned blanks and the complete-count zero fill, both recorded in manifest notes (`blank_count_cells_read_as_zero`, `core_cells_zero_filled`) and described in the `num_physicians` description. Nothing is masked, so there is nothing to record. PASS.

**§15b coverage.** The authored checks cover the real invariants:
- key metric = numerator × 100,000 / denominator
- one population per place-year
- counties sum to the state row (both counts)
- core specialties ≤ all
- 159 counties + 1 state per year × specialty
- per-edition specialty set
- metrics never NULL, population ≥ 1, year ≥ 2000, tract_geoid NULL

The printed board totals can only be asserted at run time, and are. No obvious invariant is missing. PASS.

**v1 parity:** `N/A — no v1 baseline` (docs/rebuild/v1-baseline.yaml has 0 `health/` entries).

## Cross-Era Consistency

- Overlap years: none (PDF 2006–2017, zip 2020–2024).
- Cross-year NULL sweep: no column flagged. Every metric is non-NULL in every year (nulls: county_fips 56 = state rows, tract_geoid 8,960 = always NULL by design).
- State-level series (per 100,000): all 202.2 / 199.8 / – / – / 211.2 / 230.0 / 254.3 / 253.5; FM 26.2 → 30.4; IM 27.1 / 26.2 / 28.7 / 30.0 / 30.5 / 37.5 / 39.5 / 39.9; GS 7.7 / 7.7 / 6.8 / 6.3 / 6.2 / 7.3 / 6.6 / 6.7; psychiatry 10.5 / 9.9 / 9.9 / 9.1. There is no >10× jump and no 1.5–2× single-year shift that reverts.
- The largest step is at the PDF→zip boundary: internal medicine count 3,185 (2017) → 4,059 (2020), +27%, and general surgery 646 → 788 (+22%) → 725. Both endpoints are the board's own published figures (2017 PDF, and the board's 2020 report reproduced cell for cell), so this is the source, not the transform; see Judgment Call 3.
- The 2006 and 2008 family-practice and all-physician figures match the 2010 profile's statewide series (FM 2,391 / 2,524; State Total rate 202 / 200).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Excluded zip columns are listed in manifest `not_in_gold`; zip headers are pinned both ways (`detect_era_by_columns` + exact list) |
| Era routing | PASS | Editions pinned by file name; title regex asserts the year; header labels checked (order verified by this review) |
| Filter logic | PASS | No rows filtered; the zip aggregation is documented (`zip_aggregation`) |
| Normalization map completeness | PASS | 190/190 labels; new labels stop the run (`ZIP_OTHER_LABELS` pin) |
| `strict=False` casts | PASS | None; count and population casts are `strict=True` with whole-number assertions |
| Dedup keys + tie-break | PASS / N/A | No-op by construction; collision guard + grain uniqueness pass |
| Year extraction | PASS | Pinned edition years + `SURVEY_PERIOD_YEAR` |
| §4b masks (5b) | PASS | None needed; none applied |
| Population-source prose | MEDIUM | Fix 1 |

## Required Fixes

### Fix 1: Contract says the population is "not a Census figure", but the 2013, 2017, 2022 and 2024 denominators are Census Bureau estimates (and 2024's is the July 2023 one)
- **Severity**: MEDIUM
- **Issue**: Two served texts misstate the source of the key metric's denominator. The `num_population` description says "The county's population as the board gives it beside the counts (its estimate for the year; 2008 from the Governor's Office of Planning and Budget; 2020-2024 the dashboard's period estimate), not a Census figure". The `limitations` say "the board's own population figures (its estimates for the year; … 2020-2024 the dashboard's period estimates), so it can differ slightly from a rate on Census estimates". For several years the board's denominator *is* the Census Bureau's population estimate, and for `year` 2024 it is the estimate for the year before. MCP `describe_dataset` and Data Talk would tell users the opposite. The structure doc's ETL note ("not Census PEP") has the same error.
- **Evidence**:
  - gold state `num_population` 2024 = 11,029,227. Census Bureau press release (census.gov, "population trends return to pre-pandemic norms", 2023): Georgia "increasing by 116,077 to a total population of 11,029,227", the July 1, 2023 estimate.
  - The board's own 2024 report header labels the column "2023 Population (Estimate)", and its state row is `State of Georgia 11,029,227`.
  - gold 2022 = 10,912,876. census.gov 2022 estimates release table: `Georgia | 10,711,937 | 10,788,029 | 10,912,876`, the July 1, 2022 estimate.
  - gold 2013 = 9,992,167 with Walton (13297) 85,754. A secondary source quotes "According the the U.S. Census Bureau in 2013, Georgia's population is 9,992,167. Walton County comes in at 85,754".
  - gold 2017 = 10,429,379. Census-vintage trend page: "changed from 9,712,696 in 2010 to 10,429,379 in 2017".
  - The 2022 and 2024 state figures are sums of 159 county values, so an exact match to the Census state total is not a coincidence.
  - 2006 (9,109,209), 2008 (9,533,761, OPB per its footnote) and 2020 (10,830,008) did not match a Census figure found here; 2015 (10,214,860) is unconfirmed.
- **Location**: `transform.py` `COLUMNS` (`num_population` description), `LIMITATIONS`, and optionally `YEAR_MEANING`. These are prose outside `schema_hash`, so there is no version bump.
- **Suggested fix**:
  - Replace "not a Census figure" with the per-year sources: 2013, 2017, 2022 and 2024 equal the U.S. Census Bureau's July 1 county estimates of the vintage then current (2013, 2017, 2022 and **2023**); 2008 is from the Governor's Office of Planning and Budget; 2006 and 2020 are of unstated source. If the description should not over-claim, say that 2015 likely follows the same pattern.
  - State that the 2024 rows divide by the July 1, 2023 estimate (the board's "2023 Population (Estimate)").
  - Reword the limitations clause to "so it can differ from a rate on the latest Census estimates (later vintages revise them)".
  - Re-run the transform to re-emit the contract.
  - Separately, correct the structure doc's "not Census PEP" sentence; it is outside this review's edit scope.

## NEEDS_JUDGMENT

### Judgment Call 1: Physician race, sex, age group and Medicaid/Medicare acceptance are left out of gold
- **Severity if confirmed**: LOW
- **Suspicion**: The structure doc classifies `race` as fact_key → `demographic`, and `gender` and `age_group` as fact_categorical, but none reaches gold. The transform's design decision 1 drops them all, along with the four acceptance flags.
- **Evidence available**: The transform reasons that a split of the count over the whole county population is not a rate for any group, that the valid measure is a share of physicians (a different key metric, so a separate topic by §2a), and that race and the flags are "Not Available" for all of 2021-22 and absent from every PDF year. The executed bronze checks agree: race "Not Available" on 8,706 rows (all of 2021-22), and the flags likewise.
- **Why uncertain**: This is a scope decision, not an accuracy defect. Counts of female or Black physicians are a subset of the same event (§2a subset hierarchy), so they *could* share the table under `all`-total categoricals. The coverage would be sparse, though, and the per-100,000-residents framing is weak for physician demographics.
- **Location**: transform.py module docstring, design decision 1; manifest `not_in_gold`.
- **If confirmed, suggested fix**: Recommendation: accept the exclusion as authored and register the sibling topic it proposes (share of a county's physicians by sex, age group, race and acceptance; 2020 and 2024, plus sex and age for 2022) in topic-status.yaml when that work starts. No change to this topic.

### Judgment Call 2: GENERAL PRACTICE (2022, 3 physicians) counts in `all` only, while the board's historical series groups it with family practice
- **Severity if confirmed**: LOW
- **Suspicion**: The board's 2010 profile (p. 6) reports "Family/General Prac(ti)ce" as one row, and its 2006/2008 values (26.24, 26.47 per 100,000) equal the PDF "Family Practice" counts (2,391, 2,524) over the printed population. So the board's family-practice figure for 2006–2008 included general practitioners, while the zip's GENERAL PRACTICE label (2021-22 only: Fayette 1, Gwinnett 1, Glynn 1) is left out of `family_medicine`.
- **Evidence available**: Executed zip query: `2021-2022 FAYETTE GENERAL PRACTICE 1.0; GWINNETT 1.0; GLYNN 1.0`. The label is absent from 2020 and 2024, so the board's 2020/2024 reports cannot show how the board treats it now.
- **Why uncertain**: The impact is 3 of 3,254 family-medicine physicians in 2022 (one per county, all in large counties). The current board practice is unknown.
- **Location**: transform.py `ZIP_CORE_LABELS` / `ZIP_OTHER_LABELS`.
- **If confirmed, suggested fix**: Recommendation: move "GENERAL PRACTICE" to `ZIP_CORE_LABELS` → `family_medicine`, which follows the board's own Family/General Practice grouping used for the 2006–2008 rows of the same series, and update the specialty description. Keeping it as is would also be defensible; then say in the description that general practitioners count in `all` only.

### Judgment Call 3: County and specialty discontinuities in the board's own figures (Chattahoochee 0 → 92; internal medicine +27% at 2017→2020)
- **Severity if confirmed**: LOW
- **Suspicion**: Chattahoochee County (13053, Fort Moore) has 22 physicians in 2006, 31 in 2008 and 16 in 2017 per the PDFs, 0 in 2020 and 2022 (it is one of the zip's "Not Applicable" no-physician counties in both cycles), then 92 in 2024. The 2024 figure is the dataset's maximum rate, 1,062.2 per 100,000. The statewide internal-medicine count rises 27% between the 2017 table and the 2020 cycle, and general surgery rises 22% then falls back 8%.
- **Evidence available**: All of these are the board's published numbers: board 2020 report `Chattahoochee 11,521 0 0.0 …`; board 2024 report `Chattahoochee 8,661 39 450.3 … 92 1062.2`; 2017 PDF IM total 3,185; board 2020 report IM 4,059. Gold reproduces each exactly, so this is not a transform error.
- **Why uncertain**: The cause (military physicians' license or practice-address reporting, or a change in how the board counts) is not documented in bronze. A user ranking counties per capita in 2024 gets Chattahoochee first, and a trend answer across 2017→2020 may read a reporting change as growth.
- **Location**: transform.py `LIMITATIONS`.
- **If confirmed, suggested fix**: Add one limitations sentence, with no data change: county figures can jump between cycles from reporting changes. For example, Chattahoochee (Fort Moore) shows 0 physicians in 2020 and 2022 and 92 in 2024, as the board publishes, and the 2017 table and the 2020 cycle differ in source product (PDF table vs dashboard file), so compare across that boundary with care.

## Notes

- schema_hash `a1067a05febc7668ff50c80a0a85b940e756742ea7cdaaf18889d06717e7424b`; validation 22 pass / 0 fail / 0 warning; 15 contract quality checks pass.
- Review evidence scripts and extracted text are under `data/_scratch/review_physicians_claude/` (`pdf_check.py`, `zip_check.py`, `board_check.py`). The board's 2020 and 2024 rate-and-rank PDFs used for cross-checking were fetched there for this review only, not to bronze. They could be added to bronze as validation references if wanted.
- Every PDF count in a county with a population under 2 million is pinned by its printed rate: an off-by-one count would move the rate by ≥ 0.05, beyond the ±0.05 tolerance. Together with the 0-mismatch independent parse, this rules out column or row misreads.
- Bronze `census_population` (not served) sums to 10,710,017 per period, which is not the 2020 Census count for Georgia (10,711,908). The structure doc's label "2020 Census population" is probably a pre-census estimate. This has no gold impact.
- The known platform bugs (MCP `aggregate(weighted_rate)` and Data Talk's Poisson analysis ignoring the per-N factor) are out of scope here and not raised.
