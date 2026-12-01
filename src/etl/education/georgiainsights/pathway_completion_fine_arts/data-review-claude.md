# Data Review: pathway_completion_fine_arts

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

The 2025 refresh is correct. An independent openpyxl re-derivation of all five bronze workbooks (first sheet, documented rules: `ALL` -> NULL, zfill, `NA`/`TFS` -> NULL, /100, the two-stage 2021 mask rebuilt from the docs) reproduces every gold cell, bit-exact: 3,476 bronze rows = 3,476 gold rows, 0 unmatched either way, 0 value mismatches, 2,659 / 2,659 numeric cells identical. The new year 2025 (703 rows; the workbook's only sheet is named `2023`, the year comes from `COHORT YEAR = "2025"`) carries 530 numeric `FINE ARTS` cells and 173 markers (67 `NA` + 106 `TFS`), all NULL in gold, and it is not a relabeled copy of 2023 (3 of 375 non-trivial matched cells equal). 2021-2024 are byte-identical to the pre-refresh snapshot: all 12 parquet files hash the same, and the 2021-2024 subset of current gold hashes to `topic-status.yaml`'s approved baseline `e86f9f5d…`. v1 parity: N/A. This topic was created in the 2026-07 §2a split and has no `v1-baseline.yaml` entry. No required fixes and no judgment calls. The topic needs re-approval, because the full gold hash now includes the 2025 partition.

## Manifest Verification

**Preconditions.** All six artifacts exist (`transform.py`, the shared module `_pathway_completion_shared.py`, the shared `bronze-data-structure.md` under `data/bronze/education/georgiainsights/pathway_graduation_rate/`, 15 gold parquet files, the contract, `_transform_manifest.json`, `_validation.json`).

- **Freshness:** transform mtime `2026-10-25T00:01:07Z`, then manifest `generated_at` `2026-10-25T00:25:05Z`, then validation `2026-10-25T00:30:01Z`, so the artifacts are FRESH. The shared module's mtime is `2026-10-24 23:24Z`, also before the manifest.
- **Validation:** `passed: true` (24 pass / 0 fail / 0 warning).
- **Read loss:** the manifest has no `read_loss` section, so 0 events.
- **Bronze freshness:** `scripts/check_bronze_freshness.py education georgiainsights pathway_graduation_rate` returns `PASS: all 5 bronze file checksums match; no unanalyzed files`.

### Categorical map table

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | 0 | N/A. Manifest `categorical_mappings` is `{}`. Gold columns are `year`, `district_code`, `school_code`, `fine_arts_pathway_rate` (no `demographic`, no categorical). |

The only recode is the geography sentinel `"ALL"` -> NULL. For 2025:

| bronze | gold | correct? |
|---|---|---|
| `SYSTEM ID = "ALL"` (2025: 1 row) | state row, `district_code` NULL, `school_code` NULL | Yes. `one_state_row_per_year` passes; the 2025 `states.parquet` has 1 row. |
| `SCHOOL ID = "ALL"` with a numeric `SYSTEM ID` (2025: 199 `ALL` cells minus the state row = 198) | district row, `school_code` NULL | Yes. The 2025 `districts.parquet` has 198 rows, matching the doc's Statistics table. |
| 2025 `SYSTEM ID` widths 3 (668 codes + `ALL`) / 7 (34 rows, 17 networks) | `'625'` / `'7820108'` | Yes. zfill(3) passes the 7-digit codes through. All 17 2025 network codes resolve in the districts dim (7 `state_charter`, 10 `commission_charter`). |
| 2025 `SCHOOL ID` uniformly 4-char (504 school rows; the other 199 cells are `ALL`) | unchanged by zfill(4) | Yes. 0 duplicate `(SYSTEM ID, SCHOOL ID)` keys and 0 whitespace-padded ID or `FINE ARTS` cells in 2025. |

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
- **Manifest vs the pre-refresh snapshot manifest:** 2021-2024 `row_counts.by_year` and `metric_stats` are identical, and `masked_values` is identical (47 joint + 36 lookback, years `[2021]`). The only other changes are the era label (`era_1_2021_2024` -> `era_1_2021_2025`) and the added 2025 file.
- **2025 identity churn:** the 9 new identities (e.g. `667/1821` Devereux Ackerman Academy, `7830642` + `0642` Destinations Career Academy) are in gold. The 7 gone identities (e.g. `609/0392`, `674/1051`, `7830310`) are absent from 2025 gold. The bronze-to-gold full join has 0 orphans on either side.
- **Sibling row sets:** identical `(year, district_code, school_code)` sets to `pathway_completion_advanced_academic` and `pathway_completion_ctae` (3,476 each, 0 rows only on one side). Over 2021-2024 they are also identical to `pathway_completion_world_language` (2,773 / 2,773). World Language's 2025 refresh is in progress and not yet in its gold, so that is noted here and not raised as a finding.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `COHORT YEAR` | `year` (Int32) | MAPPED. In-file value, one value per file, cross-checked against the filename year (raises otherwise). 2025: `"2025"` on all 703 rows, although the sheet is named `2023`. |
| `SYSTEM ID` | `district_code` (Utf8) | MAPPED. `"ALL"` -> NULL before zfill(3); 7-digit codes preserved. |
| `SYSTEM NAME` | — | CORRECTLY EXCLUDED. Districts-dimension attribute, dropped explicitly. The 2025 network rename (`State Charter Schools-` -> `State Specialty Schools I-/II-`) affects names only; codes are unchanged. |
| `SCHOOL ID` | `school_code` (Utf8) | MAPPED. `"ALL"` -> NULL before zfill(4). |
| `SCHOOL NAME` | — | CORRECTLY EXCLUDED. Schools-dimension attribute. 2025 has 6 trailing-space names, which never reach the fact table. |
| `ADVANCED ACADEMIC` / `WORLD LANGUAGE` / `CTAE` | — | CORRECTLY EXCLUDED. Sibling topics' metrics; used here only as inputs to the joint 2021 mask before column selection. |
| `FINE ARTS` | `fine_arts_pathway_rate` (Float64, `unit: proportion`, key metric) | MAPPED. `cast(Float64, strict=False) / 100.0` |

No gold column lacks a bronze source. `COLUMN_RENAME_MAP` has 7 entries; all 7 appear in every file's manifest `bronze_columns` (2025 included), and a missing key raises.

**Contract prose fidelity (contradictions only).** I audited the refreshed served text (`purpose`, `limitations`, `null_meaning`, column descriptions, the two authored quality-check descriptions) against the bronze doc and bronze. The contract diff vs the pre-refresh contract touches prose, the 2025 example queries, `year_range`, and `available_years` only; `schema_hash` is unchanged and `version` stays 1.1.0, which is correct for an added year with no schema change. Each 2025-dependent claim holds:

- "2021-2025" coverage: true.
- `NA`/`TFS` in "2022-2025": 2025 has only these two tokens.
- "uniformly 4-char format of 2024-2025": 2025 school IDs are all 4-char.
- "exactly one state aggregate row … all five bronze files": true.
- "verified 0 zero cells in every 2022-2025 bronze file": 2025 has 0 `FINE ARTS` zeros.
- "36 of this topic's 39" and "in this topic: 3, all absent from 2022 — 721/0391, 721/0392, 772/0110": independently reproduced.

No contradictions found. The transform's `notes=` list (which cites CTAE 98.45% for 2025; bronze 2025 state `CTAE = 98.45`) is not served (`metadata.py`: "Accepted for backward compatibility; unused").

## Value-Level Spot Checks

Bronze values below come from openpyxl (`load_workbook(...).worksheets[0]`, `values_only=True`), independent of the shared reader. Gold lookups are on `(year, district_code = SYSTEM ID.zfill(3) | NULL for "ALL", school_code = SCHOOL ID.zfill(4) | NULL for "ALL")`. Expected gold = bronze / 100.

**Full-table reconciliation (every row, every year).** 3,476 / 3,476 joined, 0 value mismatches, 2,659 / 2,659 non-null cells bit-exact, 0 detail-level file mismatches. The independent mask rebuild matched the transform's hard-asserted counts: `stage-1 joint rows: 47  stage-2 lookback cells: {'aa': 21, 'wl': 101, 'fa': 36, 'ctae': 13}`. After both stages, 3 Fine Arts zeros remain in 2021: `721/0391` Alternative Education Center at Morgan, `721/0392` Performance Learning Center, and `772/0110` Morris Innovative High School, all raw `0`, all absent from 2022. Gold NULLs per year are 83 / 195 / 187 / 179 / 173. In 2021 that is 47 joint + 36 lookback; in 2022-2025 it equals the bronze `NA`+`TFS` counts exactly.

### 4a Extreme rows (per-year min and max; the global min is 2021 0.0, the global max 1.0)

| year | extreme | bronze row | bronze `FINE ARTS` | expected | gold | verdict |
|---|---|---|---|---|---|---|
| 2025 | MIN | `7820108`/`0108` State Specialty Schools I- Mountain Education High School (AA `58.33`, WL `TFS`, CTAE `40.00`) and its network district row `7820108`/`ALL` | `17.07` | 0.1707 | 0.17070000000000002 on both rows (float artifact of 17.07/100, identical to the independent division) | MATCH. Extreme but conceivable: a dropout-recovery school whose history is 17.95 / 22.33 / 30.14 / 31.71 / 17.07 for 2021-2025. The next lows are all alternative or online schools: Foothills Regional `7820613` `37.50`, Coastal Plains `7820618` `39.39`, Gwinnett Online Campus `667/1214` `72.09`; then the next value is `86.44`. |
| 2025 | MAX | `601`/`ALL` Appling County | `100.00` | 1.0 | 1.0 | MATCH. 269 bronze `100.00` cells = 269 gold 1.0 cells. |
| 2024 | MIN | `7820618`/`ALL` State Charter Schools- Coastal Plains High School | `21.43` | 0.2143 | 0.2143 | MATCH (manifest min 0.2143) |
| 2024 | MAX | `603`/`ALL` Bacon County | `100.00` | 1.0 | 1.0 | MATCH (209 at max) |
| 2023 | MIN | `7820613`/`ALL` Foothills Charter High School | `22` | 0.22 | 0.22 | MATCH |
| 2023 | MAX | `605`/`ALL` Baldwin County | `100` | 1.0 | 1.0 | MATCH (188) |
| 2022 | MIN | `7820613`/`ALL` Foothills Charter High School | `18.18` | 0.1818 | 0.1818 | MATCH |
| 2022 | MAX | `601`/`ALL` Appling County | `100` | 1.0 | 1.0 | MATCH (146) |
| 2021 | MIN | `721`/`391` Richmond County / Alternative Education Center at Morgan | `0` | 0.0 (identity absent from 2022, so preserved) | 0.0 | MATCH |
| 2021 | MAX | `601`/`ALL` Appling County | `100` | 1.0 | 1.0 | MATCH (246) |

### 4b Ordinary traces (single era; 2025 first)

| year | bronze row | `FINE ARTS` | gold key | gold | verdict |
|---|---|---|---|---|---|
| 2025 | `ALL`/`ALL` All Systems (AA `99.70`, WL `99.39`, CTAE `98.45`) | `98.29` | `(NULL, NULL)` | 0.9829000000000001 | MATCH |
| 2025 | `633`/`0707` Cobb County / Hillgrove High School | `97.52` | `('633','0707')` | 0.9752 | MATCH |
| 2025 | `625`/`ALL` Savannah-Chatham County | `98.64` | `('625', NULL)` | 0.9864 | MATCH |
| 2025 | `625`/`0411` Islands High School | `100.00` | `('625','0411')` | 1.0 | MATCH |
| 2025 | `748`/`ALL` Ware County | `100.00` | `('748', NULL)` | 1.0 | MATCH |
| 2025 | `7820120`/`ALL` (network row) | `94.00` | `('7820120', NULL)` | 0.94 | MATCH (7-digit code preserved) |
| 2025 | `607`/`3052` Winder-Barrow High School | `99.14` | `('607','3052')` | 0.9914 | MATCH |
| 2024 | `ALL`/`ALL` (CTAE `98.24`) | `97.89` | `(NULL, NULL)` | 0.9789 | MATCH |
| 2023 | `625`/`ALL` | `97.89` | `('625', NULL)` | 0.9789 | MATCH |
| 2022 | `625`/`411` Islands HS (3-char ID) | `95.51` | `('625','0411')` | 0.9551 | MATCH |
| 2021 | `748`/`195` Ware County HS (3-char ID) | `95` | `('748','0195')` | 0.95 | MATCH |

**Regression of 2021-2024 vs the pre-refresh snapshot** (`gold_before/pathway_completion_fine_arts`):

- **Byte hashes:** all 12 per-file sha256 values are identical (e.g. 2021 `schools.parquet` `7905af0511c0e698` = `7905af0511c0e698`).
- **Rows per year and level:** identical.
- **NULL-safe value diff on `(year, district_code, school_code)`:** 2,773 / 2,773 joined, 0 only-old, 0 only-new, 0 value diffs, 0 level-file diffs. Schemas are identical.
- **NULL / zero counts per year:** unchanged (2021 83 / 3; 2022 195 / 0; 2023 187 / 0; 2024 179 / 0).

The education dimensions rebuilt today did not touch the fact gold.

### 4c Sentinel year-attribution (Risk 3)

No year-bearing strings are parsed. `year` comes from the in-file `COHORT YEAR`, which must have exactly one value per file, cross-checked against the filename year (raises otherwise). The only year literals are `ZERO_ENCODED_YEAR = 2021`, `LOOKBACK_YEAR = 2022`, and `zero_is_real_from_year=2022`.

The 2025-specific risk is the sheet name `2023`. Three checks rule it out:

- The reader opens the first sheet, and the 2025 gold equals openpyxl `worksheets[0]` of the 2025 file cell for cell.
- Gold `year=2023` is byte-identical to the snapshot, so it was not overwritten.
- The 2025 data are not a copy of the 2023 file. On matched identities with both cells numeric, raw `FINE ARTS` is equal in 132 of 504 pairs, almost all at `100`. Excluding pairs where both are `100`, it is equal in 3 / 375 for 2023 vs 2025, comparable to 1 / 383 for 2024 vs 2025 and 4 / 397 for 2023 vs 2024. The 2025 state CTAE `98.45` also matches GaDOE's cohort-2025 release cited in the bronze doc (Correction 5).

PASS.

### 4d Aggregate-row reconciliation (Risk 4): aggregates come from bronze

This is a rate-only feasibility screen, because no counts are published.

- **State row within the non-null district range every year:** 2025 0.9829 in [0.1707, 1.0] (156 districts); 2021-2024: 0.967 in [0.1282, 1.0], 0.9674 in [0.1818, 1.0], 0.9735 in [0.22, 1.0], 0.9789 in [0.2143, 1.0]. The 2021 district minimum is now 0.1282 rather than the prior review's 0.0, because the lookback mask NULLed the 2021 district-row zeros.
- **Impossible-marker screen, 2022-2025:** 0 cases of a district `NA`/`TFS` with a numeric school row, 0 cases of a district `NA` with a `TFS` school, and 0 school rows without a district row.
- **District vs its school rows** (where every school row is numeric; 111 districts in 2025): outliers are 2022 `618` Butts County (pre-existing, `97.14` vs `98.55`), plus two new 2025 cases:
  - `609` Ben Hill County: bronze `609`/`ALL` `FINE ARTS = 93.55` vs its only listed school `609`/`0291` Fitzgerald High School `96.67`. Its second school `609/0392` Hurricane Transition Academy (FA `NA` in 2022 and 2024, `TFS` in 2023) left the 2025 file.
  - `674` Heard County: bronze `674`/`ALL` `95.45` vs `674`/`0110` Heard County High School `97.67`. `674/1051` Arrow Academy Alternative School (FA `NA` in 2022-2024) left the 2025 file.

  Both are the districts whose second school dropped out of the 2025 school-level file, consistent with completers counted at the district but not at a listed school. Both values trace verbatim, and the contract `limitations` already disclose that district rows "are published aggregates, not roll-ups of the listed school rows". No transform defect.

No `.mean()` on percentages: the transform derives no aggregates. PASS.

### 4e Dedup tie-break (Risk 5)

N/A. There is one file per year and no overlap years (`files_processed` maps five files to five distinct years, single era `era_1_2021_2025`). 2025 has 0 duplicate bronze keys, and bronze == gold per year.

### 4f Suppression semantics (2025)

| year | marker | bronze row | gold | verdict |
|---|---|---|---|---|
| 2025 | `NA` | `731`/`ALL` Taliaferro County, `FINE ARTS='NA'` (AA, WL, CTAE `TFS`) | `('731', NULL)` NULL | MATCH |
| 2025 | `NA` | `667`/`1821` Devereux Ackerman Academy - Gwinnett (new identity), all four `NA` | `('667','1821')` NULL | MATCH |
| 2025 | `NA` | `7830642`/`ALL` Destinations Career Academy of Georgia (Virtual) (new network), all four `NA` | `('7830642', NULL)` NULL | MATCH |
| 2025 | `TFS` | `602`/`0103` Atkinson County High School, `FINE ARTS='TFS'` | `('602','0103')` NULL | MATCH |
| 2025 | `TFS` | `602`/`ALL` Atkinson County, `FINE ARTS='TFS'` | `('602', NULL)` NULL | MATCH |
| 2021 | lookback-masked zero | `609`/`392` Hurricane Transition Academy `(0, 0, 0, 100)`; 2022 `FINE ARTS='NA'` | `('609','0392')` NULL | MATCH |
| 2021 | lookback-masked zero | `619`/`ALL` Calhoun County `(100, 100, 0, 92.59)` | NULL | MATCH |

**2025 marker totals.** `NA` 67 + `TFS` 106 = 173 gold NULLs (districts 12 `NA` + 30 `TFS`, schools 55 + 76). Gold NULL where bronze is numeric: 0. Gold non-NULL where bronze is a marker: 0. Every 2025 numeric cell has exactly 2 decimals, and none is 0.

## Validation Cross-Read

- **5a.** `_validation.json` (2026-10-25T00:30:01Z): 24 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (4 checks incl. `no_zero_rates_from_2022` and `one_state_row_per_year`), `grain_uniqueness`, and `foreign_keys` all pass (`district_code -> districts: all 199 keys resolve`; `school_code -> schools: all 521 keys resolve`). `geography_nulling` passes at all three levels, and `null_rate_spikes` passes. Contract `schema_hash` `4d599a4cc76197900eedc837659b4067e70ee08c5e007a62926a041b8edebd29` is unchanged from the pre-refresh contract.
- **5b §4b masking audit.** The two masks live in the shared module (`_apply_joint_mask`, `_apply_lookback_mask`; there are no `_null_*` helpers in this transform). Both are recorded in `masked_values`, with counts 47 and 36, reasons, and years `[2021]`. I re-verified both counts independently from bronze, and 47 + 36 = 83 equals the gold 2021 NULL count. Both are documented in `null_meaning` and `limitations`. The range guard `fine_arts_pathway_rate_within_unit_interval` is present. Both counts are hard-asserted (`EXPECTED_2021_MASKED_ROWS`, `EXPECTED_2021_LOOKBACK_MASKED_CELLS`). The 2025 file cannot move them, since the masks read only 2021 and 2022, and the run log shows both unchanged. PASS.
- **5c §15b coverage judgment.** Quality checks: `non_empty`, the unit-derived range check, `one_state_row_per_year`, and `no_zero_rates_from_2022`. The last one now earns its keep: the 2025 file is the first new year it guards, and it passes (0 zero cells). A single-metric, no-count table has no partition-sum or co-null invariants, and identical sibling row sets are cross-topic (not expressible in one contract). Nothing missing. PASS.
- **5d v1 parity.** Script output verbatim:

```
DIFFERS from v1
  v1:  None
  now: f0a814a145195efe9ae20f799025674c439c7c1ae5a3e46e629420285c831976
```

  `v1-baseline.yaml` has no entry for `education/georgiainsights/pathway_completion_fine_arts`. The key was created in the 2026-07 §2a split; the baseline's `pathway_graduation_rate` entry is the retired four-column parent. So: **N/A, no v1 baseline**.

  Supplementary: the 2021-2024 subset of current gold hashes (same `_hash_paths` routine) to `e86f9f5d452f6c4045be90394fd0127be0206bdb80317cbd8c6254cb9e0253c3`, which equals both the pre-refresh snapshot and `topic-status.yaml`'s `approved_gold_sha256` (approved 2026-09-05). The full hash differs only by the added `year=2025` partition.

## Cross-Era Consistency

Single era (`era_1_2021_2025`, five files, identical 9-column header in the same order); no overlap years.

- **Cross-year NULL sweep (3c):** NULL share 12.1% / 28.3% / 26.9% / 25.5% / 24.6% for 2021-2025. No year is ~100% NULL, so the sweep is clean.
- **Year-over-year continuity (3d), state row:** 0.967 -> 0.9674 -> 0.9735 -> 0.9789 -> 0.9829, a smooth rise.
- **Medians and means:** per-year medians 0.9851 / 0.9821 / 0.987 / 0.9895 / 1.0, and means 0.9572 / 0.9655 / 0.9704 / 0.9729 / 0.9795. No >10x jumps and no scale shift. The 2025 median of 1.0 reflects 269 of 530 numeric cells at `100.00`, up from 209 of 522 in 2024.

The 2021 NULL rate is lower than in 2022+ because 2021 zero-encoded its suppression (masked to NULL in two stages). The 3 preserved zeros are documented.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | The rename-coverage guard raises on any missing `COLUMN_RENAME_MAP` key; the 2025 header is identical to 2024's. |
| Era routing | PASS | Single era. `detect_era_by_columns` matched the 2025 file to `era_1_2021_2025`; an unknown schema raises. |
| Filter logic | PASS | No filters (`filtered: 0` every year). The orphan `(ALL, concrete school)` quadrant raises if it ever appears; 0 in 2025. |
| Normalization map completeness | N/A | No categoricals. `"ALL"` -> NULL verified for 2025. |
| `strict=False` casts | PASS | 2025 has only `NA`/`TFS` non-numeric tokens, and 530 numeric + 173 marker = 703, so nothing was silently NULLed by the cast. |
| Dedup keys + tie-break | PASS | The collision guard runs first. The defensive dedup dropped nothing (0 duplicate bronze keys in 2025). |
| Year extraction | PASS | In-file `COHORT YEAR` (`"2025"` on all 703 rows), equal to the filename year; never the sheet name `2023`. |
| §4b masks (5b) | PASS | Joint 47 + lookback 36 recorded, documented, range-guarded, assertion-pinned, and unchanged by the refresh. |
| Shared-helper refactor | PASS | `_read_one_file` / `_apply_joint_mask` extraction and the merged year/rate cast. Behavior-preserving: 2021-2024 gold is byte-identical to the approved baseline. |

## Notes

- Contract `schema_hash` `4d599a4cc76197900eedc837659b4067e70ee08c5e007a62926a041b8edebd29` (unchanged), `version` 1.1.0 (correctly unchanged). Validation: 24 pass / 0 fail / 0 warning. Manifest `generated_at` 2026-10-25T00:25:05Z.
- **Re-approval needed.** `topic-status.yaml`'s `approved_gold_sha256` `e86f9f5d…` covers 2021-2024 only. The current full hash is `f0a814a1…`, so `check_approved_topics.py` will report drift for this topic until `/approve-topic` captures the new baseline.
- The prior review's (2026-09-05) three prose fixes and its judgment call are all resolved in the current transform and contract:
  - The 171 / 6 / 3 breakdown is served.
  - `zero_is_real_from_year=2022` is set.
  - `no_zero_rates_from_2022` is authored.
  - The per-column 2022 lookback mask was adopted.
- `pathway_completion_world_language` gold does not yet contain 2025 (its refresh is in progress). Its 2021-2024 row set matches this topic exactly.
- The 2025 district-vs-school outliers (Ben Hill `609`, Heard `674`) and the 2022 Butts County (`618`) case are bronze-published and reproduced verbatim. The contract's `limitations` example of the same phenomenon cites the CTAE sibling (Buford City 2022); it could cite this topic's own Ben Hill 2025 case, but that is a prose choice, not a contradiction.
- The 2025 all-students state rate is not yet in local gold (`graduation_rate_4_year_cohort` ends at 2024, 0.8544), so the "completer rates run well above the all-students rate" claim could not be checked in-platform for 2025. The bronze doc's cited release puts the 2025 overall rate 11.25 points below CTAE's 98.45, i.e. 87.20, well below this topic's 98.29.
- `fa_check_contracts.log` (the refresh session's `check_contracts.py` run) shows `LINT FAILED` for all 113 contracts, on `apiVersion must be one of ['v3.1.0', …]`. This is a local datacontract-cli version that predates ODCS v3.2.0, an environment issue common to every contract and not specific to this topic.
- Scratch scripts for this review are in `<scratchpad>/pathway/`: `fa_review_rederive.py`, `fa_review_regress.py`, `fa_review_checks.py`, `fa_review_misc.py`.
