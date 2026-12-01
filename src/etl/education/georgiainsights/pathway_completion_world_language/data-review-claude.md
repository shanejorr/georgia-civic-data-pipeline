# Data Review: pathway_completion_world_language

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

The 2025 refresh is correct. An independent openpyxl re-derivation of all five bronze workbooks (first sheet, documented rules: `ALL` -> NULL, zfill, `NA`/`TFS` -> NULL, /100, the two-stage 2021 mask rebuilt from the docs) reproduces every gold cell, bit-exact: 3,476 bronze rows = 3,476 gold rows, 0 unmatched either way, 0 value mismatches, 2,139 / 2,139 numeric cells identical. The new year 2025 (703 rows; the workbook's only sheet is named `2023`, the year comes from `COHORT YEAR = "2025"`) carries 410 numeric `WORLD LANGUAGE` cells (90.91 to 100.00, state 99.39) and 293 markers (169 `NA` + 124 `TFS`), all NULL in gold, and it is not a relabeled copy of 2023 (1 of 149 non-trivial matched cells equal). 2021-2024 are byte-identical to the pre-refresh snapshot: all 12 parquet files hash the same, and the 2021-2024 subset of current gold hashes to `topic-status.yaml`'s approved baseline `a5540583…`. v1 parity: N/A. This topic was created in the 2026-07 §2a split and has no `v1-baseline.yaml` entry. No required fixes and no judgment calls. The topic needs re-approval, because the full gold hash now includes the 2025 partition.

## Manifest Verification

**Preconditions.** All six artifacts exist (`transform.py`, the shared module `_pathway_completion_shared.py`, the shared `bronze-data-structure.md` under `data/bronze/education/georgiainsights/pathway_graduation_rate/`, 15 gold parquet files, the contract, `_transform_manifest.json`, `_validation.json`).

- **Freshness:** transform mtime `2026-10-25T00:40:23Z`, then manifest `generated_at` `2026-10-25T00:40:49Z`, then validation `2026-10-25T00:44:11Z`, so the artifacts are FRESH. The shared module's mtime is `2026-10-24 23:24Z`, also before the manifest.
- **Validation:** `passed: true` (24 pass / 0 fail / 0 warning).
- **Read loss:** the manifest has no `read_loss` section, so 0 events.
- **Bronze freshness:** `scripts/check_bronze_freshness.py education georgiainsights pathway_graduation_rate` returns `PASS: all 5 bronze file checksums match; no unanalyzed files`.

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | 0 | N/A. Manifest `categorical_mappings` is `{}`. Gold columns are `year`, `district_code`, `school_code`, `world_language_pathway_rate` (no `demographic`, no categorical). |

The only recode is the geography sentinel `"ALL"` -> NULL. For 2025:

| bronze | gold | correct? |
|---|---|---|
| `SYSTEM ID = "ALL"` (2025: 1 row) | state row, `district_code` NULL, `school_code` NULL | Yes. `one_state_row_per_year` passes; the 2025 `states.parquet` has 1 row. |
| `SCHOOL ID = "ALL"` with a numeric `SYSTEM ID` (2025: 199 `ALL` cells minus the state row = 198) | district row, `school_code` NULL | Yes. The 2025 `districts.parquet` has 198 rows, matching the doc's Statistics table. |
| 2025 `SYSTEM ID` widths 3 (669 cells: 668 codes + `ALL`) / 7 (34 rows, 17 networks) | `'625'` / `'7820120'` | Yes. zfill(3) passes the 7-digit codes through. The validator resolves all 199 district keys (197 before the refresh, plus the two new networks `7820620` and `7830642`). |
| 2025 `SCHOOL ID` uniformly 4-char (504 school rows; the other 199 cells are `ALL`) | unchanged by zfill(4) | Yes. 0 duplicate `(SYSTEM ID, SCHOOL ID)` keys and 0 whitespace-padded ID or `WORLD LANGUAGE` cells in 2025; every 2025 cell is read as text. All 521 school keys resolve (514 before, plus the 7 new 2025 school identities). |

- **2a Completeness:** the doc documents no vocabulary beyond `"ALL"`, which was encountered in every file. PASS.
- **2b Correctness:** the single recode is semantically right by detail level. PASS.
- **2c Contract cross-check:** the contract has no enum columns. N/A.
- **2d Unmapped:** 0 by construction. PASS.
- **2e Asian/PI conflation (Risk 1):** N/A. The skill snippet printed `SKIP: no demographic column`, and the structure doc says "No demographic breakdown".
- **2f Mutual exclusivity (Risk 6):** N/A. There is no demographic column.

### Row-count reconciliation

| year | bronze (manifest) | bronze (doc) | gold | filtered | expansion | state / district / school |
|---|---|---|---|---|---|---|
| 2021 | 688 | 688 | 688 | 0 | 1.0 | 1 / 195 / 492 |
| 2022 | 690 | 690 | 690 | 0 | 1.0 | 1 / 194 / 495 |
| 2023 | 694 | 694 | 694 | 0 | 1.0 | 1 / 195 / 498 |
| 2024 | 701 | 701 | 701 | 0 | 1.0 | 1 / 197 / 503 |
| 2025 | 703 | 703 | 703 | 0 | 1.0 | 1 / 198 / 504 |
| total | 3,476 | 3,476 | 3,476 | 0 | | |

**Assessment.** One gold row per bronze row, nothing filtered, and all five expected years are present.

- **3b parquet count:** gold parquet totals 3,476 rows, equal to the manifest's `total_gold`.
- **Manifest vs the pre-refresh snapshot manifest:** 2021-2024 `row_counts.by_year` and `metric_stats` are identical, and `masked_values` is identical (47 joint + 101 lookback, years `[2021]`). The only other changes are the era label (`era_1_2021_2024` -> `era_1_2021_2025`) and the added 2025 file.
- **Manifest `metric_stats` 2025 vs bronze:** non-null 410, null 293 (`null_pct` 0.4168), min 0.9091, max 1.0, mean 0.9958. The doc's numeric summary gives n 410, min 90.91, max 100.0, mean 99.58. Exact.
- **2025 identity churn:** the 9 new identities are in gold (`667/1821` Devereux Ackerman Academy `NA`; `675/0805` Impact Academy High School `100.00` -> 1.0; `682/0202`, `714/0111`, `776/0212` `NA`; `7820620` + `0620` Discovery Regional and `7830642` + `0642` Destinations Career Academy, all `NA`). The 7 gone identities (`609/0392`, `631/0381`, `644/0500`, `644/0503`, `674/1051`, `7830310` district + `0310`) are absent from 2025 gold. The bronze-to-gold full join has 0 orphans on either side.
- **Sibling row sets:** identical `(year, district_code, school_code)` sets to all three siblings, now through 2025: `pathway_completion_advanced_academic`, `pathway_completion_ctae`, and `pathway_completion_fine_arts` each have 3,476 rows and 0 rows only on one side.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `COHORT YEAR` | `year` (Int32) | MAPPED. In-file value, cross-checked against the filename year (2025: `"2025"` on all 703 rows; the module raises on a mismatch). |
| `SYSTEM ID` | `district_code` | MAPPED. `ALL` -> NULL, then zfill(3); 7-digit network codes pass through. |
| `SYSTEM NAME` | — | CORRECTLY EXCLUDED. Districts dimension attribute (the 2025 network renames to `State Specialty Schools I-/II- …` therefore have no gold effect). |
| `SCHOOL ID` | `school_code` | MAPPED. `ALL` -> NULL, then zfill(4). |
| `SCHOOL NAME` | — | CORRECTLY EXCLUDED. Schools dimension attribute (the 6 trailing-space names in 2025 have no gold effect). |
| `WORLD LANGUAGE` | `world_language_pathway_rate` | MAPPED. /100, `unit: proportion`, `key_metric`. |
| `ADVANCED ACADEMIC` | — | CORRECTLY EXCLUDED. Served by `pathway_completion_advanced_academic` (§2a split); still read for the joint 2021 mask. |
| `FINE ARTS` | — | CORRECTLY EXCLUDED. Served by `pathway_completion_fine_arts`; still read for the joint mask. |
| `CTAE` | — | CORRECTLY EXCLUDED. Served by `pathway_completion_ctae`; still read for the joint mask. |

Every gold column traces to bronze (no fabrication). `detail_level` is derived from the ID-null pattern and used only for the export split. The 2025 file has the same 9 headers in the same order (openpyxl header row), so the era signature and the rename-coverage guard both hold.

**Contract prose fidelity (contradictions only).** The contract diff against the pre-refresh contract is prose only: year spans `2021-2024` -> `2021-2025` (purpose, summary, limitations, `null_meaning`, column description, `year_range`, `available_years`), the example queries moved to 2025, the `school_code` description now says 2024-2025 are uniformly 4-char, and the quality-check descriptions now say "all five bronze files" / "every 2022-2025 bronze file". `schema_hash` and `version: 1.1.0` are unchanged. Every new assertion was checked against the bronze doc and the data:

- "~41-44% of rows NULL in 2022-2025": gold 43.77 / 41.35 / 43.79 / 41.68%. Holds.
- "highest suppression of the four areas": 2025 NULL shares are World Language 41.68%, Fine Arts 24.61%, Advanced Academic 16.93%, CTAE 13.94%. Holds in every year.
- "uniformly 4-char format of 2024-2025": 2025 `SCHOOL ID` widths are 4 (504) or `ALL` (199). Holds.
- "verified 0 zero cells in every 2022-2025 bronze file": 2025 has 0 zero cells in all four rate columns (AA 584, WL 410, FA 530, CTAE 605 numeric cells). Holds.
- "Coverage is 2021-2025" and the 5-file claims: five files, `COHORT YEAR` 2021-2025. Holds.
- Example `District 625 in 2025`: Savannah-Chatham has a 2025 district row (`99.31` -> 0.9931). Holds.

No contradiction found.

## Value-Level Spot Checks

All traces use the independent openpyxl read (first sheet, raw cell strings). Every gold value below equals bronze / 100, or is NULL where bronze is a marker.

**Full recomputation.** The re-derivation outer-joined to gold on `(year, district_code, school_code)` with NULL-safe keys printed: `bronze rows 3476 gold rows 3476 joined 3476`, `unmatched bronze: 0  unmatched gold: 0`, `value mismatches (all years): 0`, `bit-exact non-null matches: 2139/2139`, `detail-level file mismatches: 0`. The independent mask counts are `stage-1 joint rows: 47`, `stage-2 lookback cells: {'aa': 21, 'wl': 101, 'fa': 36, 'ctae': 13}`, and `2021 zero cells remaining: {'aa': 1, 'wl': 4, 'fa': 3, 'ctae': 1}`, equal to the module's asserted constants.

### 4a Extreme rows (2025 first, then each year's min / max)

| year | entity | bronze `WORLD LANGUAGE` | gold | verdict |
|---|---|---:|---:|---|
| 2025 min | 633/0808 Cobb Horizon High School | `90.91` | 0.9091 | MATCH (unique minimum) |
| 2025 2nd | 626 Chattahoochee County (district) and 626/0206 its high school | `91.67` | 0.9167 | MATCH (single-school district = school) |
| 2025 max | 606 Banks County (district; first of 306 rows at `100.00`) | `100.00` | 1.0 | MATCH |
| 2025 state | `ALL`/`ALL` | `99.39` (AA `99.70`, FA `98.29`, CTAE `98.45`) | 0.9939 | MATCH |
| 2024 min | 7820108 Mountain Education HS (district and school) | `36.00` | 0.36 | MATCH |
| 2023 min | 7820618 Coastal Plains Charter HS (district and school) | `35` | 0.35 | MATCH |
| 2022 min | 7820108 Mountain Education Charter HS (district and school) | `41.3` | 0.413 | MATCH |
| 2021 min | 602 Atkinson County district (one of 4 preserved zeros) | `0` | 0.0 | MATCH (preserved per the documented lookback rule) |
| 2021-2024 max | 601 Appling County / 602 Atkinson County districts | `100` / `100.00` | 1.0 | MATCH (347 / 231 / 291 / 278 rows at 1.0) |

The 2025 low tail is far higher than earlier years (minimum 0.9091 against 0.35-0.413). The cause is in bronze: the dropout-recovery networks that set the earlier minima publish `TFS` for World Language in 2025. Mountain Education `7820108/0108` is WL `43.24, 41.3, 44.83, 36.00, TFS` across 2021-2025, and its other columns stay low in 2025 (AA `58.33`, FA `17.07`, CTAE `40.00`). Coastal Plains `7820618/0618` and Foothills `7820613/0613` are also WL `TFS` in 2025. Cobb Horizon has risen steadily (`60, 70.27, 75, 88.57, 90.91`). This is a real change in which entities report, not a scale or column-swap error.

### 4b Ordinary traces (single era; 2025 state, district, school, 7-digit network, new identity)

| year | entity | bronze (AA / WL / FA / CTAE) | gold WL | verdict |
|---|---|---|---:|---|
| 2025 | 625 Savannah-Chatham County (district) | `99.77 / 99.31 / 98.64 / 97.18` | 0.9931, `school_code` NULL | MATCH |
| 2025 | 625/0411 Islands High School | `100.00 / 98.95 / 100.00 / 100.00` | 0.9895 | MATCH |
| 2025 | 633/0707 Hillgrove High School (doc sample row) | `99.70 / 98.73 / 97.52 / 99.64` | 0.9873 | MATCH |
| 2025 | 748 Ware County (district; doc sample row) | `99.34 / 100.00 / 100.00 / 99.66` | 1.0 | MATCH |
| 2025 | 748/0195 Ware County High School | `99.34 / 100.00 / 100.00 / 99.66` | 1.0 | MATCH |
| 2025 | 7820120 Georgia Cyber Academy (7-digit network, renamed `State Specialty Schools I- …`) | `99.30 / 97.83 / 94.00 / 98.43` | 0.9783 at `7820120` | MATCH |
| 2025 | 602 Atkinson County district and 602/0103 its high school | `100.00 / 97.37 / TFS / 98.89` | 0.9737 | MATCH |
| 2025 | 675/0805 Impact Academy High School (new in 2025) | WL `100.00` | 1.0 | MATCH |
| 2021-2024 | all rows | — | — | MATCH. Byte-identical to the pre-refresh snapshot (Cross-Era Consistency). |

### 4c Sentinel year-attribution (Risk 3)

The year literals in the transform path are `ZERO_ENCODED_YEAR = 2021` and `LOOKBACK_YEAR = 2022` in the shared mask, keyed on gold `year`, which comes from the in-file `COHORT YEAR`. There is no year inside a string sentinel. The one year-bearing label that could mislead is the 2025 workbook's sheet name `2023`. The reader opens the first sheet regardless of name, and the year cross-check takes `COHORT YEAR` (`"2025"` on all 703 rows) and requires it to equal the filename year. Gold `year=2025` holds exactly those 703 rows. To confirm the file is not the 2023 data relabeled: on matched identities, 2023 and 2025 share 229 equal numeric WL cells of 377, but only 1 of the 149 pairs where either side is below 100 (2024 vs 2025: 1 of 159; 2023 vs 2024: 1 of 159). Only 40 of 687 matched rows have all four tokens identical, mostly all-marker rows. **N/A**, with the sheet-name risk ruled out.

### 4d Aggregate-row reconciliation (Risk 4): aggregates come from bronze, feasibility screen

- **Marker consistency (2022-2025):** no district `NA` or `TFS` has a numeric school row (0 rows), and no district `NA` has a `TFS` school (0). District-by-school marker pairs: (NA, NA) 239, (TFS, NA) 51, (TFS, TFS) 192, (numeric, NA) 168, (numeric, TFS) 173, (numeric, numeric) 1,177. No district is numeric while every school is `NA`.
- **Fully visible districts** (district numeric, every school numeric): 66 in 2025 (118 / 62 / 73 / 67 in 2021-2024). 0 have a district rate outside their schools' `[min, max]` in any year. Among single-school districts (49 in 2025), the district rate equals the school rate in every year.
- **Partially suppressed districts:** 38 in 2025. One falls outside its visible children: 2025 Floyd County `657` publishes `98.61` while its three visible schools are `100.00` (Pepperell, Model, Coosa) and Armuchee High School `0401` is `TFS`. A suppressed school with a rate below 100 explains it. Not a violation.
- **District numeric with all school rows suppressed:** 3 in 2025 (Dooly `646` `100.00`: schools `TFS`, `TFS`; Murray `705` `93.75`: `TFS`, `NA`, `TFS`; Pike `714` `100.00`: `NA`, `TFS`, `TFS`) and 3 in 2022. Each district has at least one `TFS` school, so this is small schools that sum past the reporting threshold. Not a violation.
- **State vs districts:** the 2025 state `0.9939` lies inside the district range `[0.9167, 1.0]` (107 numeric districts). The same holds in 2021-2024.

PASS.

### 4e Dedup tie-break (Risk 5)

**N/A.** One file per year, single era, no overlap years. `assert_no_natural_key_collisions` runs before the defensive dedup, the manifest records 0 filtered rows, and 2025 has 0 duplicate `(SYSTEM ID, SCHOOL ID)` keys.

### 4f Suppression semantics

| case | bronze | gold | verdict |
|---|---|---:|---|
| 2025 `NA` (school) | 604/0105 Baker County High School: `NA` | NULL | MATCH |
| 2025 `NA` (all four columns) | 622/0112 KidsPeace: `NA`, `NA`, `NA`, `NA` | NULL | MATCH |
| 2025 `TFS` (school) | 601/0103 Appling County High School: `TFS` | NULL | MATCH |
| 2025 `TFS` (district, siblings numeric) | 733 Taylor County: AA `100.00`, WL `TFS`, FA `100.00`, CTAE `97.10` | NULL | MATCH. Per-column suppression is preserved. |
| 2025 `TFS` (district, doc sample row) | 731 Taliaferro County: `TFS`, `TFS`, `NA`, `TFS` | NULL | MATCH |
| 2021 joint all-four-zero (masked) | 47 rows; 43 of the identities reappear in 2022-2025, and 165 of their 168 later WL cells are `NA`/`TFS` | NULL | MATCH |
| 2021 preserved zeros | 602, 602/0103 (WL `100` in 2022), 721/0391, 721/0392 (absent from 2022) | 0.0 | MATCH. These are the 4 cells the limitations name. |

Completeness for 2025: the 293 `NA`/`TFS` cells (doc: `NA` 169, `TFS` 124) are all NULL in gold, and there is no other gold NULL (`gold NULL where raw is numeric: 0`, `gold non-NULL where raw is marker: 0`). The only non-numeric tokens in any 2025 rate column are `NA` and `TFS`, so the `strict=False` cast NULLs nothing else. 2025 has 86 all-four-marker rows (doc: 86). Every 2025 WL numeric cell has 2 decimals.

### Semantic check for the new year

The 2025 state `CTAE` cell is `98.45`. GaDOE's press release "Georgia CTAE graduation rate rises to 98.45%" (gadoe.org, retrieved for this review) says the rate "applies to students who complete a Career Pathway". The release states the rate is 11.25 points above the overall state rate, which implies 87.20%. That confirms the completer-graduation-rate reading and the cohort-2025 year mapping for the shared file. The World Language state rate `0.9939` is well above that overall rate, so the contract's "completer rates run well above the all-students rate" holds for 2025. (Local `graduation_rate_4_year_cohort` gold ends at 2024: state `all` 0.8544.)

## Validation Cross-Read

- `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` passes on 15 files, `contract_quality_sql` on 4 checks, and `grain_uniqueness` on `year, district_code, school_code`. `foreign_keys` resolves all 199 district keys and 521 school keys. The three `geography_nulling` checks, `percentage_scale` and `null_rate_spikes` all pass.
- Contract `schema_hash`: `c589880a52b9615a2f88412a18339815e4ae58f15ecf2a0eb1bc0afefd5e8be9`, unchanged from the pre-refresh contract. `version: 1.1.0`, unchanged, which is correct because the refresh adds rows and prose but no schema change.
- **5b §4b masking audit.** `transform.py` has no `_null_*` helper. Both masks live in the shared module and are recorded on this topic's manifest via `record_masked`: count 47 for the joint mask and count 101 for the lookback (`zero_encoded_suppression_2021_confirmed_by_2022_marker: …`), both with years `[2021]`. The counts were verified independently (47; WL 101) and against gold (2021 NULLs 148 = 47 + 101). Both masks are documented in the served `null_meaning` and `limitations`. The range guard is present: `unit: proportion` derives `world_language_pathway_rate_within_unit_interval`. The 2025 file cannot move either count, because the mask reads only 2021 and 2022 and both files' checksums are unchanged. PASS.
- **5c §15b coverage judgment.** The quality list has `non_empty`, the derived `[0, 1]` range check, `one_state_row_per_year`, and `no_zero_rates_from_2022`. The last one now also guards 2025: it holds, and it is the check that would catch a return of the zero encoding in a future file. The remaining invariants are either cross-table (identical sibling row sets) or hard-asserted at transform time (mask counts, rename coverage, orphan quadrant, year cross-check). Adequate; no fix.
- **5d v1 parity**, skill snippet output verbatim:

```
DIFFERS from v1
  v1:  None
  now: f45710955bc602bd575fa468ee6f522caa3c50fabde9b392663d77f9565222fc
v1 keys with pathway: ['education/georgiainsights/pathway_graduation_rate']
```

  **N/A, no v1 baseline** for this topic id. It was created by the 2026-07 §2a split, and the only v1 entry is the retired four-column parent. Against this topic's own approval baseline:

```
approved baseline : a554058339d88c89a36f5d58a97b9b52c37842685f3ce98afa9d44581b8c4526
snapshot (pre)    : a554058339d88c89a36f5d58a97b9b52c37842685f3ce98afa9d44581b8c4526
current 2021-2024 : a554058339d88c89a36f5d58a97b9b52c37842685f3ce98afa9d44581b8c4526
current all       : f45710955bc602bd575fa468ee6f522caa3c50fabde9b392663d77f9565222fc
```

  The full hash differs only because the 2025 partition was added, so the topic needs `/approve-topic` to capture the new baseline.

## Cross-Era Consistency

- **Single era** (`era_1_2021_2025`). All five files carry the same 9 columns in the same order (manifest `bronze_columns`; openpyxl headers). There are no overlap years.
- **Regression check of 2021-2024 against the pre-refresh snapshot:** all 12 parquet files are byte-identical (`files identical: 12 / 12`). Row counts per year and detail level are equal (195/492/1, 194/495/1, 195/498/1, 197/503/1). A NULL-safe full join on `(year, district_code, school_code)` gives `only in old: 0  only in new: 0`, `NULL-safe value diffs: 0`, `level-file diffs: 0`. The dtypes are identical. NULL/zero counts per year are unchanged: (148, 4), (302, 0), (287, 0), (307, 0). The shared module's refactor (`_read_one_file`, `_apply_joint_mask`, and the merged year/rate `with_columns`) therefore changed no output. The education dimension rebuild has no effect on fact bytes, and FK resolution still passes.
- **Cross-year NULL sweep (3c):** NULL shares are 21.51 / 43.77 / 41.35 / 43.79 / 41.68%. No ~100%-NULL year; `sweep clean`.
- **State continuity (3d):** 0.9876 -> 0.9893 -> 0.9917 -> 0.9926 -> 0.9939. Adjacent ratios are 1.0017 / 1.0024 / 1.0009 / 1.0013. No scale jump and no step that reverts.
- **2024 -> 2025:** the all-rows mean is 0.9912 -> 0.9958 and the median 1.0 -> 1.0. The numeric count rises 394 -> 410. Cells below 0.95 fall from 12 to 6, and no 2025 cell is below 0.9. The low-tail explanation is under 4a. The 2021 -> 2022 boundary is the documented encoding change, already handled by the two-stage mask.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | The rename-coverage guard raises on any missing `COLUMN_RENAME_MAP` key. Only `SYSTEM NAME` and `SCHOOL NAME` are dropped (dimension attributes). |
| Era routing | PASS | One era. The 2025 headers match the 7-column signature. The key rename `era_1_2021_2024` -> `era_1_2021_2025` reaches only the manifest label. |
| Filter logic logged + justified | PASS | No row filters (`total_filtered: 0`). The empty-file skip is logged and does not trigger. |
| Normalization map completeness | N/A | No categorical maps. |
| `strict=False` casts | PASS | The year cast follows the one-value / filename cross-check and `validate_output(required_non_null=["year", …])`. Rate casts follow reader-level `NA`/`TFS` -> NULL, and 2025 has no other non-numeric token. |
| Dedup keys + tie-break | PASS | The collision guard on all four rates runs first. Dedup is defensive only; the new comment correctly notes the `advanced_academic_pathway_rate` tie-break is moot. |
| Year extraction | PASS | From the in-file `COHORT YEAR`, never from the sheet name (2025 sheet `2023`). The year must equal the filename year. |
| Shared-module refactor | PASS | Behavior-preserving: 2021-2024 output is byte-identical to the snapshot, and the full re-derivation matches. |
| §4b mask accounting (5b) | PASS | 47 joint + 101 lookback, recorded with reasons and years, hard-asserted, range guard present. |

## Notes

- `schema_hash` `c589880a52b9615a2f88412a18339815e4ae58f15ecf2a0eb1bc0afefd5e8be9`. Validation 24 pass / 0 fail / 0 warning. Current full gold hash `f45710955bc602bd575fa468ee6f522caa3c50fabde9b392663d77f9565222fc`. The 2021-2024 subset equals the approved baseline `a554058339d8…` (2026-09-05). Re-approval is needed to record the new hash.
- The transform docstring's 2025 figures are correct: 410 numeric cells, 90.91 to 100.00, state 99.39, 169 `NA` + 124 `TFS` = 293 (41.7% of 703). The corrected 2021 comment ("~22% … 47 joint rows + 101 lookback cells of 688") is also correct: 148 / 688 = 21.5%.
- Known environment-wide issues are not raised here: `write_data_dictionary` ignores `notes=`, so the press-release figures in `notes` (including the new 98.45%) reach no served surface; and the local datacontract CLI fails `scripts/check_contracts.py` lint on apiVersion v3.2.0 for every contract.
- Bronze-doc nit, not a gold or served-prose issue (carried from the 2026-09-05 review): the "2021 zero-encoding" example for `602 / ALL / Atkinson County` says its 2021 World Language `0` "mirrors the `TFS` pattern in later years". In bronze, Atkinson's later `TFS` is in `FINE ARTS` (2022-2025). World Language is `100`, `100`, `100.00`, `97.37`. The contract's limitations describe Atkinson correctly (0 in 2021, 1.0 in 2022).
- Limitations nuance, no fix needed: "the same row identities appear as NA/TFS in later years" for the 47 joint rows holds for 165 of 168 later WL cells. The exception is 625/0518 Savannah-Chatham E-Learning Academy, which is numeric from 2023 (`100`, `90.63`, `96.67`).
- Scratch scripts for this review: `<scratchpad>/pathway/wl_review_rederive.py`, `<scratchpad>/pathway/wl_review_regress.py`, `<scratchpad>/pathway/wl_review_checks.py`.
