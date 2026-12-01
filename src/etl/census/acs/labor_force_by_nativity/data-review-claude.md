# Data Review: labor_force_by_nativity

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The data is correct. An independent recomputation from the 20 raw API JSON files (no transform code reused: batches joined on `state`+`county`, all-NULL geographies dropped, five column blocks unpivoted, percents divided by 100) reproduces every one of the 590 gold rows and all 9,440 metric cells with 0 mismatches (max proportion difference 1.1e-16, counts exact as Int64). The batch join is 1:1 with agreeing NAMEs in all 10 (vintage, level) pairs, `county_fips` = `state`+`county` on every county row, the 682 dropped county rows (137/139/136/135/135) are exactly the rows whose 80 S0501 cells are all JSON `null` (0 partially-NULL rows, 0 sentinels), and the five-value `citizenship_status` map is semantically right (verified against the downloader's pinned column labels; both hierarchy identities hold exactly on the count in all 118 geography-years; the approved `foreign_born_population` gold confirms 16+ never exceeds all-ages for any citizenship value). v1 parity: **N/A - no v1 baseline** (the baseline predates the census domain). The two Required Fixes are prose-only imprecisions in served contract text (LOW, unversioned); no gold value changes.

## Manifest Verification

### Categorical maps

| Column | Entries | Bronze values seen | Unmapped | Status |
|---|---|---|---|---|
| `citizenship_status` | 5 | 5 (C01-C05) | 0 | PASS |

Full map review (`categorical_mappings.citizenship_status.map_used`), each entry checked against the downloader's `COLUMN_LABELS` (label-verified against every vintage's `groups/S0501.json` on download) and `_nativity.S0501_COLUMN_TO_CITIZENSHIP_STATUS`:

| Bronze column block | Census header label (`download.py`) | Gold value | Correct? |
|---|---|---|---|
| `C01` | Total | `all` | Yes - the total row; `has_total: true`, `total_value: all` in the contract |
| `C02` | Native | `native` | Yes |
| `C03` | Foreign-born ("Foreign born" 2020-2022; cosmetic) | `foreign_born` | Yes |
| `C04` | Foreign-born; Naturalized citizen | `naturalized` | Yes |
| `C05` | Foreign-born; Not a U.S. citizen | `noncitizen` | Yes |

Evidence that the blocks landed on the right values (the two authored hierarchy checks are symmetric in native/foreign_born and naturalized/noncitizen, so they alone could not catch a label swap): (i) the state 2024 counts are native 7,555,470 vs foreign_born 1,152,869 - a C02/C03 swap would give Georgia an 87% foreign-born adult population; (ii) against the approved `foreign_born_population` gold (B05002, all ages), every county row's 16+ count is at or below the all-ages count for every citizenship value (0 violations over 565 matched rows), with the 16+/all-ages ratio median 0.979 for `naturalized` (max 1.000) vs 0.924 for `noncitizen` - the expected signature, since naturalized citizens are overwhelmingly adults; state 2024: naturalized 577,626 of 591,522 all ages (0.977), noncitizen 575,243 of 631,256 (0.911). (iii) The manifest note `citizenship_hierarchy_on_population_16_plus` records 0 mismatches on both identities across all 118 geography-years.

- **2a completeness**: the structure doc documents exactly five column blocks (C01-C05); all five are in `bronze_values_seen`. No documented value went unseen.
- **2c contract cross-check**: `gold_values_produced` = {all, foreign_born, native, naturalized, noncitizen} = the contract `enum` (5 values, same spelling).
- **2d unmapped**: 0.
- **2e Asian/PI conflation**: N/A - the skill script printed `SKIP: no demographic column`; `grep` on the structure doc printed `NO_NHPI_LABEL_IN_BRONZE`. The topic has no race axis.
- **2f mutual exclusivity**: PASS - single convention. There is no `demographic` column. `citizenship_status` deliberately carries the shared five-value HIERARCHY (all = native + foreign_born; foreign_born = naturalized + noncitizen) rather than the structure doc's four-value partition; this is the documented cross-topic design (`_nativity.py`, topic guidance 2026-09-23), the contract's `usage`/`limitations`/column description all say "never sum across it", and the two exact hierarchy quality checks enforce the identities. Not a finding.

### Row-count reconciliation

The manifest's per-year `filtered` (= bronze − gold) is not meaningful for this topic because the unpivot multiplies kept geographies by five; the reconciling quantity is `filtered_explicit` (dropped all-NULL county rows, reason recorded). Bronze rows are counted once per geography after the batch join (1 state + 159 counties = 160 per vintage).

| Year | Bronze geographies | Dropped (all cells NULL) | Kept geographies | × 5 citizenship blocks | Gold (manifest) | Independent bronze scan |
|---|---|---|---|---|---|---|
| 2020 | 160 | 137 | 23 (1 state + 22 counties) | 115 | 115 | 22 populated / 137 all-NULL / 0 partial |
| 2021 | 160 | 139 | 21 (1 + 20) | 105 | 105 | 20 / 139 / 0 |
| 2022 | 160 | 136 | 24 (1 + 23) | 120 | 120 | 23 / 136 / 0 |
| 2023 | 160 | 135 | 25 (1 + 24) | 125 | 125 | 24 / 135 / 0 |
| 2024 | 160 | 135 | 25 (1 + 24) | 125 | 125 | 24 / 135 / 0 |
| Total | 800 | 682 | 118 | 590 | 590 | |

- **3b actual parquet count**: 590 rows across 10 files (`year=YYYY/{counties,states}.parquet`) = manifest `total_gold` 590. Per year: 23/21/24/25/25 distinct geographies, exactly 5 state rows (one per citizenship value) each year, 118 rows per citizenship value.
- The dropped set is exactly the structure doc's Null Counts table (22/20/23/24/24 populated), and the served county names in the manifest's `county_coverage` note match the independent scan's populated-NAME lists in every vintage (e.g. 2024: Barrow, Carroll, Chatham, ..., Whitfield - 24, identical to the structure doc's list).
- All five expected vintages (2020-2024) present; no gaps (`year_gaps: []`).

## Column Coverage

From the structure doc's Gold Schema Classification (gold names differ from the doc's proposals by design - §16 vocabulary, and the five-value hierarchy instead of a four-value `nativity` partition):

| Bronze column | Gold column | Status |
|---|---|---|
| filename vintage | `year` (Int32) | MAPPED - pinned `_acs.VINTAGES` loop, filenames constructed not parsed |
| `state` + `county` | `county_fips` | MAPPED - `assemble_geography`: `state + county` (zero-padded strings), NULL on state rows |
| - | `district_code` | MAPPED - always NULL (state/county topic); contract check `district_code_always_null` |
| - | `tract_geoid` | MAPPED - always NULL; contract check `tract_geoid_always_null` |
| column block C01-C05 | `citizenship_status` | MAPPED - five-value shared hierarchy (see above) |
| `S0501_C0x_048E/M` | `num_population_16_plus` / `_moe` (Int64) | MAPPED - count, `metric_component: denominator` |
| `S0501_C0x_049E/M` | `pct_in_labor_force` / `_moe` | MAPPED - ÷100, **key metric** |
| `S0501_C0x_050E/M` | `pct_civilian_labor_force` / `_moe` | MAPPED - ÷100 |
| `S0501_C0x_051E/M` | `pct_employed` / `_moe` | MAPPED - ÷100 |
| `S0501_C0x_052E/M` | `pct_unemployed` / `_moe` | MAPPED - ÷100 (share of population 16+) |
| `S0501_C0x_053E/M` | `unemployment_rate` / `_moe` | MAPPED - ÷100 (share of the civilian labor force, served as published) |
| `S0501_C0x_054E/M` | `pct_armed_forces` / `_moe` | MAPPED - ÷100 |
| `S0501_C0x_055E/M` | `pct_not_in_labor_force` / `_moe` | MAPPED - ÷100 |
| `NAME` | - | CORRECTLY EXCLUDED - names live in the counties dimension; used only for the batch-join agreement check |
| `state` (alone) | - | CORRECTLY EXCLUDED - constant "13", consumed by `county_fips` assembly |

Every gold column traces to a pinned bronze cell (no fabricated columns); `ROW_TO_METRIC` covers exactly the downloader's eight `ROW_LABELS` (module-level assert) and `COUNT_VARIABLES ∪ PERCENT_VARIABLES == VARIABLES` (assert). Batch membership is derived from the downloader's own `_api.chunk_variables` (batch 1 = 48 vars, C01-C03; batch 2 = 32 vars, C04-C05), matching the bronze headers (states 50/34 columns, counties 51/35).

**Contract prose fidelity** (contradictions only): two imprecisions found, both LOW - see Required Fixes 1 and 2. Everything else checked agrees with the structure doc: year range 2020-2024; suppression scheme (none; unpublished geographies dropped, `suppressed_to_null: false`); percentage scale (one-decimal percent ÷ 100); the per-vintage county counts "22 in 2020, 20 in 2021, 23 in 2022, 24 in 2023, 24 in 2024"; "county margins on the citizenship subgroups reach 10 to 12 percentage points" (max county MOE in gold 0.121 = `S0501_C05_051M` = "12.1", Muscogee 2022 noncitizen); "Bibb County, 156,000 people, is unpublished" (B05002 2024 total 156,578); the foreign-born-threshold claim (see Cross-Era Consistency); the tract claim ("NULL at every census tract" - structure doc: all 2,796 tracts); every `not_in_gold` claim.

## Value-Level Spot Checks

**Cell-for-cell recomputation.** Script: read each `acs5subject_{v}_{level}_b{1,2}.json` as header + rows, key rows by `state`/`state+county`, assert NAME agreement, skip geographies whose 80 cells are all `null`, then for each of C01-C05 emit `int(048E/M)` and `float(other)/100`. Result: **expected rows 590 = gold rows 590; cells checked 9,440; mismatches 0; max abs diff on proportions 1.1e-16; 0 expected keys missing from gold; 0 gold keys unexpected**; `district_code`/`tract_geoid` NULL on every row.

### 4a Extreme-row traces (global max and min of every metric, bronze quoted)

| Metric | Extreme | Gold | Row (year / fips / status) | Bronze file | NAME | Cell = raw | Verdict |
|---|---|---|---|---|---|---|---|
| num_population_16_plus | max | 8708339 | 2024 / state / all | 2024_states_b1 | Georgia | `S0501_C01_048E`='8708339' | MATCH |
| num_population_16_plus | min | 2019 | 2022 / 13115 / naturalized | 2022_counties_b2 | Floyd County | `S0501_C04_048E`='2019' | MATCH |
| num_population_16_plus_moe | max | 11742 | 2024 / state / native | 2024_states_b1 | Georgia | `S0501_C02_048M`='11742' | MATCH |
| num_population_16_plus_moe | min | 200 | 2020 / 13247 / all | 2020_counties_b1 | Rockdale County | `S0501_C01_048M`='200' | MATCH |
| pct_in_labor_force | max | 0.829 | 2020 / 13313 / naturalized | 2020_counties_b2 | Whitfield County | `S0501_C04_049E`='82.9' | MATCH |
| pct_in_labor_force | min | 0.568 | 2022 / 13115 / native | 2022_counties_b1 | Floyd County | `S0501_C02_049E`='56.8' | MATCH |
| pct_in_labor_force_moe | max | 0.118 | 2023 / 13045 / naturalized | 2023_counties_b2 | Carroll County | `S0501_C04_049M`='11.8' | MATCH |
| pct_in_labor_force_moe | min | 0.001 | 2020 / state / all | 2020_states_b1 | Georgia | `S0501_C01_049M`='0.1' | MATCH |
| pct_civilian_labor_force | max | 0.829 | 2020 / 13313 / naturalized | 2020_counties_b2 | Whitfield County | `S0501_C04_050E`='82.9' | MATCH |
| pct_civilian_labor_force | min | 0.52 | 2022 / 13215 / naturalized | 2022_counties_b2 | Muscogee County | `S0501_C04_050E`='52.0' | MATCH |
| pct_civilian_labor_force_moe | max | 0.12 | 2022 / 13215 / noncitizen | 2022_counties_b2 | Muscogee County | `S0501_C05_050M`='12.0' | MATCH |
| pct_civilian_labor_force_moe | min | 0.001 | 2020 / state / all | 2020_states_b1 | Georgia | `S0501_C01_050M`='0.1' | MATCH |
| pct_employed | max | 0.808 | 2020 / 13313 / naturalized | 2020_counties_b2 | Whitfield County | `S0501_C04_051E`='80.8' | MATCH |
| pct_employed | min | 0.509 | 2022 / 13215 / naturalized | 2022_counties_b2 | Muscogee County | `S0501_C04_051E`='50.9' | MATCH |
| pct_employed_moe | max | 0.121 | 2022 / 13215 / noncitizen | 2022_counties_b2 | Muscogee County | `S0501_C05_051M`='12.1' | MATCH |
| pct_employed_moe | min | 0.001 | 2020 / state / all | 2020_states_b1 | Georgia | `S0501_C01_051M`='0.1' | MATCH |
| pct_unemployed | max | 0.101 | 2020 / 13247 / naturalized | 2020_counties_b2 | Rockdale County | `S0501_C04_052E`='10.1' | MATCH |
| pct_unemployed | min | 0.0 | 2023 / 13113 / naturalized | 2023_counties_b2 | Fayette County | `S0501_C04_052E`='0.0' | MATCH |
| pct_unemployed_moe | max | 0.061 | 2020 / 13073 / noncitizen | 2020_counties_b2 | Columbia County | `S0501_C05_052M`='6.1' | MATCH |
| pct_unemployed_moe | min | 0.001 | 2020 / state / all | 2020_states_b1 | Georgia | `S0501_C01_052M`='0.1' | MATCH |
| unemployment_rate | max | 0.134 | 2020 / 13247 / naturalized | 2020_counties_b2 | Rockdale County | `S0501_C04_053E`='13.4' | MATCH |
| unemployment_rate | min | 0.0 | 2023 / 13113 / naturalized | 2023_counties_b2 | Fayette County | `S0501_C04_053E`='0.0' | MATCH |
| unemployment_rate_moe | max | 0.086 | 2020 / 13073 / noncitizen | 2020_counties_b2 | Columbia County | `S0501_C05_053M`='8.6' | MATCH |
| unemployment_rate_moe | min | 0.001 | 2020 / state / all | 2020_states_b1 | Georgia | `S0501_C01_053M`='0.1' | MATCH |
| pct_armed_forces | max | 0.088 | 2022 / 13215 / naturalized | 2022_counties_b2 | Muscogee County | `S0501_C04_054E`='8.8' | MATCH |
| pct_armed_forces | min | 0.0 | 2020 / 13057 / all | 2020_counties_b1 | Cherokee County | `S0501_C01_054E`='0.0' | MATCH |
| pct_armed_forces_moe | max | 0.043 | 2022 / 13215 / noncitizen | 2022_counties_b2 | Muscogee County | `S0501_C05_054M`='4.3' | MATCH |
| pct_armed_forces_moe | min | 0.001 | 2020 / 13057 / all | 2020_counties_b1 | Cherokee County | `S0501_C01_054M`='0.1' | MATCH |
| pct_not_in_labor_force | max | 0.432 | 2022 / 13115 / native | 2022_counties_b1 | Floyd County | `S0501_C02_055E`='43.2' | MATCH |
| pct_not_in_labor_force | min | 0.171 | 2020 / 13313 / naturalized | 2020_counties_b2 | Whitfield County | `S0501_C04_055E`='17.1' | MATCH |
| pct_not_in_labor_force_moe | max | 0.118 | 2023 / 13045 / naturalized | 2023_counties_b2 | Carroll County | `S0501_C04_055M`='11.8' | MATCH |
| pct_not_in_labor_force_moe | min | 0.001 | 2020 / state / all | 2020_states_b1 | Georgia | `S0501_C01_055M`='0.1' | MATCH |

The extremes are all plausible: the highest participation (82.9%) is Whitfield's naturalized citizens (Dalton's carpet-industry workforce), the largest Armed Forces share (8.8%) is Muscogee's naturalized citizens (Fort Benning/Moore), the lowest population count (2,019) is Floyd's naturalized citizens in the one vintage Floyd was published, and the widest margins (12.0-12.1 points) sit on Muscogee's small 2022 noncitizen subgroup.

### 4b Ordinary traces (single era; all 16 columns each)

- **State 2022, `foreign_born`** (`acs5subject_2022_states_b1.json`, NAME='Georgia'): `C03_048E`='1058833' → 1058833; `C03_048M`='8859' → 8859; `C03_049E`='70.9' → 0.709; `049M`='0.4' → 0.004; `050E`='70.6' → 0.706; `051E`='68.1' → 0.681; `052E`='2.5' → 0.025; `053E`='3.5' → 0.035; `054E`='0.3' → 0.003; `055E`='29.1' → 0.291; all MOEs '0.1'-'0.4' → 0.001-0.004. **16/16 MATCH** (and equal to the structure doc's 2022 C03 series).
- **Hall County 2021, `noncitizen`** (`acs5subject_2021_counties_b2.json`, state='13', county='139' → `county_fips`='13139'): `C05_048E`='21115' → 21115; `048M`='1184' → 1184; `049E`='71.3' → 0.713; `050E`='71.1' → 0.711; `051E`='70.4' → 0.704; `052E`='0.7' → 0.007; `053E`='1.0' → 0.01; `054E`='0.1' → 0.001; `055E`='28.7' → 0.287; MOEs '3.4'/'0.5'/'0.7'/'0.2' → 0.034/0.005/0.007/0.002. **16/16 MATCH**.
- **Gwinnett County 2024, `all`** (`acs5subject_2024_counties_b1.json`, county='135' → '13135'): `C01_048E`='757103' → 757103 (the structure doc's sample row); `049E`='68.6' → 0.686; `053E`='4.2' → 0.042; `055E`='31.4' → 0.314; etc. **16/16 MATCH**.
- **Richmond County 2020, `native`** (`acs5subject_2020_counties_b1.json`, county='245' → '13245'): `C02_048E`='153880' → 153880; `049E`='61.0' → 0.61; `053E`='9.4' → 0.094; `054E`='4.0' → 0.04 (Fort Gordon/Eisenhower); `055E`='39.0' → 0.39. **16/16 MATCH**.

### 4c Sentinel year-attribution (Risk 3)

N/A. `year` is the pinned vintage from the `_acs.VINTAGES` loop (`pl.lit(vintage, dtype=pl.Int32)`); bronze filenames are constructed by `subject_bronze_file_name`, not parsed, and no data string carries a year. The only `20[0-2][0-9]` literals in code are the `source_url` and docstring prose.

### 4d Aggregate-row reconciliation (Risk 4)

The state row COMES FROM BRONZE (never derived; no `.mean()` anywhere). County-grain feasibility screen, per year × citizenship_status: the sum of served county counts is strictly below the state in all 25 groups (contract check `county_population_never_exceeds_state`), and no single county exceeds the state; served counties cover 57-66% of the state's population 16+ for `all`/`native` and 83-89% for the foreign-born values (consistent with the served set being the immigrant-receiving metro counties). The county population-weighted `pct_in_labor_force` sits 0.006-0.040 above the state row in every group (e.g. 2024 `all`: state 0.638, county-weighted 0.671, county range 0.601-0.705) - the expected direction for metro counties. Additional structural screen: the parent share must lie between its children's shares (a population-weighted mean); over 118 geography-years × 6 shares, `all` is inside [native, foreign_born] and `foreign_born` inside [naturalized, noncitizen] with **0 violations** (tolerance 0.0011). No swaps, no garbling.

### 4e Dedup tie-break (Risk 5)

N/A - single era (`files_processed` shows one `acs5subject` era, one file pair per vintage × level); `assert_no_natural_key_collisions` proves one row per natural key before the documented no-op `deduplicate_by_levels` (`LEVEL_TO_DETAIL` maps `states`→`state`, `counties`→`county`, matching `DEDUP_KEYS`; 590 rows in, 590 out).

### 4f Suppression semantics

No suppression markers exist in this source (independent scan: 0 values ≤ −222,222,222, 0 negative values, 0 non-numeric strings in 20 files). Missingness is JSON `null` only and is all-or-nothing per geography (0 partially-NULL rows), handled by DROPPING the geography: e.g. Appling County 2024 (`county`='001', the structure doc's NULL sample) has all 80 cells `null` in both batch files and has no row in gold (`13001` absent from `year=2024/counties.parquet`). Published zeros are real and served as 0.0: `pct_unemployed`=0.0 and `unemployment_rate`=0.0 occur only on Fayette County naturalized 2023 and 2024 (`S0501_C04_052E`='0.0' with `052M`='0.7'; `S0501_C04_053E`='0.0' with `053M`='1.0'/'1.1' - an estimate of zero with a published margin, exactly what `zero_is_real: true` and the `unemployment_rate` description claim); `pct_armed_forces`=0.0 on 202 county rows (e.g. Cherokee 2020 `all`: `S0501_C01_054E`='0.0', `054M`='0.1'), none on state rows.

## Validation Cross-Read

- `_validation.json` (2026-09-23T20:27:37Z): **22 pass / 0 fail / 0 warning**. `contract_parquet_schema` (10 files), `contract_quality_sql` (all 30 checks), `grain_uniqueness` (year, county_fips, district_code, tract_geoid, citizenship_status), and `foreign_keys` (county_fips → counties: all 25 keys resolve; district/tract: no populated keys) all pass; `geography_nulling` passes for both detail levels; `null_rate_spikes` and `tidy_format` clean.
- Contract `schema_hash`: `4f3f5e89ed4a3bc232e5239317d0dd49c67a82cd4662a12df095dc76c8388ed4` (version 1.0.0).
- **5b §4b masking audit**: PASS. `transform.py` defines no `_null_*` helper. The shared `_acs.null_sentinels` gate runs on all 80 variables per (vintage, level) and recorded nothing (the manifest has no `masked_values` section; the independent bronze scan confirms 0 sentinels), and `cast_cells` hard-fails on any non-null string that fails to parse or carries more than one decimal (0 offenders). Every served value is inside its unit's range (contract `within_unit_interval`/`non_negative` checks pass; max share 0.829, max MOE 0.121), so no mask is needed and none is claimed. The `null_meaning` on every metric column states "Never NULL on a served row" and the `metrics_never_null_on_served_rows` check enforces it.
- **5c §15b coverage judgment**: sufficient. Twelve authored checks cover the topic's real invariants: partition-sums-to-one (in + not-in = 1), both component reconciliations (employed + unemployed = civilian; civilian + Armed Forces = in labor force), the rate reproduction (`unemployment_rate` ≈ `pct_unemployed`/`pct_civilian_labor_force`, guarding the denominator), both hierarchy identities EXACT on the count, the five-rows-per-geography shape, one state row per year, county-sum-below-state nesting, never-NULL metrics/MOEs, and the two always-NULL geography keys. Manifest note `share_identity_max_abs_deviation`: 0.0 / 0.001 / 0.001 / 0.001377 - all inside the authored tolerances (0.0015 / 0.002) with the rounding-bound rationale documented. Optional hardening (not a fix): the parent-between-children share bound verified in 4d could be authored too; it is the one cross-row invariant on the shares that the count identities do not imply.
- **5d v1 parity**: **N/A - no v1 baseline.** `docs/rebuild/v1-baseline.yaml` has no `census/...` entries; `base.get('census/acs/labor_force_by_nativity')` → `None` (the baseline predates every non-education domain).

## Cross-Era Consistency

- Single era; no overlap years; no era boundary. `check_bronze_inventory` hard-fails on any file outside the pinned 5 × 2 × 2 set.
- **3c cross-year NULL sweep**: 17 non-key columns swept, **0 flags** (no column is ≥95% NULL in any year; every metric has 0 NULLs in every year).
- **3d level continuity**: state-level, all adjacent year pairs, all five citizenship values, all 16 metrics: **0 flags** (no >10x jump; no 1.5-2x count shift). State `all`: population 16+ 8,296,817 → 8,385,039 → 8,504,181 → 8,582,918 → 8,708,339; participation 0.633 → 0.638; unemployment rate 0.056 → 0.051 - all matching the structure doc's series. County-level adjacent-year count ratios range 0.85-1.32 (extremes on small `noncitizen` subgroups: Houston 3,430 → 4,511 → 3,844; Barrow 3,108 → 3,944), as expected for overlapping 5-year windows on small cells.
- **The served county set changes by vintage** (Newton and Richmond absent in 2021, Floyd present only in 2022, Barrow from 2022, Carroll from 2023). This is source behavior, verified two ways: the dropped rows are all-`null` in bronze, and against the approved `foreign_born_population` gold (B05002 all-ages foreign born, 159 counties per vintage) the published and unpublished sets separate cleanly on foreign-born population in every vintage - 2020: min served 7,059 (Richmond) vs max unpublished 6,966 (Floyd); 2021: 9,183 vs 6,905 (Barrow); 2022: 7,115 (Floyd) vs 6,938 (Richmond); 2023: 7,196 (Carroll) vs 6,594 (Floyd); 2024: 7,101 (Carroll) vs 6,603 (Floyd). The Census's cut is evidently ~7,000 foreign-born residents, which confirms the `limitations` claim ("a FOREIGN-BORN population threshold, not a total-population cut") and the structure doc's 2024 boundary figures (Carroll 7,101 / Floyd 6,603).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` on every batch file for NAME + geography + that batch's pinned variables; `select` keeps exactly those; bronze headers hold nothing else (50/34 and 51/35 columns). |
| Era routing correctness | N/A / PASS | One era; pinned `_acs.VINTAGES` × `LEVELS` × batch loop, no glob; inventory drift hard-fails. |
| Filter logic logged + justified | PASS | `drop_unpublished` records 682 rows via `record_filtered` with the reason; partially-NULL rows hard-fail; state level must keep exactly one row. Independent scan: 0 partial rows. |
| Normalization map completeness vs structure doc | PASS | 5/5 column blocks mapped; 8/8 rows mapped; module-level asserts tie both maps to the downloader's pins. |
| `strict=False` casts | PASS | Guarded: precision regex on every percent string before the cast; non-null count before vs after the cast must be equal (0 lost); no sentinels exist to hide behind NULL. |
| Dedup keys + tie-break | PASS | Documented no-op; `assert_no_natural_key_collisions` on the 5-column natural key; 590 in / 590 out. |
| Year extraction | PASS | Vintage literal from the pinned loop; not parsed from data. |
| §4b masking (Step 5b) | PASS | No mask needed or claimed; sentinel gate present and recorded 0. |
| Batch join (topic-specific) | PASS | Inner join on `state`(+`county`), heights must be equal three ways, NAME must agree, geography must be unique; independent scan: 159/159 counties in both batches, 0 NAME mismatches, every vintage. |
| Float representation | INFO | Plain `/100.0` leaves values such as 0.7120000000000001 and 0.6829999999999999 in gold (repo-wide percent-to-proportion convention; the contract tolerances are 0.0015). Not a data error; noted for consumers that print raw floats. |

## Required Fixes

### Fix 1: `district_code` description says S0501 is not published at school-district geography; the bronze doc records 27 of 182 districts published (not collected)
- **Severity**: LOW
- **Issue**: Served contract prose (REST schema endpoint, MCP `describe_dataset`, Data Talk grounding) states a source fact the structure doc refutes. The column is correctly NULL and no data changes; only the reason given is imprecise. The contract is also internally inconsistent: its own `district_code_always_null` quality check says "(NULL for 155 of 182 districts)".
- **Evidence**: contract `district_code.description`: "Always NULL: S0501 is not published at school-district geography for this topic, so no district rows are served." vs `bronze-data-structure.md` ETL Considerations: "On the 2024 vintage that is all 2,796 tracts, **155 of 182 unified school districts (27 populated: the Atlanta, Dalton, Gainesville and Marietta city districts and the Barrow, Chatham, ... Whitfield county districts)**, and 135 of 159 counties ... the tract and district pulls were therefore not collected."
- **Location**: `_contract_columns()` in `transform.py`, the `district_code` entry (the `tract_geoid` entry is accurate as written).
- **Suggested fix**: reword to state the collection decision, e.g. "Always NULL: this topic collects state and county geography only - the Census publishes S0501 for just 27 of Georgia's 182 unified school districts (2024 vintage), so the district level was not collected and no district rows are served. Kept for the census domain's standard key shape." Prose only; no `version` bump (descriptions sit outside `schema_hash`).

### Fix 2: `limitations` quotes Barrow County's population as 84,000; the 2024 ACS figure served by the sibling topic is 89,886
- **Severity**: LOW
- **Issue**: The threshold illustration in served `limitations` pairs Bibb's 2024 total (156,000 - correct: B05002 2024 = 156,578) with a Barrow figure that is its 2022 total (84,399, the first vintage Barrow was published), presented as a current fact. A grounded answer could quote "Barrow, 84,000" against a 2024 dataset that says 89,886.
- **Evidence**: contract `limitations`: "(Bibb County, 156,000 people, is unpublished; Barrow, 84,000, is published)". `data/gold/census/foreign_born_population` (citizenship_status=all, place_of_birth=all, region_of_birth=all), county 13013: 2020 81,294; 2021 82,138; 2022 84,399; 2023 86,982; **2024 89,886**. County 13021 (Bibb) 2024: 156,578.
- **Location**: `_limitations()` in `transform.py`.
- **Suggested fix**: either "Barrow, 90,000, is published" (2024 figures for both) or make the vintage explicit ("Barrow, 84,000 when first published in 2022"). Prose only; no `version` bump.

## Notes

- Contract `schema_hash` `4f3f5e89ed4a3bc232e5239317d0dd49c67a82cd4662a12df095dc76c8388ed4`, version 1.0.0; validation 22 pass / 0 fail / 0 warning at 2026-09-23T20:27:37Z; manifest generated 2026-09-23T20:26:22Z (FRESH relative to `transform.py`); no `read_loss`, `masked_values`, or `reclassified` sections (all zero events).
- Accepted-by-design items (not findings): the five-value `citizenship_status` hierarchy overriding the structure doc's four-value partition (shared `_nativity.py` axis across the nativity topics); §16 column names (`num_population_16_plus`, `pct_*`, `unemployment_rate`) instead of the doc's `*_pct` proposals (`canonical_vocabulary` passes); `metric_component: denominator` with no numerator (S0501 publishes no in-labor-force count - the contract says so).
- Every contract `example` value is the 2024 state `foreign_born` row and matches bronze (`C03_048E`='1152869', `049E`='71.2', `050E`='71.0', `051E`='68.3', `052E`='2.7', `053E`='3.7', `054E`='0.3', `055E`='28.8').
- The `%%` escapes in the `_limitations()` source render as single `%` in the contract ("80% of their sample", "90% margins of error") via the emitter's prose cleaner - correct as served.
- Cross-topic sanity against the approved `foreign_born_population` gold: for every served county row, 16+ ≤ all-ages for all five citizenship values (0 violations); state 2024 foreign born 1,152,869 (16+) vs 1,222,778 (all ages), matching the structure doc's check.
- No NEEDS_JUDGMENT items.
