# Data Review: educational_attainment_by_nativity

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

PASS, with no required fixes and no judgment calls. I rebuilt gold from the 40 bronze JSON files without using the transform's cell pins. Instead I took the cell-to-row mapping from the live Census API `groups/B06009.json` labels for each vintage. All 392,000 gold rows matched on all six metrics: counts and count margins exactly, and `attainment_rate` / `attainment_rate_moe` within 1e-12. The `place_of_birth = 'all'` rows also tie out exactly to the served `census/educational_attainment` topic (B15003) on all 78,400 (year × geography × level) rows, once that topic's `some_college` + `associate` are added together. This proves the band-equivalence claims in the contract. v1 parity is N/A because the census domain has no v1 baseline.

## Manifest Verification

Preconditions: artifacts fresh (transform mtime 23:01:52 < manifest 23:02:18 < validation 23:03:19 UTC); `_validation.json` `passed: true` (26 pass / 0 fail / 0 warning); no `read_loss` section, meaning 0 events.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| place_of_birth | 25 | 25 | 0 | PASS |
| attainment_level | 25 | 25 | 0 | PASS |

Manifest keys are `"<numerator cell>/<denominator cell>"`, one per served (place_of_birth, attainment_level) row. The 25 keys consume all 30 B06009 cells: 25 band cells once each, plus the 5 group totals as denominators. This matches every cell 001–030 documented in the structure doc (2a PASS). `gold_values_produced` equals the contract `enum` for both columns (2c PASS). `unmapped_count` is 0 for both (2d PASS).

**2b semantic check, every entry.** I checked each cell against the Census API variable label, fetched live on 2026-09-23 for vintages 2020, 2021, 2022, 2023 and 2024. After normalizing Census's `!!` separator, the pinned labels in `download.py` match the API for all 30 cells in all five vintages (0 mismatches), and every `*M` sibling is labelled "Margin of Error". No vintage adds B06009 variables beyond the 30.

| Bronze key (numerator/denominator) | Census label (numerator) | Denominator label | → place_of_birth | → attainment_level | Correct? |
|---|---|---|---|---|---|
| B06009_002/001 | Total:!!Less than high school graduate | Total: | all | less_than_hs | Yes |
| B06009_003/001 | Total:!!High school graduate (includes equivalency) | Total: | all | hs_grad | Yes |
| B06009_004/001 | Total:!!Some college or associate's degree | Total: | all | some_college_or_associate | Yes |
| B06009_005/001 | Total:!!Bachelor's degree | Total: | all | bachelors | Yes |
| B06009_006/001 | Total:!!Graduate or professional degree | Total: | all | graduate | Yes |
| B06009_008/007 | Born in state of residence:!!Less than high school graduate | Born in state of residence: | born_in_state | less_than_hs | Yes |
| B06009_009/007 | Born in state of residence:!!High school graduate (includes equivalency) | Born in state of residence: | born_in_state | hs_grad | Yes |
| B06009_010/007 | Born in state of residence:!!Some college or associate's degree | Born in state of residence: | born_in_state | some_college_or_associate | Yes |
| B06009_011/007 | Born in state of residence:!!Bachelor's degree | Born in state of residence: | born_in_state | bachelors | Yes |
| B06009_012/007 | Born in state of residence:!!Graduate or professional degree | Born in state of residence: | born_in_state | graduate | Yes |
| B06009_014/013 | Born in other state in the United States:!!Less than high school graduate | Born in other state in the United States: | born_other_state | less_than_hs | Yes |
| B06009_015/013 | …other state…:!!High school graduate (includes equivalency) | (same) | born_other_state | hs_grad | Yes |
| B06009_016/013 | …other state…:!!Some college or associate's degree | (same) | born_other_state | some_college_or_associate | Yes |
| B06009_017/013 | …other state…:!!Bachelor's degree | (same) | born_other_state | bachelors | Yes |
| B06009_018/013 | …other state…:!!Graduate or professional degree | (same) | born_other_state | graduate | Yes |
| B06009_020/019 | Native; born outside the United States:!!Less than high school graduate | Native; born outside the United States: | native_born_abroad | less_than_hs | Yes |
| B06009_021/019 | …Native; born outside…:!!High school graduate (includes equivalency) | (same) | native_born_abroad | hs_grad | Yes |
| B06009_022/019 | …Native; born outside…:!!Some college or associate's degree | (same) | native_born_abroad | some_college_or_associate | Yes |
| B06009_023/019 | …Native; born outside…:!!Bachelor's degree | (same) | native_born_abroad | bachelors | Yes |
| B06009_024/019 | …Native; born outside…:!!Graduate or professional degree | (same) | native_born_abroad | graduate | Yes |
| B06009_026/025 | Foreign born:!!Less than high school graduate | Foreign born: | foreign_born | less_than_hs | Yes |
| B06009_027/025 | Foreign born:!!High school graduate (includes equivalency) | Foreign born: | foreign_born | hs_grad | Yes |
| B06009_028/025 | Foreign born:!!Some college or associate's degree | Foreign born: | foreign_born | some_college_or_associate | Yes |
| B06009_029/025 | Foreign born:!!Bachelor's degree | Foreign born: | foreign_born | bachelors | Yes |
| B06009_030/025 | Foreign born:!!Graduate or professional degree | Foreign born: | foreign_born | graduate | Yes |

Semantic notes:
- "Born in state of residence" → `born_in_state`, meaning born in Georgia. This is correct because every geography is inside Georgia.
- "Native; born outside the United States" → `native_born_abroad`. The `_nativity` prose defines this as Puerto Rico / Island Areas, or born abroad to a U.S.-citizen parent, which is correct.
- **Band keys vs the served topic, proven by tie-out.** The `all`-place rows' `num_in_attainment_level` and `num_adults_25_plus` equal the served `census/educational_attainment` gold (B15003) on **78,400 / 78,400** (year × geography × level) rows, with 0 differing and 0 unmatched on either side. For that comparison I mapped the served `some_college` + `associate` onto `some_college_or_associate`. So `less_than_hs`, `hs_grad`, `bachelors`, and `graduate` are the identical bands, and `some_college_or_associate` is exactly `some_college` + `associate`. State 2024 example: bachelors 1,549,944 in both; total 7,359,821 in both.
- Naming follows Shane's 2026-09-23 topic guidance, which superseded the bronze doc's proposed `attainment` / `attainment_share` names. The divergence is intentional and is not a finding.

**2e Asian/PI conflation (Risk 1): N/A.** There is no `demographic` column, and the validator printed "No demographic column (skipped)".

**2f Mutual exclusivity (Risk 6): PASS, single convention.** `place_of_birth` is a strict partition with `all` as `total_value`. The contract check `place_of_birth_partitions_all_on_both_counts` passes, meaning all = born_in_state + born_other_state + native_born_abroad + foreign_born exactly on both counts. No rollup and split keys coexist. `attainment_level` has no total row and five mutually exclusive bands, and `levels_sum_to_place_of_birth_total` passes.

**Row-count reconciliation (3a/3b):**

| Year | Bronze geos (1 state + 159 counties + 182 SDUs + 2,796 tracts) | Filtered (explicit) | Gold rows | Expected (3,136 × 25) |
|---|---|---|---|---|
| 2020 | 3,138 | 2 (SDU 00003, 99999) | 78,400 | 78,400 |
| 2021 | 3,138 | 2 | 78,400 | 78,400 |
| 2022 | 3,138 | 2 | 78,400 | 78,400 |
| 2023 | 3,138 | 2 | 78,400 | 78,400 |
| 2024 | 3,138 | 2 | 78,400 | 78,400 |

Each (year, level) has two batch files with identical row counts: states 1, counties 159, districts 182, tracts 2,796. The expansion factor is the same in every year (24.98 = 78,400 / 3,138). The actual parquet row count is 392,000, equal to manifest `total_gold`. All five vintages in the structure doc are present.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename vintage | year | MAPPED (Int32, vintage end year, from `FILE_RE`) |
| state + county | county_fips | MAPPED (county rows only) |
| school district (unified) | district_code | MAPPED via standard-district SDU map (180 of 182; 00003 Fort Stewart + 99999 Remainder of Georgia dropped and recorded) |
| state + county + tract | tract_geoid | MAPPED (tract rows only) |
| B06009 cell id (place block) | place_of_birth | MAPPED (5 values incl. `all`) |
| B06009 cell id (band position) | attainment_level | MAPPED (5 values, no `all`, per the served-topic convention) |
| B06009_002–006, 008–012, 014–018, 020–024, 026–030 E | num_in_attainment_level | MAPPED (numerator) |
| same cells, M | num_in_attainment_level_moe | MAPPED (published integer) |
| B06009_001/007/013/019/025 E | num_adults_25_plus | MAPPED (denominator; carried on each of the group's 5 rows) |
| B06009_001/007/013/019/025 M | num_adults_25_plus_moe | MAPPED (published integer; Clarke 001M sentinel → NULL) |
| derived | attainment_rate | MAPPED (key metric, proportion) |
| derived | attainment_rate_moe | MAPPED (Census ratio formula) |
| NAME | — | CORRECTLY EXCLUDED (names live in dimensions) |
| state (alone) | — | CORRECTLY EXCLUDED (constant "13") |

Every gold column traces back to bronze, and nothing is fabricated. The transform asserts at import that the row design consumes exactly the 30 pinned cells (`set(_LEVEL_CELLS) | _TOTAL_CELLS == set(B06009_CELLS)`). `require_columns` hard-fails on any missing `*E`/`*M` column.

**Contract prose fidelity:** I found no contradictions with `bronze-data-structure.md`. I checked:
- Year range: 2020–2024.
- Suppression: none, plus the one `-555555555` sentinel on B06009_001M for Clarke County and Clarke County School District in 2022–2024.
- Scale: proportions 0–1.
- "Born in state" means Georgia.
- The limitations say zero cells exist with positive margins (bronze doc: county `025`/`019` minimum 0).
- `hs_grad` includes equivalency (Census label "(includes equivalency)").
- NAME is excluded.
- The example values (0.2144, 227,263, 1,059,942) are the state 2024 foreign-born bachelors row.

## Value-Level Spot Checks

**Full independent reconstruction.** Mapping: taken from Census API labels, not the transform's pins. Batch join: by geography. Sentinel rule: ≤ −222,222,222 → NULL. SDU mapping: standard districts only. Rate: n/t. MOE: Census ratio formula with the exact-product branch rule, then NULL above 1.0. Result: 392,000 reference rows, 392,000 gold rows, 0 unmatched on either side, and **0 mismatches** on each of `num_in_attainment_level`, `num_in_attainment_level_moe`, `num_adults_25_plus`, `num_adults_25_plus_moe`, `attainment_rate` (tol 1e-12), and `attainment_rate_moe` (tol 1e-12).

**4a Extreme rows (global max/min of every metric):**

| Metric extreme | Bronze (file, row, cells) | Gold | Verdict |
|---|---|---|---|
| attainment_rate MAX 1.0 | acs5_2021_tracts, "Census Tract 9706.02, Gordon County": B06009_026E=708, 026M=296, 025E=708, 025M=296 | foreign_born/less_than_hs n=708 ±296, d=708 ±296, rate 1.0, rate_moe 0.59125 (equal-product → addition form: 296·√2/708) | MATCH |
| attainment_rate MIN 0.0 | acs5_2023_tracts, "Census Tract 5.01; Fulton County": 002E=0, 002M=20, 001E=4306, 001M=776 | all/less_than_hs n=0 ±20, d=4306 ±776, rate 0.0, moe 0.004645 | MATCH |
| attainment_rate_moe MAX 1.0 | acs5_2022_districts, "Bacon County School District": 020E=0, 020M=23, 019E=23, 019M=30 | native_born_abroad/less_than_hs rate 0.0, moe exactly 1.0 (√(23²)/23; kept, since the mask is > 1.0) | MATCH |
| attainment_rate_moe MIN 0.000445 | acs5_2022_tracts, "Census Tract 101.31; Fulton County": 002E=2, 002M=1, 001E=1822, 001M=534 | all/less_than_hs rate 0.001098, moe 0.000445 | MATCH |
| num_in_attainment_level MAX 2,037,390 | acs5_2024_states "Georgia": 004E=2037390, 004M=13773, 001E=7359821, 001M=2039 | all/some_college_or_associate n=2,037,390 ±13,773, rate 0.276826 | MATCH |
| num_in_attainment_level MIN 0 | (Tract 5.01 Fulton 2023, above) | n=0 | MATCH |
| num_in_attainment_level_moe MAX 15,793 | acs5_2020_states "Georgia": 003E=1925374, 003M=15793 | all/hs_grad n_moe=15,793 | MATCH |
| num_in_attainment_level_moe MIN 1 | (Tract 101.31 Fulton 2022, above) 002M=1 | n_moe=1 | MATCH |
| num_adults_25_plus MAX 7,359,821 | acs5_2024_states "Georgia": 001E=7359821, 001M=2039 | all/bachelors d=7,359,821 ±2,039, rate 0.210595, moe 0.0017651 (hand check: √(12998² − 0.2106²·2039²)/7359821 = 0.0017651) | MATCH |
| num_adults_25_plus MIN 0 | acs5_2023_tracts, "Census Tract 9707.01; Baldwin County": 021E=0, 021M=14, 019E=0, 019M=14 | native_born_abroad/hs_grad d=0, rate NULL, moe NULL | MATCH |
| num_adults_25_plus_moe MAX 16,684 | acs5_2020_states "Georgia": 016E=862576, 016M=9066, 013E=2814384, 013M=16684 | born_other_state/some_college_or_associate d_moe=16,684, rate 0.306488 | MATCH |
| num_adults_25_plus_moe MIN 1 | acs5_2023_tracts, "Census Tract 9501; Laurens County": 029E=0, 029M=14, 025E=2, 025M=1 | foreign_born/bachelors d=2 ±1, rate 0.0, rate_moe NULL (√196/2 = 7.0 > 1 → §4b mask) | MATCH |

**4b Ordinary traces** (single era; one entity per detail level):

| Entity | Bronze | Gold | Verdict |
|---|---|---|---|
| County Appling 13001, 2024, foreign_born × 5 levels | acs5_2024_counties "Appling County": 026E=377 ±185, 027E=290 ±167, 028E=45 ±34, 029E=115 ±87, 030E=25 ±38; 025E=852 ±197 (matches the structure-doc sample line) | less_than_hs 377/852 = 0.44249; hs_grad 290 = 0.34038; some_college_or_associate 45 = 0.05282; bachelors 115 = 0.13498; graduate 25 = 0.02934; all margins as published | MATCH (5/5) |
| District 667 (Gwinnett), 2022, bachelors × 5 places | acs5_2022_districts "Gwinnett County School District": 005E=153186/001E=604971; 011E=32626/007E=126767; 017E=70999/013E=246505; 023E=3421/019E=14608; 029E=46140/025E=217091 | rates 0.25321 / 0.25737 / 0.28802 / 0.23419 / 0.21254; counts and margins as published | MATCH (5/5) |
| Tract 13135050440, 2020, graduate × 5 places | acs5_2020_tracts "Census Tract 504.40, Gwinnett County": 006E=283/5060; 012E=171/535; 018E=59/752; 024E=0 ±20 / 019E=174 ±103; 030E=53/3599 | rates 0.05593 / 0.31963 / 0.07846 / 0.0 (moe 0.11494) / 0.01473 | MATCH (5/5) |
| State 2020–2024, all 25 rows | structure-doc 2024 stats (001 7,359,821; bands 791,570 / 1,958,948 / 2,037,390 / 1,549,944 / 1,021,969; 007 3,209,772; 025 1,059,942; FB LTHS 241,539 = 22.8%; FB BA+ 409,800 = 38.7%) | identical in gold (FB less_than_hs 0.227879; FB bachelors + graduate = 227,263 + 182,537 = 409,800) | MATCH |

**4c Sentinel year-attribution (Risk 3): N/A.** The only year-bearing literals in transform.py are in the docstring/prose and in `source_url`. `year` comes solely from the filename vintage (`FILE_RE`), and the bronze has no in-file year column.

**4d Aggregate reconciliation (Risk 4): PASS.** No rows are derived: state, county, district, and tract rows are all published cells. Screen results:
- Counties and tracts reconcile exactly to the state row. Example, 2024 foreign_born/less_than_hs: state 241,539 / 1,059,942; county sum 241,539 / 1,059,942 (159 rows); tract sum 241,539 / 1,059,942 (2,796 rows). Contract checks `county_rows_sum_to_state` and `tract_rows_sum_to_state` pass on every cell.
- District rows fall short of the state by exactly the two dropped SDUs' populations. 2020: gap 10,266 = Fort Stewart 3,374 + Remainder 6,892 (bronze `B06009_001E`). 2024: gap 9,902 = 3,460 + 6,442. That is 0.13–0.15% of the state total. `district_rows_nest_within_state` passes.

**4e Dedup tie-break (Risk 5): N/A.** There is a single era, each vintage is its own year, and there are no overlap years. `assert_no_natural_key_collisions` ran before `deduplicate_by_levels`.

**4f Suppression semantics: PASS.** The only sentinel is Clarke County 13059 `B06009_001M`:
- 2022: `001E=73265, 001M=-555555555` → gold all/less_than_hs d=73,265, d_moe NULL, rate 0.101331, rate_moe NULL.
- 2023: `001M=-555555555` → d_moe NULL.
- 2024: `001M=-555555555` → d_moe NULL.
- 2020 and 2021 are published margins (61, 91) and are served as-is.

The same pattern holds on Clarke County School District (district_code 629) in 2022–2024. In gold, `num_adults_25_plus_moe` is NULL on exactly 10 rows per year in 2022–2024 (2 geographies × 5 `all` level rows) and on 0 rows in 2020–2021. The sibling row (2023 Clarke born_in_state/hs_grad: 009E=7651 ±911, 007E=33038 ±1397) keeps its published margins.

## Validation Cross-Read

- `_validation.json`: passed. 26 pass / 0 fail / 0 warning. `contract_parquet_schema` (20 files), `contract_quality_sql` (all 26 checks), `grain_uniqueness`, and `foreign_keys` (180 districts / 159 counties / 2,796 tracts resolve) all pass. `null_rate_spikes` passes.
- Contract `schema_hash`: `43178600d573756d964e222a815b38fcd4e00e879bc285d93a8f6bc1d317a8c5` (version 1.0.0).
- **5b §4b masking audit: PASS.**
  - `_acs.null_sentinels` → manifest `masked_values` has `B06009_001M` with 2 cells per year in 2022–2024 (the county file and the district file). That is 6 cells, matching the structure doc. It is documented in the `num_adults_25_plus_moe` `null_meaning`, in the `attainment_rate_moe` `null_meaning`, and in `limitations`. It is guarded by `count_moe_null_only_on_controlled_total`.
  - `_acs.null_moe_over_one` → manifest per-year totals for `attainment_rate_moe` are 3,502 / 3,354 / 3,566 / 3,449 / 3,466. These equal the gold rows that have a rate, a NULL rate MOE, and a published denominator margin, for each year exactly (3,502 / 3,354 / 3,566 / 3,449 / 3,466). The mask is documented in the column `description` and `null_meaning`. Two range guards keep it enforceable: `attainment_rate_moe_within_unit_interval` (proportion → [0,1]), and `attainment_rate_moe_reconciles_with_components`, which allows a NULL only where the recomputed value is above 1.
  - Composition of the masked MOEs: mostly tiny groups (native_born_abroad 13,550 and foreign_born 3,757 of 17,337 over five years; 11,095 have a 0 level count; the largest denominator is 1,020). This is the census-domain convention (`src/etl/census/CLAUDE.md`).
- **5c §15b coverage: PASS.** The authored checks cover every real cross-column invariant:
  - The five-level partition of each group.
  - The place-of-birth partition on both counts.
  - Denominator constancy across a group's 5 rows.
  - 25 rows per geography.
  - Rates sum to 1.
  - Rate ↔ components.
  - The biconditional co-null rule.
  - MOE ↔ recomputed components, and MOE strictly positive.
  - Level ≤ total.
  - NULL count margin only on the controlled total.
  - Exact county and tract additivity to the state, and bounded district nesting.
  - At most one geography FK per row.

  I found no missing obvious invariant. The cross-topic equality with `educational_attainment` cannot be written as single-contract SQL, and I verified it above instead.
- **5d v1 parity:** N/A, no v1 baseline. `docs/rebuild/v1-baseline.yaml` has no entry for `census/acs/educational_attainment_by_nativity` because the baseline predates the census domain. Script output, verbatim: `baseline entry present: False` / `DIFFERS from v1` / `v1:  None` / `now: 496427ad0117b923a90c9e104b5da91f6e377fbf03020b47c9edd8d21ebb5ae9`. The "DIFFERS" line is an artifact of the missing entry, not a parity break.

## Cross-Era Consistency

- Single era (pinned API pull, vintages 2020–2024). Cell labels are identical across all five vintages; I verified this against the live API metadata. There are no overlap years or era boundaries.
- **3c cross-year NULL sweep (Risk 2): PASS.** No column is ~100% NULL in only some years, and none is NULL in every year. NULL counts per year:
  - `attainment_rate`: 4,570 / 4,635 / 4,240 / 3,925 / 3,535 (all are zero-total groups).
  - `attainment_rate_moe`: 8,072 / 7,989 / 7,816 / 7,384 / 7,011. This equals the rate NULLs plus the §4b masks plus the 10 Clarke rows in 2022–2024.
  - Count columns: 0, except `num_adults_25_plus_moe`, which has 10 in each of 2022–2024 (Clarke).
- **3d YoY continuity: PASS.** State rates and counts move smoothly in every adjacent pair. No jump exceeds 10x, and no level shift reverts the following year. Examples:
  - All-adults 25+: 6,996,425 → 7,075,856 → 7,158,620 → 7,253,060 → 7,359,821.
  - Foreign born 25+: 921,937 → 948,443 → 969,017 → 1,016,658 → 1,059,942.
  - Foreign-born less_than_hs rate: 0.2487 → 0.2404 → 0.2316 → 0.2306 → 0.2279.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` on all 60 pinned variables; import-time assertion that all 30 cells feed the row design exactly once; only NAME is dropped, deliberately |
| Era routing correctness | PASS | Single era; `FILE_RE` hard-fails unknown filenames and levels; `EXPECTED_BATCHES = 2`; batches joined 1:1 on geography components with `validate="1:1"`, row-loss and NAME-mismatch guards |
| Filter logic logged + justified | PASS | The only filter is the SDU drop (00003, 99999), logged and recorded (`filtered_explicit` 2/yr); the dropped population equals the district-vs-state gap exactly |
| Normalization map completeness vs structure doc | PASS | 25/25 row keys; labels checked at import against `B06009_CELLS`, and here against live Census API labels for all 5 vintages |
| `strict=False` casts | PASS | None; `strict=True` is deliberate (the source is all numeric strings, and sentinels are numeric) |
| Dedup keys + tie-break | PASS | Keys are geo keys + both categoricals; the collision guard proves one row per key, so the tie-break is moot |
| Year extraction | PASS | Filename vintage only, Int32 |
| §4b masks (Step 5b) | PASS | Both masks recorded, counts verified against gold, documented, and range-guarded |

## Notes

- `schema_hash` `43178600d573756d964e222a815b38fcd4e00e879bc285d93a8f6bc1d317a8c5`. Validation: 26 pass / 0 fail / 0 warning. Contract quality SQL: 26/26 pass. Gold: 392,000 rows across 20 parquet files (5 years × 4 detail levels).
- Risk-hypothesis verdicts:
  1. Asian/PI conflation: N/A (no demographic column).
  2. Column-rename typo: PASS (NULL sweep clean).
  3. Sentinel year-attribution: N/A.
  4. Derived-row aggregation: PASS (nothing derived; exact county and tract additivity; district gap = dropped SDUs).
  5. Dedup tie-break: N/A.
  6. Mutual exclusivity: PASS.
  7. Semantically wrong mapping: PASS (live Census labels plus the 78,400-row tie-out to the served topic).
- Design observation, not a finding: for the Clarke controlled total in 2022–2024, `attainment_rate_moe` is NULL on the `all` rows. An alternative reading treats a controlled estimate's margin as zero, which would give rate_moe = MOE_level / total. The transform instead follows the served `educational_attainment` topic's handling of the same cell (NULL, documented). That is conservative, consistent across the two topics, and affects 30 rows in total.
- Wording nit, not a finding: the contract calls a NULL `attainment_rate` "a true absence" (the group has no adults 25+). Strictly, it is a published zero *estimate* that carries a positive margin (e.g. 0 ±14). The `limitations` sentence right before it says so, and this matches the served topic's phrasing. No bronze-doc contradiction.
- `num_in_attainment_level_moe` and `num_adults_25_plus_moe` are Int64 published margins. Nothing is summed, so there is no `moe_sum`. Correct.
- The Census API metadata used for the independent label check was fetched to the session scratchpad and is not stored in the repo.
