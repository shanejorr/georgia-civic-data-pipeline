# Data Review: health_center_sites

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The transform reproduces HRSA's Georgia site list exactly: an independent rebuild of all 7,680 cube cells from the 467 bronze Georgia rows matches gold cell for cell (counts exact, hours within 1e-6), every categorical recode is semantically right, and all 467 sites' coordinates fall inside a 2020 tract of the county HRSA assigns. But HRSA's file lists the same clinic twice for the two Georgia Look-Alikes that received a Health Center Program award on 2026-08-01, so gold counts 5 clinics twice. The key metric is overstated by 5 statewide (448, should be 443), doubled in Seminole County (6, should be 3), and every `look_alike` site is a duplicate of an `awardee` site (HIGH). One `limitations` sentence ("health department clinics are not in HRSA's list") is refuted by 6 Georgia sites run by county boards of health (MEDIUM). v1 parity: N/A, no v1 baseline (health domain).

## Manifest Verification

Preconditions: artifacts FRESH (transform mtime 07:28:20 < manifest 07:28:24 < validation 07:29:07, 2026-10-28 UTC); `_validation.json` `passed: true` (22 pass / 0 fail / 0 warning); `read_loss` absent (0 events).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| program | 2 | 2 | 0 | PASS |
| location_type | 4 | 3 (`Unknown` unseen) | 0 | PASS |
| setting | 9 | 3 (6 national-only / dictionary values unseen in GA) | 0 | PASS |
| site_type (routing only, not a gold column) | 3 | 3 | 0 | PASS |

**2b: every map entry reviewed**

| Column | Bronze → gold | Correct? |
|---|---|---|
| program | `Federally Qualified Health Center (FQHC)` → `awardee` | Yes. All 18,514 national rows with this label carry an `H80…` grant number (`BPS-H80-…` site ids), the Section 330 award; the dictionary decodes source code `ESR_SCP` (Health Center Program scope) to this label. Not calling it `fqhc` is right, since Look-Alikes are FQHCs too. |
| program | `Federally Qualified Health Center (FQHC) Look-Alike` → `look_alike` | Yes. All 962 rows carry `LAL…` numbers. |
| location_type | `Permanent` → `permanent`, `Mobile Van` → `mobile_van`, `Seasonal` → `seasonal` | Yes. ids 1/5/2 map one to one. |
| location_type | `Unknown` → `unknown` | Yes. It is in the dictionary's valid values and has no rows. |
| setting | `All Other Clinic Types` → `other_clinic`, `School` → `school`, `Unknown` → `unknown` | Yes. ids 7/2/0. |
| setting | `Hospital`, `Nursing Home`, `Domestic Violence`, `Correctional Facility`, `Transitional Care in Carceral Setting`, `Tribal` → snake_case equivalents | Yes. The first five are national values (ids 1, 4, 5, 6, 8), `Tribal` is in the dictionary; none occur in Georgia. |
| site_type | `Service Delivery Site` → `service_delivery` (counted in the key metric) | Yes |
| site_type | `Administrative/Service Delivery Site` → `administrative_service_delivery` (counted) | Yes. Dictionary: site type "indicates whether a … site offers direct patient care, functions in an administrative capacity, or both." |
| site_type | `Administrative` → `administrative` (`num_sites` only) | Yes |

**2c:** `gold_values_produced` + `all` equals each contract enum: program `[all, awardee, look_alike]`, location_type `[all, permanent, mobile_van, seasonal]`, setting `[all, other_clinic, school, unknown]`. PASS.
**2d:** `unmapped_count` 0 everywhere. PASS.
**2a:** Every Georgia value in the structure doc's Categorical Columns table (Health Center Type 462/5; location 384/43/40; site type 418/30/19; setting 374/84/9) is in `bronze_values_seen`, and bronze re-counts give the same numbers. PASS.
**2e Asian/PI:** N/A, no demographic column (triage script printed `SKIP: no demographic column`).
**2f mutual exclusivity:** N/A for demographics. The analogous partition (each site has exactly one value per categorical) holds: `*_values_sum_to_all` checks pass.

**Row-count reconciliation**

| Year | Bronze (national) | Filtered `site_not_in_georgia` | Georgia sites | Gold rows | Shape |
|---|---|---|---|---|---|
| 2026 | 19,476 | 19,009 | 467 | 7,680 | 48 cells (3 × 4 × 4) × 160 places (159 counties + state) |

Assessment: PASS. 19,476 − 19,009 = 467, the same as `Site State Abbreviation = GA` (467) and `State FIPS Code = 13` (467). The manifest's generic `filtered: 11796` / `expansion_factor 0.394` are the auto bronze−gold residual and mean nothing for a cube of aggregates; `filtered_explicit` is the real filter. **3b:** gold parquet rows = 7,680 = `total_gold` (7,632 county + 48 state rows).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (build date `Data Warehouse Record Create Date`, `10/23/2026` on every row) | year | MAPPED (2026) |
| State and County Federal Information Processing Standard Code | county_fips | MAPPED (all 467 in the counties dimension; names match `County Equivalent Name`) |
| Health Center Type | program | MAPPED |
| Health Center Location Type Description | location_type | MAPPED |
| Health Center Service Delivery Site Location Setting Description | setting | MAPPED |
| Health Center Type Description | (routing into num_service_delivery_sites vs num_sites) | MAPPED as a measure split. The structure doc proposed a `site_type` grain column; dropping it is a documented design decision and loses only the Service Delivery vs Administrative/Service Delivery split. |
| (row count) | num_sites, num_service_delivery_sites | MAPPED |
| Operating Hours per Week | site_hours_per_week | MAPPED (summed over service delivery sites) |
| Health Center Operator Description | — | CORRECTLY EXCLUDED (optional in the structure doc; 451/467 Health Center/Applicant, verified) |
| Site/organization ids, NPI, Medicare number | — | CORRECTLY EXCLUDED |
| Site name, address, city, ZIP, URL, coordinates | — | CORRECTLY EXCLUDED |
| Parent organization columns, grantee type, border flags, HHS region, state labels, status, schedule, calendar, added-to-scope date, empty column | — | CORRECTLY EXCLUDED (schedule Unknown 352/467, calendar Unknown 359/467: verified) |
| Congressional district and the representatives' and senators' names | — | CORRECTLY EXCLUDED. Verified absent: no site, organization or official name, `BPS-` id or `H80CS` number appears in the contract, manifest or validation report, and gold's string columns hold only FIPS and the enum codes. |

No gold column lacks a bronze source.

**Contract prose fidelity:** checked against bronze and the dictionary. Correct: 448 / 467 / 19 / 22 counties without a site / 9 unknown-setting sites all administrative / hours 0.75 to 88 / the six absent settings / "no longer lists intermittent or migrant voucher screening sites (since 2016)" (dictionary: "After 04/16/2016 the filtering criteria was changed to exclude … Migrant Voucher Screening or Intermittent") / the hours definition ("typically scheduled to be open for patient care", from the dictionary). Two contradictions: Fix 1 ("Each site counts once"; `all` = "every FQHC site") and Fix 2 (health department clinics).

## Value-Level Spot Checks

**Full independent rebuild (supersedes sampling):** I filtered bronze directly for each of the 7,680 (place × program × location_type × setting) cells, without the transform's `_expand` logic, and joined the result to gold: **0 mismatched cells** for `num_sites`, `num_service_delivery_sites` and `site_hours_per_week`. Separately, the transform's own functions run in memory reproduce gold exactly (`DataFrame.equals` → True).

**4a extreme rows (traced to bronze):**

- **Global max, state `all/all/all`: 448 / 467 / 17,610.14.** Bronze Georgia: Service Delivery Site 418 rows + Administrative/Service Delivery Site 30 = 448; + Administrative 19 = 467. Hours: SD 16,314.77 + Admin/SD 1,295.37 = 17,610.14 (Administrative 371.0 h excluded, as designed). MATCH.
- **County max, Fulton 13121 `all/all/all`: 31 / 32 / 1,190.0.** 32 bronze rows with FIPS `13121`; one is `BPS-H80-038511` (`Administrative`, setting `Unknown`, hours empty), so 31 delivering services. Their hours sum to 1,190.0. MATCH.
- **Min, 0 rows:** Bryan 13029 `all/all/all` = 0 / 0 / 0.0; bronze has 0 rows with FIPS `13029`. It is one of the 22 counties with 0 rows in bronze (137 of 159 counties have a site). MATCH.
- **Smallest site hours:** `BPS-H80-030016` (Chatham 13051, Permanent, All Other Clinic Types, Service Delivery Site) `Operating Hours per Week` = `0.75`. It is preserved inside Chatham's 800.25. Extreme but conceivable: 37 Georgia service delivery sites list under 10 hours a week (16 mobile vans, 7 seasonal school sites, 12 permanent). **Largest:** `BPS-H80-019554` (Tift 13277) `88.00`. Both are within the contract's documented 0.75–88.
- **Smallest non-zero cell:** 13069 school cells = 4.0 h (one site). MATCH via the rebuild.

**4b ordinary traces:**

- Look-Alike: Seminole 13253 `look_alike/all/all` = 3 / 3 / 121.5. Bronze `BPS-LAL-024884` 41.50 + `BPS-LAL-036250` 40.00 + `BPS-LAL-035194` 40.00 = 121.5. State `look_alike/all/all` = 5 / 5 / 197.5 (adds DeKalb `BPS-LAL-039251` 36.00 + `BPS-LAL-039250` 40.00). MATCH with bronze, but see Fix 1.
- **County attribution:** a point-in-polygon test of all 467 Georgia sites' `Geocoding Artifact` X/Y coordinates against the 2020 tract layer (`data/gold/education/_geometries/census_tract_boundaries.parquet`) found 467 inside a tract of HRSA's stated county, 0 elsewhere, 0 outside Georgia.

**4c sentinel year attribution:** the year comes from the build-date string `10/23/2026` (one value on all 19,476 rows), so gold `year` = 2026. A synthetic test of `select_snapshots` shows a pull retrieved 2027-01-01 but built 2026-12-31 is assigned to 2026, as documented. PASS.

**4d aggregate rows:** the state row is derived. The `counties_sum_to_state_row` quality check passes and the full rebuild matches every state cell. There is no `.mean()` on any metric. PASS.

**4e dedup tie-break:** there is one snapshot, so no overlap year exists. I exercised the file-level rule on synthetic `Snapshot` objects (six dated files across two build years): it picks the latest build date, then the latest retrieval date (`{2026: c_2027-01-01, 2027: f_2027-03-02}`), and records the rest in `snapshots_superseded` with their winner. At row level, `BPHC Assigned Number` is unique (asserted). PASS on the mechanism, but the row-level uniqueness key misses cross-program duplicates (Fix 1).

**4f suppression:** HRSA marks nothing (structure doc: "Suppression Markers: None"). The only empty `Operating Hours per Week` cells in Georgia are the 10 `Administrative` rows, which are excluded from hours by design (Fulton's `BPS-H80-038511` above is one). I tested the NULL path in memory by blanking one Chatham service delivery site's hours: exactly its 16 cells (8 county + 8 state) became NULL and no others did. PASS.

## Validation Cross-Read

- `_validation.json`: 22 pass / 0 fail / 0 warning. Passing: `contract_parquet_schema`, `contract_quality_sql` (18 checks), `grain_uniqueness` over `[year, county_fips, tract_geoid, program, location_type, setting]`, and `foreign_keys` (`county_fips -> counties: all 159 keys resolve`; tracts: no populated keys). `null_rate_spikes` passes; there are no warnings to explain.
- Contract `schema_hash`: `7a209515a9efa1e13c19c5a58386ac2a7536ec1a5983d9e6579fd82867faeedc`.
- **§4b masking audit:** the transform has no `_null_*` helper and the manifest has no `masked_values` section. Out-of-range site hours (<0 or >168) stop the run rather than being masked, and the contract guards hours with `hours_at_most_a_week_per_site` and a non-negative check. PASS (N/A).
- **§15b coverage:** the authored checks cover the topic's real invariants: each categorical partitions its `all` (counts and hours), counties sum to the state, a complete cube for every place, service delivery ⊆ all sites, hours 0 where no service delivery site, hours ≤ 168 × sites, counts never NULL, `tract_geoid` NULL, and year ≥ 2026. No obvious invariant is missing. PASS.
- **5d v1 parity (verbatim):** `v1 entry present: False` / `DIFFERS from v1 / v1: None / now: baa481af4e5ec80a5f59e9f85f64cf2868cbf27a6e9f1d47149089140ac39416`. This is **N/A, no v1 baseline**: the baseline predates the health domain.

## Cross-Era Consistency

- One era (`snapshot_v1`) and one year (2026); there are no overlap years and no era boundaries. 3d year-over-year continuity: N/A.
- 3c cross-year NULL sweep: no FLAG/INVESTIGATE lines. Gold NULL counts: `county_fips` 48 (state rows), `tract_geoid` 7,680 (always NULL by design), all others 0.
- Forward-looking: the Look-Alike duplicates in Fix 1 will most likely drop out of a later HRSA list once the designations are relinquished. Left as they are, they will show as spurious falls in `look_alike`, Seminole and DeKalb in the next year.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | The header is pinned exactly (`df.columns != EXPECTED_COLUMNS` raises), so no column can go missing silently. |
| Era routing | PASS | Single era; the signature and the exact header are both enforced. |
| Filter logic logged + justified | PASS | `site_not_in_georgia` 19,009 is recorded, and the FIPS and state-abbreviation definitions of Georgia are asserted to agree. |
| Normalization map completeness | PASS | The maps cover every national value plus the dictionary's `Tribal` setting and `Unknown` location type; an unknown label stops the run. |
| `strict=False` casts | PASS | None. Hours use `strict=True`. |
| Dedup keys + tie-break | **FLAG (Fix 1)** | The file-level rule is correct. At row level, uniqueness on `BPHC Assigned Number` cannot see the same clinic listed under a Look-Alike number and a new award number. |
| Year extraction | PASS | Year comes from the build date, with one value per file asserted and the build date never after retrieval. |
| §4b masks | PASS (N/A) | No masks. |
| Personal data | PASS | Only the FIPS and the four categoricals are carried past the read; no ids, names or coordinates leave the transform. |

## Required Fixes

### Fix 1: Look-Alike sites listed again under their new Health Center Program award are counted twice
- **Severity**: HIGH
- **Issue**: Both Georgia FQHC Look-Alike organizations received Health Center Program awards with every site added to scope on 08/01/2026, and HRSA's 2026-10-23 list still carries their Look-Alike records. Each of the 5 clinics therefore appears twice, once as `awardee` and once as `look_alike`, and gold counts both. As a result:
  - The key metric is overstated by 5 statewide (448, should be 443).
  - Seminole County is doubled (6, should be 3) and DeKalb is +2 (21, should be 19).
  - `num_sites` is 467 (should be 462), and state hours are 17,610.14 (should be 17,412.64 keeping the award records' hours).
  - All 5 `look_alike` sites are duplicates of `awardee` sites.
  - The contract's statements "Each site counts once" and "all = both, every FQHC site" are false for these clinics.
- **Evidence**: For each pair, the same organization (`BHCMIS Organization Identification Number`) lists the same `Site Name` at the same `Site Address`, in the same county, with the same site type, location type and setting:
  - Organization `04E01321` (SOUTHWEST GEORGIA HEALTHCARE CLINICS INC, county 13253):
    - `BPS-H80-042557` (H80CS55727, added 08/01/2026, 41.50 h) = `BPS-LAL-024884` (LALCS32518, added 11/01/2018, 41.50 h), "Southwest Georgia Pediatric CLinic", same NPI `1881867000`.
    - `BPS-H80-042559` = `BPS-LAL-036250`, "… - Holley Building", 40.00 / 40.00, same Medicare number `111803`.
    - `BPS-H80-042558` = `BPS-LAL-035194`, "… -WMSG", 40.00 / 40.00, same NPI `1396484606`.
  - Organization `04E01501` (ETHNE HEALTH, INC, county 13089):
    - `BPS-H80-042327` (H80CS55721, added 08/01/2026, **28.00** h) = `BPS-LAL-039251` (LALCS54472, added 10/01/2024, **36.00** h), "Ethne Health - Dental".
    - `BPS-H80-042265` = `BPS-LAL-039250`, "Ethne Health - Main", 40.00 / 40.00. Their addresses differ only as "Ste 4190" vs "Suite 4190".
  - Gold: Seminole `all/all/all` = `(6, 6, 243.0)`, state `look_alike/all/all` = `(5, 5, 197.5)`.
  - Nationally this is systematic: 58 organizations hold both an H80 and a LAL number, 279 name+address pairs are listed under both programs, and every one of those 279 H80 records was added to scope in 2026.
- **Location**: `site_rows()` (before the categoricals are mapped). The `BPHC Assigned Number` uniqueness assertion does not catch this.
- **Suggested fix**:
  1. In `site_rows()`, find Look-Alike records whose organization (`BHCMIS Organization Identification Number`) also lists an Active Health Center Program (H80) record with the same normalized `Site Name` and `Site Address` + `Site City` (lowercase, `suite`→`ste`, punctuation stripped). Assert that each pair agrees on county FIPS, location type, setting and site type, and keep only the H80 record: it is the current funding status, and it is the record whose hours apply after the award (Ethne Dental 28 h).
  2. Record the dropped records with `manifest.record_filtered(year, n, "look_alike_record_duplicates_awardee_site")` (5 in 2026), and add a manifest note giving the pair count per organization (counts only, no ids in served text).
  3. Say in `limitations` and the `program` description that a Look-Alike site also listed under a new Health Center Program award is counted once, as `awardee`.
  4. Consider pinning `program`'s cube vocabulary to both values: `look_alike` falls to 0 Georgia sites in 2026, and with the current seen-values rule it would drop out of the enum, so a 0 row is more informative than a missing value.
  5. Expected gold after the fix: state `all/all/all` = 443 / 462 / 17,412.64; Seminole = 3 / 3 / 121.5; DeKalb = 19 / 19 / 731.0. Update the dated prose (the 448/467 figures) through the existing fact plumbing.
  - Alternative, if Shane prefers to count HRSA's records as listed: keep the rows, but drop "Each site counts once" and state the double listing in `limitations`. This leaves `program = all` double-counting 5 clinics, so it is not recommended.

### Fix 2: `limitations` says health department clinics are not in HRSA's list, but 6 Georgia sites are county board of health clinics
- **Severity**: MEDIUM
- **Issue**: The served `limitations` ends: "Health center sites are one part of the safety net: rural health clinics, free clinics and health department clinics are not in HRSA's list." Bronze refutes the health department part. Any consumer asking whether health department clinics are included would get a grounded but wrong "no".
- **Evidence**: Georgia rows whose `Site Name` names a county health department:
  - `BPS-H80-002278` "Colquitt County Board of Health, Ellenton Clinic"
  - `BPS-H80-028094` "Colquitt Co. BOH - Ellenton Farmworker Clinic Mobile Clinic"
  - `BPS-H80-000979` "Decatur County Board of Health, Decatur Clinic"
  - `BPS-H80-042052` and `BPS-H80-030752` "Decatur County Board of Health, Bainbridge Farmworker Clinic"

  These five are under the DEPARTMENT OF COMMUNITY HEALTH GEORGIA grant (`Grantee Organization Type Description` = U.S. Government Entity), Operator = Contractor. A sixth, `BPS-H80-014893` "FCPC Bibb County Health Dept", is a First Choice Primary Care site. There are no Georgia site names with "free clinic" or "rural health clinic", so the rest of the sentence holds.
- **Location**: `limitations_text()`
- **Suggested fix**: Reword to something like "rural health clinics, free clinics and most health department clinics are not in HRSA's list (a few county health department clinics that operate as health center sites, such as the state's farmworker clinics, are)."

## NEEDS_JUDGMENT

### Judgment Call 1: "A site is a place": several HRSA sites can share one building
- **Severity if confirmed**: LOW
- **Suspicion**: `limitations` says "A site is a place, not a measure of capacity", which invites reading `num_service_delivery_sites` as a count of clinic locations. HRSA lists separate service lines in one building as separate sites.
- **Evidence available**:
  - Georgia's 405 fixed (non-mobile) service delivery records sit at 388 distinct addresses. Of the 17 extra records, 4 are the duplicates in Fix 1 and 13 are distinct HRSA sites in a shared building.
  - Rabun 13241 is the clearest case: 5 sites at one address (`BPS-H80-041290` Behavioral Health, `-041292` Women's Center, `-041079` Family Health Center, `-041078` Imaging, `-041291` Specialty Services). Gold Rabun `all/all/all` = 5 / 5 / 184.75.
  - Mobile vans also share base addresses (37 van records), but each van is a real separate unit.
- **Why uncertain**: Counting HRSA's site records is HRSA's own definition and matches its published counts. Counting distinct addresses would be our construction and fragile across address spellings. Whether a caveat suffices is a product call.
- **Location**: `limitations_text()`, `num_service_delivery_sites` description in `_metric_columns()`
- **If confirmed, suggested fix**: Keep the metric and add one sentence: "HRSA lists separate service sites even when they share a building (in Georgia on {as_of}, N service delivery sites shared an address with another), so a count of sites can exceed a count of clinic buildings." Derive N in `_year_facts`.

## Notes

- **schema_hash**: `7a209515a9efa1e13c19c5a58386ac2a7536ec1a5983d9e6579fd82867faeedc`. Validation: 22 pass, 0 fail, 0 warning, with 18 contract quality checks.
- **Risk hypotheses:**
  - 1 Asian/PI: N/A (no demographic).
  - 2 Rename typo: PASS (no column NULL in one year only; single era).
  - 3 Sentinel year: PASS (build date → 2026; synthetic year-boundary test).
  - 4 Derived aggregation: PASS (full rebuild; no means).
  - 5 Dedup tie-break: file-level PASS; row-level gap is Fix 1.
  - 6 Mutual exclusivity: N/A; the categorical partitions hold, except that the same clinic sits in both `program` values (Fix 1).
  - 7 Semantic mapping: PASS (every entry reviewed).
- `site_hours_per_week` uses `unit: count` for a fractional sum of hours. This follows the domain precedent for YPLL years (`count`, half-years) and is not a `metric_component`, so the Poisson caveat does not apply to it.
- Wording nuance, not a contradiction with bronze: the `program` description says a Look-Alike "is certified as an FQHC by HRSA". HRSA *designates* Look-Alikes as meeting program requirements, which makes them eligible for FQHC payment; "designated by HRSA" would be more precise.
- The snapshot rule serves the latest pull of each calendar year. Until a year's last pull lands, that year's gold (and its dated prose) changes with each new monthly snapshot, so an approved current year will show as drift. This is by design (decision 6, `year_meaning`) and is noted for the approval workflow.
- Scratch work (independent rebuild, point-in-polygon test, synthetic snapshot and NULL-path tests) is in `data/_scratch/review_hcs/`. Nothing in bronze, gold, the contract or `transform.py` was modified.
