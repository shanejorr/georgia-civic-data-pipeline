# Data Review: health_center_patients

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 11,680 gold observations match an independent patient-cell recomputation across all 35 ZIP-bearing workbooks; no required transformation fixes were found.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the shared ZIP allocation and crosswalk inputs.
- Artifact freshness: FRESH — all 210 source-file checksums across four bronze directories match their profiling reports, with no unanalyzed files. Manifest generated 2026-10-30T15:51:14.950613+00:00; passing validation timestamp 2026-10-30T15:51:15.066509+00:00. Transform and allocation helper predate both.
- Coverage: 2005–2025, 159 counties and Georgia; insurance is total-only through 2012 and five values from 2013. All 42 Parquet files were read.
- Independence: prior Claude and Codex review reports were not read. Patient filtering, source-cell interpretation, accumulation, rounding, and statewide sums were recomputed separately in memory without calling the topic pipeline or its allocation/cube functions.
- No transform, contract, bronze, gold, validation, or documentation files were changed. Only this report was written.

## Files Reviewed

- Transform: `src/etl/health/hrsa/health_center_patients/transform.py` (1,729 lines).
- Contract: `contracts/health/health_center_patients.odcs.yaml`.
- Bronze workbooks: `data/bronze/health/hrsa/health_center_patients/H80-2000.xlsx` through `H80-2025.xlsx`, and `LAL-2012.xlsx` through `LAL-2025.xlsx`. Inspected sheet inventories for all 40; read every ZIP and awardee-information sheet in the 35 ZIP-bearing workbooks.
- Allocation inputs: all four files under `data/bronze/census/reference/zcta/`; the 159 block population JSON files and `tl_2020_13_tabblock20.zip` under `data/bronze/census/reference/blocks/`; all five `ZIPCodetoZCTACrosswalk{2021..2025}UDS.xlsx` workbooks under `data/bronze/health/reference/hrsa_zip_zcta_crosswalk/`.
- Additional source checks: 2011 and 2012 Table3A, 2019 and 2020 Table5 headers, 2020 UIIDInfo; 2005 ZIP-sheet empty-row verification using openpyxl.
- Gold: `data/gold/health/health_center_patients/year={2005..2025}/{counties,states}.parquet`, 42 files.
- Manifest: `data/gold/health/health_center_patients/_transform_manifest.json`.
- Validation report: `data/gold/health/health_center_patients/_validation.json`.
- Supporting code: `src/etl/health/_zip_county.py`, `src/etl/health/hrsa/_shortage.py` block population reader, manifest and row-accounting utilities, schema-hash emitter, counties dimension.
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, root and ETL/domain instructions, the four bronze structure reports, source catalog C6.2, data-cleaning standards and checklist, and bronze/transform/review/fix/full-pipeline workflow instructions.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year:Int32, county_fips:String, tract_geoid:String, insurance:String, num_patients:Int64`, in contract order.
- Column roles and grain: PASS — year, county/tract FKs, insurance categorical, and one count metric; natural grain is `year, county_fips, tract_geoid, insurance`. No duplicated gold grain tuples.
- Metric units and derived quality checks: PASS — `num_patients` is the sole key metric with `unit: count`; non-negative guard is appropriate. No rates, scales, or metric components are invented.
- Categorical enums: PASS — exactly `all, uninsured, medicaid_chip_other_public, medicare, private`; all observed gold values match the enum and manifest. Coverage metadata correctly limits insurance detail to 2013–2025.
- Detail levels and layout metadata: PASS — counties default; states also available; year partitioning, local/S3 server globs, path template and 2005–2025 year range match disk.
- Foreign-key descriptors: PASS — county_fips targets global counties; tract_geoid targets global tracts and is always NULL. All 159 populated county keys resolve.
- Schema hash/version consistency: PASS — version 1.0.0; independently recomputed emitter hash `aa1b7dce478589b0434c3e9c4a34c3fc7402399106b52cc77ad6de8fcfc52cbe` matches the contract.
- Null semantics: PASS — `zero_is_real: false`, `suppressed_to_null: false`, and the metric description accurately disclose that this is an aggregate of published numeric cells, with suppressed/unplaceable cells excluded and empty aggregate cells represented by zero. The source suppression markers are not imputed as patient counts.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation follows manifest generation; `passed: true`, 22 passes, zero failures and zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all pass, including schema comparison across 42 files, grain uniqueness, all nine quality SQL checks, both FK descriptors, geography nulling and canonical vocabulary.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage (cross-column invariants authored): PASS — six authored checks enforce county sums equal the state row, insurance components within all plus rounding slack, the complete county/state/insurance cube, non-null counts, always-null tracts, and the first permissible year. Three derived checks cover non-empty data, insurance vocabulary and count bounds.
- Source-level safeguards also check insurance partitions, awardee matching, patient allocation conservation, and bronze-report pins; no equality between incomplete insurance totals and all is falsely required.

## Manifest Verification

- Files processed coverage: PASS — 81 entries: 70 ZIP/information sheets, six Census/reference entries (159 block JSON files represented by their grouped pattern), and five crosswalk editions. Auxiliary Table3A and virtual-visit checks are documented in notes. The five pre-2005 workbooks are explicitly listed as lacking ZIP sheets.
- Categorical and recode coverage: PASS — all nine distinct source metric-column names and all six source ZIP-type labels match actual workbooks. Both manifest mappings have `unmapped_count: 0`.
- Row-count reconciliation: PASS — actual gold count 11,680 equals manifest total; all 21 per-year gold counts match. Actual ZIP-sheet reads total 1,854,929 rows. Detailed accounting below explains the substantial aggregation.
- Metric stats sanity: PASS — independently recomputed every year's non-null/null counts, min, max and mean; no discrepancies. Overall count range is 0–741,197 with no metric NULLs.
- Read loss: PASS — the only event is H80-2005's single completely empty Excel row 2. Openpyxl confirms 71,107 declared data rows, 71,106 non-empty rows, and precisely that one empty row. Its manifest note acknowledges the reader's omission.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every workbook has a disposition. H80-2000 through H80-2004 have no ZIP sheet and generate no county data. All later H80 and every LAL workbook contribute through the appropriate era.
- Filter accounting: PASS — 1,769,375 non-Georgia ZIP rows, 41,432 non-Georgia awardee summary rows, and 1,028 Georgia summary rows do not contribute to allocation. No ZIP row has an invalid normalized ZIP. Exactly 43,094 Georgia ZIP rows remain across years.
- Join accounting: PASS — all 35 awardee-information keys are unique within each file, with zero unmatched ZIP-sheet awardee IDs; left joins preserve every ZIP row. Program/year namespaces remain distinct before intentional H80/LAL summation.
- Crosswalk join: PASS — each usable edition has 199 unique non-ZCTA Georgia ZIP mappings; year/ZIP resolution is many-to-one and preserves source rows. The 2021 edition is checked but excluded because of its incompatible 2010 ZCTA vintage; 2022 supplies earlier years.
- Allocation join: PASS — regenerated 1,330 unique positive-share/fallback ZCTA-county pairs over 752 ZCTAs. Repeated counties across a ZCTA are intended splits. The underlying 1,333 geographic pairs include three zero-population county parts legitimately excluded from positive shares. All placeable numeric cells match; unmapped cells are counted before the inner join.
- Helper cardinality and geography checks: PASS — 232,717 unique blocks; 230,701 assigned once to a ZCTA, 2,016 outside holding 17 residents. Block population matches TIGER POP20; ZCTA populations match Georgia DHC parts, and county/ZCTA areas match the relationship file. National DHC supplies 33,774 unique denominators. All non-border shares sum to one; the three border ZCTAs retain their actual Georgia shares.
- Other joins: PASS — 2011 H80 and 2012 H80/LAL Table3A comparisons are one-to-one with 1,128, 1,198 and 93 matched awardees respectively, zero missing or out-of-bound totals. One 2011 code-header row is excluded. H80/LAL name/address joins only identify overlap in notes and never feed patient counts. Accounting joins and cube joins use unique grouped keys.
- Deduplication accounting: PASS — final county/state aggregation is unique before the documented deduplication no-op. H80-2008 has seven repeated awardee/ZIP groups (14 rows), all awardee 968 in South Carolina ZIPs 29801/29802/29803/29805/29809/29829/29841. All are filtered out; none affects a Georgia observation. No other raw workbook has repeated raw awardee/ZIP/type keys.
- Aggregation/unpivot accounting: PASS — pre-2013 each retained ZIP contributes one cell; later each contributes five independently interpreted insurance cells. Only numeric, placeable cells generate weighted county fragments. Values are summed before rounding, then expanded to the 159-county cube; Georgia is the sum of the rounded county rows. No unaccounted gold row or value remains.

### Source-row ledger

Each H80/LAL entry is a separate workbook's actual ZIP-sheet row count. GA ZIP H80/LAL are retained source rows before unpivot. Summary rows are Georgia awardees' Other/Unknown rows, accounted for but unplaced. All other source rows are excluded by geography or summary type.

| Year | H80 source rows | LAL source rows | GA ZIP H80 | GA ZIP LAL | GA summary rows | Gold county/state rows |
|---|---:|---:|---:|---:|---:|---:|
| 2005 | 71,106 | 0 | 1,769 | 0 | 0 | 159/1 |
| 2006 | 74,202 | 0 | 1,758 | 0 | 0 | 159/1 |
| 2007 | 76,166 | 0 | 1,829 | 0 | 0 | 159/1 |
| 2008 | 70,797 | 0 | 1,582 | 0 | 0 | 159/1 |
| 2009 | 74,467 | 0 | 1,697 | 0 | 0 | 159/1 |
| 2010 | 70,975 | 0 | 1,641 | 0 | 0 | 159/1 |
| 2011 | 75,129 | 0 | 1,661 | 0 | 54 | 159/1 |
| 2012 | 82,599 | 5,896 | 2,152 | 25 | 60 | 159/1 |
| 2013 | 79,572 | 6,191 | 1,783 | 38 | 62 | 795/5 |
| 2014 | 81,718 | 4,076 | 1,939 | 17 | 66 | 795/5 |
| 2015 | 87,043 | 2,915 | 1,988 | 0 | 70 | 795/5 |
| 2016 | 90,130 | 3,066 | 2,245 | 2 | 70 | 795/5 |
| 2017 | 88,955 | 2,828 | 2,259 | 4 | 70 | 795/5 |
| 2018 | 89,830 | 3,766 | 2,298 | 0 | 70 | 795/5 |
| 2019 | 92,694 | 3,229 | 2,244 | 15 | 72 | 795/5 |
| 2020 | 91,862 | 3,601 | 2,397 | 17 | 72 | 795/5 |
| 2021 | 95,328 | 5,218 | 2,234 | 23 | 72 | 795/5 |
| 2022 | 97,142 | 5,471 | 2,346 | 21 | 72 | 795/5 |
| 2023 | 97,155 | 6,408 | 2,330 | 25 | 72 | 795/5 |
| 2024 | 97,785 | 8,407 | 2,333 | 26 | 72 | 795/5 |
| 2025 | 99,299 | 9,903 | 2,353 | 43 | 74 | 795/5 |

The generic manifest's `filtered = bronze - gold` is an arithmetic net change, not a literal count of discarded patient observations: these source rows collapse into geographic sums. Its explicit filter counts and per-year notes distinguish that aggregation from the actual filters above.

### Cell and allocation ledger

The following counts were obtained while independently iterating the actual source cells. “Numeric unplaced” counts cells, including published zero cells, whereas “unplaced patients” is the all-insurance numeric headcount excluded for lack of a geographic mapping.

| Year | GA ZIP cells | Numeric | Non-numeric | Numeric unplaced | County fragments | Unplaced patients (all) |
|---|---:|---:|---:|---:|---:|---:|
| 2005 | 1,769 | 781 | 988 | 3 | 1,399 | 70 |
| 2006 | 1,758 | 831 | 927 | 1 | 1,481 | 950 |
| 2007 | 1,829 | 908 | 921 | 0 | 1,620 | 0 |
| 2008 | 1,582 | 1,580 | 2 | 12 | 2,776 | 61 |
| 2009 | 1,697 | 1,067 | 630 | 1 | 1,936 | 369 |
| 2010 | 1,641 | 1,118 | 523 | 0 | 2,018 | 0 |
| 2011 | 1,661 | 1,190 | 471 | 0 | 2,133 | 0 |
| 2012 | 2,177 | 1,287 | 890 | 1 | 2,312 | 1,642 |
| 2013 | 9,105 | 4,846 | 4,259 | 19 | 8,648 | 31 |
| 2014 | 9,780 | 5,319 | 4,461 | 28 | 9,517 | 18 |
| 2015 | 9,940 | 5,244 | 4,696 | 30 | 9,314 | 58 |
| 2016 | 11,235 | 5,748 | 5,487 | 19 | 10,369 | 0 |
| 2017 | 11,315 | 5,985 | 5,330 | 5 | 10,805 | 0 |
| 2018 | 11,490 | 6,737 | 4,753 | 12 | 12,246 | 37 |
| 2019 | 11,295 | 6,858 | 4,437 | 10 | 12,434 | 27 |
| 2020 | 12,070 | 6,269 | 5,801 | 0 | 11,452 | 0 |
| 2021 | 11,285 | 6,487 | 4,798 | 3 | 11,762 | 0 |
| 2022 | 11,835 | 6,783 | 5,052 | 8 | 12,274 | 247 |
| 2023 | 11,775 | 6,926 | 4,849 | 9 | 12,544 | 0 |
| 2024 | 11,795 | 6,639 | 5,156 | 7 | 12,072 | 99 |
| 2025 | 11,980 | 6,838 | 5,142 | 0 | 12,457 | 0 |

For every year and insurance, the independent accumulation matches the corresponding gold cells. As an additional conservation example, 2025 all has 741,228 numeric Georgia-ZIP patients = 741,195.6098938676 unrounded allocated + 32.3901061323 out-of-state share + 0 unplaced. Summing rounded counties gives the published 741,197.

2025 categorical/status accounting from actual source cells, matching manifest notes:

| Insurance | Numeric cells | Suppressed cells | No-entry cells |
|---|---:|---:|---:|
| all | 1,970 | 426 | 0 |
| medicaid_chip_other_public | 1,172 | 1,122 | 102 |
| medicare | 1,073 | 1,195 | 128 |
| private | 1,331 | 981 | 84 |
| uninsured | 1,292 | 1,096 | 8 |

The four published insurance state counts are 175,567 uninsured + 184,973 Medicaid/CHIP/other public + 92,418 Medicare + 265,937 private = 718,895, or 96.9911% of all (741,197). No residual category or suppressed cell is reconstructed.

## Reconciliation Checks

- Artifact freshness: PASS — 40 UDS, four ZCTA, 161 block-reference and five crosswalk file checksums match; validation follows manifest and current code.
- Contract freshness: PASS — schema, hash, coverage, descriptions and layout agree with current output and declaration; no legacy metadata dependency.
- Year coverage: PASS — exactly 2005–2025; no invented 2000–2004 county figures.
- Row preservation: PASS — all 11,680 expected natural keys exist exactly once, zero extra keys, zero count mismatches.
- Column coverage: PASS — every fact key/metric/categorical in the bronze classification has lineage below. Optional program is intentionally summed.
- Recode accuracy: PASS — exact era-specific header mapping, strict ZIP-type recoding and ZIP normalization; no unknown/other fallback masks source values.
- Asian-family demographic recodes (§5b): N/A — no demographic axis in the ZIP source family or gold.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recodes.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — year, county_fips, tract_geoid, insurance, num_patients.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no awardee IDs, source ZIPs, names, addresses, program labels or internal helper fields reach gold.
- Canonical column vocabulary (§16): PASS — num_patients is a count; insurance is the sole categorical; education-specific names do not apply.
- Shared categorical utilities applied (§10a): N/A — no grade_level or subject.
- Tidy long format (§9): PASS — insurance values are rows, not metric columns; years are partitioned rows.
- FK keys present in dimension tables (§13): PASS — all 159 county keys resolve; tracts always NULL; school/demographic FKs do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — insurance totals/detail and their year coverage are correctly declared; county join and geography NULL semantics are coherent.
- Standards compliance (catch-all for §1–§16): PASS — one patient measure family, correct types and calendar-year semantics, explicit allocation/rounding/suppression limits, and final-frame manifest statistics. The marker-preserving custom reader has an actual declared-row/non-empty-row check instead of silently losing suppression status.

### Field lineage

| Gold field | Source and transformation | Audit result |
|---|---|---|
| year | Workbook filename; ReportingYear checked when present | All 21 reporting years retained |
| county_fips | Normalized patient ZIP -> itself as 2020 ZCTA, or HRSA ZIP-to-ZCTA assignment -> county population shares | Every published county count recomputed; IDs remain five-digit strings |
| tract_geoid | Documented health-domain structural NULL | NULL in all 11,680 rows |
| insurance | gz_lngUsers / NumberofUsers / NumberofPatients / TotalNumberofPatients -> all; None_UninsuredPatients -> uninsured; Medicaid_CHIP_OtherPublicPatients -> medicaid_chip_other_public; MedicarePatients -> medicare; PrivateInsurancePatients / PrivatePatients -> private | All nine source aliases and all five gold values verified |
| num_patients | Digit-only source cells -> numeric count -> county share -> county/year/insurance sum -> whole-count rounding; state sums published counties | Zero mismatches across 11,680 observations |

ZIP-type labels `Other ZIP Codes`, `Other Zip Codes`, `Others` map to unplaceable Other rows; `Unknown Residence`, `Unknown` to unplaceable Unknown rows; `ZipCode` to allocation candidates. Awardee and grant IDs are intermediate join keys, not gold columns. The remaining UDS sheets measure separate events at awardee grain and are correctly excluded. The block-reference school district assignment archive `BlockAssign_ST13_GA.zip` is unrelated to ZIP allocation and intentionally unused.

## Spot Checks

### Check 1: Earliest era and cross-state allocation

- Bronze: `data/bronze/health/hrsa/health_center_patients/H80-2005.xlsx:tblGranteeZipCodes`, awardee 1498, ZIP 36855, gz_lngUsers 47.
- Transform path: `transform.py:649` source mapping, `:884` patient-ZIP filter, `:968` allocation, `:1146` cube.
- Gold: Georgia's Troup share is 13 / 1,384; this cell contributes 47 × 13 / 1,384 = 0.4414739884 to county 13285. Independently summing all county contributions gives 150.2205255271 -> 150, matching `year=2005/counties.parquet`, insurance all.
- Result: MATCH — a valid Alabama-border ZIP is split rather than discarded or counted wholly in Georgia.

### Check 2: Users-era 2011

- Bronze: `H80-2011.xlsx:GranteeZipCodes`, BHCMISID 040390, ZIP 30506, NumberofUsers 173.
- Transform path: `transform.py:649`, `:733`, `:968`, `:1146`.
- Gold: county 13117 receives 173 × 12,849 / 45,215 = 49.1623797412 from this source row. Its full independent sum is 5,950.5867034276 -> 5,951, matching 2011 all.
- Result: MATCH — “users” is preserved in the total lane. Separately, awardee 010030 has numeric ZIP total 23,445 plus eight suppressed cells; Table3A total 23,542 lies inside 23,453–23,565.

### Check 3: 2012 total-only era and unplaced ZIP

- Bronze: `H80-2012.xlsx:HealthCenterZipCodes`, 040390 / 30044 / NumberofPatients 26; also 044310 / 31251 / 1,642.
- Transform path: `transform.py:649`, `:968`, `:1096`.
- Gold: 30044 contributes 26 to Gwinnett (13135); full county recomputation 12,149.8709040292 -> 12,150 matches 2012 all. ZIP 31251 has no ZCTA/crosswalk placement; exactly 1,642 patients are excluded and recorded in manifest notes, with no invented county allocation.
- Result: MATCH — total-only mapping and explicit negative/disposition trace.

### Check 4: Initial insurance era, PrivateInsurancePatients

- Bronze: `H80-2013.xlsx:HealthCenterZipCodes`, 040390 / 30011, total 398 and PrivateInsurancePatients 25.
- Transform path: era d1 at `transform.py:249` and `zip_sheet:649`, `to_cells:952`, `allocate_cells:968`.
- Gold: 398 × 11,450 / 18,827 = 242.0513092898 allocated toward county 13013 all; full county sum 3,618.2185048283 -> 3,618 matches. The private cell follows the same shares in insurance private; exhaustive recomputation also matched that lane and every other insurance cell.
- Result: MATCH — the old private column is retained and renamed correctly.

### Check 5: Spaced-header era

- Bronze: `H80-2015.xlsx:HealthCenterZipCodes`, 040380 / 39819, Total Number of Patients 16 and Private Patients --.
- Transform path: header-space removal in `transform.py:569`, era d2 in `zip_sheet:649`, status handling `:606`, allocation `:968`.
- Gold: ZIP 39819 lies wholly in county 13087; the source total contributes 16. Full county all sum 2,724.0735004818 -> 2,724 matches. The private marker supplies no numeric contribution.
- Result: MATCH — header harmonization preserves the numeric total and excludes the suppressed split.

### Check 6: 2020 lost-leading-zero filter

- Bronze: `H80-2020.xlsx:HealthCenterZipCodes`, BHCMISID 010130 / raw ZIP 3101 / total 126; awardee 010760 has the same raw ZIP and total 584.
- Transform path: ZIP normalization in `transform.py:649` and `year_rows:884`, using `_zip_county.normalize_zip`.
- Gold: both normalize to New Hampshire ZIP 03101 and contribute nothing to any Georgia county or state row. Exhaustive recomputation with this exclusion matches every 2020 gold observation.
- Result: MATCH — two concrete exclusions, not false Georgia patients.

### Check 7: Current-era suppression

- Bronze: `H80-2025.xlsx:HealthCenterZipCodes`, 046900 / 30519, total 22; uninsured --, Medicaid/CHIP/public --, Medicare 0, private --.
- Transform path: `transform.py:606`, `:952`, `:968`.
- Gold: total 22 contributes through ZIP shares; Medicare contributes a published zero; suppressed insurance cells contribute no invented count. All resulting 2025 county/insurance totals match the separate recomputation.
- Result: MATCH — a visible total does not disclose the suppressed insurance cells.

### Check 8: New non-ZCTA crosswalk path

- Bronze: `H80-2025.xlsx:HealthCenterZipCodes`, 040400 / ZIP 30069 / total 208 / private 118; 2025 HRSA crosswalk maps 30069 to 30060.
- Transform path: `transform.py:968`, calling `_zip_county.resolve_zcta`; group/round in `:1146`.
- Gold: 30060 is wholly in Cobb (13067), so the total contributes 208 and private contributes 118. Full county all sum 7,353.7679744361 -> 7,354 matches gold. A second checked example, 040390 / 30647 / total 23, maps to 30633 and splits among three counties; Banks receives 0.1901044656 and its full total rounds to 2,175, matching gold.
- Result: MATCH — the newly included non-ZCTA patients have a source-backed allocation.

### Check 9: Concrete collapsed-row formula, Miller County 2025

- Bronze: H80 and LAL 2025 ZIP sheets; 15 numeric source rows contribute to county 13201 all. Grouping those source cells by ZIP gives 39837 = 969 patients, 39823 = 3,071, 39841 = 90, 39845 = 3,517, 39859 = 472.
- Transform path: `transform.py:968` sums unrounded county fragments; `:1146` rounds once per county and then sums state rows.
- Gold: applying each ZIP's actual Miller share gives contributions 872.494570749915 + 45.3001248156133 + 7.905405405405406 + 197.92092632589393 + 11.092382495948137 = 1,134.713409792776. Rounded once, this is 1,135, exactly `year=2025/counties.parquet`, county_fips 13201, insurance all. One component is LAL awardee 04E01321 / 39837 / 711 × 0.9004071937563624 = 640.1895147607736.
- Result: MATCH — a full collapsed-row recomputation across both programs, with rounding applied after aggregation.

## Needs Follow-up

- The 2008 workbook contains source anomalies for awardee 968: duplicate South Carolina ZIP rows and two empty Georgia-ZIP totals (30907/30909). Its five numeric Georgia ZIP rows sum to 328 patients and are preserved. The transform docstring also flags its ZIP/Table3A inconsistency. This audit cannot identify a defensible replacement for any individual published Georgia cell; it is a source issue, not a proven transformation defect.
- Persistent domain instructions still say the HRSA ZIP-to-ZCTA crosswalk is unused, whereas the current transform, new crosswalk bronze report (explicitly recording Shane's 2026-10-30 decision), topic-status dependencies, contract and gold all use it. The health source catalog also carries the earlier 2025 state count 739,437. Refresh those descriptions outside this report-only audit; the current 741,197 is independently verified.

## Notes

- PASS concerns faithful execution of the documented allocation. These are county estimates from ZIP geography, not directly observed county headcounts or unique people across centers. Suppression omissions, older-year use of 2020 geography and the 2022 crosswalk, H80/LAL overlap in 2012–2013, and county rounding remain disclosed limitations.
- The allocation helper was executed read-only to regenerate and check geographic shares against actual Census and HRSA inputs. The independent patient accumulator reused that checked share table; this was not an independent polygon reconstruction or verification of the upstream ZIP-point locations.
- The unused 2021 crosswalk was inspected and checked, not silently skipped: 21 assignments contradict 2020 ZCTAs and five map outside Georgia's 2020 set. All four usable editions have the same 199 non-ZCTA assignments.
- Table3A comparison independently matched all 2,419 relevant awardee-year records in 2011–2012 with no cardinality or suppression-bound errors. Virtual-visit checks found zero b2 columns in 2019 and 44 in 2020, with UIIDInfo title Virtual Visits (b2).
- Transform SHA-256: `5db727ad759653786c4fb969925793313fbb29721d2a478b4b7dd57170d07d1b`. Shared allocation helper SHA-256: `e9bcdb3dea935c0a3002413d23eb5461b2609f107f890367b29171a226bfc8ac`.
- No source retrieval, approval change, gold regeneration or repair was performed.
