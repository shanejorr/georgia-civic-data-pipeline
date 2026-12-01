# Data Review: treatment_facilities

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The switch from three hand-pinned ZIPs to HRSA's ZIP Code to ZCTA crosswalk (Shane, 2026-10-30)
leaves gold byte-for-byte equal in value: all 9,600 cells match the previous run, the 10 non-ZCTA
listings (3 ZIPs) land in Thomas, Bulloch and Cobb as before, and an independent rebuild from the
directory workbooks and the crosswalk xlsx files reproduces all 1,272 substance-use and
mental-health county cells. No listing stays unplaced. One LOW prose fix (the column descriptions
do not carry the crosswalk's share); one judgment item (the 2021 edition is not used). v1 parity:
N/A, no v1 baseline for health.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| directory | 2 | 2 | 0 | PASS |
| service | 5 | 5 | 0 | PASS |

- `directory`: `SU` -> substance_use (National Directory of Drug and Alcohol Use Treatment
  Facilities), `MH` -> mental_health. Correct.
- `service`: `OTP` -> opioid_treatment_program, `BU` -> buprenorphine, `NU` -> naltrexone,
  `MD` -> accepts_medicaid, `TELE` -> telehealth. Each code is pinned with its reference-sheet
  category and name in every file (`_check_reference`), so the meanings are checked, not assumed.
  Correct. `all` in both columns is added by the transform (manifest `gold_rows` note); the
  contract enums are `[all, substance_use, mental_health]` and `[all, + the five]`.

Row counts: bronze 90,746 national listings, filtered 81,146 (other states and areas), 9,600
gold rows = 4 years x 160 places x 15 cells. Per year 2,400 gold rows (2021 21,213 / 18,813;
2022 21,451 / 19,051; 2023 20,519 / 18,119; 2024 27,563 / 25,163 bronze / filtered). Gold is a
cube of counts, not listings; Georgia listings 1,718 (= 238+163+263+166+240+138+278+232).

New manifest notes: `hrsa_zip_zcta_crosswalk` (2022-2025 used, 2021 not, with its 21 + 5
failures) and `county_placement` (1,708 listings by ZCTA, 10 by crosswalk, 0 unplaced per year,
edition by year `{2021: 2022, 2022: 2022, 2023: 2023, 2024: 2024}`).

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| zip (normalized) | county_fips (largest county of the ZIP's ZCTA, or of the crosswalk's ZCTA) | MAPPED |
| service_code_info | service (5 pinned codes + all) | MAPPED |
| file kind (SU/MH) | directory | MAPPED |
| name1, name2, street1, street2 | — | CORRECTLY EXCLUDED (matching only) |
| city | — | CORRECTLY EXCLUDED (no longer read: the hand pins that used it are gone) |
| phone, intake1, intake2, intake1a, intake2a | — | CORRECTLY EXCLUDED (never read) |
| Crosswalk ZIP_CODE, ZCTA | — (lookup) | CORRECTLY EXCLUDED |

## Value-Level Spot Checks

1. **30061** (`2025_SU_Facilities_for_All_City_All.xlsx`): `('Extension Inc', 'Womens Campus',
   'P.O. Box 793', 'Marietta', 'GA', '30061')`. Crosswalk 2024 edition (survey year 2024):
   30061 -> 30060; largest county of 30060 = Cobb 13067. Gold 2024 Cobb substance_use/all 17,
   unchanged from the previous run; the independent rebuild counts the listing in Cobb. MATCH.
2. **31799** (same file): `('Archbold Northside', None, '401 Old Albany Road', 'Thomasville', 'GA',
   '31799')` -> 31792 -> Thomas 13275. Gold 2024 Thomas substance_use/all 3. MATCH. Seen in 7
   directories (every one but MH 2025), each placed in Thomas.
3. **30459** (`national-directory-mh-facilities-2023.xlsx`, survey 2022): `('Pineland BHDD',
   'Johns Place Crisis Stabilization', '4 West Altman Street', 'Statesboro', 'GA', '30459')` ->
   30458 -> Bulloch 13031. Gold 2023 Bulloch mental_health/all 2 (survey 2023, the 2024 MH
   directory's listing). MATCH.
4. **Full rebuild** (`data/_scratch/health/decisions/crosswalk/scripts/review_rebuild_facilities.py`,
   reads the eight workbooks and the crosswalk xlsx files directly): "unplaced: 0", "county
   cells: 1272 mismatches: 0" (substance_use and mental_health, service all).
5. **Before/after**: all 9,600 cells equal to the 2026-10-28 gold ("changed: 0").
6. Extremes are unchanged (no value changed); the `directory = all` match and services were
   verified in the 2026-10-28 review and are untouched by this change.

## Validation Cross-Read

`_validation.json`: passed, 22 pass, 0 fail, 0 warnings (2026-10-30T15:51:37Z, after the
manifest). Schema, quality SQL, grain and FK checks pass. `schema_hash` and `version` unchanged
(prose-only contract diff). §4b masks: none. §15b: the quality checks (counties sum to state,
complete cube, services within all, directory all bounded, never NULL, tract NULL, year range)
still cover the gold; the crosswalk pins (`CROSSWALK_PLACEMENT_PINS`, each pin used, no listing
unplaced) are run-time checks in `place_listings`, the right layer. `check_limitations_cut`
passes. v1 parity: N/A — no v1 baseline (health domain).

## Cross-Era Consistency

Four survey years, one listing layout per file (pinned). No overlap years, no dedup. The
crosswalk edition varies by year but its Georgia rows are identical across 2022-2025, so it adds
no break. NULL sweep: no metric NULL; `tract_geoid` NULL every year (structural).

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | headers pinned exactly |
| Era routing | PASS | `FILES` pins every workbook |
| Filter logic | PASS | non-Georgia rows recorded per year |
| Normalization maps | PASS | 2 + 5 entries, codes pinned with category and name |
| Placement | PASS | ZCTA or crosswalk, then largest county; unplaced listing stops the run; pins checked |
| Dedup | N/A | documented no-op |
| Year extraction | PASS | directory year minus one, pinned per file |
| Crosswalk edition choice | NEEDS_JUDGMENT | below |
| Risks 1, 3, 5, 6 | N/A | no demographic column, no year strings, no overlap |
| Risk 4 derived rows | PASS | Georgia row = sum of counties (quality check) |

## Required Fixes

### Fix 1: Column descriptions omit what the crosswalk covers
- **Severity**: LOW
- **Issue**: The brief asks the placement prose to say what share the crosswalk covers and what
  stays unplaced. `limitations` does (10 of 1,718 listings, 0.6%; none unplaced), but the
  `county_fips` description stops at the method and `num_facilities` says nothing about
  placement, so a reader of the column alone (Data Explorer note, MCP `describe_dataset`) cannot
  see that every listing is placed.
- **Evidence**: contract `county_fips` description: "...for a PO box or hospital ZIP, which is not
  a ZCTA, the ZCTA HRSA's ZIP Code to ZCTA crosswalk assigns it; ZIP points: Esri, via HRSA)";
  manifest `county_placement.listings_by_crosswalk` 10, `listings` 1,718, unplaced 0 every year.
- **Location**: `_columns` in transform.py
- **Suggested fix**: append to the `county_fips` description the run's figures, e.g. "(10 of
  1,718 listings, 0.6%, over the four years; every listing is placed)".

## NEEDS_JUDGMENT

### Judgment Call 1: The 2021 crosswalk edition is not used
- **Severity if confirmed**: LOW
- **Suspicion**: Survey year 2021 has its own edition (2021), but the run uses 2022: the 2021
  edition is on 2010-based ZCTAs and fails the helper's stop rule (21 + 5 Georgia ZIPs).
- **Evidence available**: For this topic it changes nothing: 31799 is the only non-ZCTA ZIP in
  2021, and both editions place it in ZCTA 31792 (Thomas). The 2021 listings come from the 2022
  directories, so the 2022 edition is also the directories' own year.
- **Why uncertain**: an owner rule (own edition first) meets an owner stop rule.
- **Location**: `_zip_county.HRSA_XWALK_UNUSABLE`
- **If confirmed, suggested fix**: none.

## Notes

- The hand-pinned `NON_ZCTA_PLACEMENTS` (by ZIP, name and city) is replaced by
  `CROSSWALK_PLACEMENT_PINS` (ZIP -> expected ZCTA and county), a check rather than a source;
  `city` is no longer read.
- `schema_hash` unchanged; validation 22/22.
