# Data Review: medicare_clinicians

**Date**: 2026-10-29
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is accurate. An independent recompute from bronze reproduced all 800 gold cells exactly (0 mismatches). It used its own address key, its own parse of the four Census Geocoder responses and its own placement and distinct-NPI counting; only the shared `_zip_county.largest_county` table was reused. Every figure in the contract prose checks out against bronze. Specialty mapping: all 89 `pri_spec` values are pinned, the map entries are semantically consistent with the stated group definitions, and `unmapped_count` is 0. Placement follows Shane's rule exactly: geocoded county first, the ZIP rule only after No_Match, Tie or no street, out-of-state matches and non-Georgia ZIPs excluded, Georgia-ZIP leftovers counted in Georgia's row only. v1 parity: N/A (no v1 baseline for health). No Required Fixes. Three judgment items: the two design choices named in the brief (specialty-group membership, no per-10,000 rate) and one small coverage edge (8 Georgia-looking rows filed under another `State`).

## Manifest Verification

Preconditions: transform mtime 2026-10-30T03:33:27Z <= manifest `generated_at` 2026-10-30T03:33:56Z <= validation timestamp 03:35:06Z (FRESH); `_validation.json` `passed: true` (22 pass, 0 fail, 0 warning); no `read_loss` section (0 events; the transform stops on any line/parse difference for the national CSV and each geocoder response). `scripts/check_bronze_freshness.py health cms medicare_clinicians`: PASS for all 3 `bronze:` directories (10 + 4 + 161 files).

| Column | Entries | Bronze values seen | Unmapped | Status |
|--------|---------|--------------------|----------|--------|
| specialty_group (from `pri_spec`) | 89 | 89 (= the structure doc's 89 Georgia values) | 0 | PASS |

`gold_values_produced` = [all, behavioral_health, np_pa, ob_gyn, primary_care] = the contract enum (2c PASS). 2a: the 89 values seen are exactly the 89 in the structure doc's `pri_spec` table (the transform also pins `pri_spec_values: 89` and per-specialty rows/NPIs for the 16 group specialties, reproduced this run). 2d: unmapped 0.

Map semantics. A map value of `all` means "counted in `all` only". Every row counts in `all`, so that is the right encoding for a specialty in no group.

| Bronze `pri_spec` | Gold group | Correct? |
|---|---|---|
| FAMILY PRACTICE | primary_care | Yes |
| INTERNAL MEDICINE | primary_care | Yes (CMS code 11; see Judgment 1 on hospital-based internists) |
| GENERAL PRACTICE | primary_care | Yes |
| PEDIATRIC MEDICINE | primary_care | Yes |
| GERIATRIC MEDICINE | primary_care | Yes |
| OBSTETRICS/GYNECOLOGY | ob_gyn | Yes |
| PSYCHIATRY | behavioral_health | Yes |
| GERIATRIC PSYCHIATRY | behavioral_health | Yes |
| NEUROPSYCHIATRY | behavioral_health | Yes (physician psychiatric specialty) |
| ADDICTION MEDICINE | behavioral_health | Yes |
| CLINICAL PSYCHOLOGIST | behavioral_health | Yes |
| CLINICAL SOCIAL WORKER | behavioral_health | Yes |
| MENTAL HEALTH COUNSELOR | behavioral_health | Yes |
| MARRIAGE AND FAMILY THERAPIST | behavioral_health | Yes |
| NURSE PRACTITIONER | np_pa | Yes |
| PHYSICIAN ASSISTANT | np_pa | Yes |
| The 73 all-only values: ADULT CONGENITAL HEART DISEASE (ACHD); ADVANCED HEART FAILURE AND TRANSPLANT CARDIOLOGY; ALLERGY/IMMUNOLOGY; ANESTHESIOLOGY; ANESTHESIOLOGY ASSISTANT; CARDIAC ELECTROPHYSIOLOGY; CARDIAC SURGERY; CARDIOVASCULAR DISEASE (CARDIOLOGY); CERTIFIED CLINICAL NURSE SPECIALIST (CNS); CERTIFIED NURSE MIDWIFE (CNM); CERTIFIED REGISTERED NURSE ANESTHETIST (CRNA); CHIROPRACTIC; COLORECTAL SURGERY (PROCTOLOGY); CRITICAL CARE (INTENSIVISTS); DENTIST; DERMATOLOGY; DIAGNOSTIC RADIOLOGY; EMERGENCY MEDICINE; ENDOCRINOLOGY; ENDODONTICS; EPILEPTOLOGISTS; GASTROENTEROLOGY; GENERAL SURGERY; GYNECOLOGICAL ONCOLOGY; HAND SURGERY; HEMATOLOGY; HEMATOLOGY/ONCOLOGY; HEMATOPOIETIC CELL TRANSPLANTATION AND CELLULAR THERAPY; HOSPICE/PALLIATIVE CARE; HOSPITALIST; INFECTIOUS DISEASE; INTERVENTIONAL CARDIOLOGY; INTERVENTIONAL PAIN MANAGEMENT; INTERVENTIONAL RADIOLOGY; MAXILLOFACIAL SURGERY; MEDICAL GENETICS AND GENOMICS; MEDICAL ONCOLOGY; MICROGRAPHIC DERMATOLOGIC SURGERY (MDS); NEPHROLOGY; NEUROLOGY; NEUROSURGERY; NUCLEAR MEDICINE; OCCUPATIONAL THERAPIST IN PRIVATE PRACTICE; OPHTHALMOLOGY; OPTOMETRY; ORAL AND MAXILLOFACIAL PATHOLOGY; ORAL SURGERY; ORTHOPEDIC SURGERY; OSTEOPATHIC MANIPULATIVE MEDICINE; OTOLARYNGOLOGY; PAIN MANAGEMENT; PATHOLOGY; PERIODONTICS; PHYSICAL MEDICINE AND REHABILITATION; PHYSICAL THERAPIST IN PRIVATE PRACTICE; PLASTIC AND RECONSTRUCTIVE SURGERY; PODIATRY; PREVENTIVE MEDICINE; PULMONARY DISEASE; QUALIFIED AUDIOLOGIST; QUALIFIED SPEECH LANGUAGE PATHOLOGIST; RADIATION ONCOLOGY; REGISTERED DIETITIAN OR NUTRITION PROFESSIONAL; RHEUMATOLOGY; SLEEP MEDICINE; SPORTS MEDICINE; SURGICAL ONCOLOGY; THORACIC SURGERY; UNDEFINED NON-PHYSICIAN TYPE (SPECIFY); UNDEFINED PHYSICIAN TYPE (SPECIFY); UNDERSEA AND HYPERBARIC MEDICINE; UROLOGY; VASCULAR SURGERY | all (no group) | Yes. None fits a stated group definition. ANESTHESIOLOGY ASSISTANT is not a physician assistant; CRNA, CNM and CNS are APRNs but not nurse practitioners; HOSPITALIST, PREVENTIVE MEDICINE, CNM and GYNECOLOGICAL ONCOLOGY are excluded by name in the contract. Membership is a design choice: Judgment 1. |

The group counts tie out to bronze (`pri_spec` NPIs from the structure doc; differences are NPIs under two specialties of the same group, or rows excluded):

| Group | Sum of per-specialty NPIs (bronze doc) | Distinct NPIs, all GA rows | Distinct NPIs, GA-counted rows = gold Georgia row |
|---|---|---|---|
| primary_care | 6,679 | 6,675 | 6,673 |
| ob_gyn | 1,101 | 1,101 | 1,101 |
| behavioral_health | 3,554 | 3,553 | 3,552 |
| np_pa | 13,755 | 13,755 | 13,751 |

Clinicians with 2+ primary specialties among GA-counted rows: 68 (most often diagnostic + interventional radiology, 9; anesthesiology assistant + physician assistant, 6; hospitalist + internal medicine, 6). In two groups: 1 (internal medicine + nurse practitioner). These match the manifest and the contract's "(1 clinician(s) statewide in 2026)".

Row-count reconciliation (2026, the only snapshot):

| Step | Rows | Evidence |
|---|---|---|
| National bronze rows | 3,630,233 | manifest `bronze`; independent lazy count = 3,630,233 |
| − `row_state_not_georgia` | 3,529,685 | = 3,630,233 − 100,548 GA rows (independent scan: 100,548 rows, all `State` = "GA" exactly, 48,854 NPIs) |
| − `row_geocoded_outside_georgia` | 5 | ZIPs 38372 (TN), 35603, 36732, 36301 (AL), 32308 (FL); all Non_Exact matches in state FIPS 47/01/12 |
| − `row_zip_not_georgia` | 9 | no match or tie and a non-Georgia ZIP: 71446 (LA) ×6, 32308, 32250, 37167 |
| Georgia rows counted | 100,534 | geocoded 87,394 (exact 62,196, non-exact 25,198), ZIP rule 11,748 (after no match 10,900, after tie 477, no street 371), Georgia-unplaced 1,392 |
| Gold rows | 800 | 160 places (159 counties + Georgia) × 5 groups; parquet: counties 795 + states 5 = 800 = manifest `total_gold` (3b PASS) |

The expansion factor (0.00022) is the aggregation from rows to a distinct-count cube, as the docstring states. Every exclusion is recorded and reasoned.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| NPI | num_clinicians (distinct count) | MAPPED (counted, never written) |
| pri_spec | specialty_group | MAPPED (89-value pinned map) |
| ZIP Code | (county_fips via ZIP rule) | MAPPED as fallback placement; never written |
| adr_ln_1, City/Town, State | (address key → geocode) | MAPPED as join key only; State drives the GA filter |
| geocoder State FIPS + County FIPS | county_fips | MAPPED (Georgia matches) |
| geocoder Match indicator / Match type | — | CORRECTLY EXCLUDED (placement method, on the manifest) |
| geocoder Tract, Block, Coordinates, TIGER id, Side, input/matched address | — | CORRECTLY EXCLUDED (county only; no address-level output) |
| Ind_PAC_ID, Ind_enrl_ID, org_pac_id, adrs_id | — | CORRECTLY EXCLUDED (ids) |
| Provider Last/First/Middle Name, suff | — | CORRECTLY EXCLUDED (personal names; never read) |
| gndr, Telehlth | — | CORRECTLY EXCLUDED (structure doc marks both "optional" only; no sex or telehealth breakdown is published) |
| Cred, Med_sch, Grd_yr, sec_spec_1–4, sec_spec_all, Facility Name, num_org_mem, adr_ln_2, ln_2_sprs, ind_assgn, grp_assgn | — | CORRECTLY EXCLUDED (not_in_gold per the structure doc; secondary specialties unused, as stated) |
| (derived) tract_geoid | tract_geoid | Always NULL by design (quality check `tract_geoid_always_null`) |

No fabricated column: every gold column traces to bronze or to the domain key shape. The header is pinned exactly (30 columns, phone dropped at download), so a renamed or missing column stops the run.

Contract prose fidelity (contradictions against the structure doc): none found. Every number in `limitations`, `non_additive`, `year_meaning` and the column descriptions was recomputed from bronze and matches:
- 86.93% geocoded, 61.87% exact, 11.69% ZIP rule, 1,392 unplaced (1.38%) of 100,534 counted rows;
- 1,139 clinicians only in Georgia's row; 48,845 Georgia against 69,915 summed over counties; 15,092 clinicians in 2+ counties, 31.6% of the 47,706 placed in a county; max 30 counties;
- 14 rows excluded;
- the snapshot and release dates 2026-10-24 / 2026-10-02 / 2026-10-15.

"Nothing is suppressed" agrees with the structure doc ("Suppression Markers: None"). Data Talk's cut (484 characters) keeps the Medicare-only, snapshot, practice-or-billing and counties-don't-add caveats.

## Value-Level Spot Checks

Whole-table check first. The independent recompute (scratch script; Georgia rows read lazily with the `State` filter pushed down) rebuilt the address key (SHA-1 of street|city|state|zip5) and gave 9,435 addresses: 0 without a geocode, 0 stray response IDs. It parsed the responses with Python `csv` and applied the placement rule from the brief. Result: "gold cells 800 compared 800 mismatches 0".

Extreme rows:

| Trace | Bronze evidence | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max: Georgia `all` | 100,548 GA rows, 48,854 distinct NPIs; the 14 excluded rows belong to 14 NPIs, 9 of whom have no other GA row | 48,854 − 9 = 48,845 | 48,845 | MATCH |
| County max: Fulton 13121 `all` | recompute of the NPIs placed in 13121 (geocoded or ZIP rule) | 11,621 | 11,621 | MATCH |
| Global min: Echols 13101 and Glascock 13125 = 0 in every group | No GA row has a ZIP of the ZCTAs whose largest county they are (31648; 30810, 30820), and no row's city is in either county. The rows in ZCTAs that only touch them go elsewhere: 31631 Fargo, 2 rows, ZIP rule → Clinch; 31636 Lake Park, 5 rows, geocoded → Lowndes; 30828 Warrenton, 4 rows, geocoded → Warren | 0 (real zero; `zero_is_real: true`) | 0 | MATCH |
| Wheeler 13309 (all 1, primary_care 1) | One GA row, Glenwood 30428, `pri_spec` INTERNAL MEDICINE; batch03 response id 8fa8d2119bfa5681: "Match","Exact", state "13", county "309" | all 1, primary_care 1, others 0 | 1 / 1 / 0 | MATCH |
| Taliaferro 13265 (all 1, primary_care 1) | One row, Crawfordville 30631, FAMILY PRACTICE; batch02 id 80b7101b4c7e60f2: "Match","Non_Exact","13","265" | 1 / 1 | 1 / 1 | MATCH |
| Turner 13287 (all 1, no group) | One row, Ashburn 31714, PODIATRY; batch04 id d687eed2ef13bff5: "Match","Exact","13","287" | all 1, groups 0 | 1 / 0 | MATCH |

Ordinary traces, one per placement method:

| Trace | Bronze evidence | Expected | Gold | Verdict |
|---|---|---|---|---|
| Clinch 13065, full county | 31 rows: Homerville 31634 geocoded 9 rows / 8 NPIs; Homerville 31634 No_Match → ZIP rule 20 rows / 18 NPIs; Fargo 31631 No_Match → ZIP rule (largest county Clinch) 2 rows. Distinct NPIs 23. Primary care: internal medicine 6 + family practice 2 = 8. np_pa: NP 3 + PA 1 = 4. Clinical social worker 1. OB 0 | all 23, primary_care 8, np_pa 4, behavioral_health 1, ob_gyn 0 | 23 / 8 / 4 / 1 / 0 | MATCH |
| ZIP rule after No_Match | batch01 id 0013dc79d98d12bc: "No_Match" (Augusta, 30901); ZCTA 30901 is 100% Richmond (15,978 of 15,978 residents) | county 13245 | placed 13245 | MATCH |
| ZIP rule after Tie | batch02 id 85fb3f7eb78d9e08: "Tie" (Dawsonville, 30534; 54 rows); ZCTA 30534: Dawson 24,947 of 30,903 residents (80.7%) | county 13085 | placed 13085 | MATCH |
| No street | 372 rows: 371 by ZIP rule; 1 (ZIP 30361, not a ZCTA) Georgia-unplaced | 371 / 1 | manifest zip_rule_no_street 371; included in georgia_unplaced | MATCH |
| Geocoder corrects a wrong ZIP | Non_Exact matches whose county is outside every county of the input ZIP's ZCTA: 7 addresses / 101 rows. The matched city equals the input city in all 7, and only the ZIP was corrected: 30022→30322 (88 rows, DeKalb), 30005→30046, 30039→30306/30309, 30316→30016, 30233→30223, 30032→30052 | geocoded county kept | kept | MATCH |
| Geocoded, ZIP not a Georgia ZCTA | 16 addresses / 65 rows (30368, 33026, 31703, 80305, 21027, the malformed `3033830ND` and others). The matched city equals the input city in every case | geocoded county | kept | MATCH |
| Georgia-unplaced | 1,392 rows / 50 addresses + 1 no-street row. ZIPs 30374 (668), 30384 (256), 30368 (129), 31193 (100), 30353 (31), then PO-box ZIPs (31776 Moultrie 29, 31010 Cordele 25, …), all Georgia prefixes | counted in Georgia's row only | 1,139 clinicians only in Georgia's row | MATCH |

Non-exact match sanity: of 8,336 Georgia-matched addresses whose ZIP is a Georgia ZCTA, every geocoded county is one the ZIP's ZCTA has residents in, except the 7 same-city ZIP corrections above. So no wild non-exact mismatch moves a practice across the state.

4c sentinel year-attribution: the only year source is the file-name pull date (`Snapshot.year = int(date[:4])`). 2026-10-24 → year 2026, and CMS's release (modified 2026-10-02, released 2026-10-15) is in the same year. PASS.
4d aggregate rows: Georgia's row is derived as a distinct-NPI count, never a county sum or average. It matches the recompute exactly, and `county_sum_all` (69,915) ≠ Georgia (48,845), as documented and declared `non_additive`. PASS.
4e dedup tie-break: N/A, one snapshot and no overlap years (`snapshots_superseded` is empty). The dedup is a documented no-op.
4f suppression: N/A. CMS suppresses nothing. The two county zeros are traced above as real.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (all 9), `grain_uniqueness` (`year, county_fips, tract_geoid, specialty_group`) and `foreign_keys` (all 159 county keys resolve; tract no populated keys) all pass. `schema_hash`: 76cbfb0504b250d0cff4f0228714782573069613a1d83a232cca2bd8c12187ce.

§4b masking audit: no `_null_*` helper and no mask in `transform.py` (grep: none; no `strict=False` cast). There is no `masked_values` section, which is correct.

§15b coverage: the authored checks cover the topic's real invariants: county ≤ Georgia per group; each group ≤ `all` per place; a complete zero-filled cube (5 groups × (1 + 159)); counts never NULL; `tract_geoid` always NULL; no year before the first snapshot. The remaining invariants need columns gold does not carry (Georgia = distinct NPIs; county = its own distinct count), so they are enforced transform-side (`reconcile`) and confirmed by this review's recompute. No missing obvious invariant.

v1 parity (5d): "v1 entry: None", so N/A: no v1 baseline (health postdates the baseline).

## Cross-Era Consistency

One era (snapshot 2026-10-24, 30 columns, header pinned exactly). No overlap years, so no era boundary and no year-over-year check applies (3d N/A). Cross-year NULL sweep (3c): no FLAG and no INVESTIGATE line for `specialty_group` or `num_clinicians`. `tract_geoid` (an id column, outside the sweep) is NULL in all 800 rows by design and is enforced by a quality check.

Risk hypotheses: (1) Asian/PI conflation N/A, no demographic column. (2) Column-rename typo N/A: one era, exact header pin, no all-NULL metric. (3) Sentinel year PASS (4c). (4) Derived-row aggregation PASS (4d; distinct count, not sum). (5) Dedup tie-break N/A (4e). (6) Demographic exclusivity N/A; the overlapping `specialty_group` and `county_fips` are declared `non_additive`. (7) Semantically wrong mapping PASS (all 89 entries reviewed above).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Exact 30-column header pin; only NPI, `pri_spec`, ZIP and the address key are projected |
| Era routing | N/A | One snapshot; unknown files in the directory stop the run |
| Filter logic logged + justified | PASS | `row_state_not_georgia`, `row_geocoded_outside_georgia`, `row_zip_not_georgia` recorded per year with counts that reconcile; excluded ZIPs logged |
| Normalization map completeness | PASS | 89 `pri_spec` values pinned; an unknown value stops the run; `replace_strict` |
| `strict=False` casts | PASS | None |
| Dedup keys + tie-break | PASS | Collision guard plus a no-op dedup on (year, county_fips/state, specialty_group) |
| Year extraction | PASS | From the file-name date; `year_not_before_first_snapshot` check |
| Placement rule | PASS | Matches the brief exactly; geocode coverage, stray county and join-row guards stop the run; every Georgia-matched county is in the counties dimension |
| §5b masks | PASS | None needed or present |

## NEEDS_JUDGMENT

### Judgment Call 1: Specialty-group membership (design choice)
- **Severity if confirmed**: LOW
- **Suspicion**: The groups follow CMS primary-specialty names, so some readers' notions of the groups differ from what they hold.
- **Evidence available**: Georgia figures:
  - `primary_care` (6,673) includes INTERNAL MEDICINE (3,470 NPIs). Some of these are hospital-based (6 clinicians list both HOSPITALIST and INTERNAL MEDICINE), so the group overstates outpatient primary care. It excludes HOSPITALIST (844), PREVENTIVE MEDICINE (13) and OSTEOPATHIC MANIPULATIVE MEDICINE (15).
  - `np_pa` (13,751) is NPs and PAs in any field, twice the primary care physicians. It is not "primary care NPs and PAs".
  - `behavioral_health` leaves out CERTIFIED CLINICAL NURSE SPECIALIST (34 NPIs; some are psychiatric CNSs), and `ob_gyn` leaves out CNM (145) and GYNECOLOGICAL ONCOLOGY (31).
  - One clinician (internal medicine + nurse practitioner) is in two groups.
  - The contract states every exclusion except CNS, in the `specialty_group` description and in `limitations` (after Data Talk's cut).
- **Why uncertain**: Group membership is a product decision, not a data error; the map is applied correctly.
- **Location**: `GROUP_SPECIALTIES`, `GROUP_DESCRIPTIONS`, `limitations_text` in transform.py
- **If confirmed, suggested fix**: My recommendation is to accept as is. Optionally add one clause to the `primary_care` description: "internal medicine includes hospital-based internists who do not enroll as hospitalists". No change to gold.

### Judgment Call 2: No per-10,000-residents rate (design choice)
- **Severity if confirmed**: LOW
- **Suspicion**: The bronze report's measure-family table proposed "(and per 10,000 residents)"; the build publishes counts only.
- **Evidence available**: County rows sum to 69,915 against Georgia's 48,845 (1.43×). 15,092 of the 47,706 clinicians placed in a county (31.6%) list addresses in two or more counties, up to 30. 1,139 clinicians are in no county, and the list covers Medicare-enrolled clinicians only. A county rate would count multi-site clinicians in full in every county, inflating hub counties.
- **Why uncertain**: Users will ask "clinicians per resident", and HRSA and County Health Rankings publish such ratios with caveats. Omitting the rate is defensible, but it is a product choice.
- **Location**: `USAGE`, docstring "Key metric"
- **If confirmed, suggested fix**: My recommendation is to keep it omitted for v1. If a rate is wanted later, the cleanest basis is a fractional allocation: each clinician weighted 1/n across their n counties, so counties add up to Georgia minus the unplaced. Divide by a published population (OASIS or Census) and declare `pooled_rates`. That is a new column and a design decision, not a fix to this gold.

### Judgment Call 3: Georgia-looking rows filed under another `State`
- **Severity if confirmed**: LOW
- **Suspicion**: The `State` = "GA" filter drops rows whose city and ZIP are Georgia's but whose `State` is another state. This is the mirror image of the 5 "State GA, other-state ZIP" rows the rule already handles.
- **Evidence available**: 22 national rows have a non-GA `State` and a Georgia ZIP prefix. 8 of them carry the Georgia city that matches the ZIP: Nashville 31639 ×3 (filed TN), Cairo 39828 (TN), Ringgold 30736 (KY), Duluth 30097 (NY), Richmond Hill 31324 (NJ), Acworth 30102 (GU). 2 of those clinicians have no Georgia row, so they are missing from Georgia's count. The other 6 rows would add at most 1 to a few county cells (Berrien, Grady, Fulton); the Ringgold clinician is already counted in Catoosa. The other 14 rows (Jackson TN with 30305 ×10, Sarasota, Cape Coral, Goldenrod, McMinnville) look like out-of-state practices with ZIP errors.
- **Why uncertain**: The brief's placement rule starts from the `State` = GA rows. Including these would mean another rule and geocoding them; the impact is at most 2 of 48,845 statewide.
- **Location**: `geocode_clinicians.georgia_rows` (filter), `read_georgia_rows`
- **If confirmed, suggested fix**: My recommendation is to accept and change nothing. If Shane wants symmetry, include non-GA-`State` rows whose 5-digit ZIP is a Georgia ZCTA and whose city is that ZCTA's Georgia city, geocode them with the rest, and record the count on the manifest.

## Notes

- `schema_hash` 76cbfb0504b250d0cff4f0228714782573069613a1d83a232cca2bd8c12187ce; validation 22 pass / 0 fail / 0 warning; gold 800 rows (795 county + 5 state); contract version 1.0.0.
- ZIP-rule near-tie, within Shane's rule and not a finding: the largest group of no-street rows is 122 rows at ZIP 30097 (Duluth; 2 CMS address ids; physical, occupational and speech therapists). They go to Fulton, which holds 47.2% of the ZCTA's residents against Gwinnett's 46.7%. They count in `all` only. This is the kind of case the geocoder-first rule cannot help: the rows have no street.
- Wording, not data: `year` says "Clinicians enrolled on that date" and `year_meaning` says "A count on that date" (the pull date, 2026-10-24). The list is CMS's release (modified 2026-10-02, released 2026-10-15). Both dates are named, so this is only a nuance.
- `limitations` calls this "the better count of nurse practitioners, physician assistants and therapists". That comparative claim has no comparator on the platform; it sits after Data Talk's cut. No bronze contradiction.
- The HRSA ZIP-to-ZCTA crosswalk is not used (decision 2b honoured). Gold holds no name, NPI, address or sub-county geography.
- Recompute script: `<scratchpad>/mc_recompute.py`. Its intermediate parquet files, which held NPIs and addresses, were deleted after the review. No topic file was edited.
