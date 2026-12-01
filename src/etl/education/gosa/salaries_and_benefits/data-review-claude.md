# Data Review: salaries_and_benefits

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Refresh review (new year 2025 = school year 2024-25). The new year is exactly faithful to bronze:
all 612 rows and all 4,284 metric cells of `salaries_and_benefits_2025.csv` match gold (0
mismatches, 0 missing keys, 0 extra rows, nothing synthesized), and all 28 parquet files for
2011-2024 are byte-identical to the pre-refresh approved snapshot (their hash equals the approved
baseline `8afcdb7a…`). Every 2025 coverage claim in the contract was re-derived and holds: no
RESA rows, 203 district entities (180 standard + 21 commission + 2 state charters), the 29
missing charters (12 state + 17 commission) match the bronze-doc list, the entity set equals the
sibling `revenues_and_expenditures_2025.csv` District set, and the state row equals the sum of the
180 standard districts to $0.09. The rewritten `resa_rows_present_every_year` SQL is correct
(mutation-tested). **v1 parity: DIFFERS — explained** (v1 → approved differed by the dollar-column
rename, already explained in the prior review; approved → now differs only by the added
`year=2025` partition). One MEDIUM fix: the exact state-rollup identity the served `limitations`
now asserts "(2025 included)" is not pinned by a quality check. One LOW bronze-doc fix. One
judgment call carried forward unchanged from the 2026-09-03 review (the 2021 ~2x year).

## Manifest Verification

Preconditions: transform mtime `2026-10-25T14:14:38Z` < manifest `generated_at`
`2026-10-25T14:16:19Z` < validation `2026-10-25T14:17:38Z` → **FRESH**; `_validation.json`
`passed: true` (22 pass / 0 fail / 0 warning); no `read_loss` section (0 events). Bronze
freshness gate: `PASS: all 15 bronze file checksums match; no unanalyzed files`.

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| detail_level | 3 | `DOE OTHER`, `District`, `State` | 0 | PASS |
| staff_category | 3 | `General Administration`, `School Administration`, `Teachers and Paraprofessionals` | 0 | PASS |

The categorical maps are identical to the pre-refresh manifest (`cat maps equal: True`).
`DOE OTHER` in `bronze_values_seen` comes from the 2023-2024 files; the 2025 file carries only
`DETAIL_LVL_DESC` `District` (609) and `State` (3) (csv-module count of the raw file).

**Full map review — every entry:**

| bronze → gold | correct? |
|---|---|
| `State` → `state` | Yes — the 3 rows with `SCHOOL_DSTRCT_CD='ALL'` (2025: 3 of 3; detail × code-kind table `('State','ALL'): 3`) |
| `District` → `district` | Yes — 2025: 540 rows with 3-digit codes + 69 rows with 7-character charter codes |
| `DOE OTHER` → `district` | Yes — RESA aggregates 850-888, 2023-2024 only (cross-topic convention, unchanged); absent in 2025 |
| `General Administration` → `general_administration` | Yes |
| `School Administration` → `school_administration` | Yes |
| `Teachers and Paraprofessionals` → `teachers_and_paraprofessionals` | Yes |

Contract `staff_category` enum = `gold_values_produced`; `value_coverage` now `2011-2025, rows
3308` each (9,924 / 3). 2e Asian/PI conflation and 2f mutual exclusivity: **N/A — no demographic
column** (validator: "No demographic column (skipped)").

**Row-count reconciliation** (manifest `row_counts`, bronze = gold, 0 filtered, expansion 1.0
every year):

| year | bronze | gold | 3-digit std | RESA | 7-digit | state rows |
|---|---|---|---|---|---|---|
| 2011 | 618 | 618 | 180 | 16 | 9 | 3 |
| 2014 | 630 | 630 | 180 | 16 | 13 | 3 |
| 2018 | 657 | 657 | 179 | 16 | 23 | 3 |
| 2022 | 711 | 711 | 180 | 16 | 40 | 3 |
| 2023 | 723 | 723 | 180 | 16 | 44 | 3 |
| 2024 | 747 | 747 | 180 | 16 | 52 | 3 |
| **2025** | **612** | **612** | **180** | **0** | **23** | **3** |

(Every year 2011-2025 was computed; the table shows a subset. All years: (entities × 3) + 3 =
rows.) Total 9,924 bronze = 9,924 gold = actual parquet rows (DuckDB count over the gold glob).
The 2025 drop (747 → 612) is the documented coverage change, not loss: 45 entities gone =
16 `resa` + 12 `state_charter` + 17 `commission_charter`; **new in 2025 (not in 2024): []**;
every 2025 code is in the districts dimension.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| LONG_SCHOOL_YEAR | year | MAPPED (`2024-25` → 2025, = filename year) |
| SCHOOL_DSTRCT_CD | district_code | MAPPED (`ALL` → NULL; zfill(3); 7-char codes unchanged) |
| SCHOOL_DSTRCT_NM | — | CORRECTLY EXCLUDED (districts dimension) |
| INSTN_NUMBER / INSTN_NAME | — | CORRECTLY EXCLUDED (constant `ALL` / `All Column Values` on all 612 rows) |
| #RPT_NAME | — | CORRECTLY EXCLUDED (constant `Salary_and_Benefits`, 612) |
| DETAIL_LVL_DESC | — (routes detail_level) | CORRECTLY EXCLUDED |
| GRADES_SERVED_DESC | — | CORRECTLY EXCLUDED (one value on all 612 rows in 2025) |
| CATEGORY | staff_category | MAPPED |
| SALARIES / BENEFITS / SALARIES_AND_BENEFITS | salaries / benefits / salaries_and_benefits | MAPPED |
| REV__GF/TITLE/LOTTERY, REV__TOTAL_K_12, EXP__GF/TITLE/LOTTERY, EXP_TOTAL_K_12 | pct_revenue_gf_title_lottery, pct_revenue_total_k12, pct_expense_gf_title_lottery, pct_expense_total_k12 | MAPPED (/100) |
| — | school_code | Structural, always NULL (2025: 0 non-null) |

The 2025 file has the same 16 columns in the same order as 2023-2024 (manifest
`bronze_columns`), so the era-2 rename map and `_require_columns` guard apply unchanged. No
column fabricated. 2025 raw metric cells: 0 non-numeric, 0 comma-grouped; 34-56 leading-dot
values per percent column (`.86`), all cast cleanly.

**Contract prose fidelity (served text vs bronze doc and data)** — every 2025-related assertion
checked; no contradictions:

- `purpose`: "RESA service-agency aggregates through 2023-24", "2010-11 through 2024-25" — true.
- `limitations`: "203 (180 standard districts + 23 single-school charters; 2024: 180 + 52
  charters + 16 RESAs)" — executed: 2025 `standard 180, commission_charter 21, state_charter 2`;
  2024 `standard 180, commission_charter 38, resa 16, state_charter 14`. "29 of 2024's 52
  charters … have no 2025 row" — `gone charters: 29`, list equals the bronze doc's list
  (`True`). "from 2014 onward (2025 included) it equals the sum of traditional 3-digit
  districts only" — max |std_gap| 2014-2025 = 7.5e-10 %. "overshoots the state row by
  0.65-4.67% per staff category in 2014-2024, the year's largest gap 2.6-4.7%, and by
  0.46-1.20% in 2025" — executed: `2014-2024 all_gap range: 0.65 4.669`, `per-year largest gap
  range: 2.585 4.669`, `2025 all_gap range: 0.457 1.197`.
- `district_code` description "present 2011-2024 only, none in 2025" — per-year distinct RESA
  codes `(2024, 16), (2025, 0)`.
- `salaries` / `benefits` negative-row prose — 2025 negative counts all 0, so still exact.
- The four `pct_*` maxima (1.2346 / 1.0413 / 1.2731 / 1.2103, all 2021) — still the global
  maxima; 2025 has 0 values > 1.0 (2025 maxima 0.6381 / 0.5455 / 0.6482 / 0.5938).
- `pct_revenue_total_k12` / `pct_expense_total_k12` "implied base runs ~1.25-1.43x / ~1.28-1.44x
  that ledger in every year" — re-computed with 2025 against the refreshed `k12_revenues` /
  `k12_expenditures` gold (median across district rows): 2025 = 1.272 / 1.305; all 15 years span
  1.249-1.435 / 1.282-1.443. Still true.
- Source/source_url/tags now GOEWS — from the earlier committed `src/etl/education/gosa/__init__.py`
  change; identical form in the already-refreshed `act_scores` and `k12_expenditures` contracts.

## Value-Level Spot Checks

**Full-year trace (2025, independent csv-module parse of the raw file vs gold):**

```
bronze rows (csv module): 612
gold districts rows: 609 states rows: 3
bronze keys missing from gold: 0 []
cell mismatches: 0
states.parquet district_code all NULL: True
districts.parquet district_code no NULL: True
distinct district entities: 203 3-digit: 180 7-digit: 23
```

### 4a Extreme-row traces

Global extremes (all in 2011-2024, byte-identical to the approved gold) — each re-traced to its
bronze cell, all MATCH:

| metric | extreme | bronze | gold |
|---|---|---|---|
| salaries max | 2021 state Teachers | `SALARIES='14132075066.24'` | 14132075066.24 |
| salaries min | 2024 `7830619` Gen Admin | `SALARIES='-2000'` | -2000.0 |
| benefits max | 2021 state Teachers | `BENEFITS='6844371451.55'` | 6844371451.55 |
| benefits min | 2022 `7820212` School Admin | `BENEFITS='-191629.6'` | -191629.6 |
| salaries_and_benefits max | 2021 state Teachers | `'20976446517.79'` | 20976446517.79 |
| pct_revenue_gf_title_lottery max | 2021 `779` Jefferson City Teachers | `'123.46'` | 1.2346 |
| pct_revenue_total_k12 max | 2021 `651` Effingham Teachers | `'104.13'` | 1.0413 |
| pct_expense_gf_title_lottery max | 2021 `658` Forsyth Teachers | `'127.31'` | 1.2731 |
| pct_expense_total_k12 max | 2021 `7830614` Liberty Tech Teachers | `'121.03'` | 1.2103 |
| all minima of S&B / pct | 0.0 rows (2011 charters/RESA) | `'0'` | 0.0 |

2025 extremes — all MATCH:

- Max salaries / benefits / S&B: state Teachers, `salaries_and_benefits_2025.csv:613`
  `"State","ALL",…,"Teachers and Paraprofessionals","8841707273.6","5278221143.2","14119928416.8","51.87","42.18","52.97","42.75"`
  → gold 8841707273.6 / 5278221143.2 / 14119928416.8 / 0.5187 / 0.4218 / 0.5297 / 0.4275.
- Max `pct_revenue_gf_title_lottery` and `pct_expense_gf_title_lottery`: line 175
  `"District","658","Forsyth County",…,"Teachers and Paraprofessionals","302274540.99","172643371.45","474917912.44","63.81","54.52","64.82","51.61"`
  → gold 0.6381 and 0.6482.
- Max `pct_revenue_total_k12`: `7830633` D.E.L.T.A. STEAM Teachers `'54.55'` → 0.5455; max
  `pct_expense_total_k12`: `7830630` Baconton Teachers `'59.38'` → 0.5938.
- Minima: line 551 `"7830633",…,"General Administration","0","0","0","0","0","0","0"` → all 0.0.
  2025 has 8 zero-S&B rows (`7830632`, `7830633`, `7830634`, `7830638`, `7830641`, `7830642`,
  `7830646` General Administration; `7830639` School Administration), exactly the bronze doc's list.

### 4b Ordinary traces

- 2025 standard district `625` Savannah-Chatham, all 3 categories × 7 metrics — MATCH, e.g. line 76
  `"203131378.7","118304773.02","321436151.72","44.64","36.45","49.38","36.46"` → gold
  203131378.7 / 118304773.02 / 321436151.72 / 0.4464 / 0.3645 / 0.4938 / 0.3646.
- 2025 charter `7830632` Atlanta Unbound Academy, all 3 categories × 7 metrics — MATCH (School
  Admin `'200000.16','104474.31','304474.47','8.81','8.37','7.99','7.67'` → 200000.16 / 104474.31 /
  304474.47 / 0.0881 / 0.0837 / 0.0799 / 0.0767).
- 2025 state rows, all 3 categories × 7 metrics — MATCH (including leading-dot cells `'.97'` → 0.0097,
  `'.99'` → 0.0099).
- Era 1 (2011-2022) and 2023-2024: bronze bytes unchanged (checksums pass; 2024 SHA `b56cb6b3…`
  unchanged) and gold byte-identical to the approved, previously-traced gold (28/28 files
  `IDENTICAL`), so the prior review's per-era traces still stand.

### 4c Sentinel year-attribution (Risk 3) — PASS

`year` comes only from `LONG_SCHOOL_YEAR` (one value per file, cross-checked to the filename).
2025: `LONG_SCHOOL_YEAR {'2024-25': 612}` → gold `year values: [2025]`. No year-bearing strings
elsewhere in bronze.

### 4d Aggregate feasibility (Risk 4) — PASS

Aggregates come from bronze (the transform sums nothing). State row vs district rows, all 15
years × 3 categories × 3 dollar columns, max absolute gap against the era rule (2011-2013: all
district rows; 2014+: 3-digit non-RESA districts only): **$0.09** (`overall max:
0.09000015258789062`). 2025 teachers: state 14,119,928,416.80 vs standard-district sum
14,119,928,416.88. No swap or garbling; the 2025 composition is the same rule as 2014-2024 even
though RESAs and 29 charters left the file.

### 4e Dedup tie-break (Risk 5) — N/A

One school year per file, no overlap years; 2025 bronze has no duplicate `(district, category)`
key (trace script asserts uniqueness); `grain_uniqueness` passes.

### 4f Suppression semantics — N/A

No suppression in any year; 2025: `non-numeric metric cells: 0`, all 16 columns 0 nulls; gold
total NULLs per metric 0; `metrics_never_null` passes.

## Validation Cross-Read

- `_validation.json`: `passed: true`, 22 pass / 0 fail / 0 warning; `contract_parquet_schema`
  ("All 30 parquet file(s) match the contract"), `grain_uniqueness`, `contract_quality_sql` ("All
  14 contract quality checks pass") and `foreign_keys` ("district_code -> districts: all 254 keys
  resolve") all pass.
- Contract `version: 1.1.0` (unchanged) and `schema_hash`
  `ffaac60d83b2d20322b3c674737f23db80fbe61eabbf8d3c1b9d39848a5a7629` (unchanged from the
  pre-refresh contract). Structural diff old → new contract: same columns and order, same units
  and property-level checks; only `value_coverage`, `available_years`, `year_range`,
  `example_queries`, prose, source/tags, and the `resa_rows_present_every_year` query changed.
- **Rewritten RESA check** — `… GROUP BY year HAVING COUNT(DISTINCT CASE WHEN district_code IS
  NOT NULL AND LENGTH(district_code) = 3 AND district_code BETWEEN '850' AND '888' THEN
  district_code END) <> CASE WHEN year <= 2024 THEN 16 ELSE 0 END` — correct. Gold per-year
  counts `(2011..2024, 16), (2025, 0)` → 0. Mutation tests: 2025 gains RESA 850 → 1 (caught);
  2024 drops RESA 888 → 1; 2024 drops all RESAs → 1 (the old query returned 0 here — it could
  not see a year with no RESA rows); a 2026 copy of 2024 (16 RESAs) → 1; a 2026 copy of 2025 (no
  RESAs) → 0 (passes, as intended).
- **§4b masking audit** — N/A: no `_null_*` helpers, no `masked_values` manifest section; 2025
  adds no negative and no > 1.0 ratio.
- **§15b coverage** — the authored checks cover the component identity, subset-base ordering,
  structural `school_code` NULL, no-suppression, 3-rows-per-entity, RESA presence, and state-row
  presence. Missing: the exact state-rollup identity (Required Fix 1).
- **v1 parity** — executed verbatim:

```
DIFFERS from v1
  v1:  f4b80fd9feaa46d18f932ee4a076b8385a86c15e861d58a679fd71bbbd3a4621
  now: ba0247a4d7382f70c2782c10cfc9694946fc41bef854dfdf7d0fd32a541d4546
```

  Explained in two steps: (1) v1 → approved `8afcdb7a…` is the dollar-column rename
  (`salaries_dollars` → `salaries`, etc.), explained in the 2026-09-03 review; (2) approved →
  now is only the added 2025 partition: hashing the current gold without `year=2025` gives
  `8afcdb7a66930f4fcc7df7380caf429df7e8c43fdeb2c73fbe4ccf7395eed632`, equal to the pre-refresh
  snapshot hash and to `approved_gold_sha256` in `topic-status.yaml`.

## Cross-Era Consistency

- No overlap years. 2025 is Era 2 by column signature (manifest `era_2`), same headers as 2023-2024.
- Cross-year NULL sweep: `flags: 0` (no column ~100% NULL in any year).
- State-level year-over-year ratios 2024 → 2025 (S&B): general_administration 1.136,
  school_administration 1.095, teachers_and_paraprofessionals 1.091; pct shares 1.03-1.10. No
  scale jump and no 1.5-2x shift (the 2021 ~2x pattern does not recur).
- Entity level, 2025 vs 2024, 180 standard districts × 3 categories: ratio quantiles
  `[0.637, 0.921, 1.051, 1.089, 1.12, 1.243, 2.365]`, 95.9% within 0.8-1.3x. Rows outside 0.5-2x
  are small General/School Administration lines (e.g. `691` Gen Admin 378,828.85 → 813,459.31)
  and small charters; all traced exactly to bronze, so they are source values.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `_require_columns` covers the era-2 percent headers; 2025 has the same 16 columns |
| Era routing | PASS | 2025 → `era_2` (signature `#RPT_NAME`, `DETAIL_LVL_DESC`, `REV__TOTAL_K_12`) |
| Filter logic | PASS | no filters; 0 rows filtered in any year |
| Normalization map completeness | PASS | 2025 values `District`/`State` and the 3 categories all mapped; unmapped 0 |
| `strict=False` casts | PASS | 2025 has 0 non-numeric metric cells; `metrics_never_null` would catch a cast loss |
| Dedup keys + tie-break | N/A | no overlap; collision guard runs before dedup |
| Year extraction | PASS | `2024-25` → 2025, cross-checked to the filename |
| §4b masks (5b) | N/A | none exist; none needed for 2025 |
| Synthesized / carried-forward rows | PASS | gold 2025 keys ⊆ bronze 2025 keys; the 29 charters and 16 RESAs have no 2025 row |

## Required Fixes

### Fix 1: Pin the state-rollup identity that `limitations` asserts with a quality check
- **Severity**: MEDIUM
- **Issue**: The served `limitations` states an exact partition-sum rule — the state row equals the
  sum of all district rows in 2011-2013 and the sum of traditional 3-digit districts only "from
  2014 onward (2025 included)" — and the refresh extended that claim to 2025. No quality check
  enforces it. The 2025 file shows that GOEWS does change the entity set (RESAs and 29 charters
  left); if a future file folds charters into the state row, or a district row is mis-keyed, the
  served rule becomes false with no failing check. The 2026-09-03 review offered this check as
  optional and it was not authored.
- **Evidence**: Executed over all 15 years × 3 categories × 3 dollar columns: max absolute gap
  between the state row and the era-rule district sum = `0.09000015258789062` (2023-2025 Teachers
  only; every other cell 0.0). Candidate SQL below → `0` on current gold; mutation "2025 state row
  +0.7% (charters folded in)" → `3`; mutation "one 2025 district benefits +$5" → `1`.
- **Location**: `_emit_contract_and_readme()` in
  `src/etl/education/gosa/salaries_and_benefits/transform.py`, `quality_checks=`.
- **Suggested fix**: Add a `consistency` check, e.g. `state_rollup_equals_district_sum`, with
  `mustBe: 0`:
  `SELECT COUNT(*) FROM {object} s JOIN (SELECT year, staff_category, SUM(salaries) AS sal,
  SUM(benefits) AS ben, SUM(salaries_and_benefits) AS sb FROM {object} WHERE district_code IS NOT
  NULL AND (year <= 2013 OR (LENGTH(district_code) = 3 AND district_code NOT BETWEEN '850' AND
  '888')) GROUP BY year, staff_category) x ON x.year = s.year AND x.staff_category =
  s.staff_category WHERE s.district_code IS NULL AND (ABS(s.salaries - x.sal) > 1.0 OR
  ABS(s.benefits - x.ben) > 1.0 OR ABS(s.salaries_and_benefits - x.sb) > 1.0)`.
  Quality checks sit outside `schema_hash`, so no version bump; gold bytes do not change.

### Fix 2: Two stale or wrong statements in the bronze structure doc
- **Severity**: LOW
- **Issue**: (a) New in this refresh: the 2024-25 subsection, item 3, says
  "2023-24: 249 entities = 180 + 52 + 16 RESAs, 747 rows". 180 + 52 + 16 = 248; 249 counts the
  state rollup too (747 = 249 × 3). The transform docstring has it right ("203, not 2024's 248").
  (b) Pre-existing: the Gold Schema Classification table still gives the gold names
  `salaries_dollars` / `benefits_dollars` / `salaries_and_benefits_dollars`; gold and the contract
  use `salaries` / `benefits` / `salaries_and_benefits`. Neither is served text, so no answer is
  wrong today, but the doc is the spec the transform and reviewers read.
- **Evidence**: executed 2024 entity counts `standard 180, commission_charter 38, resa 16,
  state_charter 14` (= 248) + 3 state rows; gold columns `['year', 'district_code', 'school_code',
  'staff_category', 'salaries', 'benefits', 'salaries_and_benefits', …]`.
- **Location**: `data/bronze/education/gosa/salaries_and_benefits/bronze-data-structure.md`
  ("2024-25 file" item 3; Gold Schema Classification rows for SALARIES / BENEFITS /
  SALARIES_AND_BENEFITS).
- **Suggested fix**: Change to "248 district entities = 180 + 52 + 16 RESAs, plus the state rollup
  (249 × 3 = 747 rows)", and set the three gold names to `salaries`, `benefits`,
  `salaries_and_benefits`.

## NEEDS_JUDGMENT

### Judgment Call 1: The 2021 ~2x year is still unflagged on the key metric's description (carried forward, not introduced by this refresh)
- **Severity if confirmed**: MEDIUM
- **Suspicion**: Judgment Call 1 of the 2026-09-03 review is unchanged and I found no record of a
  decision. The 2021 file runs ~2x adjacent years on every metric (state Teachers S&B 10.53e9 →
  20.98e9 → 10.89e9); `limitations` and the four `pct_*` descriptions say so, but the
  `salaries`, `benefits` and `salaries_and_benefits` (key metric) descriptions do not. With 2025
  added, a 2011-2025 time series of the key metric still has the 2021 spike in the middle.
- **Evidence available**: 2021 gold is byte-identical to the approved gold; state YoY S&B ratio
  2021 = 1.991-2.022 and 2022 = 0.514-0.563 by category (executed above); 2025 does not repeat it
  (1.091-1.136).
- **Why uncertain**: No 2021 value is provably impossible, so §4b masking does not clearly apply;
  whether to add the caveat to the dollar descriptions (minimum) or mask 2021 (strong) is a product
  decision, and it may already have been made outside the artifacts I can see.
- **Location**: `_emit_contract_and_readme()` in
  `src/etl/education/gosa/salaries_and_benefits/transform.py` — the three dollar column
  declarations.
- **If confirmed, suggested fix**: Add to the three dollar descriptions: "2021 (school year
  2020-21) values run ~2x adjacent years on every metric (likely a two-year-cumulative
  publication); do not compare 2021 across years without that caveat." Prose only, no version
  bump.

## Notes

- Environment: `scripts/check_contracts.py` fails locally for every contract (installed
  datacontract-cli predates apiVersion v3.2.0); not counted.
- `topic-status.yaml` still carries the pre-refresh `approved_gold_sha256` (`8afcdb7a…`); the
  current gold hash is `ba0247a4…`, so `/approve-topic` is needed after this review cycle.
- The `district_code` description calls the 7-digit codes "state-charter codes"; in 2025, 21 of
  the 23 are `commission_charter` in the districts dimension. Bronze names both kinds "State
  Charter Schools…", so this is not a contradiction; a consumer filtering `district_type =
  'state_charter'` would get only 2 of the 23. Pre-existing wording, left as a note.
- Scripts used (read-only; bronze read with `uv run python -I`) are in
  `<scratchpad>/sab_scripts/review/`:
  `trace_2025.py`, `entities.py`, `extremes.py`, `quality_sql.py`, `rollup_check.py`,
  `leading_dot.py`.
