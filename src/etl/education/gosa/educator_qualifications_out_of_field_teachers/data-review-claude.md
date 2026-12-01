# Data Review: educator_qualifications_out_of_field_teachers

**Date**: 2026-10-24
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review: the 2025 file (school year 2024-25) was added. Every 2025 value traced matches
bronze. I rebuilt 2025 gold from bronze, re-casting the raw strings independently and applying the
documented drops myself, then full-joined it to gold: 0 metric mismatches, 0 rows only in gold,
0 rows only in bronze. The 37 dropped 2025 rows are all redundant charter republications: 19
placeholder aggregates, each with an identical surviving school row, and 18 identical-metric
duplicates. No 2025 row lands on 782/783/799. The 2018–2024 partitions are byte-identical to the
pre-refresh snapshot. **v1 parity: DIFFERS for the whole topic only because `year=2025` was
added.** The 2018–2024 files alone hash to `e42f579f…c367f9`, which equals the v1 baseline and
`approved_gold_sha256`.

There is one required fix, MEDIUM and contract-only, and it predates this refresh. The served
`null_semantics` says `zero_is_real: true`, so the REST schema page says "zero is a real value".
The contract's own limitations, and the bronze doc, say the 2018–2021 zeros almost certainly encode
suppression. Setting `zero_is_real_from_year=2022` fixes it with no gold change and no version
bump. The GSMST 2023–2024 stale-code bind is still the deferred item. It is not new: in 2025 the
year-scoped pin binds GSMST to 1019, and the certified_personnel cross-check finds no other
disagreeing bind in any year.

## Manifest Verification

### Categorical map table

| column | entries | bronze seen | gold produced | unmapped | status |
|---|---|---|---|---|---|
| `poverty_subgroup` | 3 | `High Poverty`, `Low Poverty`, `Total` | `high_poverty`, `low_poverty`, `total` | 0 | PASS |

**2a Completeness: PASS.** I read the raw 2025 CSV with no reader helpers and no null values:
`LABEL_LVL_2_DESC` = `Total` 2,500 / `High Poverty` 865 / `Low Poverty` 643. That matches the
bronze doc's 2025 table, with no new values. The constants hold on the raw file: `#CATEGORY_DESC`
= `Out_of_Field` (4,008), `LABEL_LVL_3_DESC` = `Teachers` (4,008), `LONG_SCHOOL_YEAR` = `2024-25`
(4,008). The 2018–2024 values are unchanged, and their partitions are byte-identical.

**2b Correctness: every entry was checked for meaning.**

| bronze → gold | correct? |
|---|---|
| `Total` → `total` | YES. This is the entity-wide row. 2025 state `total` 112,105.0 FTE vs HP 29,612.3 and LP 35,373.0. |
| `High Poverty` → `high_poverty` | YES, not inverted. The 2025 state HP rate is 4,351.9 / 29,612.3 = 0.147, published `15`. LP is 2,544.1 / 35,373 = 0.072, published `TFS` (< 10). HP is above LP, the same sign as every year 2018–2025 (state HP/LP published rates: 0.15/0.10, 0.16/0.10, 0.06/0.01, 0.10/0.04, 0.11/NULL, 0.19/NULL, 0.16/NULL, 0.15/NULL). |
| `Low Poverty` → `low_poverty` | YES. Same check in the other direction. 576 of 2,296 schools (25.1%) carry an LP row in 2025, against 551–574 earlier. |

**2c Contract cross-check: PASS.** `gold_values_produced` equals the contract `enum`.

**2d Unmapped: PASS.** `unmapped_count: 0`. `replace_strict` uses a sentinel default.

**2e Asian / Pacific Islander (Risk 1): N/A.** The skill triage found no `demographic` column
(`False`), and the grep printed `NO_NHPI_LABEL_IN_BRONZE`. The only non-geographic axis is the
school-poverty stratum.

**2f Demographic mutual exclusivity (Risk 6): N/A.** There is no `demographic` column. The
equivalent overlap risk for strata is guarded by `school_never_in_both_poverty_strata` and
`aggregate_poverty_strata_within_total`. Both pass, and the 2025 max HP + LP − Total is −19.5 FTE.

### Row-count reconciliation

| year | bronze | filtered (reason) | gold | expansion | assessment |
|---|---|---|---|---|---|
| 2018 | 3,757 | 0 | 3,757 | 1.000 | unchanged (byte-identical) |
| 2019 | 3,759 | 0 | 3,759 | 1.000 | unchanged |
| 2020 | 3,779 | 0 | 3,779 | 1.000 | unchanged |
| 2021 | 3,790 | 0 | 3,790 | 1.000 | unchanged |
| 2022 | 3,789 | 0 | 3,789 | 1.000 | unchanged |
| 2023 | 3,800 | 73 (37 placeholder + 4 source-gap school + 32 dedup) | 3,727 | 0.981 | unchanged |
| 2024 | 3,708 | 0 | 3,708 | 1.000 | unchanged |
| **2025** | **4,008** | **37 (19 placeholder + 18 dedup)** | **3,971** | 0.991 | verified below |

- **3a: PASS.** 2025 bronze by detail level is 3,656 school / 349 district / 3 state. Gold is
  3,619 school / 349 district / 3 state, and 3,656 − 19 − 18 = 3,619, as claimed. The manifest
  reason totals add up: `state_charter_placeholder_district` 56 = 37 + 19,
  `duplicate_rows_deduped` 50 = 32 + 18, `source_gap_school` 4 (2023 only). In 2025 no
  source-gap predicate fires. The two new `SOURCE_GAP_SCHOOLS` entries (Forsyth "Gateway
  Academy", DJJ "Georgia Preparatory Academy Online") are Leaders-only rows in the inexperienced
  sibling and do not occur in this topic. There is no `read_loss`, `masked_values` or
  `reclassified` section, so there were zero events. The reader returns 4,008 raw / 4,008 parsed
  rows.
- **3b: PASS.** All gold parquet holds 30,280 rows, equal to manifest `total_gold`.
- **Suppression tally (2025).** The raw file has `TFS` in `FTE` 130, `CATEGORY_FTE` 3,230 and
  `CATEGORY_FTE_PCT` 2,340 rows, and no other non-numeric token. The numeric minimum is 10 in all
  three columns, with no zeros. Gold NULL counts are 122, 3,204 and 2,335. The differences (8, 26,
  5) are exactly the NULL cells inside the 19 dropped rows (6 / 12 / 2) plus the 18 deduped
  extras (2 / 14 / 3).

## Column Coverage

| bronze column | gold column | verdict |
|---|---|---|
| `#CATEGORY_DESC` (Era 1) | — | CORRECTLY EXCLUDED: constant `Out_of_Field` in 2025, guarded by `_assert_constant_column` |
| `LONG_SCHOOL_YEAR` | `year` | MAPPED: `2024-25` → 2025, and the filename agrees |
| `SCHOOL_DSTRCT_NM` | `district_code` (name lookup) | MAPPED: names stay in the dims |
| `INSTN_NAME` | `school_code` (name lookup) + detail level | MAPPED |
| `LABEL_LVL_3_DESC` | — | CORRECTLY EXCLUDED: constant `Teachers` |
| `LABEL_LVL_2_DESC` | `poverty_subgroup` | MAPPED |
| `FTE` | `total_fte` | MAPPED |
| `CATEGORY_FTE` (2023–25) / `OUTOFFIELD_FTE` (2018–22) | `out_of_field_fte` | MAPPED |
| `CATEGORY_FTE_PCT` / `OUTOFFIELD_FTE_PCT` | `out_of_field_fte_rate` | MAPPED (/100) |

The 2025 header is byte-for-byte the Era 1 set
(`#CATEGORY_DESC,LONG_SCHOOL_YEAR,SCHOOL_DSTRCT_NM,INSTN_NAME,LABEL_LVL_3_DESC,LABEL_LVL_2_DESC,FTE,CATEGORY_FTE,CATEGORY_FTE_PCT`).
It routes to `era_1_2023_2025_category_desc` (manifest `files_processed`), and the
rename-coverage guard raises on a missing metric column. Every gold column has a bronze source.

**Contract prose fidelity (contradictions only).** I checked these claims and they hold:
coverage "2017-2018 … through 2024-2025"; the 0–100 integer percent (2025 numeric 10–97); `TFS`
from 2022 only; "55-74 percent of rows NULL" for the rate (2025: 58.8%); "430 rows publish both
… while the rate is NULL, all with computed rates between 0.008 and 0.095" (430, 0.0085–0.0948;
2025 adds 105); "19,836 of 19,836 entity-years"; the zero-spike counts (98 / 111 / 1,645 / 616
school rows, 2.9% / 3.3% / 48.3% / 18.0%); the 2025 high-poverty caveat (747 of 2,296 schools,
32.5%, against 571/570/554/555/575/557/553 in 2018–2024; state HP total_fte 29,612.3 vs 22,884.2,
out_of_field_fte 4,351.9 vs 3,605.9; LP 576 schools, steady); the 2024 no-charter caveat (2024 has
0 rows with 7-digit codes; 2023 and 2025 charter school Total rows sum to 2,051.6 and 2,059.3 FTE,
1.81% and 1.84% of the state row); "In 2023 and 2025 state charters appear only as school rows"
(0 charter district rows in either year); and the GSMST key sentence (2025 rows at 667/1019,
2023–2024 rows at 667/0808). **One contradiction:** `null_semantics.zero_is_real: true` (Fix 1).

## Value-Level Spot Checks

Every 2025 trace quotes `educator_qualifications_out_of_field_teachers_2025.csv`. Line numbers
include the header.

### 4a Extreme rows (2025)

| metric / extreme | bronze line | gold row | verdict |
|---|---|---|---|
| `total_fte` & `out_of_field_fte` MAX (state Total) | :3603 `"State of Georgia","All Georgia Schools","Teachers","Total","112105","12234.5","11"` | (NULL, NULL, total) 112105.0 / 12234.5 / 0.11 | MATCH |
| State High Poverty | :3601 `…"High Poverty","29612.3","4351.9","15"` | 29612.3 / 4351.9 / 0.15 | MATCH |
| State Low Poverty | :3602 `…"Low Poverty","35373","2544.1","TFS"` | 35373.0 / 2544.1 / NULL | MATCH (0.072 < 0.10, consistent with TFS) |
| Non-state MAX, both counts | :2253 `"Gwinnett County","Gwinnett County- All Schools","Teachers","Total","11980.2","1626.5","14"` | (667, NULL, total) 11980.2 / 1626.5 / 0.14 | MATCH (1626.5/11980.2 = 0.136) |
| `out_of_field_fte_rate` MAX 0.97 | :3524 `"State Charter Schools ","Georgia Fugees Academy Charter School","Teachers","Total","10.5","10.2","97"` (and the truncated twin :3525, same values) | (7830634, 0634, total) 10.5 / 10.2 / 0.97 | MATCH (10.2/10.5 = 0.971; twin deduped) |
| `out_of_field_fte_rate` MIN 0.10 | :1236 `"Crisp County","Crisp County- All Schools","Teachers","Total","216.1","22.6","10"` | (640, NULL, total) 216.1 / 22.6 / 0.10 | MATCH |
| `out_of_field_fte` MIN 10 | :1009 `"Cobb County","Pitner Elementary School","Teachers","Total","60.1","10","17"` | (633, 0204, total) 60.1 / 10.0 / 0.17 | MATCH |
| `total_fte` MIN 10 | :3806 `"Union County","Union County- All Schools","Teachers","High Poverty","10","TFS","TFS"`; :89–90 `"Hillside Conant School",…"10","TFS","78"`; :846 `"Utopian Academy for the Arts High School",…"Total","10","TFS","12"` | (744, NULL, hp) 10.0 / NULL / NULL; (761, 0207) 10.0 / NULL / 0.78; (631, 0383) 10.0 / NULL / 0.12 | MATCH |

The global (all-year) extremes are all in 2018–2020: rate 1.00 at Baker County Learning Center in
2018, `total_fte` 162,256.2 at the 2019 state row, and the 0/0/0 rows in 2020. The 2026-09-03
review traced them, and those partitions are byte-identical to the snapshot.

### 4b Ordinary traces (2025)

| entity | bronze | gold | verdict |
|---|---|---|---|
| Appling / Altamaha ES (601/1050) | :2–3 `"High Poverty"/"Total","25.8","TFS","TFS"` | both strata 25.8 / NULL / NULL (2024: 27.8 / NULL / NULL) | MATCH |
| Bulloch / Langston Chapel MS (616/0299) | :402–403 `"51.5","13.7","27"` | both strata 51.5 / 13.7 / 0.27 | MATCH |
| Muscogee / Kendrick HS (706/1064) | :2992–2993 `"55.2","23.8","43"` | 55.2 / 23.8 / 0.43 | MATCH |
| Randolph / Randolph County MS (720/0101) | :3250–3251 `"TFS","TFS","14"` | NULL / NULL / 0.14 | MATCH (cells suppressed independently, as in bronze) |
| Cobb district (633) | :899–901 HP `"1137.6","102.3","TFS"`, LP `"3821.7","203.3","TFS"`, Total `"6905.8","454","TFS"` | 1137.6/102.3/NULL, 3821.7/203.3/NULL, 6905.8/454.0/NULL | MATCH (454/6905.8 = 0.066, consistent with TFS) |
| Greene district (666) | :2147–2149 HP `"124","15.2","12"`, LP `"25.9","TFS","14"`, Total `"199.5","21.1","11"` | 124.0/15.2/0.12, 25.9/NULL/0.14, 199.5/21.1/0.11 | MATCH |
| Clayton / Charles R. Drew HS (pin → 631/0115) | :732–733 `"Clayton County","Charles R. Drew High School",…"82","16.5","20"` | (631, 0115) both strata 82.0 / 16.5 / 0.20; 2024 93.0 / 12.0 / 0.13 | MATCH; 0110 has no rows |
| Gwinnett / GSMST (2025 pin → 667/1019) | :2258–2259 `"Gwinnett School of Mathematics, Science and Technolo",…"Low Poverty"/"Total","77.6","12.9","17"` | (667, 1019) LP + total 77.6 / 12.9 / 0.17; no 2025 row at 0808 | MATCH |
| Jenkins / Virtual Prep (alias → 682/0202) | :2700–2701 `"Virtual Preparatory Academy of GA @ Jenkins",…"TFS","TFS","TFS"` | (682, 0202) LP + total all NULL | MATCH |
| State Specialty School (new label) | :3595–3600 Discovery Regional HS `"TFS","TFS","60"`; Excelsior Village Academies all `TFS`; Rocky Creek Charter Academy `"TFS","TFS","46"` | 7820620/0620 NULL/NULL/0.60; 7830648/0648 all NULL; 7830649/0649 NULL/NULL/0.46 | MATCH (exact, active dim names) |
| Genesis Boys / Girls | :3520 `"Genesis Innovation Academy for Boys",…"27.9","17.2","62"`; :3522 `"…for Girls",…"26.4","14.4","55"` | 7830615/0615 27.9/17.2/0.62; 7830616/0616 26.4/14.4/0.55 | MATCH (truncated twins :3521 / :3523 dropped) |

**Full-year reconciliation (all 8 years).** For each file I re-ran `_transform_era` and
`_attach_codes`, re-cast the raw strings myself, applied the documented drop predicates, grouped
by grain and full-joined to gold. Every year returns `only_gold=0 only_bronze=0
metric_mismatch=0 cast_mismatch=0`. For 2025:
`bronze=4008 kept=3989 dropped=19 groups=3971 dup_groups=18 dup_extra=18 divergent=0 gold=3971`.

**Independent check of the name resolution.**
- *Same-year certified_personnel cross-check.* For every gold school bind, I checked whether
  certified_personnel lists the bronze name, or a name it is a ≥40-char prefix of, in the same
  district and year under a different code. 2018–2022 have 0 disagreements and 2025 has 0.
  2023 and 2024 have 1 each: GSMST at 0808 against certified_personnel's 1019 (the deferred
  item). The 17 low-similarity 2025 binds are all confirmed by certified_personnel 2024-25 under
  the bound code, e.g. `Newton County Theme School at Ficquett` → 707/0123 (dim label "Newton
  County STEAM Academy"), `Judson Price Middle School` → 761/0288, and `The Kindezi School` →
  761/0123 "Kindezi West". The 18 binds with no same-year certified_personnel name hit are: 11
  truncated charter aggregates bound to the code certified_personnel lists under the full name;
  5 DJJ campuses; Lighthouse Care Center of Augusta; and Jenkins Virtual Prep. All are exact dim
  matches or the documented alias. No 2025 bind targets an inactive dim school.
- *Cross-topic.* The gold key sets of this topic and the emergency sibling (reviewed separately)
  are **identical in all 8 years**, and `total_fte` is identical wherever both publish it (0
  mismatches). The two files share the FTE denominator and the Teachers strata, so the two
  resolutions agree row for row.
- *Ablation of the new resolver entries (all 8 years).* `YEAR_SCOPED_DISTRICT_CODE_OVERRIDES`
  removed: 0 rows change. `MANUAL_SCHOOL_CODE_PINS` removed: only 2025 Clayton Charles R. Drew
  HS changes (0115 → unresolved). Jenkins alias removed: only 2025 Jenkins Virtual Prep changes
  (0202 → unresolved). `YEAR_SCOPED_SCHOOL_CODE_PINS` removed: only 2025 GSMST changes
  (1019 → 0808). Every new entry therefore touches exactly the rows it claims, and only 2025.

### 4c Sentinel year attribution (Risk 3): N/A

The year comes from `LONG_SCHOOL_YEAR`. 2025 carries the single value `2024-25`, which agrees
with the filename. The only year literals in `transform.py` are prose and the era-signature dict
keys, and no data string carries a year.

### 4d Aggregate feasibility screen (Risk 4)

Aggregates come from bronze, and the transform does no `.sum()` or `.mean()` on metrics.

- **District Total vs its school rows (2025):** exact (within 0.05 × n) in 135 of 136 complete
  districts. The exception is Greene (666): district row 199.5 against a school sum of 198.5, a
  1.0-FTE source gap. No district Total `total_fte` is below its largest school. No district
  `out_of_field_fte` is below its visible school sum or below its largest school. No district
  `out_of_field_fte` is NULL where its schools publish ≥ 10. 2024 is exact in 138 of 138.
- **State row vs districts:** the 2025 3-digit district Total rows sum to 109,988.6, which is
  0.9811 of the state row (2023: 0.9816). Adding the 52 charter school Total rows (2,059.3 FTE;
  charters have no district rows) gives **0.9995 / 0.9994 / 0.9992** for total / high / low
  poverty. 2024 has no charter rows and its districts sum to 0.9998. This matches the docstring
  and the contract caveat.
- **DJJ (891):** the 2025 file publishes five DJJ campus rows (:1501–1510) and no "Department of
  Juvenile Justice- All Schools" row. 2023 had one (2023:1399–1400). The missing 2025 DJJ
  district row is a source fact, not a drop.
- `district_fte_within_state_row` (new): passes in all 8 years (`_validation.json`).

### 4e Dedup tie-break (Risk 5)

There is one file per year, so no year is covered by two eras. Within 2025, all 18 duplicate
groups (11 entities) are inside the `State Charter Schools ` placeholder. Each pairs the bare
school-name row with its 52-char `State Charter Schools II- <entity>` aggregate, bound to the same
7-digit campus key with identical metrics (0 divergent). Examples: Academy For Classical
Education 7830623/0623 (2 strata, 127.6/NULL/NULL), Miles Ahead 7830639/0639 (16.0/11.7/0.73),
Zest 7830645/0645 (:3569–3572, `"TFS","TFS","33"`). Either winner equals bronze. The collision
guard runs before dedup.

**Placeholder drops: no data lost.** All 19 unresolved placeholder rows have a surviving gold
school row on the same stratum with identical (total_fte, out_of_field_fte, rate). Examples:
- :3490–3491 `State Charter Schools II- Atlanta Unbound Academy- A` 12 / 11 / 92 = bare :3488–3489 → 7830632/0632.
- :3576 `State Charter Schools- Dubois Integrity Academy- All` 57 / 23.1 / 40 = bare :3575 → 7820617/0617.
- :3521 and :3523, the two `State Charter Schools II- Genesis Innovation Academy` rows (27.9 / 17.2 / 62 and 26.4 / 14.4 / 55), = the bare Boys (7830615) and Girls (7830616) rows.
- :3591–3592 `State Charter Schools- Utopian Academy for the Arts ` (TFS / TFS / 33) = :3593–3594 `Utopian Academy for the Arts Trilith` → 7820619/0619. Both sit under the `State Charter Schools-` (782) container. Zest (783) has the same values by coincidence.

### 4f Suppression semantics

`TFS` is the only marker. It becomes NULL in every column (Randolph MS: NULL / NULL / 0.14; Cobb
district rate `TFS` → NULL with 6905.8 / 454.0 kept). 2025 has no zeros and a numeric floor of 10,
and the 2025 rate NULLs where both components are published (105 rows) all compute below 0.10.

## Validation Cross-Read

- `_validation.json`: **passed, 24 pass / 0 fail / 0 warning.** That includes
  `contract_parquet_schema` (24 files), `grain_uniqueness`, `contract_quality_sql` (13 checks),
  `foreign_keys` and `geography_nulling`. Freshness: transform mtime 02:20:03Z, manifest
  02:20:28Z, validation 02:20:54Z (FRESH).
- Bronze freshness: `PASS: all 8 bronze file checksums match; no unanalyzed files`. The 2025
  SHA-256 `4af93303…54cfb` matches the bronze doc.
- Contract `version: 1.0.0`; `schema_hash`
  `35a0950217777a14172f8158bc092343fe305e6e0558fd83a6ce487a3203db8f`, unchanged from the pre-run
  contract. The diff against the snapshot contract contains only prose, years, example queries,
  `value_coverage` / `total_row_years` / `available_years`, the GOEWS publisher name, and the new
  `district_fte_within_state_row` check. No version bump is correct.
- **§4b masking audit:** there are no `_null_*` helpers and no `masked_values` section. 2025 has
  no impossible values (rate 0.10–0.97; out-of-field ≤ total, 0 violations).
- **§15b coverage:** the new `district_fte_within_state_row` is sound and passes in all 8 years.
  No obvious invariant is missing. A "district Total row ≥ its largest school Total row" check
  holds 2019–2025 (0 violations). It fails only in 2018, the documented scope mix (4 rows), and
  the LP stratum breaks it every year as a source property. So it is optional hardening, not a
  required check.
- **v1 parity (5d)**, output verbatim:

```
DIFFERS from v1
  v1:  e42f579fa3182ff911a560c2a0f92478c4eb14e467cb3f27cc3ccdba13c367f9
  now: ebe6bf087fad6292db538734afda7dd7002970f669a1aa55b12dbf361b9959c7
```

  The difference is explained. Hashing the current gold without `year=2025` (the same
  `_hash_paths` routine) gives `e42f579fa3182ff911a560c2a0f92478c4eb14e467cb3f27cc3ccdba13c367f9`.
  That is identical to the v1 baseline, to `approved_gold_sha256` in `topic-status.yaml`, and to
  the scratchpad snapshot. All 21 (year × level) files for 2018–2024 are byte-identical to the
  snapshot, and polars `assert_frame_equal` on them reports equal. The only difference is the
  added 2025 partition.

## Cross-Era Consistency

- **Shared-resolver changes (claims verified).** The placeholder labels `State Charter Schools `
  and `State Charter Schools-` resolve to no district (step −1). All 119 placeholder rows in 2025
  are classed as school level: 100 resolve to 7-digit campus codes and 19 are unresolved and
  dropped. No gold row in any year sits on 782 or 783. The only umbrella rows are the 2020–2021
  district 799 "State Schools" rows (district plus schools 1893–1895). They are pre-existing,
  legitimate and unchanged. The reverse-prefix container exclusion and the retargeted aliases
  leave 2018–2024 byte-identical.
- **2025 high-poverty redraw.** School transitions 2024 → 2025: HP→HP 458, none→HP 270,
  HP→none 84, LP→HP 3, LP→LP 486, LP→none 64, none→LP 59. The stratum widened mostly by
  mid-tier schools entering HP, and the contract caveat is accurate.
- **3c NULL sweep:** no column is ~100% NULL in any single year (the skill sweep printed nothing).
  The 2025 NULL rates are `total_fte` 0.031, `out_of_field_fte` 0.807 and rate 0.588, within the
  2022–2024 bands.
- **3d continuity:** no >10x jumps. 2024 → 2025 district Total `total_fte` ratios have median
  0.961, p1 0.819 and p99 1.106, with none above 2x or below 0.5x. The district
  `out_of_field_fte` ratio median is 0.960. The state Total moved 113,554.9 / 13,214.8 / 0.12 →
  112,105.0 / 12,234.5 / 0.11. That is a plausible one-year level with no reverting spike. (The
  2024 state row also lacks the charters, which the caveat covers.)

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Rename-coverage guard; the 2025 header equals Era 1 |
| Era routing | PASS | 2025 → `era_1_2023_2025_category_desc` |
| Filter logic logged and justified | PASS | 19 placeholder + 18 dedup, manifest-recorded, all shown redundant |
| Normalization map completeness | PASS | 3 of 3 values; `replace_strict` sentinel |
| `strict=False` casts | PASS | The only non-numeric token in 2025 is `TFS`; 0 cast mismatches in all 8 years |
| Dedup keys and tie-break | PASS | 18 identical-metric groups; the collision guard runs first |
| Year extraction | PASS | `LONG_SCHOOL_YEAR`, with the filename as cross-check |
| Shared-resolver additions | PASS | Ablation: each pin or alias changes only its own 2025 rows |
| §4b masks (5b) | N/A | None |
| Served `null_semantics` | **FLAG (MEDIUM)** | `zero_is_real: true` contradicts the documented 2018–2021 zero-as-suppression anomaly (Fix 1) |

## Required Fixes

### Fix 1: Served `null_semantics` says zeros are real; the contract and bronze doc say 2018–2021 zeros are likely suppression
- **Severity**: MEDIUM
- **Issue**: The contract emits `null_semantics: {suppressed_to_null: true, zero_is_real: true}`
  because `write_data_dictionary()` is called without a `zero_is_real*` kwarg. The REST schema
  page then renders `**NULL handling:** suppressed cells are NULL (not zero); zero is a real
  value.` (`src/api/router_factory.py:219-220`). Data Talk's `zeros:` narrator line
  (`src/datatalk/answerer.py` `_zeros_line`) and the Excel About sheet stay silent, because they
  fire only when `zero_is_real` is false. The same contract's `limitations` says 2018–2021 zeros
  "almost certainly encode suppression as 0", and the bronze doc says the 2020 rate "almost
  certainly reflects an undocumented suppression encoding". As a result, a grounded answer about
  a 2020 school with `out_of_field_fte = 0` is told by the machine-readable field that the zero
  is real. Pathway completion already uses the `zero_is_real_from_year` mechanism, which was
  built for exactly this case. This predates the refresh; the switch was added 2026-09-05, after
  this topic's last review.
- **Evidence**: Gold school-level `out_of_field_fte == 0`: 98 (2018), 111 (2019), **1,645 (2020,
  48.3%)**, **616 (2021, 18.0%)**, 0 in 2022–2025. Also 15 rows in 2020–2021 publish
  `total_fte = 0` (e.g. 2020 `DeKalb County / East DeKalb Special Education Center`
  `'High Poverty','0','0','0'`, gold 644/0503 0.0/0.0/0.0). From 2022 on the numeric floor is 10
  in every column, and the 2025 raw file has `zeros: 0`. So "zeros real from 2022" is true and
  "zeros before 2022 may be suppressed" is the documented position.
- **Location**: `transform.py`, `_emit_contract_and_readme()`, the `write_data_dictionary(...)`
  call.
- **Suggested fix**: Pass `zero_is_real_from_year=2022`. REST will then read "zero is a real value
  from 2022 onward (earlier zeros may be suppressed cells)", and Data Talk will flag 2018–2021
  zeros in the rows it shows. `null_semantics` is outside `schema_hash`, so there is no version
  bump and no gold change. Re-run the transform to re-emit the contract.

## NEEDS_JUDGMENT

### Judgment Call 1: GSMST 2023–2024 rows still keyed to stale 667/0808 (deferred; not new)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: As recorded in the emergency sibling's 2026-10-24 review, and deferred pending
  re-approval of all three educator topics.
- **Evidence available**: Gold (667, 1019) has rows for 2018–2022 and 2025 (2025: 77.6 / 12.9 /
  0.17). Gold (667, 0808) has 2023 74.6 / 21.3 / 0.29 and 2024 75.6 / 23.9 / 0.32. 0808 is
  inactive in the dim, with no grades. The certified_personnel cross-check finds this bind and
  nothing else in 2023 and 2024, and 0 disagreements in 2025. I found nothing more. The contract
  limitations disclose the split.
- **Why uncertain**: The evidence is clear. The fix changes approved 2023–2024 gold, so Shane has
  to approve it.
- **Location**: `_educator_lookups.py` `YEAR_SCOPED_SCHOOL_CODE_PINS`.
- **If confirmed, suggested fix**: Drop the year scope (move the entry to
  `MANUAL_SCHOOL_CODE_PINS`). Re-run all three educator transforms and re-approve. 4 rows here
  move from 0808 to 1019.

### Judgment Call 2: Published 2020–2022 state and district out-of-field levels are far below other years (carried from 2026-09-03, extended)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The contract scopes the depression to "school-level aggregates including 2020".
  GOSA's own published state rows show it directly. A user asking for the 2020 statewide rate
  gets 0.03 with no caveat aimed at that row.
- **Evidence available**: Bronze state Total rows: 2018 `13272.7` / 11, 2019 `18058.9` / 11,
  **2020 `110800.8,3180.1,3`** (2020:3388), **2021 `6281.9` / 6**, **2022 `104530.4`, `6509.1`, `TFS`
  (6.2%)**, 2023 `12513.7` / 11, 2024 `13214.8` / 12 (2024:3328), 2025 `12234.5` / 11. The 2025 row
  (0.11) confirms the 2023–2025 level. New observation: 2022 has no zeros (explicit `TFS`
  suppression with a floor of 10), yet its state rate is still 6.2%. So the 2020–2022 dip is not
  explained by zero-encoding alone, and part of it may be real, such as COVID-era certification
  flexibility. That is a guess.
- **Why uncertain**: Gold reproduces bronze exactly, and the cause is not in the source.
- **Location**: `transform.py` `_emit_contract_and_readme()`: the `out_of_field_fte` description
  and `limitations`.
- **If confirmed, suggested fix**: Add one sentence: "GOSA's published state out-of-field rate is
  0.03 (2020), 0.06 (2021) and 0.062 (2022, computed; the published percent is suppressed) against
  0.11–0.12 in 2018–2019 and 2023–2025, at every detail level. Do not compare 2020–2022 with other
  years without this caveat." Prose only.

### Judgment Call 3: Poverty-stratum membership and decomposition caveats (shared with the emergency sibling)
- **Severity if confirmed**: LOW
- **Suspicion**: These are the emergency review's Judgment Calls 1–2, and they apply here
  unchanged. The gold key sets and FTEs of the two topics are identical in every year, so the
  stratum labels are identical too. (1) GOSA's per-year school stratum labels swing in ways real
  poverty cannot. (2) District stratum rows do not always contain their stratum-labelled school
  rows.
- **Evidence available**: HP/LP school counts. APS (761): 68/16, 67/16, 10/3, 63/17, **1/85
  (2022)**, 62/19, 48/21, 54/19. Bibb (611): 36/0 … 34/1 (2023), then 3/15 (2024) and **0/6
  (2025)**. Bronze 2025:280–281 has `"Bibb County- All Schools",…"Low Poverty","206.8"` and
  `"Total","1304.9"`, with no High Poverty row, while 2023:271 shows `"High Poverty","1325.7"`. In
  2025, 4 LP district rows are below a single LP school. For example, bronze :2099
  `"Glynn County- All Schools",…"Low Poverty","33.5"` against :2112 `"Oglethorpe Point
  Elementary School",…"Low Poverty","38.4"`. Walker, Newton and Colquitt show the same; the
  pattern also appears in 2019–2024 (1–3 per year).
- **Why uncertain**: The labels are the publisher's assignment, and the poverty inputs are not in
  bronze.
- **Location**: The `poverty_subgroup` description in `transform.py`.
- **If confirmed, suggested fix**: Apply the same caveat sentences as the emergency sibling's fix
  (stratum membership is GOSA's per-year assignment and shifts sharply for some districts; district
  stratum rows need not equal the sum of their stratum-labelled school rows). Prose only.

### Judgment Call 4: The 2018 scope wording ("district and state rows are narrow") (carried from 2026-09-03, unchanged)
- **Severity if confirmed**: LOW
- **Suspicion**: The 2018 district rows are mixed, not uniformly narrow.
- **Evidence available**: 2018 district rows sum to 122,988.0 (121,489.2 for 3-digit districts +
  1,498.8 for 7-digit), against the state row's 118,009.1 (+4.2%). The 2026-09-03 per-district
  evidence still holds, since the partition is byte-identical.
- **Why uncertain**: This is a wording choice. The operative warning ("2018 school rows do NOT sum
  to their district or state aggregates") is correct.
- **Location**: The `total_fte` description and `limitations`.
- **If confirmed, suggested fix**: "The 2018 state row is on the narrow scope; district rows are
  mixed (they sum 4.2% above the state row); do not reconcile any 2018 level with another."

## Notes

- schema_hash `35a0950217777a14172f8158bc092343fe305e6e0558fd83a6ce487a3203db8f`, version 1.0.0,
  validation 24/0/0, total gold 30,280 rows (2025: 3,971 = 3,619 school / 349 district / 3 state).
- **The "26 tiny-FTE rows" claim is correct.** Rows with `total_fte < 3` and all three metrics
  present: 92, all in 2018–2021. Of these, **26 rows (18 entities)** deviate from
  `out_of_field_fte / total_fte` by more than the 0.015 check tolerance; the maximum is 0.57.
  The transform agent's count of 41 adds the **15 rows with `total_fte = 0`** (2020–2021, 0/0/0).
  For those, polars computes 0/0 = NaN, and `NaN > 0.015` evaluates true in polars. They are not
  deviations, and the check excludes them by scope anyway.
- **The "16,777 rows" figure is not reproducible.** It appears only in transform-docstring
  judgment call 2 and is not served. The rows the scoped check actually tests (`total_fte >= 3`,
  all three metrics non-NULL) number **16,756 for 2018–2024**, as the transform agent and the
  2026-09-03 review found, and **17,418 for 2018–2025**. Suggested docstring edit: "the other
  17,418 rows". The in-scope maximum deviation is 0.012353 (2021, 755/0212) overall and 0.0067 in
  2025, as claimed.
- The `out_of_field_fte` description's "~88% of school-level rows" is the 2022 all-level NULL
  rate (88.2%). The school-level rates are 92.0% / 82.6% / 81.5% / 84.8% for 2022–2025. This is
  approximate wording, not a contradiction.
- The docstring of the placeholder predicate in `_educator_lookups.py` still describes the labels
  as from the 2023 bronze only; 2025 uses the same labels. This is cosmetic.
- Review harness scripts (not part of the repo) are in the session scratchpad under
  `review_oof/`: `resolve_years.py`, `reconcile.py`, `drops2025.py`, `cp_crosscheck.py`,
  `cp_detail2025.py`, `namecheck2025.py`, `ablate.py`, `claims.py`, `agg2025.py`, `parity.py`,
  `raw2025.py`, `spots2025.py`.
