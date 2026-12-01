# Data Review: pathway_completion_ctae

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

The 2025 refresh is correct. I re-read all five bronze workbooks with openpyxl, independently of the shared reader. I applied the documented rules: `ALL` becomes NULL, then zfill; `NA`/`TFS` become NULL; values are divided by 100; and I re-implemented the two-stage 2021 mask from its prose. The re-derivation matches gold on all 3,476 rows: 0 unmatched rows, 0 value mismatches, and 3,026/3,026 non-NULL cells equal bit for bit. The 2025 state row (`98.45` becomes 0.9845) matches GaDOE's cohort-2025 "CTAE graduation rate" release. Rockdale County's 2025 district row (`99.79 / 99.40 / 100.00 / 99.38`) matches that district's own release for all four areas, so the 2025 columns are not swapped.

Regression: the 2021-2024 gold is unchanged. All 12 parquet files are byte-identical to the pre-refresh snapshot, the NULL-safe diff on (year, district_code, school_code) finds 0 differences over 2,773 rows, and the hash of the 2021-2024 subset equals the approved baseline `4a12b9c4…`. The refactored shared helper preserves behavior: the 47 joint rows and the lookback counts AA 21 / WL 101 / FA 36 / CTAE 13 held as hard assertions in this run, and my independent re-implementation reproduces them. The contract's `schema_hash` (`594f582d…`) and `version` 1.1.0 are unchanged, and the contract diff touches only prose, year range and example queries.

v1 parity: N/A. `docs/rebuild/v1-baseline.yaml` has only the retired parent `pathway_graduation_rate`.

There are no Required Fixes. There is one judgment call: the three sibling topics have not been refreshed yet. Their gold still ends at 2024 and their transforms still say "2025 … not yet ingested", so this contract's claim that all four topics share identical row sets is false on disk until they are re-run.

## Manifest Verification

**Categorical maps.** `categorical_mappings` is `{}`. The topic has no categorical columns and no demographic column, so `unmapped_count` is 0 by construction.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | 0 | N/A |

The only "categorical" behavior in bronze is the geography sentinel `ALL` in `SYSTEM ID` / `SCHOOL ID`. In 2025 there is 1 `ALL` in `SYSTEM ID` and 199 in `SCHOOL ID`, which equals 1 state row plus 198 district rows, matching the bronze doc's Suppression Markers table. In gold these sentinels are NULL, and the validator confirms `geography_nulling` passes at all three levels.

- **2a-2d:** N/A, because there is no map. The rate columns' non-numeric vocabulary was checked instead. My openpyxl read finds only `NA` and `TFS` in every 2022-2025 rate column. In 2025 CTAE has `NA` 54 and `TFS` 44, AA `NA` 63 / `TFS` 56, WL `NA` 169 / `TFS` 124, FA `NA` 67 / `TFS` 106. Every count equals the bronze doc's table, and no new marker appears in 2025.
- **2e (Asian/PI conflation):** N/A, no demographic column. The validator reports "No demographic column (skipped)".
- **2f (mutual exclusivity):** N/A, no demographic column.

**Row-count reconciliation** (manifest `row_counts`; levels from gold files, checked against the bronze doc's Statistics table):

| year | bronze | filtered | gold | state / district / school | expansion |
|---|---:|---:|---:|---|---:|
| 2021 | 688 | 0 | 688 | 1 / 195 / 492 | 1.0 |
| 2022 | 690 | 0 | 690 | 1 / 194 / 495 | 1.0 |
| 2023 | 694 | 0 | 694 | 1 / 195 / 498 | 1.0 |
| 2024 | 701 | 0 | 701 | 1 / 197 / 503 | 1.0 |
| 2025 | 703 | 0 | 703 | 1 / 198 / 504 | 1.0 |

Summing the gold parquet gives 3,476 rows, which equals manifest `total_gold`. In my independent bronze-to-gold join the detail-level file of every row matches its ID-null pattern (0 mismatches). The 2025 counts match the bronze doc's "2025 file" section ("703 rows: 1 state, 198 district, 504 school"). `files_processed` routes `2025 Pathways Graduation Rates.xlsx` to year 2025 and era `era_1_2021_2025`. The era rename reaches only this label.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `COHORT YEAR` | `year` | MAPPED (cross-checked against the filename year; 2025 file = `"2025"` on all 703 rows) |
| `SYSTEM ID` | `district_code` | MAPPED (`ALL` becomes NULL, then zfill(3); 2025: 668 three-char codes, 34 seven-char codes, 1 `ALL`) |
| `SCHOOL ID` | `school_code` | MAPPED (`ALL` becomes NULL, then zfill(4); 2025: 504 four-char codes, 199 `ALL`, so zfill is a no-op) |
| `SYSTEM NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `SCHOOL NAME` | — | CORRECTLY EXCLUDED (dimension attribute) |
| `CTAE` | `ctae_pathway_rate` | MAPPED (0-100 divided by 100) |
| `ADVANCED ACADEMIC` / `WORLD LANGUAGE` / `FINE ARTS` | — | CORRECTLY EXCLUDED (published by the three sibling topics; read here only for the joint 2021 mask) |

Every gold column traces to bronze. The rename-coverage guard in `_transform_one_year` raises on any missing source column.

**Contract prose fidelity:** no contradictions with `bronze-data-structure.md`.
- Year range: 2021-2025 (`year_range`, purpose, summary, limitations), as in the bronze doc.
- `school_code` description: "uniformly 4-char format of 2024-2025". Verified, since 2025 `SCHOOL ID` widths are `{4: 504, 'ALL': 199}`.
- `null_meaning`: "bronze 'NA' in 2022-2025 … 'TFS'". Matches the marker vocabulary.
- `zero_is_real_from_year: 2022`: there are 0 zero cells in 2022-2025 gold.
- The limitations' Buford City 2022 example reads district 0.9865 vs high school 0.991. Gold has `764`/NULL 0.9865 and `764`/`0191` 0.991.
- The KIPP 761/0212 example reads "0 in 2021 and 1.0 in 2022". Gold has `(2021, 0.0), (2022, 1.0)`.
- "13 of this topic's 14": CTAE has 14 zero cells left after the joint stage, 13 are masked, and 1 remains (`761/0212`).

## Value-Level Spot Checks

**Full-table trace.** I re-derived all 3,476 rows from openpyxl reads of the five workbooks (first sheet; the 2025 workbook's only sheet is named `2023`). Every non-NULL cell is bit-identical to gold (3,026/3,026). Every NULL in gold is either a bronze `NA`/`TFS` cell (2022-2025: 94 / 97 / 101 / 98, the same as the gold NULL counts) or a 2021 masked zero (60 = 47 joint + 13 lookback).

**Extreme rows (per-year minimum and maximum from manifest `metric_stats`):**

| year | entity | bronze value | expected | gold | verdict |
|---|---|---|---|---|---|
| 2025 min | `7820618`/NULL Coastal Plains HS network (district row) | `35.11` | 0.3511 | 0.3511 | MATCH |
| 2025 min | `7820618`/`0618` Coastal Plains High School | `35.11` | 0.3511 | 0.3511 | MATCH |
| 2025 next | `644`/`0810` Elizabeth Andrews High School | `38.46` | 0.3846 | 0.3846 | MATCH (bronze doc: "Elizabeth Andrews High School (CTAE 38.46)") |
| 2025 next | `7820108`/`0108` Mountain Education High School | `40.00` | 0.4 | 0.4 | MATCH (bronze doc sample row) |
| 2025 max | `601`/NULL district row (one of 207 cells at 100.00) | `100.00` | 1.0 | 1.0 | MATCH |
| 2024 min | `7820613`/NULL Foothills Regional HS network | `24.29` | 0.2429 | 0.2429 | MATCH |
| 2023 min | `7820613`/NULL Foothills network | `24.75` | 0.2475 | 0.2475 | MATCH |
| 2022 min | `644`/`0810` Elizabeth Andrews HS | `15.79` | 0.1579 | 0.15789999999999998 | MATCH (float repr) |
| 2021 min (global min) | `761`/`0212` KIPP Atlanta Collegiate Academy | `(100, 100, 100, 0)` | 0.0 (kept: numeric `100` in 2022) | 0.0 | MATCH (documented preserved zero) |

**State rows (one per year):** bronze `96.71 / 97.12 / 97.75 / 98.24 / 98.45` become gold `0.9671 / 0.9712 / 0.9775 / 0.9824 / 0.9845`, all MATCH. The 2025 value 98.45 matches GaDOE's statewide cohort-2025 CTAE graduation rate, as reported in district releases (Rockdale County, Savannah-Chatham, 2026-01).

**Ordinary 2025 entities (bronze verbatim, then gold):**
- `748`/`ALL` Ware County: `99.66` becomes 0.9966. MATCH (bronze doc sample row).
- `633`/`0707` Hillgrove High School: `99.64` becomes 0.9964000000000001. MATCH.
- `625`/`0411` Islands High School: `100.00` becomes 1.0. MATCH.
- `625`/`ALL` Savannah-Chatham: `97.18` becomes 0.9718. MATCH.
- `722`/`ALL` Rockdale County, bronze row `('2025','722','Rockdale County','ALL','All Schools','99.79','99.40','100.00','99.38')`: CTAE becomes 0.9938. MATCH. Rockdale's own release gives "99.38% for the Class of 2025" and AA 99.79 / WL 99.40 / FA 100, which equals all four bronze columns, so the columns are not swapped.

**One ordinary entity in earlier years** (single era): `625`/`0411` Islands HS, bronze CTAE `99.01` (2021), `99.07` (2022), `98.92` (2024), becomes gold 0.9901 / 0.9907 / 0.9892. MATCH.

**4c Sentinel year attribution (Risk 3):** PASS. The year-bearing artifact here is the sheet name: the 2025 workbook's only sheet is `2023` (openpyxl `sheetnames: ['2023']`). Gold `year=2025` holds 703 rows from the 2025 file, and `year=2023` holds 694 rows, the 2023 file's count. Every 2025 bronze row has `COHORT YEAR = "2025"`. `ZERO_ENCODED_YEAR` / `LOOKBACK_YEAR` are mask constants, not parsed from strings.

**4d Aggregate rows (Risk 4):** District and state rows come from bronze, so I ran the feasibility screen. There are no completer counts, so the only screen possible is: a district whose school rows are all non-NULL should have a rate inside [min, max] of those rows.
- 2021: 0 of 157 fully reported districts fall outside; 2022: 1 of 139; 2023: 0 of 139; 2024: 1 of 140; 2025: 2 of 138.
- The 2025 cases are both single-school districts:
  - `609` Ben Hill County: bronze `('609','ALL',…,'96.46')` vs `('609','0291',…,'98.20')`. Its second school `609/0392` Hurricane Transition Academy left the 2025 file; it was NULL in 2022-2024.
  - `764` Buford City: `98.50` vs `98.87`.
- No district row is NULL while one of its schools is reported, in any year.
- This is the documented published-aggregate pattern (limitations: "District and state rows are published aggregates, not roll-ups … e.g. single-school Buford City 2022"). Gold equals bronze and nothing is provably impossible without counts. PASS.

**4e Dedup tie-break (Risk 5):** N/A. There is one file per year and no overlap years. `(SYSTEM ID, SCHOOL ID)` is unique in 2025 (bronze doc). The validator's `grain_uniqueness` passes and gold rows equal bronze rows.

**4f Suppression semantics:** PASS.
- `NA`: 2025 `611`/`0307` Price Academy `('NA','NA','NA','NA')` becomes NULL; 2025 `622`/`0112` KidsPeace `NA` becomes NULL.
- `TFS`: 2025 `731`/`ALL` Taliaferro County CTAE `TFS` becomes NULL.
- 2021 joint mask: `622`/`112` KidsPeace `(0, 0, 0, 0)` becomes NULL. Its 2022 row is `('NA','NA','NA','TFS')`.
- 2021 lookback mask: `612`/`115` Bleckley County Success Academy, CTAE `0`, becomes NULL. Its 2022 CTAE is `'TFS'`, and the same district's 2021 rows are district CTAE `100` and high school CTAE `100`.

## Validation Cross-Read

- `_validation.json`: `passed: true`, 24 pass / 0 fail / 0 warning (timestamp 2026-10-24T23:25:55, after manifest `generated_at` 23:24:55). `contract_parquet_schema` ("All 15 parquet file(s) match the contract"), `contract_quality_sql` ("All 4 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` all pass. The FK check covers 199 district keys and 521 school keys. All 9 new 2025 identities resolve in the rebuilt dimensions: 0 2025 district codes and 0 2025 school keys are missing.
- `schema_hash`: `594f582de7e867f9ceb73dd0ddc55c92e61ffccfddef09fbf0b3dfa5d5e122d8`, unchanged from the pre-refresh contract. `version` 1.1.0 is unchanged, which is correct: the change adds a year, not a schema change.
- **§4b masking audit:** PASS.
  - `_apply_joint_mask` is recorded in the manifest as 47 rows, years [2021]. `_apply_lookback_mask` is recorded as 13 cells, years [2021].
  - My independent re-implementation gives `stage-1 joint rows: 47  stage-2 lookback cells: {'aa': 21, 'wl': 101, 'fa': 36, 'ctae': 13}` and `2021 zero cells remaining: {'aa': 1, 'wl': 4, 'fa': 3, 'ctae': 1}`.
  - Both masks are documented in the column `null_meaning` and the limitations.
  - They are enforced by transform-time hard assertions, the `proportion` [0, 1] range check, and `no_zero_rates_from_2022`.
  - The lookback premise still holds: the 2022 rate columns contain only `NA`/`TFS` as non-numeric tokens and no empty cell.
- **§15b quality coverage:** adequate. The checks are `non_empty`, `ctae_pathway_rate_within_unit_interval`, `one_state_row_per_year` (true for 2025) and `no_zero_rates_from_2022` (true for 2025: 0 zero cells). The cross-sibling invariants (joint mask, identical row sets) cannot be written as single-table SQL and are covered by the shared module's assertions. One optional hardening is a "state row non-NULL" check (the state value is non-NULL in all five years). It is not required.
- **v1 parity** (script output, verbatim):

```
pathway keys in v1 baseline: ['education/georgiainsights/pathway_graduation_rate']
N/A — no v1 baseline entry for education/georgiainsights/pathway_completion_ctae
```

  Approval-baseline regression (stronger than v1 here), verbatim:

```
approved baseline : 4a12b9c415c22170776757c18f446fbe598cb51513bbfc5a0f819fd401e1a130
snapshot (pre)    : 4a12b9c415c22170776757c18f446fbe598cb51513bbfc5a0f819fd401e1a130
current 2021-2024 : 4a12b9c415c22170776757c18f446fbe598cb51513bbfc5a0f819fd401e1a130
current all       : 0b77e3aa0a181c9acd3c8cfd75d6fa640274a54c4775cbf20a408aa9cdd2dd37
```

  The full-topic hash differs from the approved baseline only because the `year=2025` partition was added. Re-approval is needed to capture the new baseline.

## Cross-Era Consistency

- **Single era** (`era_1_2021_2025`). The 2025 header is `['COHORT YEAR', 'SYSTEM ID', 'SYSTEM NAME', 'SCHOOL ID', 'SCHOOL NAME', 'ADVANCED ACADEMIC', 'WORLD LANGUAGE', 'FINE ARTS', 'CTAE']`, the same names and order as 2021-2024.
- **Regression 2021-2024 vs the pre-refresh snapshot:** rows per year and level are identical (2,773 rows; 0 rows only in the old snapshot, 0 only in the new gold), there are 0 NULL-safe value diffs and 0 level-file diffs, and all 12 files are byte-identical. Rebuilding the education dimensions today did not touch the fact gold, as expected, since the fact table holds no names.
- **Cross-year NULL sweep:** no flags. CTAE NULL share by year is 8.7% / 13.6% / 14.0% / 14.4% / 13.9%. The 2021 value is lower because of zero-encoding; the 2025 value is in line with 2022-2024.
- **Level continuity:** state values run 0.9671, 0.9712, 0.9775, 0.9824, 0.9845. Ratios of the all-row means between adjacent years are 1.0123, 1.0053, 1.0044, 1.0019. There are no jumps and no revert-the-next-year shifts.
- **Identity churn 2024 to 2025** (gold equals the bronze doc's list):
  - New (9): `667/1821`, `675/0805`, `682/0202`, `714/0111`, `776/0212`, `7820620` (district and school `0620`), `7830642` (district and school `0642`).
  - Gone (7): `609/0392`, `631/0381`, `644/0500`, `644/0503`, `674/1051`, `7830310` (district and school `0310`).

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Rename-coverage guard raises on any missing `COLUMN_RENAME_MAP` key; names are dropped deliberately. |
| Era routing | PASS | `detect_era_by_columns` matched the 2025 file to the single signature (manifest `era_1_2021_2025`); the rename is a label-only change. |
| Filter logic | PASS | No filters (`total_filtered` 0); gold rows = bronze rows every year. |
| Normalization map completeness | N/A | No categorical maps; suppression vocabulary (`NA`/`TFS`) complete vs bronze for 2025. |
| `strict=False` casts | PASS | Rate casts run after `NA`/`TFS` become NULL at read. Gold NULL count equals bronze marker count in every NA/TFS year (2022-2025: 94/97/101/98), so no numeric cell was lost to a failed cast. |
| Dedup keys and tie-break | PASS | Collision guard first, then defensive dedup (a no-op). The new comment ("tie-break … moot") is accurate. |
| Year extraction | PASS | `COHORT YEAR` with a filename cross-check; the 2025 sheet name `2023` is never consulted. |
| Shared-helper refactor (`_read_one_file`, `_apply_joint_mask`, year cast folded into the rate `with_columns`) | PASS | Moving code into `_read_one_file`, and the empty-file `return None` that replaces `continue`, keeps the same manifest recording order. The year and rate casts have no dependency, so folding them together changes nothing. `_apply_joint_mask` counts on the pre-mask frame, as before. Evidence: byte-identical 2021-2024 gold, and the asserted counts 47 / 21 / 101 / 36 / 13 held in this run (any mismatch raises). |
| §4b masks (Step 5b) | PASS | Both masks are ledgered, documented, asserted and range-guarded (above). |

## NEEDS_JUDGMENT

### Judgment Call 1: The sibling topics have not been refreshed, so the shared row-set claim is false on disk
- **Severity if confirmed**: MEDIUM
- **Suspicion**: This topic's served `purpose` says the four pathway topics "All four read the same bronze workbooks and publish identical (year, district, school) row sets", and its limitations say the siblings "publish the other three areas over the identical row set". Today that holds only for 2021-2024. The three siblings were not re-run, and their transforms still describe 2021-2024 coverage. If CTAE 2025 ships alone, the served text is wrong and REST/MCP/Data Talk comparisons across the four areas for 2025 would find only CTAE.
- **Evidence available**: Gold on disk: `pathway_completion_advanced_academic years: [2021, 2022, 2023, 2024] rows: 2773 | ctae-only ids: 703 sib-only ids: 0`, and the same for `_fine_arts` and `_world_language`. The sibling transforms still say 2021-2024, for example `pathway_completion_advanced_academic/transform.py:367` "is 2021-2024; a 2025 source file exists upstream but is not yet ingested." The same appears at `pathway_completion_world_language/transform.py:382` and in the year spans of `pathway_completion_fine_arts/transform.py:181,203`. Because the shared reader now ingests 2025 for every caller, re-running a sibling without these prose edits would ship a contract that contradicts its own gold.
- **Why uncertain**: This is release sequencing, not a CTAE defect. The pre-refresh snapshots exist for all four siblings, so the refresh may already be planned for them.
- **Location**: The other three `src/etl/education/georgiainsights/pathway_completion_*/transform.py` files (prose only), and their gold.
- **If confirmed, suggested fix**: Apply the same 2021-2025 prose updates to the three sibling transforms, re-run them (the shared helper's assertions will re-verify the joint and lookback counts), review them, and publish and re-approve all four together. Do not promote CTAE 2025 alone.

## Notes

- **Schema and validation:** `schema_hash` 594f582de7e867f9ceb73dd0ddc55c92e61ffccfddef09fbf0b3dfa5d5e122d8; validation 24 pass / 0 fail / 0 warning; manifest has no `read_loss` section (0 events) and `masked_values` 47 + 13 (2021).
- **External cross-checks of the 2025 file:**
  - The state CTAE value 98.45 and Rockdale's four area rates match published releases exactly.
  - Morgan County (`704`, 2025 bronze `100.00`) matches its reported 100%.
  - DeKalb (`644`, `97.53`) matches its reported "98%" after rounding.
  - Savannah-Chatham does not match. It reports "99%" for 2024-25, while the GaDOE file has `625` = `97.18`. Its earlier releases (98.3% for 2023, 97.6% for 2024) also differ from the file (97.71, 97.70). SCCPSS evidently uses its own computation. Gold faithfully mirrors GaDOE's file, so this is not a gold defect, but do not cite SCCPSS's figures against this topic.
- **Dimension observation (out of scope here):** the schools dimension name for the new 2025 school `682/0202` is `Virtual Preparatory Academy Of Ga A`, a 35-character cut. The Pathways 2025 bronze carries the full `Virtual Preparatory Academy of GA @ Jenkins`, but the dimension build does not read this bronze, and the name is not listed in `src/etl/education/school_name_repairs.csv`. It surfaces in this topic's joined `school_name`. If wanted, fix it in the dimension build (e.g. `SCHOOL_NAME_OVERRIDES`), not here.
- **Stale internal doc wording (not served):** the bronze doc's "2025 file" section still says the era key "is named `era_1_2021_2024`". The rename to `era_1_2021_2025` has since landed. The transform's `notes=` (which hold the 98.45 press-release value) are unused by `write_data_dictionary` (`metadata.py`: "Accepted for backward compatibility; unused"), so that evidence lives only in source and the bronze doc. That is fine.
- **Preserved zero:** the single preserved 2021 CTAE zero (`761/0212` KIPP Atlanta Collegiate Academy) is unchanged and documented. It was owner-confirmed on 2026-09-05.
- **Scratch scripts:** `<scratchpad>/pathway/` (`rederive.py`, `regress.py`, `checks2.py`, `hashes.py`, `nullsweep.py`, `trace2021.py`).
