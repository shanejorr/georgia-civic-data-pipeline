# Data Review: ccrpi_progress

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

The bronze→gold transformation is faithful on every axis this review can test: all four categorical recodes verified entry-by-entry against the bronze files, row counts tie out exactly (bronze == gold = 365,558 in all 8 years), 13 bronze→gold value traces (every metric's global extremes plus one full entity per era variant) all MATCH, suppression markers (`TFS`, `NA`, era-B all-or-nothing `TFS`) all land as NULL, and the combined `Asian/Pacific Islander` label correctly maps to `asian_pacific_islander` (bronze never publishes bare "Asian" or separate "Pacific Islander" rows). v1 parity: **DIFFERS — fully explained**: the v1 gold used the column name `target`; commit `38f21e2` (2026-06-24, "refactor(naming): standardize dataset & column names across all contracts") renamed it to `indicator_target` (matching sibling CCRPI topics) and updated the approved baseline in the same commit — current gold hash equals the approved baseline. Zero Required Fixes. The single judgment call is process-level, not data-level: freshness-override condition (b) fails its raw timestamp test by 12m21s (the version-bump commit landed after the manifest run, not before), while its stated intent — the manifest was produced by the code on disk — is provably satisfied.

## Manifest Verification

### Categorical map summary

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| ccrpi_flag | 3 | 3 (G, R, Y) | 0 | PASS |
| demographic | 12 | 13 | 0 | PASS |
| grade_cluster | 3 | 3 (E, H, M) | 0 | PASS |
| indicator | 8 | 8 | 0 | PASS |

### 2a Completeness

I read the distinct `REPORTING LABEL` values directly from all 8 bronze xlsx files: 2018/2023/2024/2025 have 10 labels, 2019 has the same 10 concepts with spelling drift (`American Indian / Alaskan Native`, `Asian / Pacific Islander`, `Students with Disability`), 2020/2021/2022 have only `English Learners`. Union = exactly the 13 values in the manifest's `bronze_values_seen` — no documented or observed value is missing. Flag vocabulary per the structure doc is G/Y/R + `NA`; `NA` becomes NULL on read via `SUPPRESSION_VALUES` (verified: `['*', '**', '***', '-', 'N/A', 'NA', 'TFS', 'Too Few Students', 'Too few students', 'n/a', 'na', 'tfs']`), so its absence from `bronze_values_seen` is correct. Indicator labels: all 7 Era A labels in the structure doc's drift table appear in `bronze_values_seen`, plus the Era B implicit `PROGRESS TOWARDS ELP RATE` constant (recorded from a synthetic series, documented in `_transform_era_b`). PASS.

### 2b Correctness — every map entry verified

**ccrpi_flag** (structure doc: "Flag: `G` (green / met target), `Y` (yellow), `R` (red), `NA` (no flag)"):
- `G` → `green` — correct
- `Y` → `yellow` — correct
- `R` → `red` — correct

**grade_cluster** (structure doc: "`E` (Elementary), `M` (Middle), `H` (High)"):
- `E` → `elementary` — correct
- `M` → `middle` — correct
- `H` → `high` — correct

**indicator** (structure doc drift table + line 276: "The 2018 indicators cleanly correspond to the 2019+ indicators"):
- `ELA GROWTH` → `english_language_arts_growth` — correct (2018 growth-explicit label)
- `MATHEMATICS GROWTH` → `mathematics_growth` — correct
- `ELP PROGRESS` → `progress_towards_elp` — correct
- `ENGLISH LANGUAGE ARTS` → `english_language_arts_growth` — correct (2019/2023+ label for the same growth concept; the Progress component only measures growth, so the 2019+ bare label is the same time series)
- `MATHEMATICS` → `mathematics_growth` — correct
- `PROGRESS TOWARDS LANGUAGE PROFICIENCY` → `progress_towards_elp` — correct (2019/2020 label)
- `PROGRESS TOWARDS ENGLISH LANGUAGE PROFICIENCY` → `progress_towards_elp` — correct (2023+ label)
- `PROGRESS TOWARDS ELP RATE` → `progress_towards_elp` — correct (Era B implicit; structure doc line 187/348: the composite "equals the same metric reported as `Indicator Score` for the ELP indicator in Era A")

**demographic** (all via shared `DEMOGRAPHIC_ALIASES`; verified against `src/utils/demographics.py`):
- `ALL STUDENTS` → `all` — correct
- `ASIAN/PACIFIC ISLANDER` → `asian_pacific_islander` — correct (explicit combined bucket → combined key, §5b)
- `ASIAN / PACIFIC ISLANDER` → `asian_pacific_islander` — correct (2019 spacing variant)
- `BLACK` → `black` — correct
- `HISPANIC` → `hispanic` — correct
- `WHITE` → `white` — correct
- `MULTI-RACIAL` → `multiracial` — correct
- `AMERICAN INDIAN/ALASKAN` → `native_american` — correct (2018 truncated label = American Indian/Alaska Native)
- `AMERICAN INDIAN / ALASKAN NATIVE` → `native_american` — correct
- `AMERICAN INDIAN/ALASKAN NATIVE` → `native_american` — correct
- `ECONOMICALLY DISADVANTAGED` → `economically_disadvantaged` — correct
- `STUDENTS WITH DISABILITY` → `students_with_disabilities` — correct (canonical plural)
- `ENGLISH LEARNERS` → `english_learners` — correct

Within each year the labels map 1:1 onto distinct canonical keys (drift variants never co-occur in one file — verified by the per-year distinct-label reads), so the alias collapses cannot create natural-key collisions. PASS.

### 2c Contract cross-check

Executed per column (gold distinct values vs contract `enum`, sorted):

```
2c demographic: gold==contract enum -> True
2c grade_cluster: gold==contract enum -> True
2c indicator: gold==contract enum -> True
2c ccrpi_flag: gold==contract enum -> True
```

### 2d Unmapped

`unmapped_count` is 0 for all four columns (a nonzero would have raised at `manifest.write()`). PASS.

### 2e Asian / Pacific Islander conflation (Risk 1) — PASS (explicit combined label)

Gold emits `asian_pacific_islander` from an explicit combined bronze label, so per the skill triage this records PASS with the math test run as positive evidence. Executed output, verbatim:

```
Race buckets present: ['asian_pacific_islander', 'black', 'hispanic', 'multiracial', 'native_american', 'white']
indicator_score: year=2025 total=509.5 race_sum=3149.82 ratio=6.1822 -> OK
```

The sum-ratio is structurally degenerate here (the metric is a 0-100 score — an average, not an additive count — so ~6 merely reflects six race buckets), which is why the decisive evidence is structural, and it is strong: my direct read of all 8 bronze files shows the only Asian-related label anywhere is the explicit combined `Asian/Pacific Islander` (2019: `Asian / Pacific Islander`) — there is no bare `Asian` row and no separate `Pacific Islander` row in any year (structure doc line 148 asserts the same: "No bare `Asian` row exists that could be misclassified"). Mapping the combined label to `asian_pacific_islander` is exactly the §5b convention. PASS.

### 2f Demographic mutual exclusivity (Risk 6) — PASS

`gold_values_produced` contains the rollup `asian_pacific_islander` with neither split key (`asian` / `pacific_islander` absent from gold and from the contract enum) — single convention, no overlap possible. Same for every other category (one label per concept per year). PASS — single convention.

### Row-count reconciliation (3a/3b)

| year | bronze | gold | filtered | expansion | assessment |
|------|--------|------|----------|-----------|------------|
| 2018 | 87,480 | 87,480 | 0 | 1.0 | ✓ |
| 2019 | 65,898 | 65,898 | 0 | 1.0 | ✓ |
| 2020 | 3,148 | 3,148 | 0 | 1.0 | ✓ (ELP-only release) |
| 2021 | 2,674 | 2,674 | 0 | 1.0 | ✓ (Era B) |
| 2022 | 2,721 | 2,721 | 0 | 1.0 | ✓ (Era B) |
| 2023 | 67,452 | 67,452 | 0 | 1.0 | ✓ |
| 2024 | 68,187 | 68,187 | 0 | 1.0 | ✓ |
| 2025 | 67,998 | 67,998 | 0 | 1.0 | ✓ |

No unpivot, no filtering, no placeholder rows — expansion 1.0 in every year is exactly what the structure doc predicts (one row per entity × cluster × demographic × indicator carried straight through). All 8 expected years (2018-2025) present; per-year bronze counts match the structure doc's own counts (lines 101, 203) exactly. Executed 3b check: `3b actual parquet rows: 365558 (manifest total_gold: 365558)`. PASS.

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| School Year | `year` (filename year cross-checked against the single-valued sheet column by `_check_sheet_year`) | MAPPED |
| System ID | `district_code` (ALL/null → NULL, zfill(3)) | MAPPED |
| System Name | — (detail-level detection only; name lives in districts dim) | CORRECTLY EXCLUDED |
| School ID | `school_code` (ALL/null → NULL, zfill(4)) | MAPPED |
| School Name | — (detail-level detection only; name lives in schools dim) | CORRECTLY EXCLUDED |
| Grade Configuration | — (school attribute, not a measurement; presence enforced by `_require_columns` before drop) | CORRECTLY EXCLUDED |
| Grade Cluster | `grade_cluster` | MAPPED |
| Reporting Label | `demographic` | MAPPED |
| Indicator (Era A) | `indicator` | MAPPED |
| — (Era B has no Indicator column) | `indicator` = constant `progress_towards_elp`, recorded in manifest | CORRECT BY CONSTRUCTION (structure doc line 187: Era B reports only the ELP component) |
| Indicator Score (A) / Progress Towards ELP Rate (B) | `indicator_score` (`100.00+` → 100) | MAPPED |
| Target | `indicator_target` (structure doc's suggested name was `target`; final name matches the sibling CCRPI topics `ccrpi_content_mastery` / `ccrpi_graduation_rate` and the post-`38f21e2` convention) | MAPPED |
| Flag | `ccrpi_flag` (doc suggested `flag`; final name follows education CLAUDE.md §16 `ccrpi_flag` convention) | MAPPED |
| No Positive Movement (B) | `pct_no_positive_movement` (bronze 0-100 ÷ 100 → 0-1 proportion) | MAPPED |
| Moved Less Than One Band (B) | `pct_moved_less_than_one_band` (÷100) | MAPPED |
| Moved One Band (B) | `pct_moved_one_band` (÷100) | MAPPED |
| Moved More Than One Band (B) | `pct_moved_more_than_one_band` (÷100) | MAPPED |

Every gold column traces to bronze; nothing fabricated. Both era rename maps account for every bronze column (12 Era A, 13 Era B) and `_require_columns` raises on any missing expected column.

**Contract prose fidelity (contradictions audit)** — no contradictions found. Verified claims: coverage "2018-2025, 8 files, no gap years" (matches files + `year_gaps: []`); suppression scheme "`TFS`/`NA` → NULL" (matches literal marker reads: 2024 Indicator Score literal `NA` ×17,984 + `TFS` ×16,113, Target `NA` ×65,488 + `TFS` ×1,022, Flag `NA` ×66,588 + G 1,136/R 422/Y 41 — all identical to the structure doc's counts, lines 136/154-155); scale prose (0-100 scores exempt from 0-1; band shares "bronze 0-100, divided by 100" — matches structure doc line 12 and the ÷100 in `_transform_era_b`); demographic coverage prose ("ELP rows cover all 10 groups in 2018 but only `english_learners` from 2019 on" — matches the Corrections section and my per-year label reads); `100.00+` counts (2023: 4,131; 2021: 202; 2022: 466 — I counted exactly these in bronze); "Observed range 5.74-90" for `indicator_target` (manifest min 5.74 / max 90); "`the Era A minimum is 3.13`" for `indicator_score` (manifest Era A minima 8.82/6.48/8.83/3.13/5.56/3.34 → global Era A min 3.13). The `not_in_gold` claims hold (no names, no grade configuration, no `school_year` column in gold).

## Value-Level Spot Checks

### 4a Extreme-row traces (all global extremes from the manifest's metric_stats)

**T1 — global `indicator_score` min (2021: 0.0).** Bronze 2021, King Middle School (SYSTEM ID `761`, SCHOOL ID `0373`), M, English Learners: `NO POSITIVE MOVEMENT=100.00`, `MOVED LESS THAN ONE BAND=0.00`, `MOVED ONE BAND=0.00`, `MOVED MORE THAN ONE BAND=0.00`, `PROGRESS TOWARDS ELP RATE=0.00`. Gold: `indicator_score=0.0`, `pct_no_positive_movement=1.0`, other bands 0.0. **MATCH** — confirms the contract's claim that the 0.0 is a genuine composite rate (100% no positive movement), and that `zero_is_real: true` is correct.

**T2 — Era A `indicator_score` min (2023: 3.13).** Bronze 2023, Luella Middle School (Henry County `675`, school `603`), M, English Learners, `Progress Towards English Language Proficiency`: `INDICATOR SCORE=3.13`, `TARGET=TFS`, `FLAG` empty. Gold: `indicator_score=3.13`, `indicator_target=NULL`, `ccrpi_flag=NULL`. **MATCH** (TFS target → NULL also verified here).

**T3 — global `indicator_target` min (2024: 5.74).** Bronze 2024, same school (Luella Middle, `675`/`603`), M, English Learners, ELP: `INDICATOR SCORE=24`, `TARGET=5.74`, `FLAG=G`. Gold: `indicator_score=24.0`, `indicator_target=5.74`, `ccrpi_flag=green`. **MATCH** (24 ≥ 5.74 → green is semantically consistent with "met target").

**T4 — `indicator_target` max (2025: 90.0).** Bronze 2025, Appling County district row (SYSTEM ID `601`, SCHOOL ID literal `ALL`, School Name `All Schools`), E, English Learners, `Progress Towards English Language Proficiency`: `INDICATOR SCORE=100`, `TARGET=90`, `FLAG=G`. Gold district row: `district_code='601'`, `school_code=NULL` (sentinel resolved), `indicator_score=100.0`, `indicator_target=90.0`, `ccrpi_flag=green`. Same values on school `177` → gold `0177` (zfill). **MATCH**.

**T5 — `pct_moved_more_than_one_band` max (2021: 0.9333).** Bronze 2021, Parkway Elementary School (Columbia County `636`, SCHOOL ID `0398`), E: `6.67 / 0.00 / 0.00 / 93.33`, `PROGRESS TOWARDS ELP RATE=100.00+`. Gold: `0.0667 / 0.0 / 0.0 / 0.9333`, `indicator_score=100.0`. **MATCH** — direct trace of the `100.00+` overage marker → exactly 100.

**T6 — `pct_moved_one_band` max (2021: 0.55).** Bronze 2021, C. B. Watson Primary School (Houston County `676`, `0102`), E: `20.00 / 10.00 / 55.00 / 15.00`, rate `82.50`. Gold: `0.2 / 0.1 / 0.55 / 0.15`, score 82.5. **MATCH**.

**T7 — `pct_moved_less_than_one_band` max (2021: 0.5294).** Bronze 2021, Glenn Hills Elementary School (Richmond County `721`, `2054`), E: `29.41 / 52.94 / 0.00 / 17.65`, rate `52.95`. Gold: `0.2941 / 0.5294 / 0.0 / 0.1765`, score 52.95. **MATCH**.

**T8 — Era A `100.00+` cell.** Bronze 2023, Appling County High School (`601`/`103`), H, ALL Students, Mathematics: `INDICATOR SCORE=100.00+`, `TARGET`/`FLAG` empty. Gold: `601`/`0103`, `all`, `high`, `mathematics_growth`, `indicator_score=100.0`. **MATCH**. Overage-marker census also ties out exactly: bronze `100.00+` counts 2023 = 4,131 / 2021 = 202 / 2022 = 466 (matching the docstring and contract), and 2023 gold rows with score = 100 number 4,382 = 4,131 (`100.00+`) + 251 (literal numeric 100).

### 4b Ordinary traces (one entity per era variant)

- **2018** (Era A, string IDs + drift labels), Appling County High School (`601`/`0103`): 30 bronze rows ↔ 30 gold rows. `ELA Growth`→`english_language_arts_growth`, `Mathematics Growth`→`mathematics_growth`, `ELP Progress`→`progress_towards_elp`; `American Indian/Alaskan`→`native_american`, `Students With Disability`→`students_with_disabilities`. Scores verified cell-by-cell (ELA: all 76.87, Black 88.4, EconDis 76.87, Hispanic 71.3, Multi-Racial 63.34, SWD 92.32, White 74.21; Math: all 100, Black 88.2, EconDis 100, Hispanic 100, SWD 97.83, White 100; ELP all NaN → NULL except English Learners `TARGET=TFS` → NULL). **MATCH**.
- **2019** (Era A, Int IDs + spaced drift labels), same school (`601`/Int `103` → gold `0103`): 21 ↔ 21. `American Indian / Alaskan Native`→`native_american`, `Asian / Pacific Islander`→`asian_pacific_islander`, `Students with Disability`→`students_with_disabilities`; `Progress Towards Language Proficiency`→`progress_towards_elp` (single English Learners row, `TFS` → NULL). ELA all 80.9 / Black 64.45 / Hispanic 85.85 / White 85.87; Math all 80.62 / Black 74.42 / Multi-Racial 60.01 / SWD 87.51 — all match. **MATCH**.
- **2020** (Era A layout, ELP-only), same school: 1 ↔ 1. Score 52.94, target/flag NULL, only `english_learners`/`progress_towards_elp`. **MATCH**.
- **2022** (Era B, unpadded school IDs), Hollis Hand Elementary (Troup County `741`, SCHOOL ID `194` → gold `0194`): bands `16.67 / 10 / 20 / 53.33` → `0.1667 / 0.1 / 0.2 / 0.5333` (÷100), rate `100.00+` → `indicator_score=100.0`, implicit `indicator=progress_towards_elp`. **MATCH**.
- **2025** (Era A, renamed sheet `Progress - Student Group`), Appling County Elementary (`601`/`177` → `0177`): 21 ↔ 21. ELA all 61.98 / Black 62.7 / EL 68.86 / Hispanic 65.45 / SWD 47.17 / White 60; Math all 65.55 / Black 50 / EL 74.6 / Hispanic 75.73 / SWD 78.32 / White 68.57; ELP EL row `100 / 90 / G` → `100.0 / 90.0 / green`; `TFS` cells (Asian/PI, Multi-Racial) and empty cells (Am. Indian) → NULL. **MATCH**.

### 4c Sentinel year-attribution (Risk 3) — N/A

Grep of transform.py for `20[0-2][0-9]|FY[0-2][0-9]` hits only docstrings/comments, the `SHEET_NAME_BY_YEAR` config dict, and quality-check year pins — no per-row year-bearing string parsing exists. `year` comes from the filename via `extract_year_from_filename` and `_check_sheet_year` raises unless the sheet's `School Year` column is single-valued and equal to it (structure doc confirms one calendar-year value per file). No sentinel strings of the "2021-22" type exist in this bronze. N/A with the loud-failure guard noted.

### 4d Aggregate-row reconciliation (Risk 4) — PASS (feasibility screen; aggregates come from bronze)

District/state rows are published by GaDOE, not derived. Feasibility screen over all years (district score vs its visible school rows' [min,max], ±0.5 tolerance): 38,737 district groups checked, 2,656 outside the visible range — but **0 outside when restricted to groups where every school in the district-cluster is visible** (`n_vis == n_total`: 0 violations). Every outside case has ≥1 suppressed school in the group, so the published weighted mean remains feasible. State-vs-district screen: **0 violations in 327 state groups**. The outside-rate is uniform across years (2018: 7.6%, 2019: 6.8%, 2020: 16.4%, 2021: 15.4%, 2022: 14.1%, 2023: 6.0%, 2024: 6.1%, 2025: 6.5%) — no era clustering; the higher ELP-only-year rates reflect heavier EL suppression, i.e. suppression mechanics rather than garbling. No provable aggregation defect (compare act_scores' swap signature — nothing like that here).

### 4e Dedup tie-break (Risk 5) — N/A

`files_processed` shows exactly one file per year — no overlap years. Bronze natural-key uniqueness verified independently: 0 duplicate key rows in all 8 files (87,480/65,898/3,148/2,674/2,721/67,452/68,187/67,998 rows each). The `sort_col="indicator_score"` tie-break is documented defensive code that never engages.

### 4f Suppression semantics

- `TFS` (score): 2019 Appling `TFS` cells → NULL; 2025 Asian/PI and Multi-Racial `TFS` → NULL (traces above). **MATCH**.
- `TFS` (target): 2018 Appling ELP English Learners `TARGET=TFS` → `indicator_target=NULL` (2018 trace); 2023 Luella `TARGET=TFS` → NULL (T2). **MATCH**.
- `NA` (target/flag "not applicable"): every Era A ELA/Math row (`TARGET`/`FLAG` = literal `NA`) → NULL; verified via literal-cell reads (2024: Target `NA` ×65,488, Flag `NA` ×66,588) against gold non-null counts (2024 target non-null 1,677 = 68,187 − 65,488 − 1,022; flag non-null 1,599 = G 1,136 + R 422 + Y 41). **MATCH**.
- Era B all-or-nothing `TFS`: 2022 Brookhaven Innovation Academy (district `7830613`), school `613` M row — all five metric cells literal `TFS` → gold school row `0613` all-NULL; the district row (SCHOOL ID `ALL` → NULL) likewise all-NULL. The same district's non-suppressed elementary rows carry values (100.0, 0.1667/0.0714/0.2381/0.5238). **MATCH**.

## Validation Cross-Read

`_validation.json`: **passed = true; summary pass 21 / fail 0 / warning 0** (no warnings to explain). `contract_parquet_schema` ("All 24 parquet file(s) match the contract"), `contract_quality_sql` ("All 20 contract quality checks pass"), `grain_uniqueness` (grain `['year', 'district_code', 'school_code', 'demographic', 'grade_cluster', 'indicator']`), and `foreign_keys` ("district_code -> districts: all 242 keys resolve", "school_code -> schools: all 2411 keys resolve", "demographic -> demographics: all 10 keys resolve") all pass — consistent with precondition 3. Contract `schema_hash`: `b319ac004bb30ea44d0fa6225397ebe585293af5eae3d8abaa5afd7e09d645e8`.

**§4b masking audit (5b):** transform.py contains no `_null_*` masking helpers (grep: only the `check_null_rate_spikes` sanity check) and the manifest has no `masked_values` section — consistent with the docstring's "No §4b masks" claim. Verifiable post-hoc: after the `100.00+` → 100 pre-cast mapping, every observed value lies inside its contract range (the four range quality checks pass; manifest min/max inside [0,100] and [0,1]). The `100.00+` → 100 decision is documented in the `indicator_score` contract description and the [0,100] range guard keeps it enforceable. PASS.

**§15b coverage judgment (5c):** the contract's 11 authored checks cover the topic's real invariants: band-partition sums (±0.005), Era B all-or-nothing suppression, band columns Era-B-only, target/flag only on the ELP indicator, target/flag only for `english_learners`, target/flag absent 2020-2022, ELP-only years EL-only, ELP-only years ELP-indicator-only, and ELP rows EL-only post-2018 (year-pinned to the verified years so a legitimate future re-expansion can't break the pipeline; 2018 correctly exempted as the one 10-group ELP year). Target/flag co-null is correctly NOT asserted (bronze: 2018 target non-null 1,234 vs flag 1,201 — 33 rows legitimately carry a target without a flag). No obvious missing invariant. PASS.

**v1 parity (5d):** executed output verbatim —

```
DIFFERS from v1
  v1:  bca02cd31bbc80add50c77835a61c87feb9dcc08dae147d9d28b4348c9c6af6c
  now: 154538fd142065fd069f7ead44d279044ef3d31e08b23b38a0b608213dd8e8ed
```

DIFFERS is **explained** (not a failure): the v1 transform emitted the target column as `target` (v1-pipeline transform `STANDARD_COLUMNS` line 206: `"target"`). The 2026-06-12 rebuild (commit `5a07ab6`, "parity MATCH ×2") still emitted `target` and matched v1 byte-for-byte. Commit `38f21e2` (2026-06-24, "refactor(naming): standardize dataset & column names across all contracts") renamed it to `indicator_target` — the same commit introduced `"indicator_target"` into this transform AND updated the `approved_gold_sha256` baseline in `topic-status.yaml` to `154538fd…` (both facts verified via `git log -S`). Current gold recomputes to `154538fd…`, identical to the approved baseline — **no drift**. The rename aligns this topic with sibling CCRPI topics (`ccrpi_content_mastery`, `ccrpi_graduation_rate` both use `indicator_target`). Row content is otherwise unchanged (the 2026-07-16 value_coverage re-run, commit `aadf24f`, documents "gold parquet is byte-identical").

**Freshness gate (precondition 2) — orchestrator override applied.** The skill's mechanical script prints STALE:

```
transform mtime : 2026-07-18T17:12:06.890889+00:00
manifest gen    : 2026-07-17T01:06:58.216800+00:00
validation ts   : 2026-07-17T01:06:58.370076+00:00
validation pass : True
STALE
read_loss events: 0 (0 unacknowledged)
```

Override conditions, executed and quoted:

a. `git status --porcelain -- src/etl/education/georgiainsights/ccrpi_progress/transform.py` → **EMPTY** (no output; no uncommitted changes). ✓
b. `git log -1 --format=%cI -- src/etl/education/georgiainsights/ccrpi_progress/transform.py` → `2026-07-16T21:19:19-04:00` (= 2026-07-17T01:19:19Z), which is **12m21s AFTER** the manifest's `generated_at` (2026-07-17T01:06:58Z) — the raw `≤` test FAILS. The condition's stated intent ("the manifest was produced by the code currently on disk") is nevertheless provably satisfied: the commit (`aadf24f`, "chore(contracts): regenerate 43 contracts with value_coverage") changes exactly one line of this transform — `+        version="1.1.0",` (`git show --stat`: "1 file changed, 1 insertion(+)") — and its message documents the order of operations: "One-line version= minor bump in each touched transform …, then re-ran all 43 transforms (self-validating). … gold parquet is byte-identical". The on-disk contract carries `version: 1.1.0` (line 5), which only the bumped code emits; git status is clean, so disk == the committed, manifest-producing code. The commit timestamp is later than the run simply because the code was committed after the run, not before.
c. `_validation.json`: `"passed": true`, `timestamp` 2026-07-17T01:06:58.370076+00:00 ≥ manifest `generated_at` 2026-07-17T01:06:58.216800+00:00. ✓

**Freshness verdict: STALE (mtime-only false positive from the 2026-07-18 bulk git refresh — transform mtime 2026-07-18T17:12:06Z matches the orchestrator's stated refresh timestamp to the second; override conditions (a) and (c) verified, condition (b) satisfied in substance — see Judgment Call 1).**

## Cross-Era Consistency

- **Overlap years:** none (one file per year) — see 4e.
- **Era routing:** signatures are mutually exclusive (Era A requires INDICATOR/INDICATOR SCORE/TARGET/FLAG; Era B requires PROGRESS TOWARDS ELP RATE/NO POSITIVE MOVEMENT/MOVED ONE BAND — disjoint sets), routed by column signature never by year; the manifest's per-file era assignments match the structure doc exactly (2018/2019/2020/2023/2024/2025 era_a; 2021/2022 era_b).
- **Cross-year NULL sweep (3c):** `indicator_score` 42-53% NULL per year (suppression; stable across eras). `indicator_target` and `ccrpi_flag` are ≥95% NULL in **every** year by design (ELP × `english_learners` cells only) and populated in exactly the years bronze publishes them — gold non-null flags 2018 = 1,201 (structure doc: 1,201), 2024 = 1,599 (= G 1,136 + R 422 + Y 41); non-null targets 2018 = 1,234 (doc: 1,234), 2024 = 1,677 (doc: 1,677). The four `pct_*` band columns are ~100% NULL only in Era A years and populated in 2021/2022 — the structural Era-B-only pattern, enforced by the `band_movement_era_b_only` quality check. No era-localized dead-column (rename-bug) signature (Risk 2 ruled out).
- **Era-boundary level continuity (3d):** state-level `indicator_score` means — ELA 84.19 → 84.02 → (2020-2022 not published) → 83.67 → 85.28 → 84.88; Math 83.79 → 83.83 → 84.03 → 85.87 → 86.58; ELP 76.20 → 72.88 → 61.64 → 71.34 → 68.67 → 73.38 → 73.86 (2019-2025, EL-only). No >10x jumps anywhere; no sustained 1.5-2x revert-next-year shifts (score metric; the cumulative-publication signature does not apply). The 2021 ELP dip to 61.64 is COVID-plausible and internally coherent with the band columns (`pct_no_positive_movement` state mean 0.4521 in 2021 → 0.3805 in 2022 as the composite recovers to 71.34). The 2018 ELP state mean (82.63) averages 10 demographic groups × 3 clusters (n=30) vs n=3 EL-only rows from 2019 — a coverage-mix change, not a level shift.
- **State-row structure:** gold state rows per year = 90/63/3/3/3/63/63/63 for 2018-2025 — identical to the structure doc's expected counts (line 336).
- **2023/2024 state-level ELA `high` NULLs:** all 10 demographic state rows for ELA `H` are NULL in 2023/2024 gold; the 2024 bronze file shows `INDICATOR SCORE` empty for exactly those 10 rows (GaDOE did not publish them) — bronze-faithful, not a transform drop (quoted in Step 3d work).

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | Both rename maps cover all bronze columns (12 Era A / 13 Era B); `_require_columns` raises on any miss; only `system_name`/`school_name`/`grade_configuration` are dropped, intentionally (dimension attributes / detail detection) |
| Era routing correctness | PASS | Column-signature routing with disjoint signatures; per-file era assignments in the manifest match the structure doc |
| Filter logic logged+justified | PASS | No filtering at all (`total_filtered: 0`, expansion 1.0 every year) |
| Normalization map completeness | PASS | All documented drift variants (13 demographic labels, 7+1 indicator labels, E/M/H, G/Y/R) covered and verified against direct bronze reads; unmapped guard would raise on new vocabulary |
| `strict=False` casts | PASS | 4 casts, all guarded: `100.00+` pre-mapped to `100`; suppression markers arrive NULL from the reader; residual non-numerics would NULL — and none exist (2024 marker arithmetic ties exactly: 68,187 − 17,984 `NA` − 16,113 `TFS` = 34,090 = manifest non-null score count) |
| Dedup keys + tie-break | PASS | Collision guard runs before dedup; 0 duplicate key groups in all 8 bronze files (verified); tie-break is defensive-only |
| Year extraction | PASS | Filename year cross-checked against the single-valued sheet `School Year` column; mismatch raises |
| §4b masking (Step 5b) | PASS | No masks exist; the only value transform (`100.00+` → 100) is documented in the contract and guarded by the [0,100] range check |

## NEEDS_JUDGMENT

### Judgment Call 1: Freshness-override condition (b) fails the raw timestamp test by 12m21s (commit-after-run ordering)
- **Severity if confirmed**: HIGH (if the manifest were genuinely produced by different code than what is on disk, this entire review would be auditing stale artifacts)
- **Suspicion**: The orchestrator's freshness override requires `git log -1 --format=%cI` (transform.py) ≤ the manifest's `generated_at`. Here the last commit (`aadf24f`, 2026-07-17T01:19:19Z) is 12m21s AFTER the manifest run (2026-07-17T01:06:58Z), so the mechanical test fails even though the override was expected to clear.
- **Evidence available**: (i) `git status --porcelain` for transform.py is empty — disk == HEAD. (ii) `git show aadf24f -- src/etl/education/georgiainsights/ccrpi_progress/transform.py` changes exactly one line: `+        version="1.1.0",`. (iii) The commit message states the order of operations: "One-line version= minor bump in each touched transform …, then re-ran all 43 transforms (self-validating). … gold parquet is byte-identical (check_approved_topics.py: 71 topics + 4 dimension baselines match)". (iv) The on-disk contract carries `version: 1.1.0` — only producible by the bumped code, so the 01:06:58Z run used exactly the code later committed at 01:19:19Z. (v) `_validation.json` passed with timestamp ≥ manifest `generated_at`. (vi) The transform's mtime (2026-07-18T17:12:06Z) matches the orchestrator-documented bulk working-tree refresh timestamp to the second.
- **Why uncertain**: The override's three-condition test is mechanical and condition (b) does fail as written; git timestamps alone cannot prove the working tree was not edited between the run (01:06:58Z) and the commit (01:19:19Z) — the proof above is circumstantial (though very strong: the run's own output, the contract's version line, could not exist without the one-line change the commit contains).
- **Location**: Precondition 2 / orchestrator freshness-gate override, condition (b).
- **If confirmed, suggested fix**: No data or transform change is indicated. If the pipeline wants the mechanical gate to pass cleanly on re-review, re-run `uv run python -m src.etl.education.georgiainsights.ccrpi_progress.transform` (deterministic; regenerates manifest + validation with fresh timestamps) — otherwise, treat the override as satisfied per the evidence above and accept this review.

## Notes

- schema_hash: `b319ac004bb30ea44d0fa6225397ebe585293af5eae3d8abaa5afd7e09d645e8` (contract version 1.1.0).
- Validation summary: 21 pass / 0 fail / 0 warning; 20 contract quality checks pass; FKs resolve (242 districts, 2,411 schools, 10 demographics); grain uniqueness on `['year', 'district_code', 'school_code', 'demographic', 'grade_cluster', 'indicator']`.
- Read loss: manifest has no `read_loss` section → zero events (Excel whole-sheet reads; raw == parsed by construction); precondition 4 satisfied.
- Freshness verdict (quoted from the override analysis above): STALE (mtime-only false positive from the 2026-07-18 bulk git refresh; override conditions (a) and (c) verified, condition (b) satisfied in substance — Judgment Call 1).
- v1 parity: DIFFERS, explained by the intentional `target` → `indicator_target` rename (commit `38f21e2`); current gold hash `154538fd…` equals the approved baseline in `topic-status.yaml` (no drift).
- Manifest statistics independently reproduce the structure doc's own statistics (e.g. 2024: score non-null 34,090 / mean 82.72 / min 5.56 / max 100; target non-null 1,677 / mean 75.00 / max 90 — doc line 99), a second-source confirmation of the manifest's accuracy.
- Caveat: this review verifies the gold against the bronze files on disk; it does not re-derive GaDOE's published aggregates (feasibility-screened instead, Step 4d).
