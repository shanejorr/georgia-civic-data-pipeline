# Data Review: employment

**Date**: 2026-09-05
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is byte-for-byte reproducible from bronze: an independent re-derivation of all
15,680 rows straight from the 20 raw ACS JSON files (SDU→district map, sentinel rule,
rate, and the Census ratio-MOE formula including today's zero-radicand fallback and the
>1.0 mask, all re-implemented from scratch) produced **0 mismatches on all 6 metric
columns** (94,080 cell comparisons), and the published aggregates reconcile **exactly**
in every vintage — state = Σ counties = Σ tracts, county = Σ its own tracts (795/795
pairs), and state − Σ districts equals the two dropped SDUs (`00003` Fort Stewart,
`99999` Remainder of Georgia) to the person. Both items the previous review raised are
now landed and verified: the `unemployment_rate_null_iff_no_valid_components` check is
authored and passing, and the single degenerate cell (2021 tract 13121006801, 1 of 1
in the labor force) now ships `unemployment_rate_moe = NULL` instead of `0.0`, recorded
as one of the manifest's 2 masked cells. v1 parity: **N/A — no v1 baseline** (the
baseline has no `census/*` entries). The one Required Fix is a §15b coverage gap, not a
data error: the invariant today's `moe_ratio` change establishes ("no served margin is
ever zero") is authored on the sibling `census/acs/poverty` contract
(`poverty_rate_moe_positive_when_present`) but not on this one, so the fix is
unenforced at rest for this topic.

## Manifest Verification

### Categorical mappings

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| *(none)* | 0 | — | 0 | N/A — `"categorical_mappings": {}` |

The manifest's `categorical_mappings` is an empty object, matching
`bronze-data-structure.md` → "Categorical Columns: None (no breakdown axis)". Gold
carries no `demographic` and no categorical column (validator: `demographics — "No
demographic column (skipped)"`, `categorical_normalization — pass`). Steps 2a–2d have no
map entries to verify.

**2b substitute — the semantic mappings that *do* exist here.** This topic's
bronze→gold semantic decisions are (i) which ACS variable id becomes which gold column
and (ii) the SDU code → `district_code` join. Both verified in full:

| Bronze variable | Gold column | Semantically correct? |
|-----------------|-------------|----------------------|
| `B23025_003E` (In labor force: **Civilian** labor force) | `num_civilian_labor_force` | **YES** — denominator. Contract + limitations say "CIVILIAN labor force (armed forces excluded)", which is `_003`, not `_002` ("In labor force", which includes Armed Forces). `download.py` docstring pins the same reading against `variables.json`. |
| `B23025_003M` | `num_civilian_labor_force_moe` | YES — E/M sibling pair |
| `B23025_005E` (…Civilian labor force: **Unemployed**) | `num_unemployed` | **YES** — numerator. Confirmed empirically: `_005E/_003E` = 282,204 / 5,496,061 = 0.0513 statewide in 2024 (bronze `['Georgia', '5496061', '12815', '282204', '5251', '13']`). If `_005` were the *Employed* cell (`_004`) the rate would be ~0.95; if numerator/denominator were swapped it would be ~19.5. The subset invariant `_005E ≤ _003E` holds on all 15,680 rows (contract check `unemployed_within_labor_force`, pass). |
| `B23025_005M` | `num_unemployed_moe` | YES — E/M sibling pair |
| `school district (unified)` → `district_code` | `district_code` | **YES** — all 180 mapped (SDU, `district_code`) pairs pass a bronze `NAME` vs dimension `district_name` comparison after normalisation (0 mismatches): e.g. `00120 "Atlanta City School District"` → `761 "Atlanta Public Schools"`, `02280 "Fulton County School District"` → `660 "Fulton County"`, `02550 "Gwinnett County School District"` → `667 "Gwinnett County"`, `01140 "Chickamauga City School District"` → `769 "Chickamauga City"`, `05340 "Vidalia City School District"` → `793 "Vidalia City"`. The dimension has exactly 180 `standard` districts, all with a `district_census_id`, so the SDU universe is covered with no silent gaps. |
| `NAME` | *(dropped)* | YES — `dimension_attribute`; names live in the counties / districts / tracts dimensions |
| `state` (alone) | *(dropped)* | YES — constant `"13"` |

**2c / 2d** — N/A (no enum columns; `unmapped_count` has nothing to be nonzero on).

**2e Asian/PI conflation (Risk 1)** — executed:

```
NO_NHPI_LABEL_IN_BRONZE
gold columns: ['year', 'county_fips', 'district_code', 'tract_geoid', 'unemployment_rate', 'unemployment_rate_moe', 'num_unemployed', 'num_unemployed_moe', 'num_civilian_labor_force', 'num_civilian_labor_force_moe']
SKIP: no demographic column
```

Verdict: **N/A**. No `demographic` column, no `asian*` value, no `pct_asian` column.

**2f Demographic mutual exclusivity (Risk 6)** — **N/A**, no demographic axis.

### Row-count reconciliation

| Year | Bronze | Filtered (explicit) | Gold | Expansion | Gold by level (state/county/district/tract) |
|------|--------|---------------------|------|-----------|------------------------------------------|
| 2020 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 |
| 2021 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 |
| 2022 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 |
| 2023 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 |
| 2024 | 3,138 | 2 | 3,136 | 0.99936 | 1 / 159 / 180 / 2,796 |
| **Total** | **15,690** | **10** | **15,680** | | |

Assessment: **PASS**. Bronze per year = 1 + 159 + 182 + 2,796 = 3,138; the only loss is
the 2 SDU rows/year with no standard district, recorded under
`filtered_explicit_by_reason: "SDU codes with no GCD standard district (documented):
['00003', '99999']": 10`. Those rows are, from bronze (2023):
`['Fort Stewart School District, Georgia', '1773', '290', '233', '91', '13', '00003']`
and `['Remainder of Georgia, Georgia', '2092', '337', '178', '83', '13', '99999']`. All
five expected vintages present (`years_processed: 5`, `year_gaps: []`); expansion factor
identical across years. Actual parquet rows = 15,680 = manifest `total_gold` (**3b
MATCH**). Read loss: the manifest carries no `read_loss` section (0 events); my own
scan of the 20 files found 15,690 data rows, 0 JSON nulls, 0 non-numeric cells, and
0 annotation sentinels (≤ −222,222,222) — consistent with the structure doc's "zero
JSON nulls and zero annotation sentinels in ANY file".

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| (filename vintage) | `year` | MAPPED (Int32, from `FILE_RE`) |
| `state` + `county` | `county_fips` | MAPPED (county level only) |
| `school district (unified)` | `district_code` | MAPPED via `sdu_to_district_code` (standard districts only) |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED (tract level only) |
| `B23025_005E` ÷ `B23025_003E` | `unemployment_rate` | MAPPED (derived, key metric, `proportion`) |
| (derived) | `unemployment_rate_moe` | MAPPED (derived via `_acs.moe_ratio`) |
| `B23025_005E` | `num_unemployed` | MAPPED (`metric_component: numerator`) |
| `B23025_005M` | `num_unemployed_moe` | MAPPED |
| `B23025_003E` | `num_civilian_labor_force` | MAPPED (`metric_component: denominator`) |
| `B23025_003M` | `num_civilian_labor_force_moe` | MAPPED |
| `NAME` | — | CORRECTLY EXCLUDED (`dimension_attribute`) |
| `state` (alone) | — | CORRECTLY EXCLUDED (constant `"13"`; consumed into the FKs) |

Every gold column traces to bronze or to an arithmetic derivation of bronze (no
fabrication). Every bronze file's column set matches the manifest's `bronze_columns` for
its level (`require_columns` hard-fails otherwise). Rename maps: there is a single
`select` in `transform_file` (no per-era maps); no typos.

**Contract prose fidelity** — audited `purpose` / `limitations` / `null_semantics` and
every column `description` against `bronze-data-structure.md`: year range 2020–2024
(agrees), proportion on 0–1 (agrees), no suppression observed vs `suppressed_to_null:
true` + sentinel `null_meaning`s (defensive, not contradicted — bronze has no sentinel
so the prose is never exercised), no demographic convention to check, `NAME`/`state`
`not_in_gold` reasons hold, `unemployment_rate` "NULL when the geography has no civilian
labor force" agrees with gold (all 70 NULL-rate rows have `num_civilian_labor_force = 0`,
see below), examples `0.0513` / `282204` / `5496061` are the 2024 state row. **No
contradictions found.**

## Value-Level Spot Checks

Bronze columns are `[NAME, B23025_003E, B23025_003M, B23025_005E, B23025_005M, geo…]`
i.e. `[name, clf, clf_moe, unemployed, unemployed_moe, …]`. Expected rate = unemployed /
clf; expected MOE = √(MOE_u² − p²·MOE_clf²) / clf, addition form when the radicand ≤ 0,
NULL when > 1.

### 4a — Extreme rows (global max / min of every metric)

| Metric / extreme | Bronze (file → row) | Expected | Gold | Verdict |
|------------------|---------------------|----------|------|---------|
| `unemployment_rate` **MAX** = 1.0 | `acs5_2021_tracts_b1.json` → `['Census Tract 68.01, Fulton County, Georgia', '1', '3', '1', '3', '13', '121', '006801']` | p = 1/1 = 1.0; radicand = 3² − 1²·3² = **0** → addition fallback √(9+9)/1 = 4.2426 > 1 → MOE NULL (masked) | rate 1.0, moe NULL, counts 1/3/1/3 | **MATCH** — this is the row changed today (0.0 → NULL); see §5b |
| `unemployment_rate` MIN = 0.0 (first of many) | `acs5_2020_districts_b1.json` → `['Chickamauga City School District, Georgia', '1773', '321', '0', '14', '13', '01140']` | SDU 01140 → `769`; p = 0; MOE = √(196)/1773 = 0.007896 | district 769: rate 0.0, moe 0.007896, counts 0/14/1773/321 | MATCH |
| `unemployment_rate_moe` MAX = 0.6087 | `acs5_2024_tracts_b1.json` → `['Census Tract 106.06; Muscogee County; Georgia', '23', '4', '0', '14', '13', '215', '010606']` | p = 0; MOE = 14/23 = 0.608696 | tract 13215010606: rate 0.0, moe 0.608696 | MATCH (a 23-person labor force; margin honestly wide) |
| `unemployment_rate_moe` MIN = 0.000658 | `acs5_2022_tracts_b1.json` → `['Census Tract 9603.01; Bartow County; Georgia', '1468', '377', '1', '1', '13', '015', '960301']` | p = 0.000681; radicand = 1 − p²·377² = 0.934 → √/1468 = 0.000658 | tract 13015960301: rate 0.000681, moe 0.000658 | MATCH |
| `num_unemployed` MAX = 291,506 / `num_civilian_labor_force` MAX 2020 | `acs5_2020_states_b1.json` → `['Georgia', '5201775', '11822', '291506', '5161', '13']` | p = 0.056040; MOE = 0.000984 | state 2020: 291506 / 5161 / 5201775 / 11822 / 0.056040 / 0.000984 | MATCH |
| `num_unemployed` MIN = 0 | same row as rate MIN (Chickamauga 2020) | — | 0 | MATCH |
| `num_unemployed_moe` MAX = 5,589 and `num_civilian_labor_force_moe` MAX = 15,033 | `acs5_2023_states_b1.json` → `['Georgia', '5407819', '15033', '276950', '5589', '13']` | p = 0.051213; MOE = 0.001024 | state 2023: 276950 / 5589 / 5407819 / 15033 / 0.051213 / 0.001024 | MATCH |
| `num_unemployed_moe` MIN = 1 | same row as moe MIN (Bartow 9603.01, 2022) | — | 1 | MATCH |
| `num_civilian_labor_force` MAX = 5,496,061 | `acs5_2024_states_b1.json` → `['Georgia', '5496061', '12815', '282204', '5251', '13']` | p = 0.051347; radicand 27,140,028 → MOE 0.000948 | state 2024: 282204 / 5251 / 5496061 / 12815 / 0.051347 / 0.000948 | MATCH |
| `num_civilian_labor_force` MIN = 0 | `acs5_2020_tracts_b1.json` → `['Census Tract 9800, Bryan County, Georgia', '0', '14', '0', '14', '13', '029', '980000']` | clf = 0 → rate NULL, MOE NULL (counts kept) | tract 13029980000: 0 / 14 / 0 / 14 / NULL / NULL | MATCH |
| `num_civilian_labor_force_moe` MIN = 3 | same row as rate MAX (Fulton 68.01, 2021) | — | 3 | MATCH |

### 4b — Ordinary traces, one entity per level (single era)

| Level | Bronze (file → row) | Expected | Gold | Verdict |
|-------|---------------------|----------|------|---------|
| county | `acs5_2024_counties_b1.json` → `['Appling County, Georgia', '7892', '522', '248', '144', '13', '001']` | `13001`; p = 248/7892 = 0.031424; radicand 20,466.9 → MOE 0.018128 | 248 / 144 / 7892 / 522 / 0.031424 / 0.018128 | MATCH (matches structure-doc sample) |
| county | `acs5_2022_counties_b1.json` → `['Fulton County, Georgia', '593541', '3523', '31844', '2241', '13', '121']` | `13121`; p = 0.053651; MOE 0.003762 | 31844 / 2241 / 593541 / 3523 / 0.053651 / 0.003762 | MATCH |
| district | `acs5_2023_districts_b1.json` → `['Atlanta City School District, Georgia', '285830', '3343', '16857', '1427', '13', '00120']` | SDU 00120 → `761`; p = 0.058976; MOE 0.004945 | district 761: 16857 / 1427 / 285830 / 3343 / 0.058976 / 0.004945 | MATCH |
| district | `acs5_2023_districts_b1.json` → `['Gwinnett County School District, Georgia', '502630', '3475', '20448', '1746', '13', '02550']` | SDU 02550 → `667`; p = 0.040682; MOE 0.003462 | district 667: 20448 / 1746 / 502630 / 3475 / 0.040682 / 0.003462 | MATCH |
| tract | `acs5_2024_tracts_b1.json` → `['Census Tract 111; Fulton County; Georgia', '1627', '317', '70', '67', '13', '121', '011100']` | `13121011100`; p = 0.043024; MOE 0.040318 | 70 / 67 / 1627 / 317 / 0.043024 / 0.040318 | MATCH (the contract's example GEOID) |
| state | `acs5_2021_states_b1.json` → `['Georgia', '5274596', '13021', '290843', '5368', '13']` and `acs5_2022_states_b1.json` → `['Georgia', '5350069', '11677', '280651', '5177', '13']` | p = 0.055140 / 0.052457 | state 2021: 0.055140, moe 0.001009; 2022: 0.052457, moe 0.000961 | MATCH |

**Full-table check (supersedes sampling).** Re-deriving every gold cell from the raw
JSON with an independent implementation and joining on (year, geography): 15,680
bronze-mapped rows ↔ 15,680 gold rows (0 bronze rows missing from gold, 0 gold rows
without a bronze source); **0 count mismatches, 0 rate mismatches, 0 MOE mismatches**
(tolerance 1e-12). The mapped rows plus the 10 dropped SDU rows account for all 15,690
bronze rows.

### 4c — Sentinel year-attribution (Risk 3)

`grep -nE '20[0-2][0-9]|FY[0-2][0-9]' transform.py` hits only prose (limitations,
descriptions, `example: 2024`, the `source_url`). `year` comes from the filename via
`FILE_RE` (`acs5_(?P<vintage>\d{4})_…`), and the structure doc states "filename vintage
= gold `year`". No year-bearing bronze strings exist (`NAME` carries none). **N/A**.

### 4d — Aggregate-row reconciliation (Risk 4)

The transform derives no aggregate rows (state/county/district/tract rows all come from
their own bronze files), so the feasibility screen applies. Executed, all five vintages:

| Year | State unemp / clf | Σ counties (159) diff | Σ tracts (2,796) diff | Σ districts (180) + dropped SDUs diff |
|------|-------------------|-----------------------|-----------------------|---------------------------------------|
| 2020 | 291,506 / 5,201,775 | 0 / 0 | 0 / 0 | 0 / 0 (dropped 459 / 5,038) |
| 2021 | 290,843 / 5,274,596 | 0 / 0 | 0 / 0 | 0 / 0 (dropped 395 / 4,192) |
| 2022 | 280,651 / 5,350,069 | 0 / 0 | 0 / 0 | 0 / 0 (dropped 395 / 4,240) |
| 2023 | 276,950 / 5,407,819 | 0 / 0 | 0 / 0 | 0 / 0 (dropped 411 / 3,865) |
| 2024 | 282,204 / 5,496,061 | 0 / 0 | 0 / 0 | 0 / 0 (dropped 446 / 3,923) |

County = Σ its own tracts: **795/795 (county, year) pairs match exactly** on both counts.
Verdict: **PASS** — no swaps, garbling, or impossibly-low parents anywhere; the SDU drop
is fully accounted for.

### 4e — Dedup tie-break (Risk 5)

`files_processed` shows a single era (`acs5`) with one file per (vintage, level) — no
year is covered twice. `assert_no_natural_key_collisions` runs before
`deduplicate_by_levels`, and bronze 15,690 − 10 explicit drops = 15,680 gold rows, so
dedup removed nothing. **N/A**.

### 4f — Suppression semantics

Bronze publishes no suppression: the structure doc's full scan and my own scan agree (0
sentinels, 0 nulls in all 20 files), and the manifest records no `null_sentinels` mask.
The defensive path is unexercised, so there is no suppressed cell to trace. The one
NULL-producing rule that *is* exercised is the derived-MOE known-bad mask, traced here:

| Cell | Bronze | Derivation | Gold | Verdict |
|------|--------|-----------|------|---------|
| 2021 tract 13121003700 | `['Census Tract 37, Fulton County, Georgia', '7', '11', '0', '14', '13', '121', '003700']` | p = 0/7 = 0; radicand 196 > 0 → primary 14/7 = **2.0 > 1** → NULL | rate 0.0, moe NULL | MATCH |
| 2021 tract 13121006801 | `['Census Tract 68.01, Fulton County, Georgia', '1', '3', '1', '3', '13', '121', '006801']` | p = 1; radicand **exactly 0** → fallback √18/1 = **4.24 > 1** → NULL | rate 1.0, moe NULL | MATCH |

Exactly these 2 rows have `unemployment_rate IS NOT NULL AND unemployment_rate_moe IS
NULL`, matching the manifest's `masked_values` count of 2 in 2021. The 70 rows with a
NULL rate (14/year, 15 in 2020) all have `num_civilian_labor_force = 0` (and
`num_unemployed = 0`, MOE 14 — the ACS zero-cell floor), and all 70 have a NULL MOE;
they are the 98xxxx/99xxxx uninhabited/water tracts plus a handful of zero-population
tracts (e.g. 13089023115, and 13121006801 itself in 2020: `['Census Tract 68.01, Fulton
County, Georgia', '0', '14', '0', '14', '13', '121', '006801']`).

Radicand census across all 15,680 rows: the fallback (addition) form fires on exactly 4
cells — 2020 tract 13121009407 (radicand −217.7 → MOE 0.017556), 2021 tract 13121006801
(radicand 0 → masked), 2024 tract 13121002802 (−1476.6 → 0.048892), 2024 tract
13135050115 (−26.1 → 0.004021) — and gold matches the fallback on all four. **0 gold
rows carry `unemployment_rate_moe = 0.0`** (the defect the fallback-at-zero change
targets) and 0 rows have a NULL rate with a non-NULL MOE.

## Validation Cross-Read

`_validation.json` (2026-09-05T23:34:33Z): **passed = true, 22 pass / 0 fail / 0
warning**. `contract_parquet_schema` (all 20 files), `contract_quality_sql` (all 11
checks), `grain_uniqueness` (`year, county_fips, district_code, tract_geoid`), and
`foreign_keys` (district_code → districts: 180/180; county_fips → counties: 159/159;
tract_geoid → tracts: 2,796/2,796) all pass; `null_rate_spikes` pass; `geography_nulling`
pass for all four levels.

Contract `schema_hash`: `610c57ed3696dfed469817863de3074db050460914acc58a89261b949b64b7c1`
(`version: 1.0.0`).

**§4b masking audit** — the transform has two `_null_*` helpers:

| Helper | Manifest `masked_values` | Contract description | Range guard | Verdict |
|--------|--------------------------|---------------------|-------------|---------|
| `_acs.null_sentinels` (4 count columns) | no entry — correct, 0 sentinels exist in bronze (independently rescanned: 0 values ≤ −222,222,222) | each `*_moe` count column: `null_meaning: "The source published no margin (annotation sentinel)"`; `null_semantics.suppressed_to_null: true` | `unit: count` → ≥ 0 checks present | PASS |
| `_acs.null_moe_over_one` (`unemployment_rate_moe`) | `{count: 2, reason: "derived proportion MOE exceeds 1.0 (degenerate small-sample cell)", years: [2021]}` — count independently verified (exactly 2 rows, both traced above) | column `null_meaning` names the >1.0 case; `limitations` states "a degenerate small-sample margin above 1.0 is set to NULL" | `unit: proportion` → `unemployment_rate_moe_within_unit_interval` [0,1] present | PASS |

**§15b coverage judgment** — authored checks: `rate_reconciles_with_components`,
`unemployed_within_labor_force`, `unemployment_rate_null_iff_no_valid_components`
(new since the last review; a two-directional `!=` form, stronger than poverty's
one-directional version), `at_most_one_geography_fk_per_row`; plus the six auto-derived
range checks and `non_empty`. These cover the rate arithmetic, the subset invariant, the
rate's co-null rule, and the geography structure. **One obvious invariant is missing**:
the MOE-side rule that a served margin is strictly positive — the exact invariant today's
`moe_ratio` zero-radicand change exists to guarantee, which the sibling `poverty`
contract authors as `poverty_rate_moe_positive_when_present` and the census domain guide
states outright ("so a degenerate cell never serves a 0.0 margin"). Currently it holds
in gold (0 rows with `unemployment_rate_moe = 0.0`) but nothing at rest enforces it →
**Fix 1 (MEDIUM)**. The companion one-directional rule "rate NULL ⇒ MOE NULL" (the
median topics' `moe_null_when_median_null` pattern) also holds (0 violations) and is
cheap to author alongside.

**v1 parity** — executed:

```
baseline entry present: False
DIFFERS from v1
  v1:  None
  now: 943b4a994cffb5585ef8902e23dd0b62caaa119d8ad6f9013ac7e6d5cef3cd11
census keys in baseline: []
```

Verdict: **N/A — no v1 baseline** (`docs/rebuild/v1-baseline.yaml` has no `census/*`
entries; the "DIFFERS" line is the script's output for a missing key, not a real
difference). The topic is `approved: false`, so there is no approved-hash baseline
either; that is expected, not a defect.

## Cross-Era Consistency

- **Overlap years**: none — single era `acs5`, one file per (vintage, level).
- **Era boundaries**: none to check. Year-over-year state-level continuity across all
  four adjacent pairs is smooth (ratios: `unemployment_rate` 0.98 / 0.95 / 0.98 / 1.00;
  `num_unemployed` 1.00 / 0.97 / 0.99 / 1.02; `num_civilian_labor_force` 1.014 / 1.014 /
  1.011 / 1.016; count MOEs 0.85–1.29). No >10x jump, no 1.5–2x shift-and-revert. The
  same monotone drift shows at county / district / tract means (e.g. tract-mean rate
  0.0584 → 0.0537, tract-mean MOE 0.0473 → 0.0454), as expected for 80%-overlapping
  5-year windows.
- **Cross-year NULL sweep (Risk 2)**: executed; printed no `FLAG` and no `INVESTIGATE`
  — every column is populated in every year. Per-year NULL counts: counts 0/0/0/0/0;
  `unemployment_rate` 15/14/14/14/13 (all `clf = 0` cells); `unemployment_rate_moe`
  15/16/14/14/13 (the rate's NULLs plus the 2 masked 2021 cells).

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `NAME`, `state`, `county`, `tract`, `school district (unified)` are consumed into the FKs or intentionally excluded; `harmonize_columns(STANDARD_COLUMNS)` drops nothing bronze-derived that the structure doc classifies as fact. |
| Era routing correctness | PASS | Single era; `FILE_RE` routes every file by `(vintage, level)`, unknown names / levels raise; `require_columns` hard-fails on any missing pinned variable. |
| Filter logic logged + justified | PASS | Only filter is `sdu_to_district_code` (2 rows/year), logged, `manifest.record_filtered` with the SDU list, capped at `MAX_DROPPED_SDUS = 5`, and covered by the shared `SDU_LIMITATIONS` prose. |
| Normalization map completeness | N/A | No categorical axis; the pinned variable table and the SDU map are verified above (180/180). |
| `strict=False` casts | PASS | None — all four count casts are `strict=True` deliberately (bronze verified all-numeric; drift would raise rather than NULL). |
| Dedup keys + tie-break | PASS | `GEO_KEYS_BY_DETAIL` per level, `sort_col="num_civilian_labor_force"`; moot (no duplicates: `assert_no_natural_key_collisions` guard, 15,690 − 10 = 15,680). |
| Year extraction | PASS | Filename regex; structure doc confirms vintage = gold `year`. |
| §4b masks (Step 5b) | PASS | Both helpers recorded/documented/range-guarded (table above). |
| §15b coverage (Step 5c) | FLAG | Positive-MOE invariant unauthored — Fix 1. |

## Required Fixes

### Fix 1: Author the `unemployment_rate_moe_positive_when_present` quality check (the invariant today's `moe_ratio` change establishes is unenforced at rest)
- **Severity**: MEDIUM
- **Issue**: §15b coverage gap. Today's change to `_acs.moe_ratio` (addition fallback at a zero radicand) exists so that no served proportion-MOE is ever exactly `0.0`; the census domain guide states the rule ("so a degenerate cell never serves a 0.0 margin"), and the sibling ACS rate topic `census/acs/poverty` authors it as a contract check. `employment`'s contract has no MOE-side check at all, so a regression in the shared helper (or a future edit that bypasses the fallback) would ship a `0.0` margin here again — as this topic did until today — without any validator failing.
- **Evidence**: Until the regeneration minutes before this review, gold carried 2021 tract 13121006801 with `unemployment_rate = 1.0` and `unemployment_rate_moe = 0.0` (bronze `['Census Tract 68.01, Fulton County, Georgia', '1', '3', '1', '3', '13', '121', '006801']`, radicand `3² − 1²·3² = 0`); the current gold has it NULL (masked) and **0 rows with `unemployment_rate_moe = 0.0`**, so the check passes today. `contracts/census/employment.odcs.yaml` quality names: `rate_reconciles_with_components`, `unemployed_within_labor_force`, `unemployment_rate_null_iff_no_valid_components`, `at_most_one_geography_fk_per_row` — nothing constrains `unemployment_rate_moe` beyond the auto-derived `[0, 1]` range, which admits `0.0`. `contracts/census/poverty.odcs.yaml` line 410: `name: poverty_rate_moe_positive_when_present` — `SELECT COUNT(*) FROM {object} WHERE poverty_rate_moe IS NOT NULL AND poverty_rate_moe <= 0`, `mustBe: 0`.
- **Location**: `QUALITY_CHECKS` list in `src/etl/census/acs/employment/transform.py` (module scope; consumed by `write_data_dictionary(quality_checks=…)` in `main()`).
- **Suggested fix**: Append a check mirroring poverty's — `name: unemployment_rate_moe_positive_when_present`, `dimension: accuracy`, `query: SELECT COUNT(*) FROM {object} WHERE unemployment_rate_moe IS NOT NULL AND unemployment_rate_moe <= 0`, `mustBe: 0`, with a description explaining the zero-radicand fallback + >1.0 mask. Optionally add the one-directional companion `unemployment_rate_moe_null_when_rate_null` (`WHERE unemployment_rate IS NULL AND unemployment_rate_moe IS NOT NULL`, `mustBe: 0`; currently 0 violations) following the median topics' `moe_null_when_median_null`. Re-run the transform to re-emit the contract; both are additive quality entries (no schema change, `version` stays 1.0.0) and both pass on the current gold.

## Notes

- `schema_hash`: `610c57ed3696dfed469817863de3074db050460914acc58a89261b949b64b7c1`; contract `version: 1.0.0`; `available_years: [2020…2024]`, `year_gaps: []`.
- Validation summary: 22 pass / 0 fail / 0 warning; 11 contract quality checks (1 `non_empty`, 6 auto-derived range checks, 4 authored).
- Manifest: `generated_at 2026-09-05T23:34:33Z`; transform mtime 21:23Z and `_acs.py` mtime 23:23Z both precede it (FRESH); no `read_loss`, no `reclassified`; `masked_values` = one event (2 cells, 2021).
- Topic is `approved: false` in `topic-status.yaml` (unserved), so no approved-hash drift baseline exists — expected.
- **Documented extreme (no action)**: 2021 tract 13121006801 ships `unemployment_rate = 1.0` (1 unemployed of a 1-person civilian labor force) with a NULL MOE. It is the source's published estimate, arithmetically correct, and "extreme-but-conceivable" under §4b; the MOE column's `null_meaning` ("degenerate small-sample cell") and the limitations' "tract-level margins can be large" prose cover it. The same tract publishes 0.667 / 0.500 / 0.500 (MOEs 0.497 / 0.390 / 0.433) in 2022–2024 and 0/0 (rate NULL) in 2020 — a near-empty tract, not a data error.
- Observation (not a contradiction, no fix): the shared `SDU_LIMITATIONS` prose names only Fort Stewart as an example of a dropped Census-only district; the other dropped SDU is the `99999` "Remainder of Georgia" pseudo-entry (2,092–3,125 labor force per vintage). "Its few Census-only districts (e.g. …)" covers it; changing the wording is a family-wide `_acs.py` decision, not a topic fix.
- Independent full-table recomputation script inputs: the 20 raw JSON files, `data/gold/education/_dimensions/districts.parquet` (standard districts with `district_census_id`), and the ACS ratio-MOE formula with the ≤ 0 radicand fallback and the > 1 mask. 0 mismatches on 15,680 × 6 cells.
