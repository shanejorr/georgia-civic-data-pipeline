# Data Review: health_center_patients

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The re-run with HRSA's ZIP Code to ZCTA crosswalk (Shane, 2026-10-30) is accurate: an
independent rebuild (crosswalk read straight from the xlsx files, own allocation and rounding)
reproduces all 11,607 county cells and 73 Georgia rows exactly, and every changed cell traces to
a non-ZCTA ZIP placed through the crosswalk (nothing decreased; 759 of 3,339 county-year `all`
cells moved). Non-ZCTA patients left out fall from 43,876 to 3,609 patient-years (91.8% placed),
and to 0 in 2025. One LOW wording fix; one judgment item (the 2021 edition is not used). v1
parity: N/A, no v1 baseline for health.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| insurance | 9 | 9 | 0 | PASS |
| zip_code_type | 6 | 6 | 0 | PASS |

`insurance` (every entry checked semantically):

| Bronze | Gold | Correct? |
|--------|------|----------|
| TotalNumberofPatients | all | yes (ZIP total, 2013 on) |
| NumberofPatients | all | yes (2012 total) |
| NumberofUsers | all | yes (2011; users = patients, checked against Table 3A every run) |
| gz_lngUsers | all | yes (2005-2010, HRSA's 2010-2011 crosswalk maps it to patients) |
| None_UninsuredPatients | uninsured | yes |
| Medicaid_CHIP_OtherPublicPatients | medicaid_chip_other_public | yes |
| MedicarePatients | medicare | yes |
| PrivatePatients | private | yes (2015 on) |
| PrivateInsurancePatients | private | yes (2013-2014 spelling) |

`zip_code_type`: `ZipCode` -> zip_code; `Other ZIP Codes` / `Other Zip Codes` / `Others` ->
other_zip_codes; `Unknown Residence` / `Unknown` -> unknown_residence. All correct; the column is
routing only (not in gold). `gold_values_produced` for insurance equals the contract enum
(`all`, `uninsured`, `medicaid_chip_other_public`, `medicare`, `private`).

Row counts: `total_bronze` 1,854,929, `total_filtered` 1,843,249, `total_gold` 11,680 (21 years;
160 rows a year 2005-2012, 800 from 2013 = 159 counties + Georgia x 1 or 5 insurance values).
Gold is a cube of allocated sums, not bronze rows, so the expansion factor is not a
reconciliation; the manifest `gold_rows` note says so. Parquet rows read: 11,680 (matches).

The new `hrsa_zip_zcta_crosswalk` note records all five editions as read and checked (all five
workbooks in `files_processed`): 2022-2025 used (951 Georgia ZIPs, 199 non-ZCTA, all 199 placed
in a Georgia 2020 ZCTA, 0 contradictions, 0 outside), 2021 not used (21 ZIPs that are 2020 ZCTAs
mapped elsewhere, 5 mapped to retired 2010 ZCTAs: 30164, 30438, 30475, 30903, 31304).

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| ZipCode / gz_txtZipCode (normalized) | county_fips (allocated) | MAPPED |
| ZIP count cells (era map above) | insurance x num_patients | MAPPED |
| ZipCodeType | — (routing) | CORRECTLY EXCLUDED |
| BHCMISID / gi_lngGranteeID, GrantNumber, ReportingYear, gz_lngZipID | — | CORRECTLY EXCLUDED (awardee grain, no geography) |
| Crosswalk ZIP_CODE, ZCTA | — (lookup) | CORRECTLY EXCLUDED (reference bronze) |
| Crosswalk PO_NAME, STATE, ZIP_TYPE, ZIP_JOIN_TYPE | — | CORRECTLY EXCLUDED (checked, not served) |

No gold column lacks a bronze source.

## Value-Level Spot Checks

1. **Largest relative change, Grady 2010** (`H80-2010.xlsx:tblGranteeZipCodes`): bronze row
   `gz_lngZipID 26188, gi_lngGranteeID 1535, gz_txtZipCode 39829, gz_lngUsers 600`. The 2022
   crosswalk: `('39829', 'Calvary', 'GA', 'Post Office or large volume customer', '39897',
   'Spatial join to ZCTA')`. ZCTA 39897 shares: Grady 13131 0.968480, Decatur 13087 0.031520.
   Expected +600 x 0.96848 = +581.1 in Grady. Gold Grady 2010 `all`: before 657, after 1,238
   (+581). MATCH.
2. **Largest 2025 change, Crisp** (`H80-2025.xlsx:HealthCenterZipCodes`, ZIP 31010): rows
   `043340 89 / -- / -- / -- / 54`, `044150 20 / -- / -- / -- / --`, `048270 186 / 186 / - / - / -`
   (total, uninsured, Medicaid, Medicare, private). Crosswalk 2025: `31010 Cordele -> 31015`;
   31015 Crisp share 0.995450. Expected: all +295 x 0.99545 = +293.7; private +54 x 0.99545 =
   +53.8; uninsured +186 x 0.99545 = +185.2; Medicaid and Medicare unchanged (only `--`/`-`).
   Gold Crisp 2025 before -> after: all 8,416 -> 8,709 (+293), private 4,876 -> 4,929 (+53),
   uninsured 1,148 -> 1,333 (+185), Medicaid 1,692 -> 1,692, Medicare 675 -> 675. MATCH
   (suppressed cells stay unplaced).
3. **Global max county row**: Fulton 2019 `all` 49,818 (before 49,736; +82 from crosswalk-placed
   Atlanta PO boxes). Covered by the full rebuild. MATCH.
4. **Global min**: 38 county `all` cells are 0 before and after; the crosswalk fills none of them.
5. **Full rebuild** (`data/_scratch/health/decisions/crosswalk/scripts/review_rebuild_patients.py`):
   "county cells: 11607 mismatches: 0", "state mismatches: 0". Unplaced patients by year from the
   independent mapping: `{2005: 70, 2006: 950, 2008: 61, 2009: 369, 2012: 1642, 2013: 31, 2014: 18,
   2015: 58, 2018: 37, 2019: 27, 2022: 247, 2024: 99}`, equal to `CROSSWALK_PINS`.
6. Per-year state `all`, before -> after: 2005 217,409 -> 218,293; 2012 307,485 -> 309,657;
   2025 739,437 -> 741,197. Increase = crosswalk-placed patients less the cross-county rounding
   (2025: +1,760 against 1,755 placed).

## Validation Cross-Read

`_validation.json`: passed, 22 checks pass, 0 fail, 0 warnings (timestamp
2026-10-30T15:51:15Z, after the manifest). `contract_parquet_schema`, `contract_quality_sql`,
`grain_uniqueness`, `foreign_keys` all pass. Contract `schema_hash` and `version` unchanged by
this run (prose-only diff).

§4b masks: none (counts or markers only), as before.

§15b coverage: the quality checks (counties sum to state, insurance within all + 2, complete cube,
never NULL, tract NULL, year floor) still cover the gold invariants. The crosswalk invariants
(every used edition maps Georgia ZIPs into Georgia's 2020 ZCTAs, ZCTA ZIPs map to themselves,
placed + unplaced + out-of-state = Georgia-ZIP total, the per-year pins) are run-time checks in
`_zip_county.read_zip_zcta_crosswalk` and `allocate_cells`, which is the right layer (they are not
expressible on gold). PASS.

v1 parity: N/A — no v1 baseline (health domain).

## Cross-Era Consistency

No overlap years and no dedup winner (one group-by). Cross-year NULL sweep: `insurance` and
`num_patients` never NULL; `tract_geoid` NULL in every year (structural, documented). State `all`
year-over-year ratios 1.009-1.132 (no jump). The crosswalk edition changes at 2022/2023, but the
four usable editions' Georgia rows are identical, so no series break comes from the edition.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | era column sets pinned; crosswalk header pinned |
| Era routing | PASS | `detect_era_by_columns`, exact sets |
| Filter logic | PASS | every filter recorded per year on the manifest |
| Normalization maps | PASS | 9 + 6 entries, all semantic |
| `strict=False` casts | PASS | only on cells already proved digits or markers |
| Dedup | N/A | documented no-op |
| Year extraction | PASS | file name, cross-checked against `ReportingYear` |
| Crosswalk edition choice | NEEDS_JUDGMENT | 2021 edition unusable (below) |
| Accounting | PASS | placed + unplaced ZIPs + out-of-state = Georgia-ZIP total, and crosswalk + unplaced = non-ZCTA, checked every run |
| Risk 1 Asian/PI | N/A | no demographic column |
| Risk 3 sentinel year | N/A | no year-bearing strings |
| Risk 4 derived rows | PASS | Georgia row = sum of published county rows (rebuild) |
| Risk 6 mutual exclusivity | N/A | no demographic column |

## Required Fixes

### Fix 1: The non-ZCTA share is described as PO boxes only
- **Severity**: LOW
- **Issue**: `limitations` says "ZIP codes that are not ZCTAs (PO boxes and single-organization
  ZIPs, 0.24%-1.22% of Georgia-ZIP patients a year)". That share also holds the retired or invalid
  ZIPs the same paragraph later lists as left out (3,609 patient-years, 8.2% of the non-ZCTA
  total), so the parenthetical overstates what the 0.24-1.22% is.
- **Evidence**: 2012 non-ZCTA patients 3,811 (pin), of which 1,642 are ZIP `31251`, on no
  crosswalk edition; 2006: 950 of 2,266 are `30393`.
- **Location**: `_crosswalk_sentences` in transform.py
- **Suggested fix**: "ZIP codes that are not ZCTAs (mostly PO boxes and single-organization
  ZIPs, ...)".

## NEEDS_JUDGMENT

### Judgment Call 1: The 2021 crosswalk edition is not used
- **Severity if confirmed**: LOW
- **Suspicion**: The instruction was each data year's own edition, else the nearest. The 2021
  edition exists but is built on 2019 TIGER (2010-based) ZCTAs; it fails the helper's stop rule
  (21 ZIPs that are 2020 ZCTAs mapped elsewhere, 5 mapped to retired ZCTAs), so 2005-2021 use the
  2022 edition.
- **Evidence available**: 2021 notes sheet: "uses 2019 ZCTA geographic boundaries. These are based
  on the Census 2010 ZCTA areas". Three of its five out-of-set ZIPs (`30475`, `30903`, `31304`)
  hold UDS patients in most years, so even a check limited to ZIPs in use would stop. The 2022-2025
  Georgia rows are identical, so the choice only matters for 2021 versus 2022 (8 ZIPs differ;
  `39829` goes to Cairo `39828` in 2021 and Whigham `39897` in 2022, both Grady).
- **Why uncertain**: an owner rule (own edition first) meets an owner stop rule; the stop rule
  wins in code, and the exclusion is pinned and re-checked each run.
- **Location**: `_zip_county.HRSA_XWALK_UNUSABLE`, `nearest_edition`
- **If confirmed, suggested fix**: none; keep as is. Alternative: use the 2021 edition only for
  its non-ZCTA ZIPs that map into Georgia's 2020 set (would leave 157 more 2021 patients
  unplaced).

## Notes

- Effect on gold: 759 of 3,339 county-year `all` cells and 528 insurance cells rise; none falls.
  Largest relative: Grady 2009-2015 (+34% to +88%, Calvary `39829` PO boxes); largest absolute:
  Grady 2010 +581, Chatham 2014-2017 +439 to +467 (Savannah PO boxes). The 2025 insurance rows
  now add to 96.99% of `all` (was 97.13%), because crosswalk ZIPs' insurance cells are often
  suppressed.
- Facilities and patients now share `_zip_county.resolve_zcta`; `read_zip_county` and
  `largest_county` are unchanged, so `medicare_clinicians` is unaffected.
- `schema_hash` unchanged; validation 22/22.
