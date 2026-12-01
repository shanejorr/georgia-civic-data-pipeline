# Data Review: treatment_facilities

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 9,600 gold cells reproduce the current computation, but two identifiable 2021 facilities remain unmatched across the directories, overstating the combined facility and Medicaid counts by two.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — manifest generated `2026-10-30T15:51:36.948745+00:00`; validation timestamp `2026-10-30T15:51:37.394776+00:00`. Both follow the current transform and shared ZIP helper. Every bronze checksum passes, and no bronze data file is newer than the manifest.
- Method: inspected all eight listing sheets and their eight service-code reference sheets, rebuilt the geographic lookup in memory from bronze, independently implemented the matching/service-count arithmetic in Python, and compared every gold cell. Then inspected unresolved same-address pairs for semantic matching failures. No previous review report was read.
- Main distinction: structural validation and reproduction of the implemented algorithm pass; the semantic completeness of the cross-directory matching fails.

## Files Reviewed

- Transform: `src/etl/health/samhsa/treatment_facilities/transform.py`
- Contract: `contracts/health/treatment_facilities.odcs.yaml`
- Bronze listing files, all under `data/bronze/health/samhsa/treatment_facilities/`:
  - `National_Directory_SA_Facilities_2022.xlsx`
  - `National_Directory_MH_Facilities_2022.xlsx`
  - `national-directory-su-facilities-2023.xlsx`
  - `national-directory-mh-facilities-2023.xlsx`
  - `National Directory SU 2024_Final.xlsx`
  - `National Directory MH 2024_Final.xlsx`
  - `2025_SU_Facilities_for_All_City_All.xlsx`
  - `2025_MH_Facilities_for_All_City_All.xlsx`
- Shared bronze: all four data files in `data/bronze/census/reference/zcta/`; the TIGER block archive and all 159 `dec_pl_2020_blocks_{county}.json` responses in `data/bronze/census/reference/blocks/`; all five `ZIPCodetoZCTACrosswalk{2021..2025}UDS.xlsx` workbooks in `data/bronze/health/reference/hrsa_zip_zcta_crosswalk/`.
- Gold files: `data/gold/health/treatment_facilities/year={2021,2022,2023,2024}/{counties,states}.parquet`, eight files in total.
- Manifest: `data/gold/health/treatment_facilities/_transform_manifest.json`
- Validation report: `data/gold/health/treatment_facilities/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, root and ETL `CLAUDE.md` instructions, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md` SAMHSA entry, the four bronze structure reports, and the cleaning/workflow skills and review checklist.
- Supporting code: `src/etl/health/_zip_county.py`, `src/etl/health/hrsa/_shortage.py` block-population reader, and relevant manifest, export, deduplication, contract-emission, contract-reader and validator functions in `src/utils/`.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year, county_fips, tract_geoid, directory, service, num_facilities`, in that order. Actual types are `Int32, String, String, String, String, Int64`.
- Column roles and grain: PASS — year, county FK, tract FK, two categoricals, and one count metric; grain is `(year, county_fips, tract_geoid, directory, service)`. No duplicate gold keys.
- Metric units and derived quality checks: PASS — `num_facilities` is the sole key metric, `unit: count`; nonnegative counts and never-null counts are enforced. No percentage conversion, metric components or pooled rates apply.
- Categorical enums: PASS — actual directories are `all, substance_use, mental_health`; services are `all, opioid_treatment_program, buprenorphine, naltrexone, accepts_medicaid, telehealth`, exactly matching the authored enums.
- Detail levels and layout metadata: PASS — counties are the default; each year contains 2,385 county rows and 15 state rows, matching the contract path template. All 9,600 tract keys are NULL; exactly 60 county keys are NULL, on the state rows.
- Foreign-key descriptors: PASS — county and tract targets match the global dimensions. Independently joining every populated county key found zero unresolved rows; all 159 county codes resolve. The unused tract FK is correctly nullable.
- Schema hash/version consistency: PASS — recomputed hash is `fdb125eb7e0d5ed127b4ccf7aa41ca88b7af777fca035c5c76ebb28791b5ed16`, identical to the contract; version `1.0.0`. Metadata identifies health/samhsa and survey years 2021–2024.
- Consumer metadata: the contract declares both categorical axes non-additive, explains the union-matching rule and its limitations, identifies survey versus directory years, and states that zeros mean no listings. The matching caveat does not resolve the two concrete aliases in Fix 1.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; timestamp is later than manifest generation; 22 passes, zero failures, zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all recorded checks passed. Independently executed all 11 emitted SQL checks against current parquet in an in-memory DuckDB connection: `non_empty` returned 9,600; every violation-count query returned 0.
- Validator warnings explained: N/A — none recorded; no count nulls or null-rate spikes.
- §15b quality-check coverage (cross-column invariants authored): PASS — county/state sums, complete 15-cell cube per place/year, service subset bounds, union bounds, null counts, unused tract geography, and year bounds are covered. These checks cannot establish that two differently named listings describe the same facility; the missed aliases satisfy every existing invariant.

## Manifest Verification

- Files processed coverage: PASS — all eight SAMHSA workbooks appear with correct national row counts and normalized headers. The manifest also accounts for four ZCTA inputs, TIGER blocks, the 159 block responses represented by a filename pattern, and all five HRSA editions.
- Categorical and recode coverage: PASS — `MH -> mental_health`, `SU -> substance_use`, `MD -> accepts_medicaid`, `TELE -> telehealth`, `OTP -> opioid_treatment_program`, `BU -> buprenorphine`, `NU -> naltrexone` were checked against actual source/reference values. Both manifest categoricals have `unmapped_count: 0`. The two synthetic `all` values are explicitly explained in `notes.gold_rows` rather than masquerading as observed source codes.
- Row-count reconciliation: PASS for the implemented computation — 90,746 national listing rows, 89,028 explicitly excluded non-Georgia rows, 1,718 Georgia listings, and 9,600 output cells. See the ledger and semantic matching failure below.
- Metric stats sanity: PASS — independently checked all four years' non-null counts, null counts, minima, maxima and rounded means against parquet. Counts range from 0 to 374; none are NULL.
- Service-code special case: PASS — the 2025-edition payment-group `MI` occurs on six GA MH and nine GA SU listings. The pinned category check distinguishes that stale insurance code from the SU sheet's motivational-interviewing code; neither is confused with a served service. Every other observed code resolves to its own workbook's reference sheet.
- Read loss: PASS — no recorded read-loss events; current workbook reads also passed the declared XML/pinned row-count guards.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every source listing has a known disposition. Reference-sheet rows decode codes and never become facility observations. The shared `BlockAssign_ST13_GA.zip` is intentionally unused: school-district assignments are irrelevant to county placement. The HRSA 2021 workbook is inspected and rejected as a lookup edition because it uses 2010-based ZCTAs; 2025 is checked but no survey year here selects it.
- Filter accounting: PASS — the only population filter is `state == 'GA'`. Exactly 89,028 other-state/territory listings are removed, with per-year accounting. Service selection expands only memberships actually present; unserved codes remain reference information.
- Join accounting: PASS for cardinality — rebuilt geographic tables contain 752 unique largest-county ZCTA keys and 1,330 unique `(zcta, county_fips)` share keys. The usable crosswalk has 796 distinct edition/ZIP rows (199 per edition). Placement preserves all 1,718 listings with zero unresolved counties and no multiplication. Of these, 1,708 resolve directly as ZCTAs and 10 use the crosswalk. Pair-to-listing enrichments reference unique listing IDs; every pair selects one listing on each side. Unpaired listings remain in their original directory and the union.
- Deduplication accounting: FAIL semantically — no within-directory duplicates at `(name1, name2, street1, street2, ZIP)` after normalization, and final cube deduplication is a no-op. However, the cross-directory identity step leaves the two same-facility aliases in Fix 1 as four independent facility IDs. Current pair counts are 48, 69, 60 and 136; 2021 must be at least 50 after those aliases are resolved.
- Aggregation/unpivot accounting: FAIL only for the missed identities — the implemented service expansion and union OR calculation reproduce all cells, but two union facilities are counted twice. Current county-level membership expansions are 2,250 / 2,403 / 2,252 / 2,822; the state copy doubles these before aggregation. The zero scaffold is exactly `4 years × 160 places × 15 cells = 9,600` rows and preserves every observed aggregate.

### Listing ledger

Years below are survey years; workbook editions are one year later. SU/MH counts are the actual national `Facilities List` rows, not reference rows.

| Survey year | Directory edition | SU national | MH national | Excluded outside GA | GA SU | GA MH | Current matched pairs | Current union facilities | County/state gold rows |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 2022 | 12,176 | 9,037 | 20,812 | 238 | 163 | 48 | 353 | 2,385 / 15 |
| 2022 | 2023 | 12,744 | 8,707 | 21,022 | 263 | 166 | 69 | 360 | 2,385 / 15 |
| 2023 | 2024 | 12,200 | 8,319 | 20,141 | 240 | 138 | 60 | 318 | 2,385 / 15 |
| 2024 | 2025 | 13,460 | 14,103 | 27,053 | 278 | 232 | 136 | 374 | 2,385 / 15 |
| Total | | 50,580 | 40,166 | 89,028 | 1,019 | 699 | 313 | 1,405 | 9,540 / 60 |

The manifest's legacy `total_filtered: 81,146` is the utility's arithmetic `90,746 - 9,600`; it is not the source-row exclusion count for an aggregate cube. `total_filtered_explicit: 89,028` and `facility_not_in_georgia` correctly record the actual exclusions. No unexplained source loss follows from that distinction.

### Service reconciliation

Every source directory/service total below matches its state gold row. The union service counts also reproduce the implemented OR-over-paired-listings rule; the 2021 union's all/Medicaid cells require the correction in Fix 1.

| Survey year | SU: all / OTP / BU / NU / Medicaid / telehealth | MH: all / Medicaid / telehealth | Current union: all / Medicaid / telehealth |
|---|---|---|---|
| 2021 | 238 / 62 / 89 / 67 / 136 / 159 | 163 / 135 / 135 | 353 / 232 / 263 |
| 2022 | 263 / 66 / 102 / 74 / 148 / 196 | 166 / 134 / 141 | 360 / 226 / 285 |
| 2023 | 240 / 63 / 114 / 89 / 138 / 186 | 138 / 117 / 122 | 318 / 203 / 258 |
| 2024 | 278 / 62 / 146 / 122 / 168 / 215 | 232 / 173 / 185 | 374 / 243 / 294 |

### Field lineage

| Gold field | Bronze origin and transform disposition |
|---|---|
| `year` | Pinned workbook edition minus one, `FileSpec.year` (lines 218–221). No source-year column is discarded. |
| `county_fips` | Source ZIP -> 2020 ZCTA, or the selected HRSA crosswalk edition -> ZCTA's county with most 2020 residents, through `place_listings` (lines 941–995). Every listing receives one county. |
| `tract_geoid` | Explicit NULL constant required by the health key shape; no facility tract information exists in these workbooks. |
| `directory` | Workbook SU/MH identity through `DIRECTORY_MAP`; synthetic `all` aggregates matched facility IDs. |
| `service` | Exact token membership of the five pinned codes, using each workbook's reference sheet; synthetic `all` counts every unit. |
| `num_facilities` | Distinct listing IDs per original directory, or matched facility IDs in the union, by place/year/service. The scaffold adds zero only when no source unit belongs to a cell. |

Names, program names, addresses and suite lines are identity attributes used during matching, not fact columns. City and business phones do not feed the production metric. Business phone agreement was inspected independently as corroborating alias evidence. Other service codes are deliberately outside this topic's five-service selection.

## Reconciliation Checks

- Artifact freshness: PASS — all 178 analyzed bronze data files across the four directories match checksums; no unanalyzed files. Transform, shared helper, manifest and validation timing is coherent.
- Contract freshness: PASS — current columns, authored enums, quality declarations, years and layout agree; no `_metadata.json` dependency.
- Year coverage: PASS — exactly survey years 2021–2024, with both directories in every year; 2023 edition capitalization is handled correctly.
- Row preservation: FAIL only for combined-directory identity semantics — all 1,718 GA listing rows survive, but two 2021 facilities contribute twice to the union.
- Column coverage: PASS — every field classified as a fact key, metric or categorical has the lineage above; name/address/contact exclusions are appropriate.
- Recode accuracy: FAIL for the two omitted facility aliases in Fix 1; directory and service code recodes pass exhaustively.
- Asian-family demographic recodes (§5b): N/A — no demographic field or race metrics.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual parquet order verified on all files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — six lean fact columns only; geography GEOID is the authorized FK, not a redundant label/crosswalk field.
- Canonical column vocabulary (§16): PASS — `num_facilities` and geography/category fields follow the vocabulary; education-specific names do not apply.
- Shared categorical utilities applied (§10a): N/A — neither grade nor academic subject exists.
- Tidy long format (§9): PASS — directory and service are rows, not metric-column families.
- FK keys present in dimension tables (§13): PASS — all populated county keys resolve; no school/district/demographic FK applies; tract keys are structurally NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS structurally — both categorical totals, non-additivity, natural-key grain, default detail and FK targets are explicit. Fix 1 concerns returned metric accuracy.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL only for the union double count. Types, nonnegative counts, suppression handling, geography nulling, export layout, manifest stats and validation hooks conform. Nothing is suppressed in the listing sources; zeros are counts of absent listings.

## Spot Checks

Excel row numbers below include the header as row 1.

### Check 1: Earliest edition and an existing manual spelling pin

- Bronze: `data/bronze/health/samhsa/treatment_facilities/National_Directory_SA_Facilities_2022.xlsx`, `Facilities List` row 3028: Floyd Behavioral Health, `306 Shorter Avenue`, ZIP `30165`, codes BU, NU and MD. The MH listing adds `NW` to the same street.
- Transform path: `MANUAL_PAIRS[2021]` lines 339–343; `listing_rows`, `place_listings`, and `match_directories`.
- Gold: `year=2021/counties.parquet`, county `13115` (Floyd), substance-use/all = 3, reconstructed from Floyd Behavioral Health, Highland Health Rivers/SAIOP, and New Horizons Treatment Center. Floyd Behavioral Health contributes one listing with the three service flags; the manual pin joins its two directory identities for the union.
- Result: MATCH — preserved source listing, correctly matched spelling variant, and directly recomputed county total.

### Check 2: Capitalized-header era and a crosswalk-only ZIP

- Bronze: `data/bronze/health/samhsa/treatment_facilities/national-directory-mh-facilities-2023.xlsx`, row 2155: Pineland BHDD / Johns Place Crisis Stabilization, `4 West Altman Street`, ZIP `30459`; MD present, TELE absent.
- Transform path: header lowercasing in `_read_sheet` (lines 602–617); `resolve_zcta` via `place_listings`; service-token flags in `listing_rows`.
- Gold: `year=2022/counties.parquet`, county `13031` (Bulloch), mental-health/all = 4. The four source listings are Bulloch MH Day Services, Charlie Norwood VAMC/Statesboro CBOC, Pineland Area MH/MR/SA CSB/Bulloch Counseling Center, and Johns Place. HRSA 2022 maps `30459 -> 30458`, whose largest county is Bulloch. Johns Place adds one to all and Medicaid, none to telehealth.
- Result: MATCH — all four memberships accounted for; no loss from a ZIP absent from the ZCTA set.

### Check 3: Latest edition and PO-box placement

- Bronze: `data/bronze/health/samhsa/treatment_facilities/2025_SU_Facilities_for_All_City_All.xlsx`, row 3223: Extension Inc / Womens Campus, `P.O. Box 793`, ZIP `30061`; BU and NU present, OTP/MD/TELE absent.
- Transform path: `place_listings` selects HRSA edition 2024 for survey 2024; crosswalk placement pin checks `30061 -> 30060 -> 13067`.
- Gold: `year=2024/counties.parquet`, county `13067` (Cobb), substance-use/all = 17, equal to the independently enumerated 17 source listings assigned there. Womens Campus contributes one to all, buprenorphine and naltrexone; its Mens Campus listing is a separate source program and remains separate.
- Result: MATCH — documented PO-box assignment preserves the listing and its distinct program identity.

### Check 4: Aggregated union and logical OR across service disagreements

- Bronze: all 2025-edition GA rows: SU 278, MH 232, with 136 cross-directory pairs under the current rule. Separately, the 2022-edition Anchor Hospital / Behavioral Health System listings share `5454 Yorktowne Drive`, ZIP `30349`; SU row 2862 has TELE, MH row 2050 does not.
- Transform path: `match_directories` (lines 1042–1133), `_expand` (lines 1141–1168): paired service flags use logical OR before membership expansion.
- Gold: 2024 state directory/all, service/all = `278 + 232 - 136 = 374`. For 2021 Fulton (`13121`), the union is `26 SU + 19 MH - 5 pairs = 40`; union telehealth = 29. Anchor contributes one union facility and one union telehealth membership, preserving the SU report despite MH's absent flag.
- Result: MATCH — concrete collapsed-row arithmetic and OR behavior verified, independently of the missing aliases elsewhere.

### Check 5: Intentional non-Georgia exclusion

- Bronze: `2025_SU_Facilities_for_All_City_All.xlsx`, first data row: Shelby County Treatment Center, state `AL`, ZIP `35007`.
- Transform path: `read_workbook` filters `state == 'GA'` and records `facility_not_in_georgia` (lines 654–678).
- Gold: this source listing contributes no Georgia observation. That file removes 13,182 national listings and retains 278 GA listings.
- Result: MATCH — explicitly out of scope, accounted for rather than silently lost.

### Check 6: Missed same-facility aliases and corrected aggregation

- Bronze: 2022-edition SU/MH rows 3058/2189 (Heritage Foundation / Heritage Foundation Inc) and 3072/2200 (the Toombs Pineland clinic). Full identities and source paths are in Fix 1.
- Transform path: exact compact-name matching leaves IDs `2021-SU-208` / `2021-MH-145` separate for Heritage, and `2021-SU-222` / `2021-MH-156` separate for Pineland. Neither pair is in `MANUAL_PAIRS`.
- Gold: Thomas county union all/Medicaid = 5/5; Toombs county = 4/3; Georgia union = 353/232. An in-memory counterfactual adding only these two exact pins produces 50 pairs, `238 + 163 - 50 = 351` union facilities, and 230 Medicaid facilities. County corrections are Thomas 4/4 and Toombs 3/2. Telehealth remains unchanged because each newly paired facility has TELE on only one of its listings.
- Result: MISMATCH — the implemented computation is reproducible, but these union memberships double-count the same clinics.

## Needs Follow-up

- Other same-address candidates require identity judgment; they are not additional confirmed fixes. For example, Advantage Behavioral Health Systems' Women Services and Youth Services have different program names and must not be merged merely for sharing `250 Bray Street`. Hope Harbor Wellness, Hooked on Hope and West Georgia Wellness Center have different suite/program identities. Retain source granularity unless a specific same-facility identity is established. Two matched ICan Think Positive rows differ only as `Building C` versus `Suite C`; no distinct-program evidence was found. Three 2024 pairs have withheld streets but matching provider, program and ZIP; that limitation remains inherent without facility IDs.
- The leading limitation says the 2024 MH increase is a listing change, not real growth. Bronze proves increased directory membership (8,319 to 14,103 nationally, 138 to 232 in GA), but does not by itself establish how much reflects coverage versus real openings. Confirm that causal assertion with SAMHSA or keep its interpretation qualified.

## Required Fixes

### Fix 1: Pair the two remaining identifiable 2021 clinic aliases

- **Severity**: HIGH
- **Issue**: The combined directory double-counts Heritage Foundation/Sycamore Centre and Pineland's Toombs Counseling Center in survey 2021. Both are same-clinic provider/program naming variants, comparable to aliases already pinned in the transform. Their two original directory listings should remain, but each pair must contribute one facility to `directory = 'all'`. Both listings in each pair accept Medicaid, so that union service is also overstated.
- **Evidence**: Bronze `data/bronze/health/samhsa/treatment_facilities/National_Directory_SA_Facilities_2022.xlsx`, `Facilities List` row 3058 is `('Heritage Foundation', 'Sycamore Centre', '14382 U.S. Highway 19 South', '31757')`; `National_Directory_MH_Facilities_2022.xlsx` row 2189 is `('Heritage Foundation Inc', NULL, '14382 U.S. Highway 19 South', '31757')`. Provider name differs only by `Inc`, the MH program is missing, and street, ZIP and business phone match. SU row 3072 is `('Pineland BHDD', 'Toombs Counseling Center', '204 Durden Street', '30474')`; MH row 2200 is `('Pineland Area MH/DD/AD/CSB ', 'Toombs Csl Ctr Outpatient Clinic', '204 Durden Street', '30474')`. These name the same Toombs counseling clinic using expanded agency and abbreviated center names; street, ZIP and business phone also match. Current matching gives all four distinct facility IDs. In `data/gold/health/treatment_facilities/year=2021/counties.parquet`, directory `all` has Thomas (`13275`) service `all`/`accepts_medicaid` = 5/5 instead of 4/4, and Toombs (`13279`) = 4/3 instead of 3/2. `year=2021/states.parquet` has 353/232 instead of 351/230. Adding only these two exact pins in memory confirmed the state corrections, leaving every original-directory count and the union's opioid/telehealth counts unchanged.
- **Location**: `src/etl/health/samhsa/treatment_facilities/transform.py:337-395` (`MANUAL_PAIRS`), consumed at lines 1057–1071; the uncorrected IDs are counted by `_expand` at lines 1153–1160.
- **Suggested fix**: Add the two exact bronze identity pairs above to `MANUAL_PAIRS[2021]`, with their same-clinic evidence, using the existing fail-closed one-to-one manual pairing path. Keep other programs separate; do not introduce a broad address-only merge. Re-run the transform to regenerate gold, manifest and contract, and require state 2021 union all = 351 and Medicaid = 230, Thomas union all/Medicaid = 4/4, and Toombs = 3/2. Existing directory totals must stay SU 238 and MH 163.

## Notes

- No early-stop condition triggered; all files, years, service recodes and 9,600 current gold cells were checked.
- The geographic lookup was rebuilt in memory using current bronze. Its block-to-ZCTA checks passed: 232,717 blocks, 230,701 placed in ZCTAs, 2,016 outside holding 17 residents; ZCTA populations and areas reconcile to the published reference files. All ten non-ZCTA listings resolve to the three documented HRSA assignments, with zero unresolved listings.
- Current computed gold has 1,526 / 1,425 / 1,476 / 1,363 zero cells by year. Each is supported by an empty source membership under the documented placement/counting rule, rather than a missing-input fill.
- Review calculations did not call export, contract emission, manifest write or validation-report write. Counterfactual alias additions changed only Python objects in memory. The only repository file written by this audit is this report; pre-existing edits were left intact.
- A passing generic validator does not override Fix 1: its union bounds permit both the current and corrected totals, and both versions still sum correctly across counties.
