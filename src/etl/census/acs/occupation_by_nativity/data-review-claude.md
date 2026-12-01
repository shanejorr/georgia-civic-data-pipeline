# Data Review: occupation_by_nativity

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: PASS

## Summary

Gold reproduces bronze exactly: an independent re-parse of all 20 `acs5subject_*` JSON
files (plain `json` + polars, no transform code) rebuilt the expected 3,540-row long table
and a NULL-safe full join against gold found **0 value mismatches, 0 expected-only rows and
0 gold-only rows** across every count, margin, share and share-margin. Both categorical
maps are semantically correct (pinned cell ids re-verified by label against the Census
`groups/S0501.json` metadata for vintages 2020 and 2024, independently of the
downloader), the dropped-county counts match the structure doc's null table exactly
(137/139/136/135/135, all-or-nothing NULL, 0 partial rows), and both hierarchy identities
(C01 = C02 + C03, C03 = C04 + C05) hold exactly on every published geography-vintage.
v1 parity: **N/A - no v1 baseline** (census domain predates nothing in
`docs/rebuild/v1-baseline.yaml`). No required fixes and no judgment calls.

## Manifest Verification

### Categorical maps

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `citizenship_status` | 5 | 5 (C01-C05) | 0 | PASS - every entry verified (below) |
| `occupation` | 6 | 6 (056, 061-065) | 0 | PASS - every entry verified (below) |

Neither axis is an in-file value: the categorical IS the S0501 cell id (column block /
row id), so 2a completeness = "every pinned id was observed", which the manifest's
`bronze_values_seen` confirms for all 11 ids. 2c: `gold_values_produced` equals the
contract `enum` for both columns (order aside). 2d: `unmapped_count` = 0 on both.

**`citizenship_status` (S0501 column block -> shared hierarchy, `_nativity.py`)** - labels
quoted from `https://api.census.gov/data/{2020,2024}/acs/acs5/subject/groups/S0501.json`:

| Bronze | Census column header (2024 metadata) | Gold | Correct? |
|--------|--------------------------------------|------|----------|
| `C01` | `Estimate!!Total!!...` | `all` | Yes - the total universe row |
| `C02` | `Estimate!!Native!!...` | `native` | Yes |
| `C03` | `Estimate!!Foreign-born!!...` (2020: `Foreign born`) | `foreign_born` | Yes - hyphen is cosmetic, same column |
| `C04` | `Estimate!!Foreign-born; Naturalized citizen!!...` | `naturalized` | Yes |
| `C05` | `Estimate!!Foreign-born; Not a U.S. citizen!!...` | `noncitizen` | Yes |

The five values form the shared hierarchy (all = native + foreign_born; foreign_born =
naturalized + noncitizen) by design guidance - it deliberately overrides the structure
doc's four-value partition proposal so the axis matches the other nativity topics, and
both identities are authored as exact quality checks. Not a section 5a finding.

**`occupation` (S0501 row id -> occupation group)** - row labels quoted from the same
metadata (all prefixed `Estimate!!Total!!Civilian employed population 16 years and over`):

| Bronze | Census row label suffix | Gold | Correct? |
|--------|-------------------------|------|----------|
| `056` | *(none - the universe row)* | `all` | Yes - the count universe; share served as 1.0 by design |
| `061` | `!!OCCUPATION!!Management, business, science, and arts occupations` | `management_business_science_arts` | Yes |
| `062` | `!!OCCUPATION!!Service occupations` | `service` | Yes |
| `063` | `!!OCCUPATION!!Sales and office occupations` | `sales_office` | Yes |
| `064` | `!!OCCUPATION!!Natural resources, construction, and maintenance occupations` | `natural_resources_construction_maintenance` | Yes |
| `065` | `!!OCCUPATION!!Production, transportation, and material moving occupations` | `production_transportation_material_moving` | Yes |

Adjacent rows are confirmed to be *different* blocks (057 = `CLASS OF WORKER!!Private
wage and salary workers`, 060 = `CLASS OF WORKER!!Unpaid family workers`, 066 =
`INDUSTRY!!Agriculture, ...`), so no off-by-one row could have been pinned. The ids are
identical in the 2020 and 2024 metadata, consistent with the single-era claim.

### Row-count reconciliation

Bronze rows are counted per batch file (2 batches x 159 counties + 2 x 1 state = 320 per
vintage), so the manifest's expansion factor is not directly meaningful; the
`row_flow_by_vintage` note carries the real arithmetic: gold = (published counties + 1
state) x 30 rows (5 statuses x 6 occupations).

| Year | Bronze rows | Counties dropped (all-NULL) | Published counties | Expected gold (n+1) x 30 | Manifest gold | Parquet rows | Structure-doc NULL count |
|------|-------------|-----------------------------|--------------------|--------------------------|---------------|--------------|--------------------------|
| 2020 | 320 | 137 | 22 | 690 | 690 | 660 + 30 | 137 |
| 2021 | 320 | 139 | 20 | 630 | 630 | 600 + 30 | 139 |
| 2022 | 320 | 136 | 23 | 720 | 720 | 690 + 30 | 136 |
| 2023 | 320 | 135 | 24 | 750 | 750 | 720 + 30 | 135 |
| 2024 | 320 | 135 | 24 | 750 | 750 | 720 + 30 | 135 |

3a: every vintage reconciles exactly; `filtered_explicit` (682 total, one reason) equals
the structure doc's null table row for row. All five expected vintages present. 3b: parquet
sum = 3,540 = manifest `total_gold`. My independent re-parse found exactly the same
all-60-cells-NULL geography counts (`{2020: 137, 2021: 139, 2022: 136, 2023: 135, 2024:
135}`) and **0 partially-NULL geographies**, so the drop is all-or-nothing as claimed.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| filename vintage | `year` (Int32) | MAPPED - `FILE_RE` vintage group |
| `state` + `county` | `county_fips` | MAPPED via `_acs.assemble_geography`; NULL on the state row |
| - | `district_code` | Always NULL (level not published/collected) - CORRECT, asserted by `district_code_always_null` |
| - | `tract_geoid` | Always NULL - CORRECT, asserted by `tract_geoid_always_null` |
| column id C01-C05 | `citizenship_status` | MAPPED (structure doc name `nativity`; renamed to the shared axis by design) |
| row id 056/061-065 | `occupation` | MAPPED (structure doc name `occupation_group`) |
| `S0501_C0x_056E` / `M` | `num_civilian_employed` / `_moe` | MAPPED (structure doc `civilian_employed`; renamed to `num_*` for the vocabulary registry) |
| `S0501_C0x_06[1-5]E` / `M` | `pct_of_civilian_employed` / `_moe` | MAPPED, / 100 (structure doc `occupation_share`; `_share` suffix rejected by the registry) |
| `NAME` | - | CORRECTLY EXCLUDED (names live in the counties dimension; used for the batch join only) |
| `state` alone | - | CORRECTLY EXCLUDED (constant "13") |

No gold column is fabricated: `pct_of_civilian_employed = 1.0` / `_moe = NULL` on the
`occupation = 'all'` row is the one constructed value, documented in the column
descriptions, `limitations`, and enforced by `all_row_share_is_one_with_no_margin`.

**Contract prose fidelity** (served `purpose` / `limitations` / `null_semantics` / column
descriptions vs `bronze-data-structure.md`): no contradictions. Year range 2020-2024,
"no annotation sentinel / nothing masked", 0-100 one-decimal source scale converted to
0-1, the per-vintage county counts (22/20/23/24/24) and the "foreign-born population
threshold" explanation all agree with the bronze doc. The threshold claim was
additionally tested against the sibling B05002 gold (`foreign_born_population`,
`population_count`, citizenship_status = foreign_born): across the six probed counties x
five vintages every S0501-published cell has >= 7,059 foreign-born residents and every
NULL cell <= 6,966 (Richmond 2020 7,059 published / 2021 6,771 NULL / 2022 6,938 NULL /
2023 7,227 published; Floyd 2022 7,115 published, other years 6,594-6,966 NULL; Carroll
2023 7,196 and 2024 7,101 published; Newton 2021 6,350 NULL, all other years >= 7,128
published; Bibb max 5,947 never published) - perfect separation, so the served
explanation is correct.

## Value-Level Spot Checks

Every gold value in the table was compared to bronze (full reconciliation, 0 mismatches);
the traces below quote the specific bronze cells behind the extremes and a set of
ordinary entities so the verdicts are auditable.

### 4a Extreme-row traces (bronze -> gold)

| Metric | Row | Bronze file / cell / value | Expected | Gold | Verdict |
|--------|-----|----------------------------|----------|------|---------|
| `num_civilian_employed` MAX | 2024 state, all/all | `acs5subject_2024_states_b1.json` `"Georgia"` `S0501_C01_056E='5213857'`, `_056M='14154'` | 5213857 +/- 14154 | 5213857 +/- 14154 | MATCH |
| `num_civilian_employed` MIN | 2023 Carroll 13045, naturalized | `acs5subject_2023_counties_b1.json` `"Carroll County, Georgia"` `S0501_C04_056E='1328'`, `_056M='366'` | 1328 +/- 366 | 1328 +/- 366 | MATCH |
| `num_civilian_employed_moe` MAX | 2023 state, native | `acs5subject_2023_states_b1.json` `S0501_C02_056E='4371940'`, `_056M='16249'` | 4371940 +/- 16249 | 4371940 +/- 16249 | MATCH |
| `num_civilian_employed_moe` MIN | 2022 Floyd 13115, naturalized | `acs5subject_2022_counties_b1.json` `"Floyd County, Georgia"` `S0501_C04_056E='1358'`, `_056M='314'` | 1358 +/- 314 | 1358 +/- 314 | MATCH |
| `pct_of_civilian_employed` MAX (non-all) | 2023 Forsyth 13117, naturalized, management | `acs5subject_2023_counties_b1.json` `"Forsyth County, Georgia"` `S0501_C04_061E='70.8'`, `_061M='3.1'` | 0.708 +/- 0.031 | 0.708 +/- 0.031 | MATCH |
| `pct_of_civilian_employed` MIN (non-all) | 2020 Clarke 13059, naturalized, natural_resources | `acs5subject_2020_counties_b1.json` `"Clarke County, Georgia"` `S0501_C04_064E='0.6'`, `_064M='1.0'` | 0.006 +/- 0.01 | 0.006 +/- 0.01 | MATCH |
| `pct_of_civilian_employed_moe` MAX | 2022 Newton 13217, noncitizen, service | `acs5subject_2022_counties_b2.json` `"Newton County, Georgia"` `S0501_C05_062E='28.5'`, `_062M='20.2'` (count `_056E='2223'` +/- `'787'`) | 0.285 +/- 0.202 | 0.285 +/- 0.202 | MATCH |
| `pct_of_civilian_employed_moe` MAX (tie) | 2024 Newton 13217, noncitizen, service | `acs5subject_2024_counties_b2.json` `S0501_C05_062E='29.4'`, `_062M='20.2'` | 0.294 +/- 0.202 | 0.294 +/- 0.202 | MATCH |
| `pct_of_civilian_employed_moe` MIN | 2020 state, all, natural_resources | `acs5subject_2020_states_b1.json` `S0501_C01_064E='8.8'`, `_064M='0.1'` | 0.088 +/- 0.001 | 0.088 +/- 0.001 | MATCH |
| `pct_of_civilian_employed` MAX overall | every `occupation='all'` row | *(no bronze share cell)* | 1.0 / NULL by construction | 1.0 / NULL on all 590 `all` rows | MATCH (design) |

The extremes are real, not scale errors: the max share (70.8% of Forsyth's naturalized
workers in management) and the 20.2-pp margin on a 2,223-person noncitizen group are
what a small ACS cell looks like. 10 non-`all` rows carry a share margin larger than the
share (e.g. Clarke 0.6 +/- 1.0) - genuine published values, served as-is. No row has a
count margin larger than its count.

### 4b Ordinary traces (all 5 columns x 6 rows per entity)

| Entity | Bronze (quoted) | Gold | Verdict |
|--------|-----------------|------|---------|
| 2024 Gwinnett 13135 (structure-doc sample) | C01: `056=496754+/-3895`, `061=41.6+/-0.7`, `062=15.5+/-0.5`, `063=19.9+/-0.5`, `064=9.6+/-0.5`, `065=13.3+/-0.6`; C03: `056=178596+/-3951`, `061=32.6+/-1.1`, `064=16.5+/-1.1`; C04: `056=91852+/-2891`; C05: `056=86744+/-2515`, `064=26.2+/-1.8` | all: 496754+/-3895, mgmt 0.416+/-0.007, service 0.155+/-0.005, sales 0.199+/-0.005, natres 0.096+/-0.005, prod 0.133+/-0.006; foreign_born: 178596+/-3951, mgmt 0.326+/-0.011, natres 0.165+/-0.011; naturalized 91852+/-2891; noncitizen 86744+/-2515, natres 0.262+/-0.018 | MATCH (30/30 cells) |
| 2022 Chatham 13051 (99.8 share-sum row) | C02: `056=129456+/-2083`, `061=38.4`, `062=18.9`, `063=21.4`, `064=5.9`, `065=15.2` (sum 99.8) | native: 129456+/-2083, 0.384/0.189/0.214/0.059/0.152 | MATCH; sum 0.998 within 0.003 |
| 2020 Chatham 13051 (100.1 share-sum row) | C02: `061=38.0`, `062=20.5`, `063=21.4`, `064=6.1`, `065=14.1` (sum 100.1); C04: `056=5886+/-1020`, `063=20.1+/-9.3` | native 0.38/0.205/0.214/0.061/0.141; naturalized 5886+/-1020, sales 0.201+/-0.093 | MATCH |
| 2021 DeKalb 13089 | C01: `056=388413+/-3364`, `061=47.3+/-0.8`; C05: `056=40176+/-2105`, `064=19.3+/-2.2`, `065=19.1+/-2.1` | all 388413+/-3364, mgmt 0.473+/-0.008; noncitizen 40176+/-2105, natres 0.193+/-0.022, prod 0.191+/-0.021 | MATCH |
| 2023 Paulding 13223 | C03: `056=8260+/-958`, `061=39.7+/-5.9`; C05: `056=3330+/-607`, `061=43.0+/-11.1` | foreign_born 8260+/-958, mgmt 0.397+/-0.059; noncitizen 3330+/-607, mgmt 0.43+/-0.111 | MATCH |

Rounding is lossless: no bronze share or share-margin string carries more than one
decimal and no count string is non-integer (scan of all 60 cells x 118 published
geography-vintages), so `/ 100` then `round(4)` cannot alter a value.

### 4c Sentinel year-attribution (Risk 3) - N/A

`year` comes only from the filename vintage (`FILE_RE`); the sole year-bearing literal in
transform.py outside prose is the `source_url` (`ACSST5Y2024`). No sentinel strings.

### 4d Aggregate-row reconciliation (Risk 4) - PASS (feasibility screen)

State and county rows both come from bronze (nothing derived). Feasibility: for every
vintage x citizenship_status the state count >= the sum of the published county counts
and >= the largest county (25/25 OK; county-sum / state ratios 0.61-0.90, consistent with
20-24 of 159 counties served, e.g. 2024 foreign_born state 787,518 vs county sum 691,624
= 0.878). The hierarchy identities hold **exactly** on all 118 published
geography-vintages in bronze (0 failures) and on gold (contract checks
`all_equals_native_plus_foreign_born`, `foreign_born_equals_naturalized_plus_noncitizen`
pass). The share partition sums to 99.8-100.1 over all 590 (geography, column) groups in
bronze (min at 2022 Chatham C02; max at 2020 Chatham C02, 2020 Cherokee C04, 2020 Clarke
C01), matching the transform's stated range and inside the contract's 0.003 tolerance.

### 4e Dedup tie-break (Risk 5) - N/A

Single era, one pinned pull per (vintage, level); `assert_no_natural_key_collisions`
proves zero duplicates before `deduplicate_by_levels` (documented no-op).

### 4f Suppression / unpublished geographies - PASS

No suppression markers exist (structure doc sentinel scan: 0; `null_sentinels` recorded no
mask). The unpublished-geography path was traced instead: 2024 Appling 13001 is JSON
`null` in all 60 cells (`distinct cell values: {None}`) -> 0 gold rows; 2021 Richmond 13245
and 2021 Newton 13217 (60/60 NULL) -> 0 gold rows, while 2020 Richmond
(`S0501_C01_056E='83015'`, `C03_056E='3700'`, 0/60 NULL) and 2022 Floyd
(`C01_056E='43616'`, 0/60 NULL) are served. Dropped rows are never served as NULL
metrics (all four metric columns have 0 NULLs except the structural `_moe` on `all` rows).

## Validation Cross-Read

`_validation.json` 2026-09-23T20:26:39Z: **passed = true, 22 pass / 0 fail / 0 warning**;
`contract_parquet_schema` (10/10 files), `contract_quality_sql` (19/19), `grain_uniqueness`
and `foreign_keys` (county_fips: all 25 keys resolve; district/tract: no populated keys)
all pass. Contract `schema_hash`:
`8e84efb0a9c5001855369997371c192add5605ded643f4900e625fd1905faa27`.

**Section 4b masking audit.** One helper, `_null_impossible_values` (negative count/margin,
share or share-margin outside [0, 1]). The manifest has **no `masked_values` section**
(= zero events, consistent with the metric stats: count min 1,328, share range 0.006-1.0,
share-margin 0.001-0.202). Handling is documented in the `pct_of_civilian_employed` and
`num_civilian_employed` descriptions / `null_meaning`, and the range guards are in place
(`unit: count` -> `>= 0`, `unit: proportion` -> `[0, 1]`, both emitted as quality SQL), so a
future mask stays enforceable. `_acs.null_sentinels` also ran with zero hits. PASS.

**Section 15b coverage judgment.** The 13 authored checks cover every real cross-column
invariant: the share partition (tolerance-bounded, pivot-style), the `all`-row structural
fact, share/margin co-null, count/margin never-null, denominator constant across the six
occupation rows, both hierarchy identities (exact), row-shape (6 occupations per status,
5 statuses per geography, 30 state rows per year), and the two always-NULL FKs. Nothing
obvious is missing; the only unauthored relation (count margin < count) is not an
invariant of the source. PASS.

**v1 parity** (`docs/rebuild/v1-baseline.yaml` has no `census/` entries):

```
baseline entry present: False
any census keys in baseline: []
DIFFERS from v1
  v1:  None
  now: 7707f4d465d661183c612e3dd8b7ea4e04956739bb1b6016feaeb70b072fc789
```

Verdict: **N/A - no v1 baseline** (the `DIFFERS` line is the script's rendering of a
missing entry; the current gold sha256 is recorded above for the approval baseline).

## Cross-Era Consistency

- **Overlap years:** none - single era `acs5subject`, one pull per (vintage, level).
- **Cross-year NULL sweep (Risk 2):** no flags. NULL rate is 0.0 in every year for
  `num_civilian_employed`, `num_civilian_employed_moe`, `pct_of_civilian_employed`; exactly
  0.1667 (= 1/6, the `all` row) every year for `pct_of_civilian_employed_moe`. No
  era-localized rename signature.
- **Year-over-year continuity (3d):** state-level counts move smoothly (all: 4.91M ->
  4.98M -> 5.07M -> 5.13M -> 5.21M; foreign_born 684k -> 788k); every state-level share
  moves by <= 1.4 pp between adjacent vintages (e.g. all/management 0.385 -> 0.416,
  noncitizen/natural_resources 0.208 -> 0.219). The largest adjacent-year ratio on any
  state series is 1.40 and the smallest 0.71, both on share *margins* of 0.001-0.005 - no
  >10x jump and no ~2x level shift anywhere.
- **Served county set:** 2020 (22), 2021 (20: drops Newton, Richmond), 2022 (23: adds
  Barrow, Floyd, Newton; still no Richmond), 2023-2024 (24: adds Carroll, Richmond; drops
  Floyd) - each change is explained by the ~7,000 foreign-born publication threshold
  (see Column Coverage), not by a transform defect.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `_acs.require_columns(wide, VARIABLES)` hard-fails on any missing pinned cell; only `NAME`/`state`/`county` are intentionally not carried. |
| Era routing | PASS | Single era; `FILE_RE` rejects any non-`acs5subject_*` name, unsupported level, or duplicate batch. Batches joined 1:1 on `NAME + state (+ county)`, never by position; my re-parse confirmed identical `NAME` across batches for every geography. |
| Filter logic logged + justified | PASS | `drop_unpublished` logs the count + sample names and records one `record_filtered` reason per vintage (682 total); partially-NULL rows hard-fail. |
| Normalization map completeness | PASS | Both maps asserted at import against the downloader's pinned `ROW_LABELS` / `COLUMN_LABELS` and the shared `CITIZENSHIP_STATUS_VALUES`; labels independently re-verified against Census metadata. |
| `strict=False` casts | PASS | Casts are `strict=True` on purpose (all-numeric source verified; JSON `null` -> NULL under either mode); documented in the module docstring. |
| Dedup keys + tie-break | PASS | Keys = geography + `citizenship_status` + `occupation` per level; `sort_col=COUNT` is a documented no-op behind the collision guard. |
| Year extraction | PASS | Filename vintage only; `year_range` from `_acs.VINTAGES` (2020-2024). |
| Section 4b masks (Step 5b) | PASS | Zero masks; recorded-on-hit, documented, range-guarded. |
| `all`-row constructed share | PASS (design) | 1.0 / NULL margin per design guidance; enforced by contract check; the only NULLs in the table. |

## Notes

- Contract `schema_hash`: `8e84efb0a9c5001855369997371c192add5605ded643f4900e625fd1905faa27`;
  current gold sha256 (approve baseline): `7707f4d465d661183c612e3dd8b7ea4e04956739bb1b6016feaeb70b072fc789`.
- Validation: 22 pass / 0 fail / 0 warning; 19 contract quality checks pass.
- Risk hypotheses: 1 (Asian/PI) N/A - no `demographic` column, `NO_NHPI_LABEL_IN_BRONZE`;
  2 (rename) PASS; 3 (sentinel year) N/A; 4 (aggregation) PASS; 5 (dedup) N/A; 6
  (mutual exclusivity) N/A for `demographic`; the `citizenship_status` hierarchy is the
  intended shared axis, documented and check-enforced, not a violation; 7 (semantic map)
  PASS with independent label verification.
- Two optional prose refinements, not defects (the bronze doc does not refute either):
  (i) `limitations` says county margins on the naturalized/noncitizen columns "run to
  several percentage points" - the median is 4.8 pp and p90 8.6 pp, but 5.4% of those
  county rows exceed 10 pp and the max is 20.2 pp (Newton noncitizen service); "several
  percentage points, and above 10 points for the smallest county groups" would describe
  the tail. (ii) The publication cut is evidently a ~7,000 foreign-born-resident threshold
  (perfect separation in the B05002 probe); the prose could say so instead of "large
  enough". Neither changes any served value.
- The `value_coverage` property is absent from the contract - expected, since both
  categoricals carry an `all` total.
- Independent verification used `curl` against `api.census.gov` group metadata (no API
  key); all pinned labels matched in both the 2020 and 2024 vintages.
