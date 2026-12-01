# Data Review: certified_personnel_experience

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Refresh review for the new gold year 2025 (school year 2024-25, `certified_personnel_2025.csv`). An independent rebuild of 2025 straight from bronze (own label maps and pivot, no transform or helper import) matches gold on all 8,455 rows and all six metric columns with 0 mismatches, and the 2011-2024 gold is byte-identical to the pre-refresh snapshot (42 of 42 parquet files), whose hash equals the approved baseline `f275604c…`. No Required Fixes. Four judgment calls, all LOW or MEDIUM-if-confirmed: the 30 districts with no 2025 district rows (passed through as published; policy already with Shane, evidence added here) and three served-prose items carried forward unresolved from the 2026-09-03 review and re-confirmed on 2025. v1 parity: N/A (no v1 baseline for this derived topic; v1 holds only the retired `certified_personnel` id).

## Manifest Verification

Preconditions: transform mtime 2026-10-24T23:36:30Z < manifest `generated_at` 2026-10-24T23:49:37Z ≤ `_validation.json` timestamp 2026-10-24T23:53:02Z → `FRESH`; shared helpers `_certified_personnel_shared.py` / `_educator_lookups.py` last modified 23:18Z (also before the manifest). `passed: true`. `read_loss`: 0 events (section absent). Bronze freshness gate re-run: `PASS: all 15 bronze file checksums match; no unanalyzed files`.

### Categorical maps

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `employee_type` (shared recode, recorded per file, 15 files) | 3 | 3 (`Administrators`, `PK-12 Teachers`, `Support Personnel`) | 0 | PASS — equals contract `enum` |
| `years_experience_measure` (pivot key → gold column names) | 6 | 6 (`< 1`, `1-10`, `11-20`, `21-30`, `> 30`, `Average`) | 0 | PASS — `gold_values_produced` = the six contract metric columns |

**2a completeness.** The bronze doc states 2024-25 has "the same 27 labels … the same 3 values" (`EMPLOYEE_TYPE`) and "No new or dropped family, label, or pair". Independently on the 2025 file: Years Experience rows 50,730 = 8,455 × 6; labels `['1-10', '11-20', '21-30', '< 1', '> 30', 'Average']`; employee types the same three. Every documented value is in `bronze_values_seen`.

**2b full map review — every entry:**

| bronze | gold | correct? |
|---|---|---|
| `Administrators` | `administrators` | YES |
| `PK-12 Teachers` | `pk_12_teachers` | YES |
| `Support Personnel` | `support_personnel` | YES |
| `Years Experience` / `< 1` | `num_staff_less_than_1_yr` (Int64) | YES — open lower band |
| `Years Experience` / `1-10` | `num_staff_1_to_10_yr` | YES |
| `Years Experience` / `11-20` | `num_staff_11_to_20_yr` | YES |
| `Years Experience` / `21-30` | `num_staff_21_to_30_yr` | YES |
| `Years Experience` / `> 30` | `num_staff_over_30_yr` | YES — open upper band |
| `Years Experience` / `Average` | `avg_years_experience` (Float64, key metric) | YES — the bronze doc: the pair "is a summary statistic (mean years of experience) rather than a band count"; 2025 trace 756/8010 support: bands (0,0,0,0,1), `Average` "51" → 51.0 |

**2c** `employee_type` enum = `gold_values_produced`; the pivot asserts set equality with `STANDARD_COLUMNS`. **2d** `unmapped_count` 0 on both maps.

**2e Asian/PI conflation (Risk 1):** N/A — snippet output `SKIP: no demographic column`. (The bronze-doc grep hits one line about the composition sibling's race buckets; this topic carries no race axis.) **2f mutual exclusivity (Risk 6):** N/A — no demographic column.

### Row-count reconciliation

| year | bronze | filtered_explicit (21/27 sibling labels) | pivot collapse 6→1 (implicit) | gold | bronze/27 |
|---|---|---|---|---|---|
| 2011-2024 | unchanged from the approved run (per-year counts identical to the snapshot manifest) | | | 115,579 | ✓ every year |
| 2025 | 228,285 | 177,555 | 42,275 | 8,455 | 8,455 ✓ |

Expansion factor 1/27 = 0.037037 in all 15 years; `per-year gold == bronze/27: True`; 2025 `filtered_explicit == bronze × 21/27: True`. **3b** parquet rows 124,034 = manifest `total_gold` 124,034. 2025 by level: states 3, districts 605 (= 16,335 bronze district rows / 27), schools 7,847 (= 211,869 / 27), matching the bronze doc's detail-level counts.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| `#RPT_NAME` | — | CORRECTLY EXCLUDED — asserted constant (`['CERTIFIED_PERSONNEL']` in 2025) then dropped |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED — `2024-25` → 2025 (single value asserted) |
| `SCHOOL_DSTRCT_CD` | `district_code` | MAPPED — `ALL` → NULL; lengths {3, 7} in 2025 |
| `SCHOOL_DSTRCT_NM` | — | CORRECTLY EXCLUDED — dimension attribute |
| `INSTN_NUMBER` | `school_code` | MAPPED — `ALL` → NULL; length {4} in 2025 |
| `INSTN_NAME` | — | CORRECTLY EXCLUDED — dimension attribute |
| `GRADES_SERVED_DESC` | — | CORRECTLY EXCLUDED — never read; 2025's literal `N/A` (26,541 rows, 0 nulls) has no gold effect (gold columns are the 10 contract columns only) |
| `DATA_CATEGORY` | — (filter) | MAPPED as the family filter (`Years Experience`) |
| `DATA_SUB_CATEGORY` | the six metric column names | MAPPED via the pivot |
| `EMPLOYEE_TYPE` | `employee_type` | MAPPED |
| `MEASURE` | the six metric values | MAPPED |

No fabricated columns. Code changes in this refresh (diff vs HEAD): prose, the era key rename `era_1_2023_2024_rpt_name` → `era_1_2023_2025_rpt_name` (both the signature dict and the `#RPT_NAME` assert branch, consistently), and the contract `limitations=` override. No logic change.

**Contract prose fidelity (served text vs bronze doc):** no contradictions found. Verified: `purpose` coverage "through 2024-25"; `limitations` "30 of 233 districts have school rows but no district rows in 2024-25 … as did 6 districts in 2017-18 and 2 in 2018-19" (gold: 2018 → 6, 2019 → 2, 2025 → 30, list identical to the bronze doc's; first three sentences equal the old derived limitations verbatim); `avg_years_experience` "observed range [0, 51] across all 15 source years" (gold min 0.0, max 51.0); the band-consistency check's "1,105 rows sit on the lower edge, 697 on the upper; largest overshoot 0.0033" (recomputed: 1,105 / 697 at ≤0.005; min slack −0.00333). `purpose`'s "For every … school district" is qualified by the limitations sentence (see Judgment Call 1).

## Value-Level Spot Checks

Gold tuple order: (`<1`, `1-10`, `11-20`, `21-30`, `>30`, `avg`). Bronze quoted as the six `Years Experience` lines (label → `MEASURE`).

**100% check, 2025:** independent rebuild from `certified_personnel_2025.csv` (all-string read, own `ALL`→NULL, own label/employee maps, own pivot) joined to gold on (district_code, school_code, employee_type): only-in-bronze 0, only-in-gold 0, level mismatches 0, and for each of the six metrics `8455/8455 equal; mismatches 0`. 2025 bronze for the family: non-numeric `MEASURE` 0, fractional band values 0, negatives 0, duplicate keys 0, mixed sentinels 0, `Average` range [0.0, 51.0].

**4a extreme-row traces (2025):**

| trace | bronze (`certified_personnel_2025.csv`) | gold | verdict |
|---|---|---|---|
| 2025 MAX of all five bands (state teachers); `21-30` = 28,249 is the new global max | `"2024-25","ALL","All Column Values","ALL",…,"Years Experience","< 1","PK-12 Teachers","7086"`; `1-10` "46261", `11-20` "38162", `21-30` "28249", `> 30` "5224", `Average` "13.82" | 2025 / NULL / NULL / pk_12_teachers: (7086, 46261, 38162, 28249, 5224, 13.82) | MATCH |
| global MAX `avg_years_experience` = 51.0 | `"756","Wilcox County","8010","Central Office","N/A",…,"> 30","Support Personnel","1"`, other bands "0", `Average` "51" (2024 file: same cell `"> 30"` "1", `Average` "50") | 2025 / 756 / 8010 / support_personnel: (0, 0, 0, 0, 1, 51.0) | MATCH — one veteran, inside [0, 60] |
| school MAX `<1` = 42 | `"660","Fulton County","1319","Fulton Academy of Science and Technology",…,"PK-12 Teachers"`: `< 1` "42", `1-10` "2", others "0", `Average` ".3" | (42, 2, 0, 0, 0, 0.3) | MATCH (".3" → 0.3) |
| school MAX `1-10` = 256 and `11-20` = 211 (7-digit code) | `"7820120","State Charter Schools- Georgia Cyber Academy","0120",…,"PK-12 Teachers"`: "4", "256", "211", "68", "6", "11.93" | 2025 / 7820120 / 0120: (4, 256, 211, 68, 6, 11.93) | MATCH — `zfill(3)` left `7820120` intact |
| school MAX `21-30` = 207 | `"7820613",…,"0613","Foothills Regional High School",…,"Support Personnel"`: "1", "83", "169", "207", "102", "21.43" | (1, 83, 169, 207, 102, 21.43) | MATCH |
| school MAX `>30` = 157 | `"7820108",…,"0108","Mountain Education High School",…,"PK-12 Teachers"`: "11", "47", "139", "188", "157", "23.52" | (11, 47, 139, 188, 157, 23.52) | MATCH |
| district MAX (all five bands) | `"667","Gwinnett County","ALL","All Column Values",…,"PK-12 Teachers"`: "881", "5198", "3630", "2706", "538", "13.16" | 2025 / 667 / NULL: (881, 5198, 3630, 2706, 538, 13.16) | MATCH |
| district MAX avg = 31.2 | `"730","Talbot County","ALL",…,"Administrators"`: "0", "0", "0", "3", "2", "31.2" | (0, 0, 0, 3, 2, 31.2) | MATCH |
| district MIN avg = 1.5 | `"7830646","State Charter Schools II- Sankofa Montessori","ALL",…,"Support Personnel"`: "0", "2", "0", "0", "0", "1.5" | (0, 2, 0, 0, 0, 1.5) | MATCH |
| MIN avg = 0.0 (16 rows in 2025, largest n = 9) | `"660",…,"1319",…,"Support Personnel"`: `< 1` "9", others "0", `Average` "0" | (9, 0, 0, 0, 0, 0.0) | MATCH — all 16 avg=0 rows have staff only in `<1` (real zeros) |

Earlier-year global maxima (gold byte-identical to the approved snapshot, re-grepped in bronze): 2011 state teachers `1-10` 47761 / `> 30` 5361 (`"2010-11","ALL",…,"1-10","PK-12 Teachers",47761`), 2018 state teachers `11-20` 40863 (`"2017-18","ALL",…,"11-20","PK-12 Teachers",40863`), 2023 state teachers `< 1` "8050" — unchanged from the prior review's MATCH traces.

**4b ordinary traces:**

| era | bronze | gold | verdict |
|---|---|---|---|
| Era 1, 2025, school | `"644","DeKalb County","5067","Southwest DeKalb High School","09,10,11,12",…,"PK-12 Teachers"`: "15", "20", "23", "23", "0", "13.57" | 2025 / 644 / 5067: (15, 20, 23, 23, 0, 13.57) | MATCH |
| Era 1, 2025, district | `"741","Troup County","ALL",…,"Administrators"`: "0", "1", "27", "36", "5", "22.39" | 2025 / 741 / NULL: (0, 1, 27, 36, 5, 22.39) | MATCH |
| Era 1, 2025, single-school charter that kept its aggregate | district `"7830615",…,"ALL",…,"Support Personnel"`: "0", "1", "5", "1", "0", "13.57"; school `"7830615",…,"0615","Genesis Innovation Academy for Boys",…`: the same six values | district row (0, 1, 5, 1, 0, 13.57) | MATCH |
| Era 1, 2025, state | `"ALL",…,"ALL",…,"Administrators"`: "57", "1189", "4351", "5515", "1120", "20.88"; `"Support Personnel"`: "493", "4804", "6641", "6218", "1251", "17.14" | (57, 1189, 4351, 5515, 1120, 20.88); (493, 4804, 6641, 6218, 1251, 17.14) | MATCH |
| Era 2 and Era 1 2023-2024 | gold 2011-2024 byte-identical to the approved snapshot; the 2026-09-03 traces of those rows (2016 644/5067, 2011 601/0103, 2024 741/0189, 2023 732) still hold | — | MATCH (by identity) |

**Regression check 2011-2024 vs the pre-refresh snapshot:** `old files: 42; byte-identical: 42; differ: 0; missing in new: []`; new-only files are the three `year=2025` files. Row counts per (year, level): 0 of 42 cells differ. Natural-key join: only-in-old 0, only-in-new 0, value diffs 0 in each of the six metrics, 115,579 rows. Snapshot hash `f275604c…` equals `approved_gold_sha256` in `topic-status.yaml`, so the served years are exactly the approved gold.

**4c sentinel year-attribution (Risk 3):** N/A — no bronze string carries a year besides `LONG_SCHOOL_YEAR`; year literals in code are the era key and prose. Year derivation PASS: the 2025 file's single `LONG_SCHOOL_YEAR` `2024-25` → gold `year` 2025 on all 8,455 rows.

**4d aggregate reconciliation (Risk 4):** aggregates come from bronze; feasibility screens:
- *Within-row (mean vs its own bands)*, 2025: 0 rows with n = 0; 0 below the band lower bound − 0.01; 0 above the upper bound + 0.01 (the authored quality check enforces this on every year).
- *District vs school rows*, 2025 (605 district rows): district n < max single-school n 0; any band < max school band 0; district mean outside [min, max] school mean ± 0.01 in 2 (1-6 per year in 2011-2024); n below the school sum 381, equal 223, above 1; median ratio 0.981 (2011-2024: 0.980-0.993). Same pattern as earlier years.
- *Single-school districts that kept aggregates:* district row == school row on all six metrics in 65 of 65 cells in 2025 (23 districts) and 1,152 of 1,152 across all years.
- *State vs sum of district rows:* Σdistrict n / state n was 0.9995-1.0076 in 2011-2024 (district sums almost always slightly above the state, multi-district staff deduplicated). In 2025 it drops to 0.971 (administrators), 0.982 (teachers), 0.945 (support) because of the 30 missing districts; adding those districts' school rows restores 1.0024 / 1.0053 / 1.0072, in line with 2024's 1.0020 / 1.0053 / 1.0072, and the state mean minus the n-weighted filled mean is −0.0003 / +0.0022 / +0.0029 (2011-2024 range −0.013 to +0.006). The 2025 state rows are consistent; the gap is fully explained by the omitted district rows.

**4e dedup tie-break (Risk 5):** N/A — 15 disjoint `LONG_SCHOOL_YEAR` values, 0 duplicate keys in 2025; no `duplicate_rows_deduped` reason in the manifest.

**4f suppression semantics:** N/A — 0 non-numeric `MEASURE` in the family in 2025 (and all earlier years per the prior review); 0 NULL metric cells in gold; `suppressed_to_null: false`, `zero_is_real: true` are correct.

## Validation Cross-Read

`_validation.json` (2026-10-24T23:53:02Z): `passed: true`, 24 pass / 0 fail / 0 warning. `contract_parquet_schema` (45 files), `contract_quality_sql` (11 checks: non-empty, enum, 5 × count ≥ 0, plus the 4 authored), `grain_uniqueness` (`year, district_code, school_code, employee_type`), `foreign_keys` (245 district keys, 3,375 school keys resolve — includes the new 2025 codes `7820620`, `7830648`, `7830649`), and geography nulling for all three levels pass. No warnings to explain.

Contract `schema_hash` `167aeba533a2e79b1a38b4cd634e78b1061d882e30468b2bbdca88851e14dbae` — unchanged from the pre-refresh contract (the contract diff is prose, `example_queries` year, `value_coverage`, `available_years`, `year_range`, source name/URL); `version` 1.0.0 stays correct (no schema change).

**5b §4b masking audit:** N/A — no §4b mask helper in the transform or shared module (the grep hits are `check_null_rate_spikes` and `null_aggregate_geography`, neither a mask), no `masked_values` section, and 2025 has no impossible values (no negatives, no fractional bands, mean in [0, 51]).

**5c §15b coverage judgment:** the authored checks cover this table's invariants: mean range [0, 60], 3 state rows per year, never-null grid, and mean-vs-band consistency (the 2026-09-03 Fix 1, now in place, 0 violations on 124,034 rows). No check assumes district-row coverage, so the 2025 gap cannot trip one. Nothing missing.

**5d v1 parity (output verbatim):**
```
v1 baseline entry present: False
DIFFERS from v1
  v1:  None
  now: ecb0344cff090306252be1389e4cc99a1be2813944b85a009c553a8b2c400dda
approved_gold_sha256 (topic-status): f275604c11e1cb772bb502bdede83a82bbb36d3fbd54251ad8e53e392a597649
pre-refresh snapshot hash          : f275604c11e1cb772bb502bdede83a82bbb36d3fbd54251ad8e53e392a597649 -> EQUALS approved
current gold hash                  : ecb0344cff090306252be1389e4cc99a1be2813944b85a009c553a8b2c400dda -> differs (2025 partition added; re-approval pending)
```
Interpretation: **N/A — no v1 baseline** for this derived topic. The current hash differs from the approved baseline only because the `year=2025` partition was added (2011-2024 files byte-identical); re-approval will capture `ecb0344c…`.

## Cross-Era Consistency

- **Eras:** Era 2 `era_2_2011_2022_base` (12 files) and Era 1 `era_1_2023_2025_rpt_name` (2023, 2024, 2025); the 2025 file has the same 11 columns in the same order as 2023-2024, and `files_processed` routes it to Era 1.
- **Overlap years:** none.
- **Boundary 2024 → 2025 (state rows):** teachers mean 13.72 → 13.82, n 123,931 → 124,982; administrators 20.69 → 20.88; support 17.04 → 17.14. Every band moves < 20% except administrators `<1` 89 → 57 (ratio 0.64): bronze verbatim (`"< 1","Administrators","57"`), 57 of 12,232 staff, the same small-count noise this band showed before (2012 58 → 2013 125; 2017 59 → 2018 156 → 2019 43; support `<1` 2011 355 → 2012 562). No >10× jump, no shift-and-revert in any count.
- **3c cross-year NULL sweep (Risk 2):** 0 columns flagged; metric NULLs 0 in all six columns; `district_code` NULLs 45 (= 15 × 3 state rows), `school_code` NULLs 9,300 (= 45 state + 9,255 district rows).

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Pivot asserts exact column set; `#RPT_NAME` asserted constant; `GRADES_SERVED_DESC` never read (2025 `N/A` irrelevant). |
| Era routing correctness | PASS | Era 1 signature (renamed key, both uses updated) matches 2023-2025; 12 + 3 files routed as documented. |
| Filter logic logged + justified | PASS | 21/27 sibling labels recorded per year (`measure_family_owned_by_sibling_topic`, 177,555 in 2025); the 6→1 collapse reconciles exactly. |
| Normalization map completeness | PASS | No new 2025 label or employee type; `default="99999999"` routes novelties to the unmapped guard. |
| `strict=False` casts | PASS | Defensive only (0 non-numeric in 2025); `experience_measures_never_null` would fail a future marker. |
| Dedup keys + tie-break | PASS / not exercised | Collision guard first; 0 rows removed. |
| Year extraction | PASS | `2024-25` → 2025; single value asserted. |
| Geography sentinel + zfill | PASS | `ALL` → NULL before zfill; 0 mixed sentinels in 2025; 7-digit codes intact (traced). |
| District-row passthrough | PASS (policy → JC1) | Gold has exactly the district rows bronze publishes: 203 of 233 districts in 2025; the 30 missing match the bronze doc list; no district row lacks school rows. |
| §4b masks (5b) | N/A | None needed. |
| §15b coverage (5c) | PASS | All real invariants authored. |

## NEEDS_JUDGMENT

### Judgment Call 1: District rows for the 30 districts the 2024-25 file omits (policy already deferred to Shane)
- **Severity if confirmed**: LOW
- **Suspicion**: Gold passes the source through faithfully, so in 2025 there are no district-level experience rows for 29 single-school state charter / specialty districts and `799` State Schools. District-level queries (Data Explorer, MCP, Data Talk) return nothing for them in 2025 while 2024 has rows, and summed district rows fall 1.8-5.5% short of the state row in 2025 (vs between 0.05% under and 0.76% over in every earlier year). The `purpose` still opens "For every Georgia public school, school district, and the state as a whole"; only `limitations` qualifies it.
- **Evidence available**: Bronze: `7820120` (Georgia Cyber Academy) has 0 `INSTN_NUMBER = ALL` rows in the 2025 file vs 81 in 2024; `799` has 0. Gold gap list = bronze doc list (`matches bronze-doc list: True`). In this family, a single-school district's aggregate equals its school row in 1,152 of 1,152 cells across all years (65 of 65 in 2025), so copying would be exact for the 29. For `799`, the 2023 and 2024 district band counts equal the sums of its 4 schools exactly (e.g. 2024 teachers (9, 25, 31, 17, 6) both ways), but the mean would have to be rebuilt as an n-weighted mean of rounded school means (approximate to about 0.01), and 2025 overlap is unverifiable. Filling the 30 districts' school rows brings Σdistrict / state back to 1.0024 / 1.0053 / 1.0072 (2024: 1.0020 / 1.0053 / 1.0072).
- **Why uncertain**: Whether to synthesize is a product decision (passthrough vs reproducing what GOEWS used to publish); the transform documents the passthrough and the `limitations` text discloses it.
- **Location**: `main()` / a new step after `null_aggregate_geography` in `transform.py` (or the shared reader), plus `description=` in `_emit_contract_and_readme()`.
- **If confirmed, suggested fix**: Either keep the passthrough and change the purpose to "for every Georgia public school, for each school district GOEWS publishes an aggregate for, and the state", or copy the one school row to a district row for the 29 single-school districts (record the count on the manifest as a synthesis, describe it in `limitations`) and leave `799` absent. Keep the same choice in the composition and compensation siblings.

### Judgment Call 2: Absent (entity, employee_type) cells mean zero staff, but the purpose says every entity has all three groups (carried from 2026-09-03, unresolved)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The `purpose` says the experience distribution is published "for each of three employee groups". An entity-year with no staff in a group has no row for that group rather than a zero row, so a grounded consumer asked about such a cell answers "not published" where the faithful answer is 0.
- **Evidence available**: 2025 gold: schools with 1 group 134, 2 groups 258, 3 groups 2,399; districts with 2 groups 4 (the bronze doc's "199 of 203 districts publish `Support Personnel` aggregates"), and those 4 districts have no school rows for the missing group either (0 cells with school rows but no district row). All-zero cells (band sum 0): 0 of 124,034 gold rows, so absence is the only way a zero-staff group appears.
- **Why uncertain**: GOEWS does not document what an absent cell means; "zero staff" is the only reading consistent with zero all-zero cells, but it is inferred.
- **Location**: `_emit_contract_and_readme()` — `description` and `limitations` in `transform.py`.
- **If confirmed, suggested fix**: Say "for each employee group the entity employs" in the purpose and add to `limitations`: "An entity-year with no staff in an employee group has no row for that group (the source publishes no all-zero rows); treat an absent row as zero staff." Optionally author a structural check that Σ bands > 0 on every row (0 violations today).

### Judgment Call 3: The "district count can be smaller than a single school's count" caveat is not observed in this family (carried from 2026-09-03, unresolved)
- **Severity if confirmed**: LOW
- **Suspicion**: `notes[3]` says "a district count can even be smaller than a single school's count". The non-additivity mechanism is real, but the extreme it names never occurs in this table, so the prose over-warns.
- **Evidence available**: District total n < max single-school n: 0 of 9,255 district rows across 2011-2025 (0 of 605 in 2025); per band: 0 for all five. The real pattern is district n below the school sum (381 of 605 in 2025; median ratio 0.981; min 0.333).
- **Why uncertain**: The sentence says "can", and `notes` are not served (the served `non_additive` reason does not make the claim). Low stakes.
- **Location**: `notes[3]` in `_emit_contract_and_readme()`, `transform.py`.
- **If confirmed, suggested fix**: Replace with "so district counts are usually below the sum of their school rows (median ratio about 0.98)", keeping the never-sum instruction.

### Judgment Call 4: "Sum the bands to rebuild the staff total" is exact at school/district level but not at state level vs the sibling topic (carried from 2026-09-03, unresolved)
- **Severity if confirmed**: LOW
- **Suspicion**: Each band `description` (served) says the bands "may be summed WITHIN a row to rebuild the entity's staff total". At state level the band sum exceeds the total the `certified_personnel_composition` sibling publishes, in every year including 2025.
- **Evidence available**: 2025 bronze, Σ five bands vs Σ Gender (Female + Male) per cell: 8,452 of 8,455 cells equal; the 3 mismatches are the state rows: administrators 12,232 vs 12,222, teachers 124,982 vs 124,887, support 19,407 vs 19,357 (max 0.26%). The bronze doc reports the same gender sums.
- **Why uncertain**: Both topics pass the source through faithfully; the residual is GOEWS's own state aggregation. Whether served prose needs a tolerance note is editorial.
- **Location**: `_band_description()` in `_emit_contract_and_readme()`, `transform.py`.
- **If confirmed, suggested fix**: Append: "At school and district level the band sum equals the staff total in `certified_personnel_composition`; at state level it runs up to about 0.3% higher (the source's own state aggregation)."

## Notes

- `schema_hash` `167aeba533a2e79b1a38b4cd634e78b1061d882e30468b2bbdca88851e14dbae` (unchanged); validation 24 pass / 0 fail / 0 warning; 11 contract quality checks pass.
- Manifest: 15 files, 3,348,918 bronze rows → 124,034 gold rows; `read_loss`, `masked_values`, `reclassified` absent (0 events).
- Risk hypotheses: 1 N/A (no demographic column), 2 PASS (no NULL-year signature), 3 N/A/PASS (year from `LONG_SCHOOL_YEAR`), 4 PASS (aggregates from bronze; within-row, district-vs-school and state-vs-district screens clean once the 30 omitted districts are accounted for), 5 N/A (no overlap years), 6 N/A, 7 PASS (all 9 map entries verified).
- Scope: the 21 sibling labels were not value-reviewed (CORRECTLY EXCLUDED). The shared module was reviewed only for what this topic reads; `_educator_lookups.py` is not imported by this transform.
- Scratch scripts (independent rebuild, regression diff, screens): `<scratchpad>/cpe_review/`.
