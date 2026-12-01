# Data Review: deaths_by_cause_detailed

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review, round 2)
**Status**: NEEDS FIXES

## Summary

The values are right, and both changes since round 1 landed as stated.
- **Helper pass (2026-10-29, 5ccb1a53).** It is byte-identical in gold: `gold_sha_before.txt` equals `gold_sha_after_decisions.txt` on all 52 files. The contract changed only by the second dementia sentence, which names `other_nervous_system_diseases` as the cause holding G31.1. Its four figures match bronze: 1,215 / 5,849 deaths and Alzheimer's 47.8 / 30.9.
- **Decision 3 race mask (2026-10-30, 2acc4bd5).** It changed exactly the seven 2000-2006 county files.
  - Against the pre-mask snapshot, every changed cell is non-NULL → NULL on a race-group row of one of the 52 masked county-years. That is 30,576 counts and 27,611 cells of each rate, on 10 counties and all 84 causes.
  - It is the same county-year set as the NCHS topic. No `all`, sex, `race_unknown` or population cell moved, and Georgia is never masked.
- **Contract.** It re-emits from the current code exactly: limitations, usage, purpose, every column and all 23 authored checks. The mask clause sits inside Data Talk's cut (486 characters).

There are two LOW prose fixes, the ones the sibling NCHS round-2 review predicted: the `county_populations_add_to_georgia` description and the USAGE single-row claim. There is also one optional wording judgment. v1 parity: N/A (health, no v1 baseline).

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| cause | 84 | 84 | 0 | PASS (map equals `CAUSE_TREE` codes exactly; enum 84 = contract) |
| demographic | 12 | 12 | 0 | PASS (11 gold values = contract enum) |

**cause map (84 entries).** These are unchanged since round 1, whose two fixes are applied:
- `Neural Tube Defects` maps to `nervous_system_malformations` (Q00-Q07).
- The five glosses are corrected: hypertension "I10, I12 and I1A.0"; bronchitis "J40-J42 … acute bronchitis (J20-J21) is only in respiratory_diseases"; sickle_cell_anemia "D57.0-D57.3, D57.8 and D58.2"; meningococcal "A39 only … viral meningitis (A87) in infectious_and_parasitic_diseases"; and the substance-use and overdose clause now includes undetermined intent.

Re-checked semantically this round:
- The labels that mislead: Throat Cancer → esophageal_cancer (C15), Skin Cancer → melanoma (C43), Meningitis → meningococcal_infection (A39), Lymph Cancer (Hodgkin's) → hodgkin_lymphoma (C81), Disorders Related to Drug Use → substance_use_disorders (F10-F19), Poisoning → unintentional_poisoning (X40-X49).
- Obstructive Heart Disease → ischemic_heart_disease (I20-I25); Hardening of the Arteries → atherosclerosis (I70); All other Other Diseases of Circulatory System → other_arterial_diseases (I72-I78).
- Prematurity → prematurity_and_low_birth_weight (P07); Blood Poisoning → septicemia.
- Every remaining entry is a literal snake-case of its label.

All correct. **G31.1 holder:** G31.1 is in ICD-10 chapter G. The nervous group is one of the four complete groups (its causes add up to it exactly; the `complete_groups_add_up` check passes), and Alzheimer's (G30) and Parkinson's (G20-G21) are listed separately. So G31.1 can only be in `other_nervous_system_diseases`. Its rise of 4,634 deaths (2013-2025) is consistent with G31.1's rise of 3,942.

**demographic map (12 entries).** `All Races`/`All Sexes` → all, `Male`/`Female`, the six non-Hispanic races (from the `Not Hispanic` column of the cross), `Hispanic` (All Races × Hispanic) → hispanic, and `Race Unknown` → race_unknown (the derived residual all − seven). All correct.

**Row counts.**
- Per year: bronze 800,814 − explicit filters 666,414 (summary rows, OASIS race-only and ethnicity-only cells, and the duplicate `all` rows of the race-eth and sex requests) + 13,440 derived race_unknown rows (160 × 84) = 147,840 = 160 × 11 × 84.
- Total: 26 years × 147,840 = 3,843,840.
- The actual parquet sum is 3,843,840, equal to the manifest's `total_gold`.

## Column Coverage

| bronze | gold | status |
|---|---|---|
| Deaths | num_deaths | MAPPED |
| Death Rate | death_rate_per_100k | MAPPED |
| Age-Adjusted Death Rate | age_adjusted_death_rate_per_100k | MAPPED (key metric) |
| Population (dtt_population) | num_population | MAPPED |
| YPLL 75, YPLL Rate | — | CORRECTLY EXCLUDED (family 2, the YPLL topics) |
| SMR significance, % by cause, % within state | — | CORRECTLY EXCLUDED (flags and computable shares; `rt.NOT_SERVED_SENTENCE`) |
| SES rows | — | CORRECTLY EXCLUDED (invalid SES rates; served prose says so) |

Contract prose fidelity (contradictions only): none found against the bronze doc or bronze values. Two USAGE and description claims are wrong against the gold itself (Fixes 1-2).

## Value-Level Spot Checks

All checks were decoded from the raw gzipped responses and their request bodies, independently of `_dtt`. Log: `data/_scratch/health/decisions/reviews/deaths_by_cause_detailed.r2.claude_rawtrace.log`.

| trace | bronze (file, cell) | gold | verdict |
|---|---|---|---|
| Max key metric | 2008 c01 race-eth (Tattnall, Multiracial, All Causes, Not Hispanic): Deaths 8, crude 4040.404…, AA 7871.982191499999; pop 198 | 8 / 4040.404… / 7871.98… / 198 | MATCH (description quotes 7,872.0) |
| Max crude | 2020 c01 race-eth (Glascock, Black, All Causes): 8, 4081.632653061224, 3432.3452636; pop 196 | identical | MATCH |
| Max count | 2021 c01 none (Georgia, All Causes): 112,353, 1040.976…, 969.622…; race_unknown 112,353 − 112,325 = 28; male 58,800, female 53,553 | identical | MATCH |
| Masked county-year | 2002 c01 race-eth (Walker, All Causes): white 517, black 23, asian 1 (-5), all 684, race_unknown 684 − 541 = 143 (20.9%) | race rows: count and both rates NULL, population kept (58,766 / 2,485 / 223); all 684, race_unknown 143, male 322, female 362 unchanged | MATCH (mask) |
| Masked, nested cause | 2002 c09 race-eth (Walker, White, Stroke): 33; c08 Major Cardiovascular white 220 | NULL / NULL; stroke all 45, race_unknown 12; group all 285, race_unknown 51 | MATCH |
| Exact-20% boundary | 2000 (Camden, All Causes): all 195, race_unknown 39 (0.2000) | race rows kept (white 113, black 43, hispanic 0/0.0/0.0) | MATCH (`> 20%`, not masked) |
| Ordinary 2024 | c03 race-eth (Cobb, Lung Cancer): white 121 / 32.598… / 19.791…; multiracial 1 (-5); native_american null → 0 | identical; multiracial rates NULL; native_american 0 / 0.0 / 0.0 | MATCH |
| Ordinary 2013 | c01 (Columbia, Blood Poisoning): all 21; black 4 (-5); hispanic null | septicemia 21; black 4 / NULL / NULL; hispanic 0 | MATCH |
| Ordinary 2007 | c15 race-eth and c02 sex (Chatham, Neural Tube Defects): all 2 (-5), white 1, black 1, male null, female 2 | nervous_system_malformations identical; male 0 / 0.0 / 0.0 | MATCH |
| G31.1 holder | 2013 / 2025 c01 none (Georgia, All other Diseases of the Nervous System): 1,215 / 5,849 | 1,215 / 5,849 | MATCH (prose) |
| Alzheimer's AA | 2018 / 2025 (Georgia): 47.7784937 / 30.9498892 | identical | MATCH (prose 47.8 / 30.9) |
| Code -3 | 2025 c01 race-eth (Lumpkin, Asian, All Causes): Deaths 4, crude -5, AA -3 | 4 / NULL / NULL, pop 341 | MATCH |
| Code -2 | 2025 c01 race-eth (Seminole, Pacific Islander): Deaths 1, crude -2, AA -2 | 1 / NULL / NULL, pop 0 | MATCH |

- **4c sentinel year:** N/A. The year comes from the request's `Times` (one file per year), and every trace's partition equals its request year.
- **4d aggregates:** the state row is OASIS's `Georgia` row, not derived. Checks:
  - `counties_add_to_georgia` passes where nothing is masked.
  - `race_group_counties_bounded_by_georgia` bounds the 4,116 group-year-cause sums with a masked county and tests the other 11,172 exactly.
  - The pooled probe at 2003 white, all causes: Georgia 45,785; unmasked counties 44,548. The difference of 1,237 is within the masked counties' known-race deaths.
- **4e dedup:** N/A (each key is built once; documented no-op).
- **4f suppression:** the -5, -3, -2 and `null`-as-zero traces are above.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` all pass (159 counties, 11 demographics).
- `schema_hash` is b00318e4…739b (was 2d470f6f… before the mask; `num_deaths` `required` is now false). `version` stays 1.0.0 for an unapproved, never-served topic.
- Freshness:
  - transform mtime 05:24Z < manifest 05:51:26Z ≤ validation 05:51:28Z;
  - bronze gate PASS (3,027 + 271 files);
  - `_hospital.py` changed later (0d2a2f20), but the only function this topic calls that changed is `race_mask_null_meaning`, and its new `kept` default is the old text. The regenerated contract equals the file.
- **§4b masking audit:**
  - **No-population mask:** 51,299 cells per rate (manifest = null_meaning = gold rows with population 0 and deaths 0).
  - **Race mask:** recorded in `masked_values` per column and year. Its totals of 27,611 / 27,611 / 30,576 equal the gold diff exactly. It is described in the three metric `null_meaning`s, the `limitations` lead and its sentence, and the USAGE. It is enforced both ways:
    - `race_groups_masked_where_race_mostly_unknown` (0 on gold; catches an un-NULLed Walker 2002 white count in a planted mutation);
    - `counts_null_only_where_race_mostly_unknown` (0; catches a planted NULL on Cobb 2010 black stroke).
- **§15b coverage:** the authored checks cover the topic's invariants:
  - the crude-rate identity, the 1-4 withholding, zero deaths → zero rates and no rate without population;
  - the hierarchy (the listed, complete and groups checks, masked rows skipped);
  - the race, sex and population partitions;
  - counties to Georgia, plus the bounded race form;
  - the full grid, covid_19 before 2020 and the mask both ways.

  Optional hardening: the hospital topics' exact form, `hosp.race_counties_exact_check`, holds on this gold (0) and would test the 588 masked year-cause sums exactly over the seven groups. The bounded form leaves slack there.
- v1 parity: N/A, no v1 baseline (health).

## Cross-Era Consistency

- Cross-year NULL sweep: no column is ~100% NULL in any year.
- Count NULLs exist only in 2000-2006: 4,116 / 5,292 / 3,528 / 5,880 / 4,116 / 2,940 / 4,704 = 84 × 7 × (7, 9, 6, 10, 7, 5, 8) masked county-years.
- Georgia all-cause deaths rise smoothly from 63,657 (2000) to 112,353 (2021) and 97,802 (2025).
- State-level year-over-year checks flagged only real events:
  - covid_19 and its group spike in 2021;
  - influenza dips in 2021 (168 → 25 → 129);
  - influenza 2001 (27 → 2 → 6), a mild season on small counts.

  No scale jumps.
- The race mask ends at 2006, inside the documented race_unknown break (1,027-1,960 a year in 2000-2006, at most 371 since). The kept county-years closest to the threshold (Camden 2000 at exactly 20.0%, Seminole 2005 at 19.6%) are correctly unmasked.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | all four measures carried; exclusions documented |
| Era routing | N/A | one format, all years; `check_bronze_years` pins 2000-2025 |
| Filter logic | PASS | every filtered decoded row logged with its reason (manifest `filtered_explicit_by_reason`) |
| Normalization maps | PASS | 84/84 causes, 12/12 groups, `check_page_cause_tree` pins the page's list |
| `strict=False` casts | PASS | decoder raises unless the values are rows × measures; negative codes handled explicitly |
| Dedup | PASS | collision guard first; documented no-op |
| Year extraction | PASS | from the request |
| Race mask (decision 3) | PASS | exactly the 52 county-years of the NCHS topic; only race-group cells; both directions checked |
| §4b masks (5b) | PASS | both masks recorded, described and enforceable |
| Pooling prose | LOW | Fixes 1-2 |

## Asian / Pacific Islander and Mutual Exclusivity

- 2e: **PASS, split convention.** Race buckets present: asian, black, hispanic, multiracial, native_american, pacific_islander, race_unknown, white. Pacific Islanders are OASIS's own non-Hispanic "Native Hawaiian or Other Pacific Islander" row.
- 2f: **PASS, single convention.** There are 0 `asian_pacific_islander` rows.

## Required Fixes

### Fix 1: `county_populations_add_to_georgia` says the pooled crude rate of all counties is Georgia's
- **Severity**: LOW
- **Issue**: The check's description ends "so the pooled crude rate of all counties is Georgia's". For a race group in a masked year it is not. Pooled over the rows with a count, as USAGE says, the masked counties' deaths and population both drop out. Pooled over every row, the deaths drop out and the population stays.
- **Evidence**: 2003 white, all causes: Georgia 45,785 deaths / 5,234,969 = 874.6. The counties pooled over rows with a count give 44,548 / 5,049,674 = 882.2. 2003 black, stroke: Georgia 49.27; pooled 49.5. (`deaths_by_cause_detailed.r2.claude_pool.log`)
- **Location**: `quality_checks()`, the `county_populations_add_to_georgia` entry
- **Suggested fix**: "… so the pooled crude rate of all counties is Georgia's, except a race group's in a year the race mask NULLs some of its county counts." The sibling death topics have the same sentence (fix ledger, round 2).

### Fix 2: USAGE says the pooled formula equals `death_rate_per_100k` on a single row
- **Severity**: LOW
- **Issue**: USAGE: "SUM(num_deaths) * 100000 / SUM(num_population) over rows where num_deaths is not NULL is their crude death rate (pooled_rates), equal to death_rate_per_100k on a single row." On a single row with 1-4 deaths this rebuilds the rate OASIS withholds. That contradicts the key metric's own null_meaning ("Never recompute a withheld rate from the counts") and the limitations ("never recomputes a withheld rate").
- **Evidence**: 572,898 rows have 1-4 deaths, population > 0 and a NULL crude rate. The single-row formula fills every one.
- **Location**: `USAGE`
- **Suggested fix**: Drop ", equal to death_rate_per_100k on a single row". Pooling across places stays as written, as congenital_syphilis and fetal_deaths did.

## NEEDS_JUDGMENT

### Judgment Call 1: "the platform adds no suppression of its own" now sits beside a platform mask
- **Severity if confirmed**: LOW
- **Suspicion**: The limitations read "the platform adds no suppression of its own and never recomputes a withheld rate", and two sentences later describe the race mask, which NULLs 30,576 published counts (a quality mask, not small-cell suppression).
- **Evidence available**: `rt.SUPPRESSION_SENTENCE` text in the contract; the race-mask sentence.
- **Why uncertain**: The mask is described accurately and inside the cut. The sentence is about disclosure suppression, and readers may not conflate the two. The fix ledger lists this as optional for all death topics.
- **Location**: `rt.SUPPRESSION_SENTENCE` (shared), or a local replace in `limitations_text`
- **If confirmed, suggested fix**: "adds no small-cell suppression of its own".

## Notes

- `schema_hash` b00318e4832fe3b9674fbf349e53ca4f6c3218adc5441d39e6e1ca1dba1c739b; validation 22/0/0; 30 contract quality checks (23 authored).
- Contract diff since 5ccb1a53 (word level): the mask's USAGE, limitations, demographic, crude description and three null_meanings; `num_deaths` description "never NULL" → "NULL only by the race mask"; three new checks; the hierarchy and sum checks skip masked rows; value_coverage counts drop by the masked rows. Nothing else.
- Not caught by any check: in a masked year, moving deaths between two race groups of Georgia's own row (a planted 3-death shift, white to black, 2003 stroke, passed every check). That is inherent to masking. Georgia's race rows are traced to bronze above.
- `race_group_populations_add_to_all` computes `n` but does not test it. Harmless: `full_grid_every_year` covers completeness.
- The unscaled `pooled_rates` per-N issue is the known platform item (`fix-weighted-rate-scale`), not a topic fix.
- Probes (read-only): `data/_scratch/health/decisions/reviews/deaths_by_cause_detailed.r2.claude_{maskdiff,prose_regen,pool,rawtrace,checks,sweeps,codes}.{py,log}`.
