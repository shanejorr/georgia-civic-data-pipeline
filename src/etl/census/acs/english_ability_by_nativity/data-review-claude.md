# Data Review: english_ability_by_nativity

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

PASS. I rebuilt the whole gold table from the 40 B16005 bronze files with my own code: my own cell-numbering map, SDU join, zero-rule MOE sums, and ratio-MOE math. I did not import the transform. The rebuild matches all 282,240 gold rows on every one of the 14 metric columns, with zero NULL-pattern mismatches and zero value mismatches. Integer counts match exactly, and the largest float difference is 4.2e-16. The pinned B16005 cell labels match the Census `groups/B16005.json` metadata in every vintage from 2020 to 2024.

v1 parity is N/A: the census domain postdates the v1 baseline, and the baseline has no entry for this topic. As Shane's guidance directs, the review did not flag the absent C16002 files (collected, not transformed), the wide ability-count shape, or the `pct_limited_english` name.

## Manifest Verification

**Preconditions**: FRESH. Transform mtime 22:11:53Z is earlier than manifest `generated_at` 22:12:18Z, which is earlier than the validation timestamp 22:13:16Z. `_validation.json` has `passed: true` (26 pass / 0 fail / 0 warning). The manifest has no `read_loss` section, so there were 0 events. `scripts/check_bronze_freshness.py` reports "PASS: all 60 bronze file checksums match; no unanalyzed files".

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| citizenship_status | 18 | 18 | 0 | PASS |
| language_group | 18 | 18 | 0 | PASS |

The manifest keys each served row by its **denominator cells**. The full member lists for each column are in the `row_design` note. The table below checks every map entry against the official Census labels, fetched from `api.census.gov/data/{v}/acs/acs5/groups/B16005.json` for all five vintages; the pinned `B16005_CELLS` labels showed 0 mismatches in every vintage.

| Bronze key | Official label (2024 metadata) | citizenship_status | language_group | Correct? |
|---|---|---|---|---|
| B16005_001 | `Estimate!!Total:` | all | all | YES |
| B16005_003+B16005_025 | `Native:!!Speak only English` + `Foreign born:!!Speak only English` | all | english_only | YES |
| B16005_004+B16005_026 | `Native:!!Speak Spanish:` + `Foreign born:!!Speak Spanish:` | all | spanish | YES |
| B16005_009+B16005_031 | `…!!Speak other Indo-European languages:` (both nativities) | all | other_indo_european | YES |
| B16005_014+B16005_036 | `…!!Speak Asian and Pacific Island languages:` (both) | all | asian_pacific_island | YES |
| B16005_019+B16005_041 | `…!!Speak other languages:` (both) | all | other | YES |
| B16005_002 | `Estimate!!Total:!!Native:` | native | all | YES |
| B16005_003 | `Total:!!Native:!!Speak only English` | native | english_only | YES |
| B16005_004 | `Total:!!Native:!!Speak Spanish:` | native | spanish | YES |
| B16005_009 | `Total:!!Native:!!Speak other Indo-European languages:` | native | other_indo_european | YES |
| B16005_014 | `Total:!!Native:!!Speak Asian and Pacific Island languages:` | native | asian_pacific_island | YES |
| B16005_019 | `Total:!!Native:!!Speak other languages:` | native | other | YES |
| B16005_024 | `Estimate!!Total:!!Foreign born:` | foreign_born | all | YES |
| B16005_025 | `Total:!!Foreign born:!!Speak only English` | foreign_born | english_only | YES |
| B16005_026 | `Total:!!Foreign born:!!Speak Spanish:` | foreign_born | spanish | YES |
| B16005_031 | `Total:!!Foreign born:!!Speak other Indo-European languages:` | foreign_born | other_indo_european | YES |
| B16005_036 | `Total:!!Foreign born:!!Speak Asian and Pacific Island languages:` | foreign_born | asian_pacific_island | YES |
| B16005_041 | `Total:!!Foreign born:!!Speak other languages:` | foreign_born | other | YES |

Ability cells: each group's four children (sub + 1 through sub + 4) are, in order, `Speak English "very well"`, `"well"`, `"not well"`, and `"not at all"`. For example, `B16005_005 = Native:!!Speak Spanish:!!Speak English "very well"` and `B16005_045 = Foreign born:!!Speak other languages:!!Speak English "not at all"`. They map to `num_speak_english_very_well`, `_well`, `_not_well`, and `_not_at_all`. `num_limited_english` is well + not well + not at all, which is the Census "less than very well" definition. The transform asserts at import that all 45 pinned cells land on at least one served row. My rebuild confirms each ability column value by value.

- **2a Completeness**: every documented axis value is seen: the 3 nativity values, 6 language values, and 4 abilities, which are served as wide columns.
- **2c Contract cross-check**: `gold_values_produced` equals the contract enum for both columns ({all, native, foreign_born} and the 6-value language enum).
- **2d**: `unmapped_count` is 0 for both columns.
- **2e Asian/PI conflation (Risk 1)**: N/A. The table has no `demographic` column (script output: `SKIP: no demographic column`; grep output: `NO_NHPI_LABEL_IN_BRONZE`). The closest analog is language, not race: `asian_pacific_island` is the Census's own combined label "Asian and Pacific Island languages", and it is served as the combined group. Correct.
- **2f Mutual exclusivity (Risk 6)**: PASS, single convention. B16005 publishes only native and foreign born, with no naturalized or noncitizen rows, so no rollup sits beside its split. `citizenship_status` is a documented hierarchy (all = native + foreign_born), and `language_group` is a partition. Both are enforced by contract SQL.

**Row-count reconciliation** (manifest `row_counts` compared with the actual parquet):

| Year | Bronze rows (1+159+182+2796) | Explicitly filtered | Gold rows | Check |
|------|------|------|------|------|
| 2020–2024 (each) | 3,138 | 2 (SDU `00003` Fort Stewart, `99999` Remainder of Georgia) | 56,448 = 3,136 × 18 | exact |

- Gold per year by level: state 18, county 2,862 (159 × 18), district 3,240 (180 × 18), tract 50,328 (2,796 × 18).
- **3b**: actual parquet rows = 282,240 = manifest `total_gold`.
- Expansion factor 17.9885 = (3,138 − 2) × 18 / 3,138, the same in every year.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename vintage | year | MAPPED |
| state + county | county_fips | MAPPED |
| school district (unified) | district_code (via standard-district SDU map) | MAPPED |
| state + county + tract | tract_geoid | MAPPED |
| B16005 nativity block | citizenship_status | MAPPED |
| B16005 language block | language_group | MAPPED |
| B16005 ability position | num_speak_english_{very_well,well,not_well,not_at_all} (wide, per topic guidance) | MAPPED |
| B16005_*E subtotals / cells | num_population_5_plus, num_limited_english, the 4 ability counts | MAPPED |
| derived rate | pct_limited_english (the structure doc's `limited_english_share`, renamed per §16 and topic guidance) | MAPPED |
| B16005_*M | every `*_moe` sibling (6 count MOEs + the rate MOE) | MAPPED |
| NAME | — (used only for the batch-join NAME-equality guard) | CORRECTLY EXCLUDED (dimension_attribute) |
| state (alone) | — | CORRECTLY EXCLUDED (constant "13") |
| C16002 `*_b1.json` | — | CORRECTLY EXCLUDED (collected, not transformed; `files_processed` lists only 40 files, all b2/b3) |

No fabricated columns: every gold metric traces to a B16005 cell or an exact one-step sum of cells.

**Contract prose fidelity**: no contradictions with `bronze-data-structure.md` on year range (2020–2024), universe (persons 5+), scale (0–1 proportion), suppression (only `-555555555` on `B16005_001M`; zeros real), the SDU drops, or the C16002 exclusion. One minor wording imprecision is described in Notes.

## Value-Level Spot Checks

My rebuild covers every row. The traces below quote bronze values; each bronze cell is shown as (estimate, margin).

**Extreme rows (4a):**

| Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max of all counts: state 2024 all/all | `001=('10304177','868')`; well cells `006=59607, 011=6481, 016=8005, 021=2252, 028=107389, 033=39527, 038=58531, 043=16887`; not-well `…=206,771`; not-at-all `…=97,256` | pop 10,304,177; well 298,679; limited 298,679 + 206,771 + 97,256 = 602,706; rate 0.0584914 | pop 10304177, pop_moe 868.0, limited 602706, well 298679, pct 0.05849142537 | MATCH |
| Max `pct_limited_english` = 1.0: tract 13285960700 (Troup), 2024 FB/API | `036=('52','62')`, `037=('0','20')`, `038=('0','20')`, `039=('52','62')`, `040=('0','20')` | limited 52/52 = 1.0; limited MOE √(62² + 20²) = 65.146 (zero rule: one 20); rate MOE subtraction form √(4244 − 3844)/52 = 0.3846 | pct 1.0, limited_moe 65.14598990, pct_moe 0.38461538 | MATCH |
| Min `pct_limited_english` = 0: tract 13121002900 (Fulton), 2024 native/all | `002=('2204','217')`; all 12 limited cells `('0','14')`; very-well `005=43, 010=28, 015=39, 020=12` | limited 0, MOE 14 (largest zero margin only); pct 0; pct_moe 14/2204 = 0.006352; very-well 122, MOE √(46² + 36² + 35² + 24²) = 72.201 | 0, 14.0, 0.0, 0.006352087, 122, 72.20110802 | MATCH |
| Max `pct_limited_english_moe` = 1.0: tract 13059001700 (Clarke), 2024 native/OIE | `009=('14','16')`, `010=('14','16')`, `011/012/013=('0','14')` | num 0, MOE 14; 14/14 = 1.0 (boundary, not > 1, so served) | pct_moe 1.0 | MATCH |
| Max `num_population_5_plus_moe` (derived): state 2024 all/english_only | `003=('8460454','14283')`, `025=('251179','6088')` | 8,711,633; √(14283² + 6088²) = 15,526.36 | 8711633, 15526.3592964 | MATCH |
| Min `num_limited_english_moe`: tract 13309780200 (Wheeler), 2021 native/spanish | `004=('7','6')`, `006/007/008=('1','2')` | limited 3, MOE √12 = 3.4641; rate 3/7; subtraction MOE √(12 − (3/7)²·36)/7 = 0.33159 | 3, 3.4641016, 0.4285714, 0.3315934 | MATCH |
| Min `num_population_5_plus_moe` = 1: tract 13021013603 (Bibb), 2024 FB/API | `036=('8','1')`, `037=('8','1')`, `038-040=('0','14')` | pct 0; rate MOE 14/8 = 1.75 > 1, so NULL (masked) | pop_moe 1.0, pct 0.0, pct_moe None | MATCH |
| Min `num_population_5_plus` = 0: tract 13015960404 (Bartow), 2024 native/OIE | `009-013` all `('0','20')` | empty group, so rate NULL; MOEs 20 | pop 0, pct None, pct_moe None, limited 0 | MATCH |
| State 2020 native/all (min `pct_limited_english_moe`) | `002=('8805067','11928')`; well `55041+5090+5543+2166`, not-well `16912+2525+2149+741`, not-at-all `4037+27+89+83` | 67,840 + 22,327 + 4,236 = 94,403; 94403/8805067 = 0.0107214 | 94403, 0.01072144028 | MATCH |

**Ordinary rows, one per level (4b; single era):**

| Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|
| County 13135 (Gwinnett) 2022 FB/spanish | `026=('92855','2655')`, `028=('23641','1482')`, `029=('29000','1968')`, `030=('11929','1027')` | 64,570; 0.695385; MOE √(1482² + 1968² + 1027²) = 2669.10 | 64570, 0.6953852781, 2669.0966637 | MATCH |
| District 667 (Gwinnett, SDU 02550) 2020 all/spanish (derived) | `004=('72983','2905')`, `026=('85984','2818')` | pop 158,967; MOE √(2905² + 2818²) = 4047.24; limited 11932 + 22218 + 2698 + 26659 + 589 + 11632 = 75,728 | 158967, 4047.2396766, 75728 | MATCH |
| Tract 13135050440 2023 FB/all | `024=('3188','1286')`; limited cells sum 2,633 | 2633/3188 = 0.825910 | 2633, 0.8259096612 | MATCH |
| County 13121 (Fulton) 2021 native/english_only | `003=('798691','4513')` | pop only; abilities, numerator, and rate NULL | 798691, 4513.0, all ability/rate columns None | MATCH |

- **4c Sentinel year-attribution (Risk 3)**: N/A. transform.py has no year parsing. The only year literals are in prose and docstrings, and `year` comes from `pl.lit(vintage)` in the pinned `_acs.VINTAGES` loop. All 40 `files_processed` entries have `year` equal to the filename vintage (0 mismatches).
- **4d Aggregate reconciliation (Risk 4)**: no percentages are averaged. The rate on every derived row is recomputed from summed counts, and the rebuild matches. State (all, all) population = county sum = tract sum exactly in every year (2024: 10,304,177 for all three). The district sum is 10,282,849 for 180 districts. The gap of 21,328 equals the two dropped SDUs exactly: Fort Stewart 7,918 + Remainder of Georgia 13,410. All 182 bronze SDU rows sum to 10,304,177.
- **4e Dedup tie-break (Risk 5)**: N/A. There are no overlapping eras. `assert_no_natural_key_collisions` passed, and grain uniqueness passed.
- **4f Suppression semantics**: the one marker type is traced. County 13059 (Clarke) 2024 has `B16005_001E='123494', B16005_001M='-555555555'`, and gold (all, all) has `num_population_5_plus=123494`, `num_population_5_plus_moe=None`, `pct_limited_english=0.05262604` (6,499 / 123,494; well 2,419 + not-well 2,757 + not-at-all 1,323), and `pct_limited_english_moe=None`. District 629 (Clarke, SDU 01170) is the same. My bronze scan found exactly 36 sentinel cells, all on `B16005_001M`: Seminole, Taylor, and Twiggs in 2020, through Clarke, Clinch, Hall, and Johnson in 2024, with Hall's district unaffected in 2023–2024. That matches the structure doc.

## Validation Cross-Read

- `_validation.json`: 26 pass / 0 fail / 0 warning. `contract_parquet_schema` (20 files), `grain_uniqueness`, `contract_quality_sql` ("All 43 contract quality checks pass"), and `foreign_keys` (districts 180, counties 159, tracts 2,796 all resolve) are all passing.
- Contract `schema_hash`: `55cdc70f829391cf1c44f260f9b2ebecb1d2bae643676893ff7577169562479c`, `version: 1.0.0`.
- **§4b masking audit (5b)**:
  - `_acs.null_sentinels`: the manifest records `B16005_001M` masks per (year, level) of 3+3, 3+3, 4+4, 5+4, and 4+3, for 36 in total. These equal the gold NULL `num_population_5_plus_moe` rows per year (6, 6, 8, 9, 7). The masks are documented in that column's `null_meaning` and guarded by the `population_moe_null_only_on_controlled_total` check.
  - `_acs.null_moe_over_one`: the manifest records `pct_limited_english_moe` masks per year of 4,684, 4,739, 4,902, 5,003, and 5,004. Each equals the gold count of rows with a present rate, both component margins present, and a NULL rate margin. The masks are documented in the column description and `null_meaning`, and guarded by the `pct_limited_english_moe_within_unit_interval` and `pct_limited_english_moe_reconciles_with_components` checks (NULL only where recomputed > 0.999999999). PASS.
- **§15b coverage (5c)**: PASS. The 43 checks cover:
  - all three exact partitions (citizenship, language, ability), each as a pivot
  - the english_only structural NULLs and 18 rows per geography
  - the co-null rules for the rate (a biconditional)
  - the rate and its MOE reconciled against components
  - a zero-rule MOE reconciliation for every derived margin (published-row numerator, citizenship rollup, language rollup, and total row)
  - exact county-to-state and tract-to-state additivity, and the bounded district nesting

  I found no missing obvious invariant.
- **v1 parity (5d)**: N/A, no v1 baseline. Script output verbatim:
  ```
  entry present: False
  DIFFERS from v1
    v1:  None
    now: 17bdd0b81c8a08541c02be46a16b11292263adfd8c74c5d355bdb2353752a172
  ```
  `docs/rebuild/v1-baseline.yaml` has no `census/acs/english_ability_by_nativity` key, because the census domain postdates v1. The "DIFFERS" line is compared against `None`, not a real difference.

## Cross-Era Consistency

- Single era (pinned API pull, 2020–2024). No overlap years.
- **3c cross-year NULL sweep (Risk 2)**: no FLAG or INVESTIGATE lines. No column is about 100% NULL in any year. Per year, `num_limited_english` and the ability columns are NULL on exactly 9,408 rows (3,136 geographies × 3 english_only rows). `num_population_5_plus` is never NULL.
- **3d YoY continuity (state level)**: every adjacent-year ratio is between 0.97 and 1.19 for large cells. The largest is FB/spanish "not at all" 2022 → 2023, at 1.18. Examples: all/all population 9,864,494 → 10,304,177 (ratios 1.0096–1.0119); FB/all rate 0.4173 → 0.4080; FB/spanish rate 0.6689 → 0.6712. There are no > 10x jumps and no one-year level shifts that revert. Small cells move more: native/other "not at all" goes 83 → 66 → 28 → 42 → 67, which is sampling noise on tiny counts with their own MOEs.
- Empty groups, where population is 0 and so the rate is NULL, are expected sparsity. On 2024 non-english_only rows they number: county 317 / 2,385, district 387 / 2,700, tract 12,859 / 41,940, state 0. Rows with a NULL rate and population > 0 number 0.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` checks every pinned variable per batch. An import-time assert checks that all 45 cells are used. |
| Era routing | PASS | Single era. Pinned `VINTAGES` × `LEVELS` loop over b2/b3 pairs. `check_bronze_inventory` hard-fails on unexpected or missing files. |
| Filter logic logged + justified | PASS | The only filter drops 2 SDUs per year (`00003`, `99999`). It is logged and in the manifest (`filtered_explicit_by_reason`: 10). The dropped rows equal the district gap exactly. |
| Normalization map completeness | PASS | 18 of 18 row keys. All 45 cells were verified against Census metadata in every vintage. |
| `strict=False` casts | PASS | Followed by a parse-loss guard that hard-fails. The rebuild found 0 non-numeric values and 36 sentinels. |
| Dedup keys + tie-break | PASS (N/A) | One row per natural key, proven by the collision guard. The sort column is recorded. |
| Year extraction | PASS | `pl.lit(vintage)` from the pinned loop. `files_processed` year equals the filename vintage for all 40 files. |
| Batch join | PASS | 1:1 inner join on the geography components with a height and NAME-equality guard. My rebuild re-joined independently with 0 unmatched keys. |
| §4b masks (5b) | PASS | Both mask helpers are recorded, documented, and range-guarded, and the counts reconcile to gold. |

## Notes

- **Method**: an independent rebuild of every gold row from bronze (plain `json` + Python, no transform imports), with the cell design derived from the B16005 numbering and cross-checked against the official Census labels. All 282,240 rows matched with 0 extra or missing rows. There were 0 NULL-pattern mismatches and 0 value mismatches across the 14 metric columns (maximum float difference 4.2e-16).
- **Structure-doc arithmetic error, doc only, gold is correct**: the Summary in `bronze-data-structure.md` says "foreign-born persons speaking English less than 'very well' total 494,200 (40.7%)". The 2024 state bronze gives well 222,334 + not well 180,031 + not at all 92,859 = **495,224** (40.80% of 1,213,712). Check from the bronze cells: `028=107389 + 033=39527 + 038=58531 + 043=16887`, and so on. Gold serves 495,224 / 0.408024. I recommend correcting that sentence the next time the structure doc is touched. No data impact.
- **Minor wording imprecision, no data impact**: the contract `limitations` and the `pct_limited_english_moe` `null_meaning` say the controlled total applies in "3-5 counties and their school districts". In 2023 and 2024, Hall County's total is controlled but the Hall County School District's (669) is not. Bronze doc: "(districts: all but Hall)". `num_population_5_plus_moe`'s `null_meaning` already says "coterminous school districts", which is accurate. Adding "coterminous" to the other two texts would make them precise. This is optional.
- **Design choice, consistent with domain precedent**: on the 6–9 controlled-total (all, all) rows per year, `pct_limited_english_moe` is NULL through NULL propagation, rather than computed with MOE_den = 0. This follows the educational_attainment precedent and is documented in `null_meaning`. It is conservative and not an inaccuracy.
- A rate MOE of exactly 1.0 is served on 1,015 rows (960 tract, 24 county, 31 district). These are num = 0 with MOE_num = den (949 rows) or num = den (64 rows), plus 2 other rows. The mask is strictly > 1.0 by design (`_acs.null_moe_over_one`), so these boundary values are legitimately served.
- Scratch artifacts, including the rebuild script and the Census label metadata, are in the session scratchpad, not the repo.
