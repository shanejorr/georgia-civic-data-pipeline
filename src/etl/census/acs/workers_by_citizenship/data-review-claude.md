# Data Review: workers_by_citizenship

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold data is accurate: every one of the 16 bronze-to-gold traces (global max/min
rows of both metrics, one entity per detail level across all five vintages) matched
bronze exactly on all five citizenship cells and their margins, the five-entry
`citizenship_status` map is semantically correct against the Census B08111 labels, and
an independent scan of all 20 bronze files confirms 0 sentinels, 0 non-numeric cells,
0 hierarchy violations, and exact state = sum(159 counties) = sum(2,796 tracts) =
sum(180 districts) + the two dropped SDUs in every vintage. v1 parity: N/A (no v1
baseline entry; the baseline predates the census domain). Two fixes, neither touching
the numbers: the contract's quality list has no district-level nesting check (the only
district-map failure mode the domain guide warns about — a charter receiving its host
SDU's estimates — is unguarded at contract level), and the served `tract_geoid`
example `13135050432` is not a real tract.

## Manifest Verification

**Preconditions**: transform mtime 2026-09-23T19:36:33Z ≤ manifest generated_at
2026-09-23T19:47:10Z ≤ validation timestamp 2026-09-23T19:48:27Z → FRESH.
`_validation.json` `passed: true` (26 pass / 0 fail / 0 warning). `read_loss`,
`masked_values`, `reclassified` sections absent (zero events). Bronze gate:
`check_bronze_freshness.py` → `PASS: all 20 bronze file checksums match; no
unanalyzed files`.

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `citizenship_status` | 5 | 5 (`B08111_001`…`B08111_005`) | 0 | PASS |

**2a Completeness**: the structure doc's "Pinned cells → Census labels" table lists
exactly the five cells 001–005; `bronze_values_seen` contains exactly those five.
No documented value went unencountered.

**2b Correctness — every entry** (bronze label from `download.py::LABEL_BY_CELL`,
run-time verified against each vintage's `groups/B08111.json`):

| Bronze cell | Census label | Gold value | Correct? |
|-------------|--------------|------------|----------|
| `B08111_001` | `Total:` | `all` | Yes — the universe total (workers 16+ at work) |
| `B08111_002` | `Total:!!Native` | `native` | Yes |
| `B08111_003` | `Total:!!Foreign born:` | `foreign_born` | Yes — subtotal of 004+005 |
| `B08111_004` | `Total:!!Foreign born:!!Naturalized U.S. citizen` | `naturalized` | Yes |
| `B08111_005` | `Total:!!Foreign born:!!Not a U.S. citizen` | `noncitizen` | Yes |

The map's value tuple is asserted at import to equal
`_nativity.CITIZENSHIP_STATUS_VALUES` (the shared five-value hierarchy). Serving
`foreign_born` (003) as a fifth value beside its children is the explicit 2026-09-23
instruction and matches `foreign_born_population`; it overrides the structure doc's
four-value proposal and is **not** flagged here.

**2c Contract cross-check**: contract `enum` = {all, native, foreign_born,
naturalized, noncitizen} = manifest `gold_values_produced` = gold distinct values.
PASS. **2d Unmapped**: `unmapped_count: 0`. PASS.

**2e Asian/PI conflation**: N/A — gold has no `demographic` column and no race
metric (script printed `SKIP: no demographic column`).
**2f Demographic mutual exclusivity**: N/A for `demographic` (absent).
`citizenship_status` is hierarchical by design (see above); both identities are
authored as contract quality checks and pass.

### Row-count reconciliation

| Year | Bronze rows | SDU rows dropped | (bronze − dropped) × 5 cells | Gold (manifest) | Gold (parquet) |
|------|-------------|------------------|------------------------------|-----------------|----------------|
| 2020 | 3,138 (1+159+182+2,796) | 2 | 15,680 | 15,680 | 15,680 |
| 2021 | 3,138 | 2 | 15,680 | 15,680 | 15,680 |
| 2022 | 3,138 | 2 | 15,680 | 15,680 | 15,680 |
| 2023 | 3,138 | 2 | 15,680 | 15,680 | 15,680 |
| 2024 | 3,138 | 2 | 15,680 | 15,680 | 15,680 |
| **Total** | 15,690 | 10 | 78,400 | 78,400 | 78,400 |

Expansion factor 4.9968 identical in every year (5 cells per geography, 2 of 3,138
bronze rows dropped). Per-file parquet counts: states 5, counties 795, districts 900
(180 × 5), tracts 13,980 (2,796 × 5) in every year. All five expected vintages present.
`filtered_explicit_by_reason`: `SDU codes with no GCD standard district (documented):
['00003', '99999']` = 10 rows. Assessment: PASS, exact.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| (filename vintage) | `year` | MAPPED (`pl.lit(vintage)` from `FILE_RE`) |
| `state` + `county` | `county_fips` | MAPPED (county level only) |
| `school district (unified)` | `district_code` | MAPPED via `sdu_to_district_code` (180/182) |
| `state` + `county` + `tract` | `tract_geoid` | MAPPED (tract level only) |
| `B08111_00XE` (variable id) | `citizenship_status` | MAPPED (5/5) |
| `B08111_00XE` (value) | `workers_count` | MAPPED (Int64, unit count, key metric) |
| `B08111_00XM` (value) | `workers_count_moe` | MAPPED (Int64, unit count) |
| `NAME` | — | CORRECTLY EXCLUDED (names live in dimensions; used here only for trace cross-checks) |
| `state` (alone) | — | CORRECTLY EXCLUDED (constant `13`) |
| `detail_level` (in-pipeline) | — | CORRECTLY EXCLUDED (drives file split; validator `star_schema_compliance` pass) |

Every gold column traces to bronze; nothing fabricated. Structure-doc gold names
`naturalized_citizen` / `not_a_citizen` are superseded by the shared vocabulary
`naturalized` / `noncitizen` (instructed).

**Contract prose fidelity** (contradictions only): the served `limitations` claims
were checked against bronze — "six [counties] in vintage 2024 report 0 foreign-born
workers with margins of 14-23": bronze 2024 counties with `B08111_003E = 0` are
Charlton (M 23), Clay (14), Glascock (14), Johnson (20), Quitman (14), Randolph (20)
— exactly six, range 14–23. "special-use census tracts (tract numbers 9800/9900)
report 0 workers in total": all 12 tracts numbered 98xxxx/99xxxx have `B08111_001E =
0` in 2020 and 2024. "No annotation sentinel appears in vintages 2020-2024": 0 cells
≤ −222,222,222 across all 20 files. `workers_count_moe.null_meaning` cites
`-555555555` (the Census controlled-estimate MOE code) — correct. No contradiction
found in descriptive prose. The one served value the data refutes is the
`tract_geoid` **example** (Fix 2).

## Value-Level Spot Checks

All traces: bronze cell read directly from the raw JSON (row located by geography
components), expected transform = identity cast to Int64 + relabel, compared to the
gold row(s) for that (year, geography). Each trace covers all five cells, estimate
**and** MOE.

**4a Extreme rows**

| Trace | Bronze (file / NAME) | Bronze E/M per cell | Gold | Verdict |
|-------|----------------------|---------------------|------|---------|
| Global max `workers_count` (5,149,633) | `acs5_2024_states_b1.json` / `Georgia` | all 5149633/15028; native 4387650/15202; foreign_born 761983/9150; naturalized 380769/6752; noncitizen 381214/6391 | identical | MATCH |
| Global max `workers_count_moe` (15,850) | `acs5_2023_states_b1.json` / `Georgia`, native | 4335249/15850 | 4335249/15850 | MATCH |
| Global min `workers_count_moe` (1; 2 rows) | `acs5_2023_tracts_b1.json` / `Census Tract 9501; Laurens County` (13175950100) | all 1180/270; native 1178/270; foreign_born 2/1; naturalized 0/14; noncitizen 2/1 | identical | MATCH |
| Global min `workers_count` (0; 6,800 rows) — county case | `acs5_2024_counties_b1.json` / `Quitman County` (13239) | all 541/131; native 541/131; foreign_born 0/14; naturalized 0/14; noncitizen 0/14 | identical | MATCH |
| Global min `workers_count` (0) — tract total case | `acs5_2020_tracts_b1.json` / `Census Tract 9800, Bryan County` (13029980000) | all five cells 0/14 | identical | MATCH |
| Max county | `acs5_2024_counties_b1.json` / `Fulton County` (13121) | all 566583/4385; native 464583/5232; foreign_born 102000/3011; naturalized 54270/2340; noncitizen 47730/2176 | identical | MATCH |
| Max foreign-born county (doc sample) | `acs5_2024_counties_b1.json` / `Gwinnett County` (13135) | all 474684/4477; native 309414/4507; foreign_born 165270/4097; naturalized 87359/2896; noncitizen 77911/2384 | identical | MATCH |

Bronze-wide zero census: 6,800 zero estimates across all 20 files = exactly the 6,800
gold rows with `workers_count = 0`; 0 zero-MOE cells anywhere (consistent with "no
controlled estimates").

**4b Ordinary traces (one per level, spread over vintages)**

| Trace | Bronze NAME | Bronze E/M (all / native / foreign_born / naturalized / noncitizen) | Verdict |
|-------|-------------|---------------------------------------------------------------------|---------|
| state 2020 | `Georgia` | 4852255/11818; 4186492/14124; 665763/8225; 313467/5808; 352296/7014 | MATCH |
| state 2022 | `Georgia` | 5010799/12962; 4309023/14133; 701776/6836; 347415/5702; 354361/6040 | MATCH |
| county 13001 2021 | `Appling County, Georgia` | 7300/416; 6657/414; 643/165; 124/95; 519/154 | MATCH |
| county 13139 2023 | `Hall County, Georgia` | 98823/1335; 76900/1474; 21923/1102; 7534/730; 14389/1068 | MATCH |
| district 667 (SDU 02550) 2024 | `Gwinnett County School District, Georgia` | 468636/4551; 305656/4540; 162980/4080; 86649/2891; 76331/2345 | MATCH |
| district 761 (SDU 00120) 2022 | `Atlanta City School District, Georgia` | 257100/3571; 230842/3750; 26258/1645; 12603/1128; 13655/1199 | MATCH |
| district 660 (SDU 02280) 2020 | `Fulton County School District, Georgia` | 305000/4250; 236842/4636; 68158/2848; 33657/2074; 34501/1962 | MATCH |
| tract 13121000100 2020 | `Census Tract 1, Fulton County, Georgia` | 3089/328; 2777/344; 312/138; 186/99; 126/79 | MATCH |
| tract 13001950100 2022 | `Census Tract 9501; Appling County; Georgia` | 1541/311; 1419/311; 122/145; 40/39; 82/117 | MATCH |

**SDU → district_code semantic check** (2024): joining bronze `NAME` to the
dimension's `district_name` through the map, 176/180 names agree after
normalization; the 4 differences are naming variants of the same district
(`Chatham County School District` → Savannah-Chatham County 625; `Decatur City School
District` → City Schools Of Decatur 773; `Spalding County School District` →
Griffin-Spalding County 726; `Upson County School District` → Thomaston-Upson County
745). PASS. The standard-district map is 180 census ids ↔ 180 codes, 1:1.

**4c Sentinel year-attribution** (Risk 3): N/A. Year literals in `transform.py`
occur only in docstrings/prose and the `example`/`year_range` metadata; `year` is
`pl.lit(vintage)` from the filename regex, and no bronze string carries a year.

**4d Aggregate-row reconciliation** (Risk 4): no rows are derived — all four levels
come from bronze. Feasibility screen, gold, every year × status: county sum − state
= 0 and tract sum − state = 0 for all 25 (year, status) pairs. District sum is below
state by exactly the two dropped SDUs: e.g. 2020 `all` kept-180 sum 4,836,799 +
Fort Stewart (00003) 4,776 + Remainder of Georgia (99999) 10,680 = 4,852,255 = state
(EXACT in 2020, 2021, 2022, 2023, 2024). Dropped-SDU shares of the state total are
0.28–0.32% (`all`) and 0.09–0.18% (`noncitizen`). PASS.

**4e Dedup tie-break** (Risk 5): N/A — single era, no overlap years;
`assert_no_natural_key_collisions` ran on the combined frame and raised nothing.

**4f Suppression semantics**: N/A — bronze carries no suppression marker of any
kind (0 non-numeric cells, 0 negative values, 0 sentinels ≤ −222,222,222 over all
156,900 value cells). `_acs.null_sentinels` ran and masked nothing.

**Sibling plausibility**: 2024 state foreign-born workers 761,983 vs
`foreign_born_population` 2024 state foreign-born population 1,222,778 (62%); native
workers 4,387,650 vs native population 9,717,629 (45%). The direction and magnitude
are plausible for a working-age-concentrated immigrant population.

## Validation Cross-Read

`_validation.json`: 26 pass / 0 fail / 0 warning; `contract_parquet_schema` (20/20
files), `contract_quality_sql` (11/11), `grain_uniqueness`, `foreign_keys`
(district_code 180/180, county_fips 159/159, tract_geoid 2,796/2,796),
`geography_nulling` (4 levels), `null_rate_spikes` all pass.
Contract `schema_hash`: `0451f993b73350744803d8ad870e6db416c8164907f33561063e3da92841a437`.

**5b §4b masking audit**: no `_null_*` helper in `transform.py`. The only mask gate
is `_acs.null_sentinels` (records via `manifest.record_masked`); it masked 0 cells,
so the manifest correctly omits `masked_values`. Both metric columns document the
NULL meaning in their contract description / `null_meaning`, and `unit: count`
derives the `>= 0` range guard. PASS. Casts: `cast(pl.Int64, strict=True)` on all ten
variables before reshaping; `harmonize_columns` uses polars' default strict cast. No
`strict=False` anywhere. PASS.

**5c §15b coverage judgment**: authored checks cover both hierarchy identities
(001 = 002 + 003; 003 = 004 + 005), the five-rows-per-geography shape with one
non-NULL total, MOE co-null, county → state additivity, tract → state additivity, and
one-FK-per-row. **Gap**: nothing constrains district rows relative to the state. The
county and tract checks cannot see a district-map error, and the domain guide's named
failure mode (a charter receiving its host SDU's estimates, or a duplicated/mis-joined
SDU) would inflate the district sum without failing any contract check; only the
transform-internal uniqueness assertion guards it, and that does not run in the
nightly `check_contracts.py --s3-test`. See Fix 1.

**5d v1 parity**: N/A — `docs/rebuild/v1-baseline.yaml` has no entry for
`census/acs/workers_by_citizenship` (script output: `baseline has entry: False` /
`DIFFERS from v1  v1: None  now: 31ce8986…5478`). Expected: the baseline predates the
census domain.

## Cross-Era Consistency

Single era (`acs5`, vintages 2020–2024); no overlap years; identical 13/14/12/15-column
headers per level in every vintage (manifest `bronze_columns`). Cross-year NULL sweep:
`citizenship_status`, `workers_count`, `workers_count_moe` have 0 NULLs in every year
(no Risk 2 signature). Year-over-year state-level continuity, `workers_count` ratios:
`all` 1.015/1.017/1.012/1.015; `foreign_born` 1.027/1.027/1.050/1.035; `native`
1.014/1.015/1.006/1.012; `naturalized` 1.056/1.049/1.057/1.037; `noncitizen`
1.000/1.006/1.042/1.032 — smooth, no >10x jump and no revert-next-year level shift.
State MOEs stay in 4,949–15,850 across all years. PASS.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Only `NAME`, `state`, `county`, `tract`, `school district (unified)`, `_variable`, `detail_level` are dropped — each documented as excluded; `require_columns` hard-fails a missing pinned variable. |
| Era routing | N/A | Single era; `FILE_RE` rejects unknown names, unknown levels raise, a second batch per (vintage, level) raises. |
| Filter logic logged + justified | PASS | Only filter is the SDU drop: `manifest.record_filtered` (10 rows, reason names `['00003', '99999']`), cap 5, documented in limitations. |
| Normalization map completeness | PASS | 5/5 cells vs structure doc; asserted equal to `LABEL_BY_CELL` keys and to the shared vocabulary. |
| `strict=False` casts | PASS | None; `strict=True` explicit on all ten variables. |
| Dedup keys + tie-break | PASS (moot) | `assert_no_natural_key_collisions` before `deduplicate_by_levels` (partitioned by `detail_level`, keys = geography + `citizenship_status`, `sort_col=workers_count` desc keep-first); 0 collisions. |
| Year extraction | PASS | Filename vintage via regex → `pl.lit(vintage, Int32)`. |
| §4b masking (5b) | PASS | Zero masks; gate present and recorded; descriptions document NULL semantics. |
| Contract quality coverage (5c) | MEDIUM | No district-level nesting check — Fix 1. |
| Served example fabricated | LOW | `tract_geoid` example is not a real tract — Fix 2. |

## Required Fixes

### Fix 1: Author a district-rows-nest-within-state quality check
- **Severity**: MEDIUM
- **Issue**: The contract enforces county → state and tract → state additivity but
  nothing about district rows. A mis-joined SDU map (the domain guide's named hazard:
  a charter or a second code receiving a host SDU's estimates, or a duplicated SDU
  row) would inflate the district sum past the state total, and a silently dropped
  standard district (the drop cap tolerates up to 5) would shrink it — neither fails
  any contract check today, and the transform-internal uniqueness assertion does not
  run in the nightly R2 conformance test.
- **Evidence**: Gold 2020–2024, every `citizenship_status`: `state − Σ district` =
  15,456 / 14,357 / 14,119 / 14,433 / 14,132 for `all` (0.28–0.32% of state), which
  equals exactly the two dropped SDUs' bronze values (2020: Fort Stewart `B08111_001E`
  = 4,776 + Remainder of Georgia = 10,680). The invariant `Σ district < state` and
  `state − Σ district < 1% of state` holds with wide margin in all 25 (year, status)
  groups, so it is enforceable with no tolerance tuning.
- **Location**: `QUALITY_CHECKS` in `src/etl/census/acs/workers_by_citizenship/transform.py`
- **Suggested fix**: Add a `district_rows_nest_within_state` check (dimension
  `consistency`, `mustBe: 0`) that, per `year, citizenship_status`, computes
  `state_total` (all three FKs NULL) and `district_sum` (rows with `district_code IS
  NOT NULL`) and counts groups where `district_sum > state_total OR (state_total −
  district_sum) > 0.01 * state_total` (NULL-guarded like the county check). Note in
  the description that the gap is the two documented Census-only SDUs (Fort Stewart
  00003, Remainder of Georgia 99999). Re-run the transform; no `version` bump (quality
  checks are outside `schema_hash`).

### Fix 2: Replace the fabricated `tract_geoid` contract example
- **Severity**: LOW
- **Issue**: The served `tract_geoid` example `13135050432` (Gwinnett "Census Tract
  504.32") does not exist in bronze, gold, or the tracts dimension. `examples` are
  served by the REST schema endpoint and MCP `describe_dataset` as grounding; a
  consumer that queries the example key gets an empty result.
- **Evidence**: gold rows with `tract_geoid = '13135050432'`: 0; tracts dimension
  rows: 0 (of 2,796); bronze 2024 Gwinnett tracts numbered 0504xx include `050430`
  (`Census Tract 504.30`) and `050433` (`Census Tract 504.33`) but no `050432`. The
  `county_fips` example `13135` and `district_code` example `667` both resolve.
- **Location**: `_contract_columns()` → `tract_geoid` → `"example"` in
  `src/etl/census/acs/workers_by_citizenship/transform.py`
- **Suggested fix**: Use a real served tract, e.g. `13135050433` (Gwinnett Census
  Tract 504.33, present in all five vintages), and re-run the transform so the
  contract re-emits. Examples sit outside `schema_hash`; no `version` bump.

## Notes

- Contract `schema_hash`: `0451f993b73350744803d8ad870e6db416c8164907f33561063e3da92841a437`;
  validation 26 pass / 0 fail / 0 warning; 11 contract quality checks (4 auto-derived
  + 7 authored) all pass.
- The five-value `citizenship_status` hierarchy (with `foreign_born` served beside
  `naturalized` + `noncitizen`) is the 2026-09-23 instruction and matches the shared
  `_nativity.py` vocabulary and `foreign_born_population`; the structure doc's
  four-value partition proposal (`naturalized_citizen` / `not_a_citizen`) is
  superseded and its "Categorical" / "Gold Schema Classification" rows are now stale
  relative to gold. Not a data defect; noted so the doc can be brought in line if
  desired.
- Zero-total tracts beyond the 9800/9900 special-use tracts exist and are real
  published zeros (MOE 14): 2020 Fulton 68.01, Muscogee 106.06, DeKalb 231.15; 2024
  DeKalb 231.15. The limitations prose names only the special-use tracts, which is
  accurate but not exhaustive — no contradiction, no action required.
- The two MOE = 1 cells (Laurens tract 9501, 2023, `foreign_born` and `noncitizen`
  with estimate 2) are as published; they are below the usual zero-cell margin (14)
  because the estimate is non-zero.
- Six zero-foreign-born counties is a 2024 figure; the count varies by vintage
  (2020: 3, 2021: 3, 2022: 1, 2023: 3, 2024: 6 — Glascock in every vintage). The
  prose correctly scopes the six to vintage 2024.
- No NEEDS_JUDGMENT items: every uncertainty resolved to executed evidence.
