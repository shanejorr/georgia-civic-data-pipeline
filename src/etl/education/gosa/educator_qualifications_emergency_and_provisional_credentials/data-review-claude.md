# Data Review: educator_qualifications_emergency_and_provisional_credentials

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (2025 file added, school year 2024-25). Every 2025 value traced matches bronze.
I rebuilt the 2025 gold from bronze through the transform's own resolution step and compared
the full join: 0 metric mismatches, 0 rows only in gold, 0 rows only in bronze. The 37 dropped
2025 rows are all redundant charter republications: 19 placeholder aggregates, each with an
identical surviving school row, and 18 identical-metric duplicates collapsed by dedup. No 2025
row lands on the 782/783/799 umbrella codes. The 2018–2024 gold is frame-equal and byte-identical
to the pre-refresh snapshot. **v1 parity: DIFFERS for the whole topic only because the
`year=2025` partition was added.** The 2018–2024 parquet files hash to
`f549f6ea…629e9`, which equals both the v1 baseline and the approved `approved_gold_sha256`.

The one load-bearing finding is a shared-resolver mis-bind that this refresh carries into 2025.
Gwinnett School of Mathematics, Science and Technology (GSMST) is bound to school code
**667/0808** in 2023, 2024 and 2025. 0808 is an inactive dim row that appears only in a
FY2010 Georgia Insights file. The school's code is **1019** in certified_personnel in every
year from 2011 to 2025, and in this topic's own 2018–2022 gold. The second finding is
documentation only: the 2024 file has no state-charter teachers at all, and its state rows
exclude them. The served contract never says so.

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | gold produced | unmapped | status |
|---|---|---|---|---|---|
| `poverty_subgroup` | 3 | `High Poverty`, `Low Poverty`, `Total` | `high_poverty`, `low_poverty`, `total` | 0 | PASS |

**2a Completeness: PASS.** The raw 2025 CSV (read with no null values) carries
`LABEL_LVL_2_DESC` = `Total` 2,500 / `High Poverty` 865 / `Low Poverty` 643. That matches the
bronze doc's 2025 table exactly, and there are no new values. The other constants are also
verified on the raw file: `#CATEGORY_DESC` = `Emergency` (4,008), `LABEL_LVL_3_DESC` =
`Teachers` (4,008), `LONG_SCHOOL_YEAR` = `2024-25` (4,008).

**2b Correctness: every entry was verified semantically.**

| bronze → gold | correct? |
|---|---|
| `Total` → `total` | YES. This is the entity-wide row. |
| `High Poverty` → `high_poverty` | YES, not inverted. The 2025 state high-poverty rate computes to 3,181.3 / 29,612.3 = 0.1074, the published `11`. The low-poverty rate computes to 1,969.1 / 35,373 = 0.0557. That is the expected sign, as in every prior year (state HP/LP computed rates 2018–2025: 0.098/0.072, 0.095/0.074, 0.120/0.067, 0.128/0.065, 0.099/0.050, 0.101/0.052, 0.128/0.061, 0.107/0.056). |
| `Low Poverty` → `low_poverty` | YES. Same check in the other direction. |

**2c Contract cross-check: PASS.** `gold_values_produced` equals the contract `enum`.

**2d Unmapped: PASS.** `unmapped_count: 0`.

**2e Asian / Pacific Islander (Risk 1): N/A.** The skill snippet printed `SKIP: no demographic
column`, and the bronze doc has no NHPI label. The only non-geographic axis is the
school-poverty stratum.

**2f Demographic mutual exclusivity (Risk 6): N/A.** There is no `demographic` column. The
analogous stratum overlap is guarded by `school_never_in_both_poverty_strata` and
`aggregate_poverty_strata_within_total`, and both pass.

### Row-count reconciliation

| year | bronze | filtered (reason) | gold | expansion | assessment |
|---|---|---|---|---|---|
| 2018 | 3,757 | 0 | 3,757 | 1.000 | unchanged from approved |
| 2019 | 3,759 | 0 | 3,759 | 1.000 | unchanged |
| 2020 | 3,779 | 0 | 3,779 | 1.000 | unchanged |
| 2021 | 3,790 | 0 | 3,790 | 1.000 | unchanged |
| 2022 | 3,789 | 0 | 3,789 | 1.000 | unchanged |
| 2023 | 3,800 | 73 (37 placeholder + 4 source-gap school + 32 dedup) | 3,727 | 0.981 | unchanged |
| 2024 | 3,708 | 0 | 3,708 | 1.000 | unchanged |
| **2025** | **4,008** | **37 (19 placeholder + 18 dedup)** | **3,971** | 0.991 | see below |

- **3a: PASS.** 2025 bronze by detail level is 3,656 school / 349 district / 3 state, which
  matches the bronze doc table. Gold is 3,619 school / 349 district / 3 state, and
  3,656 − 19 − 18 = 3,619. The manifest reason totals add up across years:
  `state_charter_placeholder_district` 56 = 37 + 19, `duplicate_rows_deduped` 50 = 32 + 18,
  `source_gap_school` 4 (2023 only). No source-gap drop fires in 2025. The two new
  `SOURCE_GAP_SCHOOLS` entries (Forsyth "Gateway Academy" and DJJ "Georgia Preparatory Academy
  Online") do not occur in any file of this topic, because they are Leaders-only rows in the
  sibling. There is no `read_loss`, `masked_values` or `reclassified` section, which means zero
  events. The direct read returns 4,008 raw / 4,008 parsed rows for 2025.
- **3b: PASS.** All gold parquet holds 30,280 rows, which equals manifest `total_gold`.
- **Suppression tally (2025)**: the raw file has `TFS` in `FTE` 130, `CATEGORY_FTE` 3,440 and
  `CATEGORY_FTE_PCT` 2,780 rows, and no other non-numeric token. Gold NULL counts are 122,
  3,404 and 2,748. The differences are exactly the NULL cells inside the 19 dropped and 18
  deduped rows: `total_fte` 6 + 2, `emergency_fte` 18 + 18, rate 14 + 18.

## Column Coverage

| bronze column | gold column | verdict |
|---|---|---|
| `#CATEGORY_DESC` (Era 1) | — | CORRECTLY EXCLUDED: constant `Emergency` in 2025, guarded by `_assert_constant_column` |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED: `2024-25` → 2025, filename agrees |
| `SCHOOL_DSTRCT_NM` / `INSTN_NAME` | `district_code` / `school_code` (lookup) | MAPPED: names stay in the dims |
| `LABEL_LVL_3_DESC` | — | CORRECTLY EXCLUDED: constant `Teachers` |
| `LABEL_LVL_2_DESC` | `poverty_subgroup` | MAPPED |
| `FTE` | `total_fte` | MAPPED |
| `CATEGORY_FTE` (2023–25) / `Emergency_FTE` / `OUTOFFIELD_FTE` | `emergency_fte` | MAPPED |
| `CATEGORY_FTE_PCT` / `Emergency_FTE_PCT` / `OUTOFFIELD_FTE_PCT` | `emergency_fte_rate` | MAPPED (/100) |

The 2025 header is byte-for-byte the Era 1 set. It routes to `era_1_2023_2025_category_desc`
(manifest `files_processed`), and the rename-coverage guard would raise on a missing metric
column. No gold column lacks a bronze source.

**Contract prose fidelity (contradictions only).** The coverage "2017-2018 … through 2024-2025",
the 0–100 percent scale (2025 numeric 10–67), `TFS` from 2021 on, "64-76 percent of rows NULL"
(2025: 69.2%), and the 2025 high-poverty caveat (747 HP schools vs 553–575 in 2018–2024, about
a third; state HP 29,612.3 vs 22,884.2) all agree with bronze and gold. The 2018–2024 HP school
counts are 571, 570, 554, 555, 575, 557 and 553, and 747 / 2,296 = 0.325. One omission: the
purpose says the report covers "every Georgia public school … and the state as a whole", but
the 2024 file has no state-charter schools and its state row excludes them. The only place the
transform documents this is `notes=`, which `write_data_dictionary` no longer emits
(`metadata.py`: "notes: Accepted for backward compatibility; unused"). See Fix 2.

## Value-Level Spot Checks

Every 2025 trace below quotes `educator_qualifications_emergency_and_provisional_credentials_2025.csv`
(line numbers include the header).

### 4a Extreme rows (2025)

| metric / extreme | bronze line | gold row | verdict |
|---|---|---|---|
| `total_fte` & `emergency_fte` MAX (state Total) | `"State of Georgia","All Georgia Schools","Teachers","Total","112105","9266.3","TFS"` | (NULL, NULL, total) 112105.0 / 9266.3 / NULL | MATCH |
| State High Poverty | `…"High Poverty","29612.3","3181.3","11"` | 29612.3 / 3181.3 / 0.11 | MATCH |
| State Low Poverty | `…"Low Poverty","35373","1969.1","TFS"` | 35373.0 / 1969.1 / NULL | MATCH |
| Non-state MAX, both counts | :2253 `"Gwinnett County","Gwinnett County- All Schools","Teachers","Total","11980.2","1680.2","14"` | (667, NULL, total) 11980.2 / 1680.2 / 0.14 | MATCH (1680.2/11980.2 = 0.140) |
| 2nd emergency_fte | :1320 `"DeKalb County- All Schools",…"Total","5666.8","672.3","12"` | (644, NULL) 5666.8 / 672.3 / 0.12 | MATCH |
| `emergency_fte_rate` MAX 0.67 | :2232 `"Gwinnett County","Devereux Ackerman Academy - Gwinnett","Teachers","Total","TFS","TFS","67"` | (667, 1821) NULL / NULL / 0.67 | MATCH (new 2025 school; dim name exact) |
| `emergency_fte_rate` MIN 0.10 | :17–18 `"Atlanta Classical Academy",…"57.8","TFS","10"` | (761, 0415) low_poverty + total 57.8 / NULL / 0.10 | MATCH |
| `emergency_fte` MIN 10 | :9 `"Appling County- All Schools",…"High Poverty","165.9","10","TFS"` | (601, NULL, high_poverty) 165.9 / 10.0 / NULL | MATCH |
| `total_fte` MIN 10 | :89–90 `"Hillside Conant School",…"10","TFS","TFS"` and :846 `"Utopian Academy for the Arts High School",…"Total","10","TFS","10"` | (761, 0207) 10.0 / NULL / NULL; (631, 0383) 10.0 / NULL / 0.10 | MATCH |

The global (all-year) extremes are all from 2018–2020 (rate 1.00 at Macon YDC 2018,
`total_fte` 162,256.2 at the 2019 state row, true zeros 2018–2020). The prior review traced
them, and those partitions are byte-identical to the snapshot.

### 4b Ordinary traces (2025)

| entity | bronze | gold | verdict |
|---|---|---|---|
| Bulloch / Langston Chapel MS (616/0299) | :402–403 `"High Poverty"/"Total","51.5","10","19"` | both strata 51.5 / 10.0 / 0.19 | MATCH |
| Muscogee / Kendrick HS (706/1064) | :2992–2993 `"55.2","17.1","31"` | 55.2 / 17.1 / 0.31 | MATCH |
| Randolph / Randolph County MS (720/0101) | :3250–3251 `"TFS","TFS","28"` | NULL / NULL / 0.28 | MATCH (independent cell suppression preserved) |
| Clayton / Charles R. Drew HS (pin → 631/0115) | :732–733 `"Clayton County","Charles R. Drew High School",…"82","22","27"` | (631, 0115) 82.0 / 22.0 / 0.27 | MATCH, pin justified (below) |
| Jenkins / Virtual Prep (alias → 682/0202) | :2700–2701 `"Virtual Preparatory Academy of GA @ Jenkins",…"TFS","TFS","TFS"` | (682, 0202) low_poverty + total all NULL | MATCH |
| State Specialty School (new label) | :3595–3600 Discovery Regional HS / Excelsior Village Academies `TFS,TFS,TFS`; Rocky Creek Charter Academy `"TFS","TFS","33"` | 7820620/0620 and 7830648/0648 all NULL; 7830649/0649 NULL / NULL / 0.33 | MATCH (exact dim names, active) |
| Greene County district Total (666) | `"Greene County- All Schools",…"Total","199.5","10.7","TFS"` | 199.5 / 10.7 / NULL | MATCH |

**Full-year reconciliation (2025).** I re-ran `_transform_era` and `_attach_codes` on the raw
file, applied the documented drops independently, grouped by grain and full-joined to gold:
`bronze=4008 kept=3989 groups=3971 dup_groups=18 divergent=0 gold=3971 only_gold=0 only_bronze=0
metric_mismatch=0 cast_mismatch=0`. The same harness gives zero mismatches on 2023 and 2024.

**Pin, alias and override evidence (ablation over all 8 years).**
- `YEAR_SCOPED_DISTRICT_CODE_OVERRIDES` emptied: **0 rows differ.** The Utopian aggregate in
  this topic arrives as an `INSTN_NAME` under the `State Charter Schools-` placeholder, never
  as a district name, so `resolve_district` never sees the year-scoped key.
- `MANUAL_SCHOOL_CODE_PINS` emptied: only `(2025, Clayton County, Charles R. Drew High School)`
  changes, from 0115 to unresolved. The evidence supports 0115. certified_personnel 2024-25
  lists 0110 with `"Positions","Number","Support Personnel",".5"` only, and 0115
  (grades 09–12) with `"PK-12 Teachers","94"` and `"Administrators","6"`. 0115 is the active
  dim row with grades 09–12. Gold 2018–2024 for 631/0115 runs continuously, e.g. 2024
  93.0 / 26.0 / 0.28 → 2025 82.0 / 22.0 / 0.27.
- The Jenkins alias removed: only `(2025, Jenkins County, Virtual Preparatory Academy of GA @
  Jenkins)` changes. Target 682/0202 is the dim's 35-char cut "Virtual Preparatory Academy Of
  Ga A", the district's only k-12 virtual school.

**Same-year certified_personnel cross-check (all years).** For every gold school bind, I checked
whether certified_personnel lists the bronze name, or a name it is a ≥40-char prefix of, in the
same district and year under the same code. The results: **0 disagreements in 2018–2022, and
exactly 1 in each of 2023, 2024 and 2025: GSMST, bound to 0808 while certified_personnel says
1019** (Fix 1). The 2025 binds with no same-year name hit (18) are the 11 deduped charter
truncations, each bound to the same campus code that certified_personnel lists under the full
name, plus DJJ campuses, Lighthouse Care Center and Jenkins Virtual Prep, all exact dim-name
matches. The retargeted aliases (Kindezi → "Kindezi West" 761/0123, Centennial, King MS,
Charles Drew Ja Sr, Union Point → Greene County ES) therefore bind to the codes GOSA itself
publishes.

**2024 → 2025 renames sharing a code** (21, non-charter) all agree with certified_personnel
2024-25. Examples: Royston ES → South Franklin ES (659/1052), Greene County Primary → Greene
County ES (666/0201), Terrell HS → Terrell County HS (735/0105), Centennial Place Academy →
Centennial Academy (761/0199), Pine Ridge ES → Stephenson ES (644/0190), Bishop Hall Charter
→ Thomas County Academy (736/0100).

### 4c Sentinel year attribution (Risk 3): N/A

The year comes from `LONG_SCHOOL_YEAR`. The single value `2024-25` → 2025 agrees with the
filename, and no data string carries a year.

### 4d Aggregate feasibility screen (Risk 4)

Aggregates come from bronze, and the transform does no `.sum()` or `.mean()` on metrics.
The 2025 results:

- **District Total vs its school rows:** exact (within 0.05 × n) in 135 of 136 complete
  districts. The exception is Greene (666): 199.5 vs school sum 198.5, with the five school
  rows quoted above summing to 198.5, so it is a 1.0-FTE source gap. Across all strata, no
  district emergency count falls below its visible school sum, no district row is NULL where
  its schools sum to ≥ 10, and no district Total is below its largest school.
- **State row vs districts:** 2025 district Total rows sum to 109,988.6 = 0.9811 of the state
  row (2023: 0.9816). Adding the 52 state-charter school rows, which have no district rows,
  gives **0.9995 / 0.9994 / 0.9992** for total / high / low poverty. The 2,116.4-FTE gap is
  the charters (2,059.3), as the transform docstring says. 2024 district rows sum to 0.9998 of
  the state row with zero 7-digit rows (Fix 2).
- `district_fte_within_state_row` (new): passes. No 2025 district row exceeds the state row
  for its stratum. The inexperienced sibling's 2025 district Leaders fault cannot appear here,
  because this topic is Teachers-only.

### 4e Dedup tie-break (Risk 5)

One file per year means there are no cross-era overlap years. Within 2025, all 18 duplicate
groups (11 entities) pair a bare school-name row with the 52-char-truncated `State Charter
Schools II- <entity>` aggregate under `State Charter Schools `, bound to the same 7-digit
campus key with identical metrics (0 divergent). Examples are Academy For Classical Education
7830623/0623 (2 strata), Miles Ahead 7830639/0639 and Zest 7830645/0645. Either winner equals
bronze.

**Placeholder drop: no data lost.** All 19 unresolved placeholder rows have a surviving gold
school row on the same stratum with identical (total_fte, emergency_fte, rate). Examples:
`State Charter Schools- Dubois Integrity Academy- All` Total 57.0 / 24.0 / 42 equals the bare
`Dubois Integrity Academy` (7820617/0617) 57.0 / 24.0 / 0.42. The two `State Charter Schools
II- Genesis Innovation Academy` rows (27.9 and 26.4) equal the bare "…for Boys" (7830615) and
"…for Girls" (7830616) rows. `State Charter Schools- Utopian Academy for the Arts ` (all TFS)
equals `Utopian Academy for the Arts Trilith` (7820619/0619).

### 4f Suppression semantics

`TFS` → NULL in every column (Randolph MS, Cobb district rate `TFS` → NULL with 6905.8 / 248.0
preserved). There are no zeros in 2025, the numeric floor is 10, and
`reporting_floor_respected_from_2021` passes.

## Validation Cross-Read

- `_validation.json`: **passed, 24 pass / 0 fail / 0 warning.** This includes
  `contract_parquet_schema` (24 files), `grain_uniqueness`, `contract_quality_sql` (14 checks),
  and `foreign_keys` (243 district keys, 2,415 school keys resolve). Artifacts are fresh:
  manifest 01:43:44Z, validation 01:46:45Z, transform mtime 01:21:09Z.
- Bronze freshness: `PASS: all 8 bronze file checksums match; no unanalyzed files`. The 2025
  SHA-256 `9813c278…d967b` matches the bronze doc.
- Contract `version: 1.0.0`, `schema_hash` `2c38701537a70afc578be7768152b086b8ed0f90687c4d3ac63762856fac0ab8`,
  unchanged from the pre-run contract. The diff against the snapshot contract is prose, years,
  example queries, `value_coverage`, the GOEWS publisher name, and the new quality check. That
  is correctly no version bump.
- **§4b masking audit:** there are no `_null_*` helpers and no `masked_values` section. There
  are no impossible values in 2025 (rate 0.10–0.67, emergency ≤ total, 0 violations).
- **§15b coverage:** the new `district_fte_within_state_row` is a sound structural invariant
  and passes in all 8 years. The remaining cross-level sums cannot be authored as checks: the
  2018 scope mix and the 2023/2025 charter shape make state-vs-district equality false by
  source design. No missing obvious invariant.
- **v1 parity (5d)**, output verbatim:

```
DIFFERS from v1
  v1:  f549f6eadf534ed640f8524f5ad984119c091c47c08dfe316f667cfd1e8629e9
  now: 52ef372eda26f3091f01760e128e654a954aa378f7ea1966cc29b5fc3bc0a4b1
```

  This is explained. Hashing the current gold without `year=2025` gives
  `f549f6eadf534ed640f8524f5ad984119c091c47c08dfe316f667cfd1e8629e9`, identical to the v1
  baseline, to `approved_gold_sha256` in `topic-status.yaml`, and to the scratchpad snapshot.
  The only difference is the added 2025 partition. `polars` `assert_frame_equal` over all 21
  (year × level) files for 2018–2024 reports EQUAL. Note that Fix 1 will change 2023 and 2024
  bytes and break this parity on purpose.

## Cross-Era Consistency

- **Shared-resolver changes (claims verified).** The placeholder labels `State Charter Schools `
  and `State Charter Schools-` now return no district (step −1). All 119 placeholder rows in
  2025 were classed as school level; 100 resolved to 7-digit campus codes and 19 were
  unresolved and dropped. 0 gold rows in any year sit on 782/783. The only umbrella rows in
  gold are the 2020–2021 district 799 "State Schools" (Deaf/Blind) rows, which are legitimate
  and unchanged. The reverse-prefix container exclusion and the retargeted aliases leave
  2018–2024 frame-equal. `YEAR_SCOPED_DISTRICT_CODE_OVERRIDES` does not touch this topic (0
  rows by ablation).
- **2024 has no state-charter rows: source fact.** The 2024 file has 0 rows under any charter
  or specialty label and 0 resolved 7-digit codes. Its only "charter" name is Fulton's
  Riverwood International Charter School. The same is true of the out-of-field 2024 file
  (0 charter rows) and of the inexperienced 2024 Teachers rows: that file's 112 charter rows
  are all `Leaders`. All three 2024 files publish
  the identical state Teachers Total of 113,554.9, which equals their district sum (0.9998).
  The 2023 and 2025 state rows include about 2,050–2,120 charter FTE. The bronze doc records
  that the held 2024 file matched the currently published 2023-24 file on 2026-10-24. This is
  documented in the transform docstring and in the unemitted `notes=` only (Fix 2).
- **Teachers poverty strata.** School level is internally consistent in 2025: stratum rows
  mirror Total, no school is in both strata, and no stratum row lacks a Total row. The Teachers
  stratum labels are **identical across all three sibling files in every year 2018–2025**:
  `only_emerg=0` and `only_other=0` against both inexperienced and out-of-field (e.g. 2025:
  1,508 stratum rows each), with identical FTEs. So the sibling's Leaders-vs-Teachers label
  contradiction has no Teachers counterpart. State stratum rows reconcile with district
  stratum rows plus charter school rows within 0.1% in 2019–2025. Two long-standing source
  properties are NOT new in 2025 and go to NEEDS_JUDGMENT:
  - district stratum rows do not decompose exactly into their stratum-labelled school rows;
  - stratum membership swings sharply for some districts between years.
- **2025 high-poverty redraw.** School transitions 2024→2025: HP→HP 458, HP→none 84,
  none→HP 270, LP→HP 3, LP→LP 487. The redraw is mostly mid-tier schools entering HP, and the
  contract caveat is accurate.
- **3c NULL sweep:** no column is ~100% NULL in any single year. The 2025 NULL rates are
  `total_fte` 0.031, `emergency_fte` 0.857 and rate 0.692, within the 2021–2024 bands.
- **3d continuity:** no >10x jumps. 2024→2025 district Total ratios have median 0.961,
  p1 0.82 and p99 1.11, with none above 2x or below 0.5x. The state Total moved
  113,554.9 → 112,105.0. The like-for-like regular-district sum moved 113,530.0 → 109,988.6
  (−3.1%) because the 2024 state row lacks charters. That is a plausible one-year level, with
  no reverting spike.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Rename-coverage guard; the 2025 header equals Era 1 |
| Era routing | PASS | 2025 → `era_1_2023_2025_category_desc` |
| Filter logic logged and justified | PASS | 19 placeholder + 18 dedup, manifest-recorded, all proven redundant |
| Normalization map completeness | PASS | 3 of 3 values; `replace_strict` sentinel |
| `strict=False` casts | PASS | The only non-numeric token in 2025 is `TFS`; 0 cast mismatches |
| Dedup keys and tie-break | PASS | 18 identical-metric groups; the collision guard runs first |
| Year extraction | PASS | `LONG_SCHOOL_YEAR` with the filename as cross-check |
| Shared resolver: truncated GSMST name | **FLAG (MEDIUM)** | The step-4 prefix compare binds `…Technolo` to the stale 0808 row (Fix 1) |
| §4b masks (5b) | N/A | None |

## Required Fixes

### Fix 1: GSMST 2023–2025 rows bound to a stale school code (0808 instead of 1019)
- **Severity**: MEDIUM
- **Issue**: Gwinnett School of Mathematics, Science and Technology is published under the
  52-char-truncated name `Gwinnett School of Mathematics, Science and Technolo` in the
  2023–2025 bronze. That name fails the year-aware cert-personnel lookup, which keys on the full
  name. The guarded prefix compare in `resolve_school` (step 4) then finds exactly one dim name
  starting with it: **667/0808** "Gwinnett School Of Mathematics, Science And Technology",
  which is `active=false`, has no NCES id and no grades, and comes only from a FY2010 Georgia
  Insights enrollment file (`"667","Gwinnett County","0808-Gwinnett School of Mathematics,
  Science and Technology",…`). The school's real code, **1019**, carries the dim label "Gwinnett
  School Of Mathematics Scie", a 35-char cut that the dim's truncation repair left alone because
  of the comma (`school_name_repairs.csv`: `left_alone,667,1019,…"35 characters, ends in a word
  fragment"`). That label doesn't prefix-match. The result is that GSMST's series splits across
  two codes at 2023. For 2023–2025, dimension-attribute filters (`school_level='high'`, `locale`)
  and county joins silently drop the school.
- **Evidence**: certified_personnel lists only `"667",…,"1019","Gwinnett School of Mathematics,
  Science and Technology"` in 2011, 2014, 2017, and every year 2018–2025. Gold has
  `(2018–2022, 667, 1019)` rows (e.g. 2021 71.1 / 13.5 / 0.19) and then `(2023, 667, 0808)`
  74.6 / 12.5 / 0.17, `(2024, 667, 0808)` 75.6 / 10.3 / 0.14 and `(2025, 667, 0808)`
  77.6 / NULL / 0.10. Bronze 2025:2258–2259 reads `"Gwinnett County","Gwinnett School of
  Mathematics, Science and Technolo","Teachers","Low Poverty"/"Total","77.6","TFS","10"`. The
  same-year cert-personnel cross-check flags this one bind in 2023, 2024 and 2025, and nothing
  else in any year. The sibling topics have the same split: inexperienced 2023–2025 and
  out-of-field 2023–2024 are also on 0808.
- **Location**: `src/etl/education/gosa/_educator_lookups.py`, `MANUAL_SCHOOL_CODE_PINS`
  (consulted in `EducatorNameResolver.resolve_school` step 0.5, before the prefix compare).
- **Suggested fix**: Add `("667", "gwinnett school of mathematics, science and technolo"): "1019"`
  to `MANUAL_SCHOOL_CODE_PINS`, with the certified_personnel evidence in a comment. Re-run this
  transform and the inexperienced and out-of-field transforms. 2023 and 2024 gold will change
  (6 rows here move from 0808 to 1019), so the approved baselines must be re-captured. Optional:
  add a `SCHOOL_NAME_OVERRIDES` entry giving 1019 its full name in `build_dimensions.py`. The pin
  is still required afterwards, because the two dim rows would then share the full name and the
  cardinality guard would refuse both.

### Fix 2: Served contract does not say that 2024 omits state-charter teachers, state row included
- **Severity**: LOW
- **Issue**: The purpose promises "every Georgia public school, school district, and the state
  as a whole". The 2024 file has no state-charter schools, and the 2024 state rows (all three
  strata) exclude them: the state equals the district sum at 0.9998. In 2018–2023 and 2025 the
  state rows include about 1,500–2,120 state-charter teacher FTE (7-digit district rows
  1,498.8–1,773.2 in 2018–2022; charter school rows about 2,050–2,060 in 2023 and 2025; about
  1.8% of the statewide total). Statewide 2023→2024
  and 2024→2025 comparisons therefore mix populations. For example, the state Total shows
  −1.3% for 2024→2025, while regular districts fell 3.1%. In 2023 and 2025 the charters appear
  as school rows only, with no charter district rows. This is stated only in the transform's
  `notes=` list, which `write_data_dictionary` no longer emits (`notes: Accepted for backward
  compatibility; unused`), so no served surface carries it.
- **Evidence**: 2024 gold has 0 rows with 7-digit district codes, and the bronze has 0 rows under
  `State Charter`/`Specialty`/`Commission` labels. State vs district Total, all three sibling
  2024 files: `113554.9` vs `113530.0` (0.9998). 2023: 113,416.6 vs 111,330.5 (0.9816, gap
  2,086.1). 2025: 112,105.0 vs 109,988.6 (0.9811, gap 2,116.4, of which the 52 charter school
  rows are 2,059.3).
- **Location**: `transform.py`, `_emit_contract_and_readme`, the `limitations=` string (the
  content of the "Dropped-row classes" note is the source to move).
- **Suggested fix**: Add one sentence to `limitations`. For example: "The 2024 file publishes no
  state-charter schools: they are absent at every level, and the 2024 state rows exclude them
  (about 2,000 teacher FTE, about 1.8% of the statewide total in 2023 and 2025), so statewide
  totals are not like-for-like across 2023, 2024 and 2025. In 2023 and 2025 state charters
  appear only as school rows, with no charter district rows." This is prose only: no gold
  change and no version bump. Optionally add one line to the bronze doc's 2024 categorical
  section.

## NEEDS_JUDGMENT

### Judgment Call 1: Poverty-stratum membership is unstable for some districts across years
- **Severity if confirmed**: MEDIUM
- **Suspicion**: GOSA's per-year school stratum labels swing in ways real poverty cannot.
  District high- or low-poverty trends built on them, and on the district stratum rows, would
  be misleading.
- **Evidence available**: The school label counts below come from gold and are identical in
  bronze. APS (761) has HP/LP 68/16, 67/16, 10/3, 63/17, **1/85 (2022)**, 62/19, 48/21, 54/19.
  Bronze 2022 reads `"Atlanta Public Schools- All Schools","Teachers","High Poverty","11"`
  vs `"Low Poverty","3571.7"` of Total 3599.7, while 2023 has HP 2517.9. Bibb (611) has HP 33–36
  schools in 2018–2023 (2023 district `"High Poverty","1325.7"` of `"Total","1328.7"`), then 3 HP
  / 15 LP in 2024, and **0 HP / 6 LP in 2025** (`"Bibb County- All Schools","Teachers","Low
  Poverty","206.8","16.4","TFS"`, no High Poverty row). DJJ campuses alternate LP/HP from year to
  year. School transitions show the jumps: 2021→2022 has 68 schools HP→LP; 2022→2023 has 69
  LP→HP, of which 60 are APS; 2023→2024 has 26 HP→LP, of which 14 are Bibb. 2024→2025 has only 3
  LP→HP. The labels are identical in all three sibling reports, so they are the publisher's
  assignment, not a file glitch.
- **Why uncertain**: Gold reproduces bronze exactly, and the poverty inputs (direct-certification
  rates) are not in bronze, so the labels cannot be proven wrong, only implausible. The 2024–2025
  Bibb change may reflect a definition or input change at GOSA rather than an error.
- **Location**: Contract `limitations` / `poverty_subgroup` description in `transform.py`.
- **If confirmed, suggested fix**: Add a caveat that stratum membership is GOSA's per-year
  assignment and shifts sharply for some districts (APS 2022, Bibb 2024–2025, DJJ campuses), so
  a single district's stratum series is not a reliable trend. Do not mask the rows.

### Judgment Call 2: District stratum rows do not decompose into their stratum-labelled school rows
- **Severity if confirmed**: LOW
- **Suspicion**: The `poverty_subgroup` description says `high_poverty` "covers only the entity's
  schools in the state's highest-poverty quartile". A consumer may then rebuild a district's HP
  figure from its HP school rows and get a different number.
- **Evidence available**: The Total stratum reconciles exactly (2025: 135 of 136 districts), but
  the stratum rows do not. In 2025, district HP minus the HP-school sum has median +1.2% and p90
  6.1%, with a max of 30% at district 722 (256.1 vs 178.1). Four LP district rows are smaller
  than a single LP school row, e.g. bronze 2025 `"Glynn County- All Schools",…"Low
  Poverty","33.5"` vs `"Oglethorpe Point Elementary School",…"Low Poverty","38.4"`; also Colquitt
  37.9 vs 39.5, Newton 59.5 vs 59.8 and Walker 24.5 vs 25.1. The same pattern exists in every
  year 2019–2024 (HP p90 between 3% and 19%: 0.187, 0.070, 0.041, 0.029, 0.071, 0.141; LP
  minimums as low as −0.33; 2023 and 2024 have 1 and 3 LP rows below a single school), so 2025
  is not a regression.
- **Why uncertain**: The cause is not in bronze. It looks like person-level stratum allocation:
  a split-assignment teacher is counted under one stratum at district level but pro-rated at
  school level. That is a guess.
- **Location**: The `poverty_subgroup` description in `transform.py`.
- **If confirmed, suggested fix**: Add one sentence to the description: district and state
  stratum rows are published aggregates and need not equal the sum of that district's
  stratum-labelled school rows. No check change is needed. The existing
  `aggregate_poverty_strata_within_total` stays valid.

## Notes

- schema_hash `2c38701537a70afc578be7768152b086b8ed0f90687c4d3ac63762856fac0ab8`, version
  1.0.0, validation 24/0/0, total gold 30,280 rows (2025: 3,971).
- The 2018–2024 traces from the 2026-09-03 review (extremes, Josey HS per era, state and district
  ordinaries, the 2018 scope mix and the 2023 dedup) still hold, because those partition files are
  byte-identical.
- 2025 binds to inactive dim schools: 2 rows, both the GSMST 0808 case (Fix 1).
- The docstring of the placeholder regex in `_educator_lookups.py` still says "published by the
  2023 educator-quality bronze"; 2025 uses the same labels. This is cosmetic.
- Review harness scripts (not part of the repo) are in the session scratchpad, under
  `review_emerg/`: `resolve_years.py`, `reconcile2025.py`, `ablate.py`, `cp_crosscheck.py`,
  `strata.py`, `strata_gap.py`, `cross_topic_strata.py`.
