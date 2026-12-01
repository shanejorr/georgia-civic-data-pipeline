# Data Review: deaths_by_cause_georgia_rankable

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Round 2, after the 2026-10-29 helper pass and decision 3's race mask
(2026-10-30). The mask landed exactly as stated, and nothing else moved. Only
the seven 2000-2006 county files differ from the pre-mask baseline
(`gold_sha_before.txt` = `gold_sha_after_decisions.txt` for this topic). A
cell diff against the pre-mask snapshot shows 20,748 deaths and 18,328 cells
of each rate going from non-NULL to NULL. All of them are on the seven race
groups' rows of the 52 county-years (10 counties, 2000-2006) whose
`race_unknown` share on cause `all` is above 20%. No other cell changed, and
neither did any population, row, state file or year from 2007 on. The masked
set is the same 52 county-years as in the NCHS and Detailed topics.
Validation passes 22/22, with 29 of 29 contract checks. The contract on disk
is what the current code emits.

There are three LOW prose fixes, all in served text, none in values:
- a check description still says the pooled county crude rate is Georgia's;
- USAGE says the pooled formula equals the crude rate "on a single row", so it
  rebuilds 416,561 withheld rates;
- the no-population count and the "count stays 0" clause predate the mask.

v1 parity: N/A (health has no v1 baseline).

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Status |
|--------|-------------|--------------------|----------|--------|
| cause | 56 | 56 | 0 | PASS (plus computed `all_other_causes` = 57, the contract enum) |
| demographic | 12 | 12 | 0 | PASS (11 gold values; `All Races` / `All Sexes` both -> `all`) |

**cause** (every entry checked against OASIS's Georgia Rankable labels and the
gold code's meaning): All -> all; Septicemia -> septicemia; Human
Immunodeficiency Virus (HIV) Disease -> hiv_disease; Tuberculosis ->
tuberculosis; Meningococcal Infection -> meningococcal_infection; Covid-19 ->
covid_19; Malignant Neoplasms of Lip, Oral Cavity, Pharynx, and Esophagus ->
cancer_lip_oral_cavity_pharynx_esophagus; Malignant Neoplasm of Stomach ->
cancer_stomach; Malignant Neoplasms of Colon, Rectum and Anus ->
cancer_colon_rectum_anus; Malignant Neoplasms of Liver and Intrahepatic Bile
Ducts -> cancer_liver_and_bile_ducts; Malignant Neoplasm of Pancreas ->
cancer_pancreas; Malignant Neoplasms of the Trachea, Bronchus and Lung ->
cancer_trachea_bronchus_lung; Malignant Melanoma of the Skin ->
melanoma_of_skin; Malignant Neoplasm of the Breast -> cancer_breast; Malignant
Neoplasm of the Cervix Uteri, Uterus, and Ovary -> cancer_cervix_uterus_ovary;
Malignant Neoplasm of Prostate, and Testis -> cancer_prostate_testis;
Malignant Neoplasm of Bladder, Kidney, and Renal Pelvis ->
cancer_bladder_kidney_renal_pelvis; Malignant Neoplasms of Meninges, Brain and
Other Parts of Central Nervous System ->
cancer_brain_and_central_nervous_system; Hodgkins Disease -> hodgkins_disease;
Leukemia -> leukemia; Anemias -> anemias; Diabetes Mellitus ->
diabetes_mellitus; All Other Endocrine, Nutritional and Metabolic Diseases ->
other_endocrine_nutritional_metabolic_diseases; Mental and behavioral
disorders due to psychoactive substance use -> substance_use_disorders; All
Other Mental and Behavioral Disorders -> other_mental_behavioral_disorders;
Alzheimers Disease -> alzheimers_disease; Parkinsons Disease ->
parkinsons_disease; All Other Diseases of the Nervous System ->
other_nervous_system_diseases; Essential (Primary) Hypertension and
Hypertensive Renal, and Heart Disease ->
hypertension_and_hypertensive_heart_and_renal_disease; Acute Rheumatic Fever
and Chronic Rheumatic Heart Diseases ->
rheumatic_fever_and_rheumatic_heart_diseases; Ischemic Heart and Vascular
Disease -> ischemic_heart_and_vascular_disease; Cerebrovascular Disease ->
cerebrovascular_disease; Influenza -> influenza; Pneumonia -> pneumonia;
Asthma -> asthma; All COPD Except Asthma -> copd_except_asthma; Alcoholic
Liver Disease -> alcoholic_liver_disease; All Other Chronic Liver Disease and
Cirrhosis -> other_chronic_liver_disease_and_cirrhosis; Nephritis, Nephrotic
Syndrome and Nephrosis -> nephritis_nephrotic_syndrome_and_nephrosis;
Infections of Kidney -> infections_of_kidney; All Other Diseases of the
Genitourinary System -> other_genitourinary_diseases; Diseases of the
Musculoskeletal System and Connective Tissue ->
musculoskeletal_and_connective_tissue_diseases; Certain Conditions Originating
in the Perinatal Period -> perinatal_conditions; Congenital Malformations,
Deformations and Chromosomal Abnormalities -> congenital_malformations; SIDS ->
sids; Motor Vehicle Crashes -> motor_vehicle_crashes; Falls -> falls;
Accidental Discharge of Firearms -> accidental_firearm_discharge; Accidental
Drowning and Submersion -> accidental_drowning; Accidental Exposure to Smoke,
Fire and Flames -> accidental_smoke_fire_and_flames; Accidental Poisoning and
Exposure to Noxious Substances -> accidental_poisoning; Suffocation ->
suffocation; All Other Unintentional Injury -> other_unintentional_injury;
Intentional Self-Harm (Suicide) -> suicide; Assault (Homicide) -> homicide;
Legal Intervention -> legal_intervention. All 56 correct. OASIS's "All Other
..." categories map to `other_...`, which keeps them apart from the computed
`all_other_causes`.

**demographic**: All Races -> all; All Sexes -> all; Hispanic -> hispanic (All
Races x Hispanic, any race); White / Black or African-American / Asian /
American Indian or Alaska Native / Native Hawaiian or Other Pacific Islander /
Multiracial -> white / black / asian / native_american / pacific_islander /
multiracial (each x Not Hispanic); Race Unknown -> race_unknown (computed, all
minus the seven); Male -> male; Female -> female. All 12 correct.

**2c**: produced values (56 causes plus the derived residual; 11
demographics) equal the contract enums. **2d**: `unmapped_count` 0 on both.

**2e Asian/PI**: PASS, split convention. Printed: `race buckets present:
['asian', 'black', 'hispanic', 'multiracial', 'native_american',
'pacific_islander', 'white'] -> SPLIT`. Georgia 2025: all 97,802, seven groups
97,725, race_unknown 77 (ratio 0.9992), so the buckets are exhaustive through
race_unknown.

**2f exclusivity**: PASS, single convention (no `asian_pacific_islander`).

**Row counts** (manifest `row_counts`):

| Year | Bronze rows | Filtered (explicit) | Derived (race_unknown + residual) | Gold |
|------|-------------|---------------------|-----------------------------------|------|
| each of 2000-2025 | 531,300 | 441,700 | 8,960 + 1,760 | 100,320 |

531,300 - 441,700 + 10,720 = 100,320 = 160 places x 11 groups x 57 causes,
every year. The filters are summary rows (5,427,240), race x ethnicity cells
that are not platform groups (5,591,040), and duplicate all rows of the
race-eth and sex requests (465,920, cross-checked). Actual parquet rows:
2,608,320 = manifest `total_gold` (3b). The mask changes no row count (diff:
697,851 rows before and after in the 2000-2006 county files, same key set).

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| Geography (county name) | county_fips | MAPPED (Georgia -> NULL) |
| request `Times` | year | MAPPED |
| Race, Ethnicity, Sex | demographic | MAPPED (one-way breakdowns) |
| Cause | cause | MAPPED (+ computed all_other_causes) |
| Deaths | num_deaths | MAPPED |
| Death Rate | death_rate_per_100k | MAPPED |
| Age-Adjusted Death Rate | age_adjusted_death_rate_per_100k | MAPPED |
| Population (dtt_population) | num_population | MAPPED |
| Years of Potential Life Lost (YPLL) 75, YPLL Rate | (premature_death_ypll_georgia_rankable) | CORRECTLY EXCLUDED: family 2 |
| Deaths - SMR Significance; Percent of Deaths by Cause; Percent of Deaths Within State | — | CORRECTLY EXCLUDED: flag / computable |
| Age; SES Vulnerability | — | CORRECTLY EXCLUDED: life-table input; SES rates invalid |

Contract prose against `bronze-data-structure.md`: no contradiction (years
2000-2025, `null` = zero, `-5` on 1-4 events, split race convention, the
`not_in_gold` measures).

## Value-Level Spot Checks

These are raw traces with my own decoder
(`deaths_by_cause_georgia_rankable.r2.claude_rawtrace.py`), which reads the
gzipped responses with their request bodies and uses none of `_dtt.py`. The
pre-mask column comes from the snapshot.

**Extremes**
- Highest key metric, Tattnall 2008, multiracial, cause All. Bronze `(8,
  4040.4040404040406, 7871.982191499999)`, population 198. Gold identical, 198.
  MATCH. It is still the served maximum after the mask; the contract quotes
  7,872.0.
- Largest count, Georgia 2021 all causes. Bronze all `(112353,
  1040.9765999156123, 969.6221406)`, population 10,793,038; male 58,800; female
  53,553. Gold identical. MATCH.

**The mask**
- Quitman 2006 (13239), All. Bronze all 27 deaths, white 10, black 6, other
  race groups `null` (0), so race_unknown = 27 - 16 = 11, a share of 0.4074,
  above 20%. Gold: all 27, race_unknown 11, male 11, female 16, all unchanged.
  Every race group's deaths and rates are NULL, with populations kept (white
  1,260, black 1,238, pacific_islander 0). The pre-mask snapshot held the
  bronze values (white 10, 793.65, 432.04). MATCH.
- Walker 2006 (13295), Ischemic Heart and Vascular Disease (a non-`all`
  cause in a masked county-year). Bronze white 59, black 1 (`-5` rates),
  race_unknown 32 of 93. Gold race rows are NULL; all 93 and male/female 44/49
  are unchanged. MATCH: the mask covers every cause of the county-year.
- Camden 2000 (13039), the boundary: 39 / 195 = exactly 0.2000, kept
  (strictly above 20% masks). Gold race rows equal bronze: white `(113,
  351.74, 788.49)`, black `(43, 487.42, 849.21)`. The contract's converse
  check (`t_unknown > 0.2 * t_all`) would fail if this county-year were masked.
  MATCH.

**Ordinary**
- Fulton 2015, accidental poisoning. All `(144, 14.38, 13.46)`, black 58,
  white 84, male 108, female 36, population 1,001,401. Hispanic 2 deaths with
  bronze rates `-5`, which gold has as NULL. MATCH.
- Georgia 2024 breast cancer. All AA 11.454 against female 20.357, matching
  the limitations' pinned 11.5 / 20.4. MATCH.

**4c sentinel year**: N/A. Year is the request's `Times`; the 2006 files land
in `year=2006` (traces above).
**4d aggregates**: Georgia is OASIS's own row. Counties add up to Georgia
(contract checks), and the masked race groups are covered by the bounded
check below. The race_unknown residual traced: Quitman 2006 is 11 = 27 - 16.
**4e dedup**: N/A. Each key is built once; the tie-break is a documented no-op.
**4f suppression**: `-5` goes to NULL, traced on Walker 2006 black and Fulton
2015 hispanic.

Value coverage beyond these traces: round 1 (2026-10-28) rebuilt all
2,608,320 rows from raw bronze with an independent reader, with 0 mismatches.
The pre-mask snapshot is byte-identical to the baseline that review saw, and
the cell diff shows only masked cells changed, so that rebuild still covers
every unmasked cell.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warning;
`contract_parquet_schema`, `contract_quality_sql` (29/29), `grain_uniqueness`
and `foreign_keys` all pass. Freshness: transform mtime 05:23Z is before the
manifest (05:43:01Z), which is before validation (05:43:03Z). No `read_loss`
events.

**Contract equals current code**
(`deaths_by_cause_georgia_rankable.r2.claude_prose_regen.py`): the code was
rebuilt from the manifest's `prose_facts` and `code_totals` with the current
transform and helpers. USAGE, purpose, every column description and
null_meaning, and all 22 authored checks are identical to the file. The
limitations differ only by the emitter turning `4%%` into `4%`. The
`_hospital.py` changes after the mask commit (0d2a2f20) do not change this
topic's output.

**Decision 3 mask** (`deaths_by_cause_georgia_rankable.r2.claude_maskdiff.py`):
- Pre-mask shares: 52 county-years above 20% (2000: 7, 2001: 9, 2002: 6,
  2003: 10, 2004: 7, 2005: 5, 2006: 8). The counties are 13039, 13047, 13049,
  13061, 13083, 13099, 13101, 13239, 13253 and 13295, never Georgia. The lowest
  masked share is 0.2037; the highest kept share is 0.2000 (Camden 2000).
- Cell diff (non-NULL to NULL, race-group rows only, 0 cells outside the
  mask):
  - num_deaths: 20,748 = 52 x 7 x 57;
  - each rate: 18,328;
  - num_population: 0.
  These equal the manifest's `masked_values` and the `unknown_race_mask` note.
- Kept rows in masked county-years (11,856 all/sex/race_unknown rows) have 0
  NULL counts.

**§4b masking audit**
- Decision 5a, no-population rates: recorded per column and year (34,199 a
  column). It is in both rates' `null_meaning` and enforced by
  `no_rate_without_population`.
- Decision 13, race mask: recorded, in the null_meanings of all three masked
  columns and in limitations (inside the cut). It is enforced both ways:
  - `race_groups_masked_where_race_mostly_unknown`;
  - `counts_null_only_where_race_mostly_unknown`.
- One inconsistency is under Fix 3.

**§15b coverage**
- The partition and add-up checks skip only masked rows:
  - `causes_add_to_all`: masked rows filtered out;
  - `race_groups_add_to_all`: masked county-years;
  - `counties_add_to_georgia`: skips the 2,793 (year, race group, cause)
    groups with a masked county.
- `race_group_counties_bounded_by_georgia` tests exactly those 2,793 groups.
  My recomputation (`deaths_by_cause_georgia_rankable.r2.claude_served.py`)
  finds 0 violations. Georgia minus the unmasked counties is 0 in 2,183
  groups and equals the masked counties' known-race deaths in 506. Summed over
  the seven groups, it equals the masked known-race deaths exactly in 399 of
  399 year-causes (2003 all causes: white 1,237 + black 166 + hispanic 7 +
  asian 2 = 1,412).
- The skipped groups are tested, so "a check skips every race group" does not
  apply here.

**Data Talk cut** (495 characters): it ends "Sex-specific cancer rates on all
and race rows divide by both sexes." and contains "Race groups are NULL in 52
county-years (2000-2006) with over 20% unknown race". `check_limitations_cut`
holds the needle. The Georgia 2024 residual figure (21,205) now sits after the
cut, as intended.

**Served facts after the mask**:
- "63% of rows with at least one death have no age-adjusted rate" is 415,232
  of 655,797 served (63.3%; pre-mask 63.4%).
- The highest key metric, 7,872.0 (Tattnall 2008 multiracial), is unchanged.
- The race-break, sex-cancer, dementia and residual figures are all Georgia
  rows, never masked.

**v1 parity**: N/A, no v1 baseline for health.

## Cross-Era Consistency

There is one response layout for every year, with no overlap years.

**3c NULL sweep**: no column is about 100% NULL in any year. num_deaths is NULL
only in 2000-2006, on exactly the mask's cells (2,793 / 3,591 / 2,394 / 3,990
/ 2,793 / 1,995 / 3,192 = county-years x 399). num_population is NULL on 9.1%
of rows every year (race_unknown).

**3d continuity**: Georgia all-cause deaths and the AA rate move smoothly (year
ratios 0.91-1.09). The only one-year spikes or dips above 1.5x both
neighbours, for causes with 100+ deaths, are real events: covid_19 2021
(15,790) and influenza 2021 (25, the 2020-21 flu season). The only drop above
10x is influenza 2001 (2 against 27 and 6), small counts.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Decoder stops unless values = rows x measures |
| Era routing | PASS | One layout; batches per year, `c12` one-cause batch handled |
| Filter logic | PASS | Every filtered row logged with its reason |
| Normalization completeness | PASS | 56/56 labels, 12/12 demographics |
| `strict=False` casts | PASS | None affecting values (round 1) |
| Dedup keys + tie-break | PASS | No-op, collision guard first |
| Year extraction | PASS | From request `Times` |
| Race mask order (pins, then mask, then served facts) | PASS with Fix 3 | Pins and the no-population proof read published counts; `served_facts` reads masked gold; the no-population figures predate the mask |
| §4b masks recorded + documented + enforced | PASS | Both masks |

## Required Fixes

### Fix 1: county_populations_add_to_georgia still says the pooled county crude rate is Georgia's
- **Severity**: LOW
- **Issue**: The served quality-check description reads "County populations add up to Georgia's for every group but race_unknown, so the pooled crude rate of all counties is Georgia's." In 2000-2006 the race mask NULLs a race group's deaths in the masked counties while their populations stay. Any pooled county crude rate of a race group in those years leaves the masked counties out, so it is not Georgia's. Every other add-up and pooling sentence carries the mask exception (USAGE, the crude-rate description, limitations, the demographic description); this one does not.
- **Evidence**: White 2003, all causes. Georgia has 45,785 deaths on 5,234,969 people, crude rate 874.6. County populations sum to 5,234,969, but pooled over the rows with a count the counties give 44,548 deaths on 5,049,674 people, a rate of 882.2 (`deaths_by_cause_georgia_rankable.r2.claude_pool.log`). In 2010, an unmasked year, the pool equals Georgia's 912.5.
- **Location**: `quality_checks()`, the `county_populations_add_to_georgia` entry, in `transform.py`.
- **Suggested fix**: Keep the population claim and qualify the rate clause, e.g. "..., so the pooled crude rate of all counties is Georgia's, except for a race group in a year the race mask NULLs some county rows (pooled over rows with a count, those counties are left out)." Or drop the pooled-rate clause.

### Fix 2: USAGE says the pooled formula equals the crude rate "on a single row"
- **Severity**: LOW
- **Issue**: USAGE reads "SUM(num_deaths) * 100000 / SUM(num_population) over rows where num_deaths is not NULL is their crude death rate (pooled_rates), equal to death_rate_per_100k on a single row." On the 416,561 rows where OASIS withholds the crude rate (`-5`, 1-4 deaths), that single-row formula rebuilds the withheld rate. The limitations say "the platform ... never recomputes a withheld rate", and the age-adjusted rate's null_meaning says "Never recompute a withheld rate from the counts." The same claim was ruled a fix in congenital_syphilis (Codex MEDIUM) and fetal_deaths (Claude Fix 3, LOW) on 2026-10-30. The hospital siblings say "where OASIS publishes it".
- **Evidence**: The contract's `code_totals` gives `death_rate_per_100k` `-5`: 416,561 rows. Fulton 2015 hispanic accidental poisoning has 2 deaths, bronze rate `-5`, gold NULL, and the single-row formula gives 2 x 100000 / 76,961 = 2.6.
- **Location**: `USAGE` in `transform.py`.
- **Suggested fix**: "..., equal to death_rate_per_100k on a single row where OASIS publishes it (never rebuild a withheld rate)", or drop the single-row clause.

### Fix 3: no-population figures predate the race mask
- **Severity**: LOW
- **Issue**: Both rates' null_meaning quotes "no residents in the group (population 0) and no deaths ... (our mask, 34,199 rows)". The limitations say "(our mask; the count stays 0)", and the manifest reason says "count kept as published (0)". `facts()` counts these before the mask. After it, 672 of those rows are race-group rows in masked county-years whose `num_deaths` is now NULL, not 0. Served gold has 33,527 rows with population 0 and deaths 0, plus those 672 with NULL deaths. This is the "served facts computed before the mask" pattern in its smallest form; no quoted value is wrong.
- **Evidence**: `deaths_by_cause_georgia_rankable.r2.claude_served.log`: `[served] rows population 0 and deaths 0 (non-residual): 33527`, `[pre-mask] ... 34199`, `served rows with population 0 and num_deaths NULL (race mask): 672`. Example: Quitman 2006 pacific_islander, population 0, pre-mask deaths 0, now NULL.
- **Location**: `facts()` (the no-population proof) and the `null_meaning` wiring in `column_specs()`. The wording comes from `rt.rate_null_meaning` and `rt.NO_POPULATION_SENTENCE`.
- **Suggested fix**: Keep the proof where it is (it needs published counts). Word the served clause so it holds after the mask, e.g. "(our mask, 34,199 rows; 672 of them are race rows the race mask also NULLs, whose count is NULL)", and in the limitations "the count stays 0 unless the race mask NULLs it". Or count the clause on the masked gold.

## Notes

- **schema_hash**: `71c1f06a43c992908a1dc0d16343986e0d5db63955c498a19a3e5e17f74acecd`.
  It was `27be52f8...` before the mask: `num_deaths` went from
  `required: true` to `false`. The version stays 1.0.0, which is fine for an
  unapproved topic.
- **Validation**: 22 pass, 0 fail, 0 warnings; 29 contract checks.
- **Optional, not a fix**: `_hospital.race_counties_exact_check` (the exact
  seven-group form) holds here on all 399 year-causes. Adding it beside the
  local bounded check would make the masked-county test exact. The bounded
  check alone already tests every group the add-up check skips.
- **Nit**: the cut's "with over 20% unknown race" is shorthand. The share is
  `race_unknown` / all, mostly unknown ethnicity in 2000-2006, which the
  limitations say later, and the null_meanings say "race or ethnicity".
- **Nit**: "the platform adds no suppression of its own" (helper
  `SUPPRESSION_SENTENCE`) stands beside two platform masks. It is true of
  small-cell suppression, and the mask sentences call themselves "our mask";
  the count description says "NULL only by the race mask".
- **Platform item, not a per-topic fix**: the unscaled `pooled_rates` per-N
  issue (`fix-weighted-rate-scale`).
- **Scratch evidence**: `data/_scratch/health/decisions/reviews/deaths_by_cause_georgia_rankable.r2.claude_*`
  (maskdiff, prose_regen, checks, served, rawtrace, pool: `.py` + `.log`).
