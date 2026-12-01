# Data Review: physicians_by_specialty

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 8,960 gold rows from the actual PDF tables and zipped CSVs found no missing keys, extra keys, incorrect counts, incorrect populations, or rate discrepancies. All source rows have an explained disposition within the transform's declared core-specialty scope.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all seven bronze checksums match the structure report; transform mtime precedes manifest generation; contract and validation are from the same completed run.
- Coverage: eight years, 159 counties in every year, eight specialty values overall, 16 Parquet files, 8,904 county rows and 56 state rows.
- Method: read every county-table PDF using `pdfplumber`/pdfminer independently of the transform's Poppler extraction; read both ZIP members in memory using Python's CSV parser; independently aggregate and compare every gold key and all three metrics. Count and population comparisons were exact; rate tolerance was 1e-10. No transform functions were used to construct expected values.
- Independence: no prior Claude or Codex review was read. Neither the transform nor gold, bronze, contract, or validation artifacts were rewritten.

## Files Reviewed

- Transform: `src/etl/health/workforce/physicians_by_specialty/transform.py` (all 1,695 lines).
- Contract: `contracts/health/physicians_by_specialty.odcs.yaml`.
- Bronze directory: `data/bronze/health/workforce/physicians_by_specialty/`:
  - `2006 Specialty by County Spreadsheet.pdf`, all five pages.
  - `Physicians by County_Specialty2008.pdf`, all five pages.
  - `2013 Rate and Rank Data.pdf`, all three pages.
  - `2015 Rate and Rank Data.pdf`, all three pages.
  - `2017 Physicians Rate and Rank Report.pdf`, all four pages.
  - `Physician Workforce Primary Care Core Specialties 2010.pdf`, inspected to verify its different state/MSA/PCSA content and exclusion.
  - `physician_data.zip`: `physician_data/physician_individual.csv` (39,103 rows) and `physician_data/physician_summary.csv` (477 rows).
- Gold: `data/gold/health/physicians_by_specialty/year={2006,2008,2013,2015,2017,2020,2022,2024}/{counties,states}.parquet`, every row and column.
- Manifest: `data/gold/health/physicians_by_specialty/_transform_manifest.json`.
- Validation report: `data/gold/health/physicians_by_specialty/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet` and `data/gold/_dimensions/tracts.parquet`; corresponding `contracts/_dimensions/{counties,tracts}.odcs.yaml` FK targets.
- Supporting context: root and ETL `CLAUDE.md` instructions; `src/etl/health/CLAUDE.md`; `docs/health-data-sources.md` C2; `docs/contract-creation.md`; `docs/codex-review-contract.md`; cleaning standards/checklist and bronze, transform, review, fix, and pipeline skills; bronze structure/provenance documents; `topic-status.yaml`; workforce downloader; shared PDF reader, bronze reader, crosswalk, transform, metadata, contract, vocabulary, and validation logic relevant to this topic.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year, county_fips, tract_geoid, specialty, num_physicians, num_population, physicians_per_100k`, in that order. Actual types are `Int32, String, String, String, Int64, Int64, Float64`.
- Column roles and grain: PASS — roles are year, county FK, tract FK, categorical, and three metrics. Natural grain is `(year, county_fips, tract_geoid, specialty)`. State rows have both geography keys NULL; county rows have only county FIPS populated. There are no duplicate grain tuples.
- Metric units and derived quality checks: PASS — both counts have `unit: count`, with numerator/denominator components respectively; the sole headline is `physicians_per_100k`, `unit: rate_per_population`. Rates are count / population x 100,000, not proportions. Non-negativity checks and ten authored invariants supplement enum/non-empty checks.
- Categorical enums: PASS — eight specialties match actual gold and manifest destinations. `value_coverage`, missing-year lists, and `total_row_years` match gold. `all` is absent in 2013 and 2015; emergency medicine begins in 2013 and psychiatry in 2017.
- Detail levels and layout metadata: PASS — `counties` default, `states` additional detail; partition column `year`; `health/physicians_by_specialty/year={year}/{detail}.parquet`; local and S3 paths agree with current files. No empty or unexpected Parquet files.
- Foreign-key descriptors: PASS — `county_fips` targets global counties; `tract_geoid` targets global tracts. All 159 populated county keys resolve; no tract keys are populated. County dimension names and FIPS are each unique.
- Schema hash/version consistency: PASS — independently reconstructed hash `a1067a05febc7668ff50c80a0a85b940e756742ea7cdaaf18889d06717e7424b` matches the contract; initial version is `1.0.0`. Authored columns, roles, units, vocabulary, grain, available years, and layout agree.
- Served semantics: PASS — descriptions identify renewal-cycle end years, self-reporting, core-specialty scope, omitted physician attributes, unknown specialties, recomputed rates, source anomalies, and repeated population denominators. The `non_additive` declaration correctly prevents treating population summed across specialties as a population total.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T06:05:53.216335+00:00`; validation timestamp `2026-10-28T06:06:54.758611+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — existing report has 22 passing checks, zero failures and zero warnings, including all required checks. All 15 contract SQL checks were also executed independently in an in-memory DuckDB connection: non-empty returned 8,960; every violation query returned zero.
- Validator warnings explained: N/A — none. All three metrics are populated in every year; actual metric NULL counts are zero.
- §15b quality-check coverage (cross-column invariants authored): PASS — rate/components reconciliation, positive population, one population per place/year, county-to-state reconciliation for both counts, core counts within `all`, 159 counties plus one state row per specialty/year, edition-specific specialty coverage, non-NULL metrics, year floor, and always-NULL tract key are enforced. No missing applicable invariant identified.

## Manifest Verification

- Files processed coverage: PASS — five county PDFs and both ZIP members are recorded. The 2010 profile is explicitly accounted for in `notes.files_not_read`; it is classified outside this county-table series by the bronze profile. ZIP file records use 2024 as the archive's latest year, while `notes.zip_aggregation` and row counts account separately for all three cycles.
- Categorical and recode coverage: PASS — actual source values equal the manifest's 321 county-name spellings and 190 specialty labels (180 ZIP labels plus ten printed PDF labels). Every map entry was checked against its intended destination and independent expected rows; both categoricals have `unmapped_count: 0`. The 321 county spellings resolve to 159 FIPS; the specialties resolve to eight gold values.
- Row-count reconciliation: PASS — manifest `total_gold: 8960` equals the 16 files. Its 39,902 bronze rows comprise 799 PDF table rows plus 39,103 physician-group CSV rows; the 477 population lookup rows are recorded as a processed file without being counted as additional physician observations. The net `total_filtered: 30942` is bronze minus gold, combining CSV aggregation with PDF expansion, not a count of discarded physicians.
- Metric stats sanity: PASS — all 24 metric/year summaries match final Parquet counts, NULL counts, minima, maxima, and means to recorded precision. County counts are non-negative integers; population is positive (minimum 1,387); maximum county rate is 1,062.2329984990 per 100,000, a valid population-scaled rate.
- Read-loss/masking events: PASS — no read-loss or masked-value events. All source counts are non-negative integers. Two inconsistent printed rates are replaced by explicitly described component calculations, preserving their counts and rows.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the following ledger was independently reconstructed. Each PDF contains all 159 distinct counties; printed state rows are checked against county sums and replaced with one derived state row per specialty. ZIP periods cover the same 159 counties exactly.

| Bronze file/member and year | Source observation rows | Specialties served | County gold rows | State gold rows | Gold total |
| --- | ---: | ---: | ---: | ---: | ---: |
| `2006 Specialty by County Spreadsheet.pdf`, 2006 | 160 (159 counties + GEORGIA) | 6 | 954 | 6 | 960 |
| `Physicians by County_Specialty2008.pdf`, 2008 | 160 (159 counties + GEORGIA) | 6 | 954 | 6 | 960 |
| `2013 Rate and Rank Data.pdf`, 2013 | 159 counties | 6 | 954 | 6 | 960 |
| `2015 Rate and Rank Data.pdf`, 2015 | 160 (159 counties + Totals) | 6 | 954 | 6 | 960 |
| `2017 Physicians Rate and Rank Report.pdf`, 2017 | 160 (159 counties + Totals) | 8 | 1,272 | 8 | 1,280 |
| `physician_individual.csv`, 2019–2020 | 13,803 | 8 | 1,272 | 8 | 1,280 |
| `physician_individual.csv`, 2021–2022 | 8,716 | 8 | 1,272 | 8 | 1,280 |
| `physician_individual.csv`, 2023–2024 | 16,584 | 8 | 1,272 | 8 | 1,280 |
| Total observation rows | 39,902 | — | 8,904 | 56 | 8,960 |

`physician_summary.csv` supplies 159 population lookup rows per cycle, 477 total. The 2010 profile supplies no rows to this series: its state rates have no population/count components, and its MSA/PCSA figures do not have county grain. Actual inspection confirms the profile's distinct content; it is not silently missing from the inventory.

- Filter accounting: PASS — no input physician-group row is discarded from the `all` count. The core branch selects only its eight explicitly mapped labels (two aliases for family medicine); other labels contribute to `all` only. Race, age, gender and four acceptance flags are aggregated over, not used to exclude physicians. PDF headers, footnotes and ranks are non-observation structure. Missing edition-wide specialties are absent rather than zero-filled.
- Join accounting: PASS — the no-physician-marker consistency join finds no county/cycle with both a zero marker and physician rows. There are 477 unique county/cycle totals. The intentional cross join with seven core values creates 3,339 cells; the unique observed core aggregate has 1,981 keys; its left join preserves all 3,339 grid cells and fills 1,358 absent counts with zero. Appending 477 `all` rows gives 3,816 ZIP county rows. The population lookup has 477 distinct keys, no duplicates, zero unmatched keys on either side and no row multiplication: 3,816 before and after. The FIPS lookup has 321 unique source-name keys mapping through a 159-name dimension with unique normalized names; all 8,904 combined county rows remain, with zero unmatched names or multiplication.
- Deduplication accounting: PASS — 17 raw CSV categorical-key groups contain 34 rows, with different counts; six groups occur in 2020, six in 2022 and five in 2024. These are summed rather than dropped. Independent aggregate totals agree with all 477 published county rates to their source precision. The final 8,960 assembled rows are already unique; the explicit `num_physicians` tie-break removes zero rows. PDF years and CSV years do not overlap.
- Aggregation/unpivot accounting: PASS — PDF wide rows yield 5,088 county cells plus 32 derived state cells. CSV groups yield 3,816 county cells plus 24 state cells. All 8,960 expected rows match current gold, including all three metric values. No unexplained expansion, collapse, or fabricated nonzero observation remains.

| ZIP gold year | Raw rows | Physicians in `all` | Physicians in core values | Other/unknown physicians retained in `all` only | Observed core cells | Core zero fills | Explicit no-physician counties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2020 | 13,803 | 24,914 | 13,962 | 10,952 | 665 | 448 | 9 |
| 2022 | 8,716 | 27,750 | 14,284 | 13,466 | 664 | 449 | 10 |
| 2024 | 16,584 | 27,954 | 14,356 | 13,598 | 652 | 461 | 10 |

The 80,618 physician observations across cycles all remain in their county/cycle `all` totals. Specialty UNKNOWN contributes 0, 2,195 and 1,860 respectively, consistent with the contract caveat. The seven core values are a subset of these totals; adding core rows to `all` would double-count.

## Reconciliation Checks

- Artifact freshness: PASS — freshness script returned `PASS: all 7 bronze file checksums match; no unanalyzed files`. Transform mtime is `2026-10-28T06:05:43.941063+00:00`, before manifest generation. Current source inventory, partition inventory, values and manifest agree.
- Contract freshness: PASS — contract mtime is `2026-10-28T06:05:53.295573+00:00`, after manifest generation and before passing validation; schema and independent hash agree. No legacy metadata artifact was used.
- Year coverage: PASS — exactly 2006, 2008, 2013, 2015, 2017, 2020, 2022 and 2024, with no unexplained partitions. CSV cycle end years are correct.
- Row preservation: PASS — independent reconstruction matched 5,120 PDF-derived rows and 3,840 ZIP-derived rows; zero missing keys, extra keys or metric mismatches.
- Column coverage: PASS — all keys and metrics of the declared county-density family have direct lineage, below. The bronze profile's demographic/acceptance axes are intentionally collapsed rather than retained as breakdowns; total counts are conserved. No demographic coverage is claimed by the served table.
- Recode accuracy: PASS — `Family Practice`/`Family Medicine` and CSV FAMILY PRACTICE/FAMILY MEDICINE map to `family_medicine`; OB/GYN and OBSTETRICS AND GYNECOLOGY map to `obstetrics_gynecology`; SURGERY maps to the core `general_surgery`; subspecialties remain in `all` only. Explicit mapping covers every source label, with no catch-all fallback accepting new labels.
- Asian-family demographic recodes (§5b): N/A — race is aggregated over and not recoded or served. The combined source Asian/Pacific Islander bucket is included in totals without being relabeled Asian-only.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows or synthesized demographic rollups.
- Demographic collision aggregation before dedup (§5): N/A — demographic labels do not enter the gold natural key. Raw physician counts are summed before final deduplication.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order matches the seven-column contract order.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — county names, PCSA, MSA and other labels are absent; only required geography keys remain.
- Canonical column vocabulary (§16): PASS — count columns use `num_*`; rate has an explicit per-100k name. No conflicting education-specific vocabulary applies.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject columns. County normalization uses the shared dimension/crosswalk.
- Tidy long format (§9): PASS — specialty is a row axis rather than separate metric columns; year is a partition/key.
- FK keys present in dimension tables (§13): PASS — 159/159 populated county FIPS resolve; tract key always NULL. School, district and demographic FKs do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — `specialty` is the single filterable breakdown, `all` availability is year-aware, FKs target the correct dimensions, rate components are explicit, and repeated population is marked non-additive across specialty.
- Standards compliance (catch-all for §1–§16): PASS — one physician-density family, correct natural keys and dtypes, positive denominators, source-backed zeros, no suppression markers or impossible metric values. Pre-export validation and NULL-spike checks precede export; generic contract-driven validation follows contract emission. No correctness-affecting standards violation identified.

### Field-level lineage and exclusions

| Gold field or excluded source field | Bronze origin and disposition | Transform location |
| --- | --- | --- |
| `year` | Printed PDF title/edition year; CSV survey-period end year 2020/2022/2024 | `transform.py:1005`, `transform.py:1249` |
| `county_fips` | Every printed/capitalized county name mapped through the counties dimension; NULL on derived Georgia rows | `transform.py:1502`, `transform.py:1522` |
| `tract_geoid` | Typed NULL constant: no source tract grain | `transform.py:1538` |
| `specialty` | PDF group headers; eight ZIP core labels mapped to seven core values, plus all-source totals | `transform.py:952`, `transform.py:1310`, `transform.py:1346` |
| `num_physicians` | PDF counts; three source blanks next to zero rates read as zero; CSV integer-valued counts summed by county/specialty and across counties for Georgia | `transform.py:1093`, `transform.py:1279`, `transform.py:1346`, `transform.py:1522` |
| `num_population` | Printed PDF county population or CSV `estimated_population`; copied across specialty, summed once per county within each state/specialty | `transform.py:952`, `transform.py:1429`, `transform.py:1522` |
| `physicians_per_100k` | `num_physicians * 100000 / num_population` on every county and state row | `transform.py:1538` |
| Printed rate | Independently compared with components, then replaced by unrounded calculation; only two pinned source inconsistencies | `transform.py:1116`, `transform.py:1465` |
| Printed state counts | Checked against county sums; not appended as a second state copy; 2006 pediatrics `####` is display overflow | `transform.py:1156` |
| Ranks | Derived ordering with inconsistent tie conventions; excluded | `transform.py:952`, `transform.py:1655` |
| Race, age group, gender, acceptance flags | Summed over in this unsplit physician-density series; no source group is omitted from its county total | `transform.py:1346` |
| Non-core specialty labels, including UNKNOWN and GENERAL PRACTICE | Retained in `all`; excluded from the core-only branch, not normalized into a false core specialty | `transform.py:1310`, `transform.py:1346` |
| `pcsa`, `msa`, `census_population` | County attributes or a constant Census count; period-specific `estimated_population` is the actual denominator | `transform.py:1429`, `transform.py:1663` |
| `total_hours_worked` | Optional hours statistic excluded from this density table, documented in manifest; unavailable throughout 2021–2022 | `transform.py:1662` |
| 2010 profile | Explicitly outside this county-table series; not interpreted as county data or component-complete observations | `transform.py:1641` |

## Spot Checks

### Check 1: Earliest PDF and a conflicting printed rate

- Bronze: `2006 Specialty by County Spreadsheet.pdf`, p. 1, Barrow: population 59,437, Family Practice count 14, printed rate 21.9.
- Transform path: `parse_county_row` at `transform.py:952`; rate mismatch pin at `transform.py:1116`; final component calculation at `transform.py:1538`.
- Gold: `year=2006/counties.parquet`, FIPS `13013`, `family_medicine`: 14 physicians, population 59,437, rate 23.5543516665. `14 * 100000 / 59437` reproduces it. Count and row preserved; inconsistent printed rate replaced and documented.
- Result: MATCH.

### Check 2: Second early edition, ordinary row

- Bronze: `Physicians by County_Specialty2008.pdf`, p. 1, Bibb pediatrics: count 38, population 154,891, printed rate 24.5.
- Transform path: early-edition parsing at `transform.py:952`, then FIPS resolution and rate calculation at `transform.py:1502` and `transform.py:1538`.
- Gold: `year=2008/counties.parquet`, FIPS `13021`, `pediatrics`: 38 / 154,891, rate 24.5333815393. Source cell correctly reshaped.
- Result: MATCH.

### Check 3: 2013 blank and inconsistent zero rate

- Bronze: `2013 Rate and Rank Data.pdf`, p. 2, Murray pediatrics has a blank count beside rate 0.0 and zero rank 98; p. 3, Union pediatrics explicitly prints count 1 but rate 0.0.
- Transform path: pinned blank handling at `transform.py:1093`; rate discrepancy check at `transform.py:1116`; component calculation at `transform.py:1538`.
- Gold: Murray FIPS `13213` is count 0, population 39,267, rate 0.0. Union FIPS `13291` preserves count 1 and population 21,566, yielding 4.6369284986. The blank case does not shift subsequent columns; the Union source count is preserved.
- Result: MATCH.

### Check 4: 2015 blank count and state reconciliation

- Bronze: `2015 Rate and Rank Data.pdf`, p. 2, Jenkins internal medicine count blank beside rate 0.0; Jones has the same blank. Printed Totals internal medicine count is 3,060.
- Transform path: `fill_blank_counts` at `transform.py:1093`; county/printed-total comparison at `transform.py:1156`; state rollup at `transform.py:1522`.
- Gold: Jenkins FIPS `13165`: count 0, population 8,957, rate 0.0. Independent county sum for internal medicine equals the printed and gold state total 3,060. Both blanks are valid zeros, not suppressed or discarded rows.
- Result: MATCH.

### Check 5: Expanded 2017 layout

- Bronze: `2017 Physicians Rate and Rank Report.pdf`, p. 1, Bibb psychiatry: 30 physicians, population 152,862, printed rate 19.6.
- Transform path: 2017 edition includes psychiatry and all-physician groups; `parse_county_row` at `transform.py:952`; final calculation at `transform.py:1538`.
- Gold: `year=2017/counties.parquet`, FIPS `13021`, `psychiatry`: count 30, population 152,862, rate 19.6255446089. All eight groups are aligned correctly.
- Result: MATCH.

### Check 6: CSV aggregation with explicit formula recomputation

- Bronze: ZIP `physician_individual.csv`, 2019–2020, FULTON, PSYCHIATRY: 88 group rows (first CSV line 1,225). Counts occur as 44×1, 12×2, 7×3, 3×4, 6×5, 8×6, 4×7, and one each of 8, 10, 11 and 23. ZIP summary population is 1,091,550.
- Transform path: `aggregate_zip` at `transform.py:1346`, summary lookup at `transform.py:1429`, rate calculation at `transform.py:1538`.
- Gold: `year=2020/counties.parquet`, FIPS `13121`, `psychiatry`: count 259, population 1,091,550, rate 23.7277266273. Summing the listed group counts gives 259; `259 * 100000 / 1091550` gives the gold rate. This verifies a real many-to-one collapse and its denominator lookup.
- Result: MATCH.

### Check 7: 2022 label alias and non-core disposition

- Bronze: ZIP individual CSV lines 20,251 and 32,105 contain one FAMILY PRACTICE physician each, in RICHMOND and CATOOSA during 2021–2022. GENERAL PRACTICE occurs separately at lines 7,486, 7,826 and 14,070, one physician each in FAYETTE, GWINNETT and GLYNN.
- Transform path: explicit specialty map and guard at `transform.py:1310`; all-row totals and core-only branch at `transform.py:1346`.
- Gold: 2022 family medicine totals are 144 for Richmond (`13245`) and 32 for Catoosa (`13047`), including the two FAMILY PRACTICE counts. GENERAL PRACTICE has no core row and is retained only in county `all` totals; Fayette has 360 all physicians and 46 family medicine physicians. Independent full-source aggregation matches both figures, confirming its GENERAL PRACTICE physician is not misclassified into family medicine.
- Result: MATCH.

### Check 8: Duplicate-key source rows are both retained in a sum

- Bronze: ZIP individual CSV, 2023–2024, DEKALB, PSYCHIATRY: lines 1,423 and 17,147 have identical eleven categorical values but counts 2 and 1. All 94 DeKalb psychiatry group rows sum to 219. Summary population is 762,992.
- Transform path: duplicate accounting at `transform.py:1287`; sum at `transform.py:1346`; rate at `transform.py:1538`.
- Gold: `year=2024/counties.parquet`, FIPS `13089`, `psychiatry`: count 219, population 762,992, rate 28.7027911171. Both duplicate-key counts contribute; neither is discarded by the later gold deduplication.
- Result: MATCH.

### Check 9: Explicit no-physician marker and absent core cells

- Bronze: ZIP individual CSV line 34,235, 2023–2024 ECHOLS: Not Applicable specialty, count 0; summary population 3,709. TALIAFERRO likewise has no physician, population 1,609, and no FAMILY MEDICINE source group.
- Transform path: marker checks at `transform.py:1310`; county × core grid and zero fill at `transform.py:1346`.
- Gold: 2024 Echols (`13101`) `all` is 0 / 3,709, rate 0.0. Taliaferro (`13265`) `family_medicine` is 0 / 1,609, rate 0.0. All seven core cells exist for each of the ten explicit zero-physician counties in 2024. No Not Applicable specialty is served.
- Result: MATCH.

### Check 10: Derived state row and display overflow

- Bronze: 2006 PDF GEORGIA pediatrics total is `####`, while all 159 county pediatrics counts are readable and sum to 1,548. County populations sum to 9,109,209.
- Transform path: printed-total overflow pin/check at `transform.py:1156`; county-to-state aggregation at `transform.py:1522`.
- Gold: `year=2006/states.parquet`, `pediatrics`, both geography keys NULL: 1,548 physicians, population 9,109,209, rate `1548 * 100000 / 9109209 = 16.9937916673`. Display overflow is not treated as suppression, and no second printed state row is appended.
- Result: MATCH.

### Check 11: Intentionally excluded profile

- Bronze: `Physician Workforce Primary Care Core Specialties 2010.pdf`, p. 6, contains state specialty rates for 1998–2010, including family/general practice and state totals; other tables use MSA/non-MSA or PCSA geography. These are not 159-county rows with population/count components.
- Transform path: exact source inventory check at `transform.py:881`; explicit `files_not_read` note at `transform.py:1641`.
- Gold: no 2010 partition and no PCSA/MSA categories; existing 2006/2008 rows come from their county tables, without duplicate profile-derived state observations. Exclusion agrees with bronze classification and the declared series scope.
- Result: MATCH.

## Notes

- All 4,770 printed county rates were recomputed independently. Only Barrow 2006 family medicine and Union 2013 pediatrics differ beyond half the printed 0.1 unit; both are pinned and documented. ZIP county-summary maximum differences are 0.0497636542 in 2020 and zero in 2022/2024.
- There is no suppressed physician count to reconstruct. Small values 1 and 2 are explicitly published; zero markers, three blank count cells with zero rates, and Excel `####` overflow have distinct, verified handling.
- This is a review of the source inventory on disk and the declared core-specialty density series. It does not claim that physician demographic, acceptance, hours, non-core specialty or rate-only profile breakdowns have been published in another topic. Their exclusion/aggregation is explicit; every ZIP physician count is retained in `all`.
- No transform, validation, bronze, gold, contract, shared utility, or approval-state change is required by this audit. Topic approval remains a separate user action.
