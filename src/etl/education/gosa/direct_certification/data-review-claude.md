# Data Review: direct_certification

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

FY2025 refresh review. Value fidelity is clean. An independent re-read of both 2025 bronze files (pandas/xlrd, not `src.utils.readers`) reproduces all 2,554 new gold rows (2,319 school, 234 district, 1 state) with zero rate, numerator, or denominator mismatches, zero missing keys, and zero extra keys. The 25 pre-2025 gold parquet files are byte-identical to the pre-refresh snapshot, and the gold hash without `year=2025` equals the approved baseline `05c8882a…` in `topic-status.yaml`. Contract `version` stays 1.0.0 and `schema_hash` is unchanged. The FY2024-onward DC-M wording matches the GOEWS download-page footnote, and every number the contract cites checks out against gold and bronze. v1 parity: `N/A — no v1 baseline` for the merged topic id (only the two pre-merge predecessor ids are in the baseline).

There are two prose-only Required Fixes, found by reading the publisher's own definition page and its 2024-25 memo. **MEDIUM:** the served `limitations` says the source "gives no reason" for the FY2025 decline, but GOEWS's 2024-25 Direct Certification Memo attributes it mainly to Medicaid disenrollment during post-pandemic eligibility redetermination. **LOW:** the "free school meals" framing is too narrow from FY2024 on, because the Medicaid category certifies students for free *or reduced-price* meals.

## Manifest Verification

**Categorical map table.** The manifest's `categorical_mappings` is `{}`. The gold table has no `demographic` column and no categorical columns; the grain is `year`, `district_code`, `school_code`.

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| (none) | 0 | 0 | 0 | N/A — no categorical columns in this topic |

**Full map review.** There are no recode maps. The value-shaping rules are non-categorical, and each was verified value by value (see Value-Level Spot Checks):
- `SYSTEM_ID` → `district_code` via `zfill(3)`
- `SCHOOL_ID` → `school_code` via `zfill(4)`
- `direct_cert_perc` (0-100) → `direct_cert_rate` (÷100, rounded to 3 decimals)
- `K12_POVERTY_STUDENT_CT` → `num_direct_cert_students`
- `K12_STUDENT_COUNT` → `num_k12_students`
- `SYSTEM_ID == '999'` → state detail, with both geography keys NULL

The 2025 bronze doc lists only `SYSTEM_NAME` / `SCHOOL_NAME` as string columns. Both are dimension attributes. Steps 2a-2d are N/A.

**2e Asian / Pacific Islander conflation (Risk 1)**: `N/A`. Snippet output verbatim:

```
SKIP: no demographic column
```

No era of either family publishes a subgroup breakdown. The 2025 column sets are `FISCAL_YEAR, SYSTEM_ID, SYSTEM_NAME, direct_cert_perc, K12_POVERTY_STUDENT_CT, K12_STUDENT_COUNT` (district) and the same plus `sys_sch, SCHOOL_ID, SCHOOL_NAME` (school).

**2f Demographic mutual exclusivity (Risk 6)**: `N/A — no demographic column`.

**Row-count reconciliation.** The table compares manifest `row_counts.by_year` with the structure doc's per-family counts and the gold parquet row counts by file.

| year | school (doc) | district (doc) | bronze (manifest) | gold (manifest) | gold parquet (schools + districts + states) | filtered | factor | verdict |
|------|-------------|----------------|-------------------|-----------------|---------------------------------------------|----------|--------|---------|
| 2014 | 2,261 | 198 | 2,459 | 2,459 | 2,261 + 198 | 0 | 1.0 | MATCH, unchanged from approved |
| 2015 | 2,254 | 198 | 2,452 | 2,452 | 2,254 + 198 | 0 | 1.0 | MATCH, unchanged |
| 2016 | 2,247 | 203 | 2,450 | 2,450 | 2,247 + 203 | 0 | 1.0 | MATCH, unchanged |
| 2017 | 2,290 | 207 | 2,497 | 2,497 | 2,290 + 207 | 0 | 1.0 | MATCH, unchanged |
| 2018 | 2,297 | 213 | 2,510 | 2,510 | 2,297 + 213 | 0 | 1.0 | MATCH, unchanged |
| 2019 | 2,299 | 214 | 2,513 | 2,513 | 2,299 + 214 | 0 | 1.0 | MATCH, unchanged |
| 2020 | 2,296 | 215 | 2,511 | 2,511 | 2,296 + 215 | 0 | 1.0 | MATCH, unchanged |
| 2021 | 2,302 | 221 | 2,523 | 2,523 | 2,302 + 221 | 0 | 1.0 | MATCH, unchanged |
| 2022 | 2,308 | 223 | 2,531 | 2,531 | 2,308 + 222 + 1 | 0 | 1.0 | MATCH, unchanged |
| 2023 | 2,310 | 227 | 2,537 | 2,537 | 2,310 + 226 + 1 | 0 | 1.0 | MATCH, unchanged |
| 2024 | 2,318 | 235 | 2,553 | 2,553 | 2,318 + 234 + 1 | 0 | 1.0 | MATCH, unchanged |
| **2025** | **2,319** | **235** | **2,554** | **2,554** | **2,319 + 234 + 1** | 0 | 1.0 | **MATCH (new)** |
| total | | | 30,090 | 30,090 | 30,090 | 0 | 1.0 | MATCH |

Assessment:
- **Expansion and filtering.** The expansion factor is 1.0 in every year: no unpivot, no filtering, and dedup removed nothing (`total_filtered = 0`).
- **2025 files.** My independent read gives `district bronze: (235, 6)` and `school bronze: (2319, 9)`, which matches the doc. `FISCAL_YEAR` holds only `['2025']` in both 2025 files.
- **Year coverage.** All 12 expected years are present and `year_gaps: []`.
- **Read loss.** The manifest has no `read_loss` section, which means zero events.
- **Parquet total (3b).** The current gold has 30,090 rows in total, equal to the manifest `total_gold`.

## Column Coverage

| bronze column | doc role | doc gold name | actual gold column | status |
|---------------|----------|---------------|--------------------|--------|
| `SCHOOL_YEAR` (2014) / `FISCAL_YEAR` (2015+) | fact_key | `year` | `year` | MAPPED (2025: single value `2025` in both files; equals filename year) |
| `SYSTEM_ID` | fact_key | `district_code` | `district_code` | MAPPED (2025: 234 codes plus `999` → state; new codes `7820620`, `7830648`, `7830649` present; codes `7820121`, `7820212`, `7830310` absent in 2025 bronze and gold, present in 2024) |
| `SCHOOL_ID` (school) | fact_key | `school_code` | `school_code` | MAPPED (`zfill(4)`; e.g. bronze `288` → `0288`) |
| `SYSTEM_NAME` | dimension_attribute | — | — | CORRECTLY EXCLUDED |
| `SCHOOL_NAME` (school) | dimension_attribute | — | — | CORRECTLY EXCLUDED |
| `direct_cert_perc` | fact_metric | `direct_cert_rate` | `direct_cert_rate` | MAPPED (÷100, round 3) |
| `K12_POVERTY_STUDENT_CT` | fact_metric | `num_direct_cert_students` | `num_direct_cert_students` | MAPPED (FY2020+) |
| `K12_STUDENT_COUNT` | fact_metric | `num_k12_students` | `num_k12_students` | MAPPED (FY2020+) |
| `sys_sch` (school) | not_in_gold | — | — | CORRECTLY EXCLUDED (2025: `sys_sch == SYSTEM_ID+SCHOOL_ID` on every row, 0 exceptions) |

No gold column is fabricated. All six gold columns trace to bronze.

**Rename maps.** The refresh changed the transform only in prose and in the era-id labels. A diff against the pre-refresh `transform.py` shows `era_4_2020_2024_xls_counts` → `era_4_2020_2025_xls_counts` and `era_1_2020_2024_with_counts` → `era_1_2020_2025_with_counts`, applied consistently in the signature dict, the year-column dict, `SCHOOL_ERAS_WITH_COUNTS` and `DISTRICT_ERA_WITH_COUNTS`. No value-handling line changed. The manifest routes both 2025 files to those Era 4 ids.

**Contract prose fidelity** (version / hash / numbers / break wording):
- `version: 1.0.0` before and after; `schema_hash: 335e0faaae4e3eedca087da3c4a83fcc6a87ca2038581d1be65f7d453782ce4b` before and after. Correct: no schema change.
- **DC-M break.** The served `limitations` says "from FY2024 onward the Medicaid DC-M category is included … the GOEWS download page footnotes both 2023-24 and 2024-25 with it". I checked the download page on 2026-10-25. Both the district and school "Directly Certified" lists mark `2024-25*` and `2023-24*`. The footnote says Medicaid income, used to determine free or reduced-price lunch eligibility, was added to the Directly Certified criteria from 2023-24 onward under Georgia's USDA Medicaid Demonstration Project. The rate description ("from FY2024 onward … 2024->2025 is within the same methodology") and the purpose ("(from FY2024)") agree. **Accurate.**
- **Year-bound text.** Every year-bound phrase now reads 2014-2025, 2022-2025, or 2020-2025. The "24 bronze files" count is right.
- **Cited numbers.** All verified; see the Validation Cross-Read table.
- **Wrong claims found.** Two claims are contradicted by the publisher's own documents: Fix 1 ("gives no reason") and Fix 2 ("free school meals"). The bronze doc does not refute either one; it carries the same framing, so the fix should update the bronze doc too.

## Value-Level Spot Checks

**Full 2025 reconciliation.** This is an independent re-read of the bronze `.xls` with pandas/xlrd, `dtype=str`, `keep_default_na=False`. It applies the expected rules and does a full outer join to gold on the natural keys:

```
district rows: bronze(non-999)=234 gold=234 joined=234 mismatches=0
school rows: bronze=2319 gold=2319 joined=2319 mismatches=0
STATE bronze row: [('2025', '999', 'State of Georgia', '47.5', '805571', '1695167')]
STATE gold row: [{'year': 2025, 'district_code': None, 'school_code': None, 'direct_cert_rate': 0.475, 'num_direct_cert_students': 805571, 'num_k12_students': 1695167}]
```

The 2025 bronze has zero non-numeric or blank metric cells in either family. Rate cells are clean one-decimal or integer strings: district `{1 decimal: 211, integer: 24}`, school `{1 decimal: 2082, integer: 237}`.

**4a Extreme-row traces (2025).** Bronze values are quoted from the 2025 `.xls` rows.

| metric / extreme | bronze row (file: 2025) | expected | gold | verdict |
|---|---|---|---|---|
| district rate max 0.903 | district `7830621` "State Specialty Schools II- SLAM Academy of Atlanta": perc `90.3`, num `215`, den `238` | 0.903 / 215 / 238 | `7830621`: 0.903 / 215 / 238 | MATCH |
| district rate min 0.135 (tie) | `773` "City Schools of Decatur": `13.5`, `704`, `5219`; `7820614` "…International Charter School of Atlanta": `13.5`, `114`, `846` | 0.135 / 704 / 5219; 0.135 / 114 / 846 | same | MATCH |
| district num & den max | `667` "Gwinnett County": `39.6`, `71507`, `180694` | 0.396 / 71507 / 180694 | 0.396 / 71507 / 180694 | MATCH |
| district num min 33 (tie) | `7820620` "…Discovery Regional High School": `24.3`, `33`, `136`; `7830649` "…Rocky Creek Charter Academy": `70.2`, `33`, `47` | as published | 0.243/33/136; 0.702/33/47 | MATCH |
| district den min 47 | `7830649`: `70.2`, `33`, `47` | 0.702 / 33 / 47 | 0.702 / 33 / 47 | MATCH |
| school rate max 1.0 (17 rows) | e.g. `604`/`183`: `100`, `6`, `6`; `611`/`307`: `100`, `14`, `14`; `622`/`112`: `100`, `50`, `50` | 1.0 | 1.0 | MATCH (17 rows, as the bronze doc states) |
| school rate min 0.025 | `644`/`288` "Kittredge Magnet School" (DeKalb): `2.5`, `14`, `552` | `644`/`0288` 0.025/14/552 | 0.025 / 14 / 552 | MATCH |
| school num & den max | `7820120`/`120` "Georgia Cyber Academy (Virtual)": `63.3`, `6302`, `9952` | `7820120`/`0120` 0.633/6302/9952 | 0.633 / 6302 / 9952 | MATCH |
| school num & den min 1 | `646`/`205` "Dooly County Prep Academy": `100`, `1`, `1` | `646`/`0205` 1.0/1/1 | 1.0 / 1 / 1 | MATCH |
| largest rate-vs-counts deviation (2025) | `749`/`105` "Warren County Middle School": `91.3`, `146`, `160` (146/160 = 0.9125) | 0.913 | 0.913 (dev 0.0005) | MATCH (half-up rounding in source) |

**4b Ordinary traces: one entity per era, both families.** The entity is Appling County `601` (district) and school `601`/`0103`.

| year (era) | district bronze → gold | school bronze → gold | verdict |
|---|---|---|---|
| 2014 (`SCHOOL_YEAR`, CSV) | `40` → (0.4, NULL, NULL) | `0103`, `30` → (0.3, NULL, NULL) | MATCH |
| 2016 (`FISCAL_YEAR`, CSV) | `41` → 0.41 | `32` → 0.32 | MATCH |
| 2017 (note row, xls) | `43.400000000000006` → 0.434 | `103`, `36.4` → `0103` 0.364 | MATCH |
| 2018 (note row, xls) | `44.2` → 0.442 | `36.1` → 0.361 | MATCH |
| 2020 (counts) | `41.5`, `1386`, `3343` → 0.415/1386/3343 | `31`, `303`, `978` → 0.31/303/978 | MATCH |
| 2024 (counts) | `69`, `2233`, `3238` → 0.69/2233/3238 | `63`, `664`, `1054` → 0.63/664/1054 | MATCH |
| **2025 (counts)** | `63.1`, `2014`, `3194` → 0.631/2014/3194 | `56.6`, `573`, `1013` → 0.566/573/1013 | MATCH |

A second ordinary 2025 school row, Bryan County `615`/`286` (`54.2`, `496`, `915`), maps to `615`/`0286` 0.542/496/915: MATCH.

State rows, bronze → gold:
- 2022: `26.799999237060547`, `454364`, `1693971` → 0.268 / 454364 / 1693971
- 2023: `30.399999618530273`, `517526`, `1702081` → 0.304 / 517526 / 1702081
- 2024: `53.900001525878906`, `916859`, `1699631` → 0.539 / 916859 / 1699631
- **2025: `47.5`, `805571`, `1695167` → 0.475 / 805571 / 1695167**

All MATCH.

Non-standard codes in 2025: `799` "State Schools" (`39.2`, `105`, `268`) and `891` "Department of Juvenile Justice" (`77.6`, `318`, `410`) are present as district rows; there is no `890` row. This matches the contract's code list.

**4c Sentinel year-attribution (Risk 3)**: `N/A`. The transform has no year-in-string parsing. `year` is read from the in-file `FISCAL_YEAR`/`SCHOOL_YEAR`, single-valued per file, and cross-checked against the filename year (raises on mismatch). 2025: `FISCAL_YEAR uniq: ['2025']` in both families.

**4d Aggregate-row reconciliation (Risk 4).** The aggregates come from bronze; nothing is derived.
- **District vs school sums, 2025.** Every district row with counts equals the sums over its school rows exactly: 1,352 of 1,352 district-years for 2020-2025, of which 2025 = 234. Examples: `601` district 2014/3194 equals 5 schools summing to 2014/3194; `667` district 71507/180694 equals 141 schools summing to 71507/180694.
- **State vs district sums, 2025.** State `805571 / 1695167` equals the sum of the 234 district rows, `805571 / 1695167`.
- **Feasibility, all years.** 0 district rates fall outside their schools' [min, max] range, both for 2014-2019 (1,233 district rows, all with schools) and for 2020-2025.
- **Rate averaging.** No `.mean()` on a percentage is used in any aggregation.

**4e Dedup tie-break (Risk 5)**: `N/A`. Each file is one fiscal year, so no year is covered by two eras or files. Dedup removed 0 rows, and the manifest has no `duplicate_rows_deduped` filter event.

**4f Suppression semantics**: `N/A`. There are no suppression markers. The 2025 bronze has 0 non-numeric metric cells in either family. `direct_cert_rate_never_null` passes, and the count NULLs are exactly the 2014-2019 publication boundary.

## Validation Cross-Read

- **`_validation.json`**: `passed: true`, summary `pass 24 / fail 0 / warning 0` (timestamp 2026-10-25T13:47:22Z, after manifest `generated_at` 13:42:24Z; transform mtime 13:42:18Z: FRESH).
  - `contract_parquet_schema` ("All 28 parquet file(s) match the contract"), `contract_quality_sql` ("All 17 contract quality checks pass"), `grain_uniqueness`, and `foreign_keys` all pass.
  - FK resolution, run against the education dimensions rebuilt 2026-10-24: "district_code -> districts: all 247 keys resolve", "school_code -> schools: all 2529 keys resolve".
- **Bronze freshness**: `PASS: all 24 bronze file checksums match; no unanalyzed files`. The 2025 file hashes equal the structure doc's (`33d09d55…` district, `c2d638b5…` school).
- **schema_hash**: `335e0faaae4e3eedca087da3c4a83fcc6a87ca2038581d1be65f7d453782ce4b`, identical to the pre-refresh contract. `version: 1.0.0` is unchanged.
- **Contract-cited numbers**, checked against gold. Each gold value traces to bronze per the spot checks above.

| claim (where) | cited | verified | verdict |
|---|---|---|---|
| statewide rate FY2024 → FY2025 (`limitations`) | 0.539 -> 0.475 | state rows 0.539 / 0.475 (bronze `53.900001525878906` / `47.5`) | CORRECT |
| statewide certified count FY2023 → FY2024 (`limitations`) | 517,526 -> 916,859 | state rows 517526 / 916859 | CORRECT |
| FY2025 rates lower in district and school means (`limitations`) | lower | district mean 0.6285 → 0.5643; school mean 0.5976 → 0.5353 | CORRECT |
| max rate-vs-counts deviation (rate `description`, `direct_cert_rate_matches_counts`) | 0.0005, both families | overall max 0.000500000000000056 (2020-2025, every year/level ≤ 0.0005; 0 rows above); 2025 max 0.0005 | CORRECT |
| district-years reconciled (`district_counts_equal_school_sums`) | 1,352 of 1,352 | 215+221+222+226+234+234 = 1,352 district rows with counts; 1,352 have school rows; 1,352 exact matches | CORRECT |
| 2014-2019 district rate within school range (`limitations`) | every | 1,233/1,233; 0 outside | CORRECT |
| state counts = district sums in all four years (`state_counts_equal_district_sums`) | 2022-2025 | e.g. 2025: 805571/1695167 vs district sums 805571/1695167 | CORRECT |
| special codes (`district_code` description) | 799 2020+, 890 2019 only, 891 2017+, 7991893-5 2014-2019 | 799 [2020..2025]; 890 [2019]; 891 [2017..2025]; 7991893/4/5 [2014..2019]; 7-digit prefixes only 782/783/799 | CORRECT |
| non-contract notes (not served) | 916,859 -> 805,571; 1,699,631 -> 1,695,167; district ~0.63 -> ~0.56; ~0.38 -> ~0.63 | 916859/805571; 1699631/1695167; 0.6285→0.5643; 0.3761→0.6285 | CORRECT |
| "the source gives no reason" for the FY2025 decline (`limitations`) | no reason | GOEWS 2024-25 memo gives one (Medicaid disenrollment) | **WRONG → Fix 1** |
| "directly certified for free school meals" (title, summary, purpose, rate description, short_description) | free meals | GOEWS: Medicaid category covers free or reduced-price eligibility from 2023-24 | **TOO NARROW for FY2024+ → Fix 2** |

- **§4b masking audit (5b)**: no `_null_*` helpers in `transform.py` (grep finds only `check_null_rate_spikes`), the manifest has no `masked_values` section, and the docstring states there are no masks. Every 2025 value is physically possible: rate in [0.025, 1.0], counts ≥ 1, numerator ≤ denominator. PASS.
- **§15b coverage judgment (5c)**: the 17 quality checks cover the real invariants:
  - school → district partition identity
  - state = sum of districts
  - rate ≈ numerator / denominator
  - numerator ≤ denominator, denominator > 0
  - counts absent before 2020 and present from 2020
  - state-row presence (none before 2022, exactly one from 2022)
  - key-shape checks

  All pass with 2025 included. PASS. Optional: the "2014-2019 district rate within its schools' range" sentence in `limitations` is verified (1,233/1,233) but unenforced. It is not a required fix.
- **v1 parity (5d)**, verbatim output:

```
DIFFERS from v1
  v1:  None
  now: 3cf2efb330bc6967c692b823b09fc183755fb48d6e9d45db513c9cdb492ed125
related baseline keys: ['education/gosa/direct_certification_district', 'education/gosa/direct_certification_school']
```

  Verdict: `N/A — no v1 baseline` for `education/gosa/direct_certification`. The baseline holds only the two pre-merge predecessor ids, whose layouts are not hash-comparable to the merged three-level table; it also predates FY2025. The meaningful baseline is the 2026-06-23 approval. The current gold hash *without* `year=2025` is `05c8882aaa831716cdaa70a2405124e8dd7e0c26c6f143eea5a923c9f3ee6d13`, exactly the `approved_gold_sha256` in `topic-status.yaml`, and the pre-refresh snapshot hashes to the same value. The whole hash difference is therefore the 3 added 2025 files.

## Cross-Era Consistency

- **Regression vs pre-refresh gold** (`gold_before/direct_certification`):
  - Row counts per year × detail level are identical for 2014-2024, 25 cells with 0 diffs.
  - File hashes: 25 identical, 0 differing.
  - Value diff on `(year, district_code, school_code, detail)`: 27,536 vs 27,536 rows, 0 only-in-current, 0 only-in-old, 0 value mismatches.
  - 2025 adds 2,319 school + 234 district + 1 state rows.
- **Era boundary for 2025**: both 2025 files match the Era 4 signatures exactly (same column names and order as 2024). No new era, overlap, or dedup.
- **Year-over-year continuity (3d)**, district-row mean rate ratio and district-sum count ratios:
  - 2024/2023 = 1.671 (num ×1.772, den ×0.999). This is the documented DC-M break.
  - 2025/2024 = 0.898 (num ×0.879, den ×0.997). This is the documented FY2025 decline, explained by the publisher as Medicaid disenrollment (Fix 1).
  - No >10× jumps anywhere. The 2024 rise does not revert in 2025, so it is not the cumulative-publication signature. The denominator is flat (1,699,631 → 1,695,167), so the decline is in the numerator, consistent with the memo. The memo's "approximately 110,000 fewer students" matches gold (916,859 − 805,571 = 111,288).
- **Cross-year NULL sweep (3c)**: verbatim output `FLAG num_direct_cert_students: ~100% NULL only in [2014, 2015, 2016, 2017, 2018, 2019]` and the same for `num_k12_students`. This is the documented publication boundary: counts start in FY2020, as stated in `null_meaning` and pinned by `counts_null_before_2020` / `counts_present_2020_onward`. It is not a rename bug. `direct_cert_rate` is 0% NULL in every year, 2025 included.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Only `sys_sch` (redundant; verified equal to `SYSTEM_ID+SCHOOL_ID` on all 2,319 rows of 2025) and name columns (dimension attributes) are dropped. |
| Era routing correctness | PASS | Both 2025 files route to `era_4_2020_2025_xls_counts` / `era_1_2020_2025_with_counts` by column signature; the refresh only relabeled the ids. |
| Filter logic logged + justified | PASS | No filters; `total_filtered = 0`. |
| Normalization map completeness | N/A | No categorical maps. |
| `strict=False` casts | PASS | Rate and count casts use `strict=False`, but the 2025 bronze has 0 non-numeric cells, `direct_cert_rate_never_null` and `counts_present_2020_onward` would catch any NULL from a failed cast, and the independent re-read matches all rows. |
| Dedup keys + tie-break | PASS | Dedup on per-detail natural keys removed 0 rows; collision guard runs first. |
| Year extraction | PASS | In-file year column, single-valued, cross-checked with filename (2025 both families). |
| §4b masks (5b) | PASS | None needed; none present. |
| Contract prose (served) | FLAG | Fix 1 (MEDIUM) and Fix 2 (LOW): prose only; no value impact. |

## Required Fixes

### Fix 1: Served `limitations` says the source gives no reason for the FY2025 decline; GOEWS does give one
- **Severity**: MEDIUM
- **Issue**: The served `limitations` says "FY2025 rates are lower than FY2024 statewide (0.539 -> 0.475) and in the district and school means; the source gives no reason and does not mark it as a methodology change." The second half is right: the definition did not change. The first half is wrong.
  - GOEWS's "2024 - 2025 Direct Certification Memo" is linked from https://goews.georgia.gov/directcert, the page the transform's own notes already cite. Its document URL is https://goews.georgia.gov/document/document/2025-direct-certification-memo/download.
  - The memo's section heading says the 6-point drop from 2023-24 to 2024-25 was "Driven Primarily by Medicaid Eligibility Redetermination". It breaks the drop down by component: the Medicaid component fell about 7 points, while SNAP and the other components moved by about ±0.3 points. It attributes the decline mainly to Medicaid disenrollment as states resumed Medicaid eligibility redeterminations after the pandemic continuous-enrollment period (April 2023 to May 2024). It also says about 110,000 fewer students were directly certified.

  The REST schema, MCP `describe_dataset` and Data Talk serve this text as grounding. A user asking "why did direct certification drop in 2025?" would be told the source gives no reason when the publisher states one.
- **Evidence**:
  - Contract `description.limitations` contains "the source gives no reason and does not mark it as a methodology change".
  - The memo (fetched 2026-10-25, 5 pages) attributes the decline to Medicaid redetermination. Its Table 1 lists the same four DC categories as for 2023-24, which confirms there was no definition change.
  - Gold is consistent with the memo: state numerator 916,859 → 805,571 (−111,288) against a flat denominator of 1,699,631 → 1,695,167.
  - The memo's averages (districts 63.7% → 57.5%, schools 59.6% → 53.2%) differ from gold's means (0.6285 → 0.5643, 0.5976 → 0.5353). Its footnote 3 explains why: state charter schools are reported with schools and residential treatment centers are removed. Keep the contract's gold-based figures; do not copy the memo's averages.
- **Location**: `transform.py` → `_emit_contract_and_readme()` → the `limitations=` string (served). Also, for consistency: the module docstring "Two methodology breaks" bullet and the FY2025 entry in `notes=`, both of which say "the source gives no reason". The same sentence is in `bronze-data-structure.md` (Summary item 2, "The source gives no reason for the FY2025 decline…", and the ETL Considerations bullet "FY2024 → FY2025 decline").
- **Suggested fix**: replace the clause with something like: "FY2025 rates are lower than FY2024 statewide (0.539 -> 0.475; about 111,000 fewer students certified on a nearly flat K-12 base) and in the district and school means. GOEWS's 2024-25 Direct Certification Memo (https://goews.georgia.gov/directcert) attributes the decline mainly to Medicaid disenrollment as Medicaid eligibility redeterminations resumed after the pandemic (April 2023-May 2024); the direct certification definition did not change, so 2024->2025 is within one methodology." This is a prose-only change: it sits outside `schema_hash`, needs no version bump, and leaves gold values unchanged. Re-run the transform to re-emit the contract and update the bronze doc's two sentences to match.

### Fix 2: "Free school meals" framing is too narrow for the FY2024+ Medicaid category
- **Severity**: LOW
- **Issue**: Several served strings define the metric as direct certification for **free** meals:
  - the title "Direct Certification for Free School Meals"
  - the summary "automatically eligible for free school meals"
  - the purpose's first sentence and the `direct_cert_rate` description "directly certified for free school meals"
  - the `short_description` "automatically eligible for free meals (via SNAP/TANF, foster, homeless, migrant, or Medicaid)"

  From FY2024 the Medicaid category certifies students whose household Medicaid income is within the free **or reduced-price** limit. Some FY2024-FY2025 directly certified students are therefore certified for reduced-price meals, not free meals. The purpose already describes the Medicaid criterion correctly ("at or below the free/reduced-price-lunch standard"), but the short_description and the headline sentences contradict it for the Medicaid route.
- **Evidence**:
  - The GOEWS definition page (https://goews.georgia.gov/directcert, headed "2024-2025 Direct Certification Definition") defines the fourth category as Medicaid income not exceeding the free or reduced-price lunch eligibility standards. It says the change increased the number of students Directly Certified for free/reduced-price meals (FRPM).
  - The 2024-25 memo's Table 1 note says the same: Medicaid is used to determine free or reduced-price lunch eligibility from 2023-24.
  - The download-page footnote on 2023-24 and 2024-25 uses the same free-or-reduced wording.
- **Location**: `transform.py` → `_emit_contract_and_readme()`: `title=`, `summary=`, `description=` (first sentence), and the `direct_cert_rate` column's `description` (first sentence) and `short_description`.
- **Suggested fix**: keep "free meals" for the SNAP/TANF/homeless/foster/migrant categories and state that the FY2024+ Medicaid category covers free or reduced-price eligibility. For example, short_description: "Share of K-12 students automatically certified for school meals without an application (via SNAP/TANF, foster, homeless, or migrant status for free meals; from FY2024 also via Medicaid income for free or reduced-price meals), on a 0-1 scale." Consider retitling to "Direct Certification for School Meals". This is prose only, with no version bump. The bronze doc Summary ("automatically eligible for free school meals … Medicaid expansion") could be aligned in the same pass.

## Notes

- **Contract**: `version: 1.0.0` and `schema_hash: 335e0faaae4e3eedca087da3c4a83fcc6a87ca2038581d1be65f7d453782ce4b`, both unchanged from the pre-refresh contract. Expected: the change is an added year with no new column or enum.
- **Validation**: 24 pass / 0 fail / 0 warning. 17/17 contract quality checks pass, and the FKs resolve against the rebuilt dimensions (247 district keys, 2,529 school keys).
- **Environment**: `scripts/check_contracts.py` was not used as evidence. The known local datacontract-cli version issue with apiVersion v3.2.0 is not specific to this topic.
- **Approval baseline**: the pre-2025 gold equals the approved baseline (`05c8882a…`). `/approve-topic` will capture the new gold hash (`3cf2efb3…`) and the new dimension baselines, since the education dimensions were rebuilt on 2026-10-24.
- **Stale bronze-doc sentence (not a data issue)**: the bronze doc's ETL Considerations still says the era ids are `era_4_2020_2024_xls_counts` / `era_1_2020_2024_with_counts` with a "now stale" label. The transform has since relabeled them to `…2020_2025…`, and the manifest shows the new ids. Worth a one-line doc touch-up when Fix 1 edits that file.
- **Not served**: the transform's `notes=` kwarg is accepted but unused (`src/utils/metadata.py`: "unused since the gold README was retired"). The numbers in the notes are correct anyway.
- **Copyright**: publisher wording from the memo and web pages is paraphrased above. The only verbatim external text is the memo heading.
- **Scratch scripts**: `<scratchpad>/dc_scripts/review_claude/` (`regression.py`, `trace_2025.py`, `gold_checks.py`, `era_traces.py`).
