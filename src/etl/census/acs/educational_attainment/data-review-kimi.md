# Data Review: educational_attainment

**Date**: 2026-09-04
**Reviewer**: Kimi (automated data review)
**Status**: PASS

## Summary

Gold faithfully reproduces the ACS B15003 bronze at all four geography levels:
all 12 extreme-row traces and 3 full ordinary traces re-derived from raw bronze
JSON match gold exactly (bucket sums, sqrt-sum-of-squares MOEs, ratio-formula
rate MOEs, sentinel handling), the six-bucket collapse map is semantically
correct against the Census API's own variable labels, and every feasibility
screen ties out exactly (state == sum of 159 counties == sum of 2,796 tracts;
state − sum of 180 districts == the two dropped SDUs' universes, to the person,
in all 5 vintages). v1 parity: N/A — no v1 baseline (the baseline predates the
census domain). Validation is 22 pass / 0 fail / 0 warning; all masks (6
sentinel cells + 1 degenerate MOE) are recorded on the manifest, documented in
the contract, and verified against bronze.

## Manifest Verification

Categorical map table (`attainment_level` — the only categorical; the bronze
"categorical" is the pinned B15003 member-cell list per bucket):

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| attainment_level | 6 | 6 | 0 | PASS |

Full map review — every entry verified semantically against the Census Bureau's
published B15003 variable labels (fetched from
`https://api.census.gov/data/2024/acs/acs5/variables.json`, the same source
`download.py` pins against):

| bronze (member cells) → gold | Census labels of member cells | correct? |
|------------------------------|-------------------------------|----------|
| B15003_002+…+B15003_016 → less_than_hs | "No schooling completed", "Nursery school", "Kindergarten", "1st"–"11th grade", "12th grade, no diploma" | YES — all 15 cells are below-diploma attainment |
| B15003_017+B15003_018 → hs_grad | "Regular high school diploma", "GED or alternative credential" | YES — exactly the two high-school-credential cells |
| B15003_019+B15003_020 → some_college | "Some college, less than 1 year", "Some college, 1 or more years, no degree" | YES — both no-degree cells |
| B15003_021 → associate | "Associate's degree" | YES |
| B15003_022 → bachelors | "Bachelor's degree" | YES |
| B15003_023+B15003_024+B15003_025 → graduate | "Master's degree", "Professional school degree", "Doctorate degree" | YES — all post-baccalaureate |

Mechanical checks: the member-cell sets partition B15003_002–025 contiguously
with no gaps or overlaps (`sorted(cells) == [B15003_002 … B15003_025]`, n=24);
`gold_values_produced` == contract `enum` == `[associate, bachelors, graduate,
hs_grad, less_than_hs, some_college]`; `unmapped_count: 0`; `unmapped_values: []`.

- **2a completeness**: PASS — all 6 bucket cell-sets documented in
  `bronze-data-structure.md` (Eras table) appear in `bronze_values_seen`.
- **2b correctness**: PASS — table above (100% coverage, authoritative labels).
- **2c contract cross-check**: PASS — gold values equal the contract enum.
- **2d unmapped**: PASS — 0.
- **2e Asian/PI conflation**: N/A — gold has no `demographic` column and no
  `pct_asian` column (gold columns: `year, county_fips, district_code,
  tract_geoid, attainment_level, attainment_rate, attainment_rate_moe,
  num_in_attainment_level, num_in_attainment_level_moe, num_adults_25_plus,
  num_adults_25_plus_moe`). Triage rule records N/A.
- **2f mutual exclusivity**: N/A — no demographic column. The six
  `attainment_level` buckets are mutually exclusive by construction and the
  exact-partition invariant is enforced by the passing
  `bucket_counts_sum_to_universe` + `rates_sum_to_one` contract checks; no
  rollup row is served (`has_total: false`).

Row-count reconciliation (manifest `row_counts`):

| year | bronze | gold | filtered | expansion | assessment |
|------|--------|------|----------|-----------|------------|
| 2020 | 3,138 | 18,816 | 0 (+2 explicit) | 5.9962 | PASS |
| 2021 | 3,138 | 18,816 | 0 (+2 explicit) | 5.9962 | PASS |
| 2022 | 3,138 | 18,816 | 0 (+2 explicit) | 5.9962 | PASS |
| 2023 | 3,138 | 18,816 | 0 (+2 explicit) | 5.9962 | PASS |
| 2024 | 3,138 | 18,816 | 0 (+2 explicit) | 5.9962 | PASS |

Bronze 3,138/yr = 159 counties + 182 districts + 1 state + 2,796 tracts,
matching the structure doc's rows-per-level table and every `files_processed`
entry's `bronze_rows` (40 files: 5 vintages × 4 levels × 2 batches — all
processed, single era `acs5`). Gold = 3,138 × 6 buckets − 12 (2 dropped SDUs ×
6 buckets) = 18,816; the factor is identical across years. The 10
`filtered_explicit` events (SDU `00003` + `99999` × 5 years) are the documented
SDU→standard-district drops (see Value-Level Spot Checks). All expected
vintages 2020–2024 present (structure doc + contract `available_years`,
`year_gaps: []`). Parquet row total: 94,080 == manifest `total_gold` (3b PASS).

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| (filename vintage) | year | MAPPED — `FILE_RE` extracts vintage from `acs5_{vintage}_{level}_b{n}.json`; no in-file year column exists (structure doc confirms) |
| state + county | county_fips | MAPPED — 5-digit, county rows only |
| school district (unified) | district_code | MAPPED — SDU→standard-district via dim `district_census_id` (180/180 unique reverse map) |
| state + county + tract | tract_geoid | MAPPED — 11-digit, tract rows only |
| B15003_0XXE member-cell sets | attainment_level | MAPPED — pinned 6-bucket collapse |
| B15003_0XXE / B15003_001E | attainment_rate | MAPPED (derived ratio) |
| B15003_0XXM / B15003_001M | attainment_rate_moe | MAPPED (derived, Census ratio formula) |
| B15003_0XXE | num_in_attainment_level | MAPPED (member-cell sums) |
| B15003_0XXM | num_in_attainment_level_moe | MAPPED (sqrt-sum-of-squares) |
| B15003_001E | num_adults_25_plus | MAPPED (published, repeated per bucket row) |
| B15003_001M | num_adults_25_plus_moe | MAPPED (published; sentinel → NULL) |
| NAME | — | CORRECTLY EXCLUDED (dimension_attribute; names live in dims) |
| state (alone) | — | CORRECTLY EXCLUDED (constant "13") |

Gold has exactly the 11 classified columns — no fabrication; every gold column
traces to bronze or to a documented derivation from bronze. There are no era
rename maps (single pinned schema); `BATCH_JOIN_KEYS` match the bronze geography
headers per level (verified by successful 1:1 batch merges + NAME-equality
assertions on every file loaded during the traces).

**Contract prose fidelity** (contradictions-only audit vs bronze): none found.
`purpose` (vintages 2020–2024, 24 cells → six levels, 90% MOEs), `limitations`
(25+ universe, no `all` row, hs_grad includes GED, MOE approximation prose,
period-estimate/no-differencing rule, 2020 tract boundaries, SDU gap with Fort
Stewart named — confirmed `"Fort Stewart School District, Georgia"` in bronze),
`attainment_level` bucket descriptions (match Census labels), and
`num_adults_25_plus_moe.null_meaning` (`-555555555` confirmed present in
bronze) all agree with the source. The contract examples are real values:
state 2024 universe 7,359,821 and bachelors share 0.2106 match gold/bronze.

## Value-Level Spot Checks

**4a Extreme-row traces** — global max and min of every metric, fully
re-derived from raw bronze JSON (bucket sum, `moe_sum`, `moe_ratio` with
negative-radicand fallback, sentinel rule, >1-MOE nulling). 12/12 MATCH:

| metric | extreme | gold row (year, geography, bucket) | bronze-recomputed | verdict |
|--------|---------|------------------------------------|-------------------|---------|
| attainment_rate | MAX 0.88163 | 2022, tract 13121001901 (Tract 19.01, Fulton), associate | 216/245 = 0.88163 | MATCH |
| attainment_rate | MIN 0.0 | 2020, tract 13001950302 (Tract 9503.02, Appling), bachelors | 0/1234 = 0.0 | MATCH |
| attainment_rate_moe | MAX 0.72383 | 2022, tract 13215000300 (Tract 3, Muscogee), less_than_hs | √(744.32² − (0.3902·242)²)/1020 = 0.72383 | MATCH |
| attainment_rate_moe | MIN 0.000845 | 2021, state, associate | √(5980² − (0.0815·2439)²)/7075856 = 0.000845 | MATCH |
| num_in_attainment_level | MAX 1,958,948 | 2024, state, hs_grad | 1,512,981+445,967 (017E+018E) = 1,958,948 | MATCH |
| num_in_attainment_level | MIN 0 | 2020, tract 13001950302, bachelors | 022E = 0 | MATCH |
| num_in_attainment_level_moe | MAX 17,067.50 | 2020, state, hs_grad | √(017M²+018M²) = 17,067.50 | MATCH |
| num_in_attainment_level_moe | MIN 2.0 | 2020, tract 13121009407 (Tract 94.07, Fulton), associate | 021M = 2 | MATCH |
| num_adults_25_plus | MAX 7,359,821 | 2024, state (all 6 rows) | 001E = 7,359,821 | MATCH |
| num_adults_25_plus | MIN 0 | 2020, tract 13029980000 (Tract 9800, Bryan), all rows | 001E = 0 → rate NULL | MATCH |
| num_adults_25_plus_moe | MAX 2,920 | 2021, district 761 (SDU 00120, Atlanta City SD) | 001M = 2,920 | MATCH |
| num_adults_25_plus_moe | MIN 7 | 2023, county 13071 (Colquitt) | 001M = 7 | MATCH |

**4b Ordinary traces** — one entity per level (single era), all buckets:

- Appling County (13001), 2024: bronze raw cells `002E–025E = [284, 0, 0, 20,
  0, 0, 3, 14, 142, 128, 192, 252, 382, 420, 125, 4727, 723, 1043, 1781, 950,
  760, 504, 93, 53]`, `001E = 12596`, `001M = 206` → gold less_than_hs 1,962 /
  hs_grad 5,450 / some_college 2,824 / associate 950 / bachelors 760 /
  graduate 650, universe 12,596 — all MATCH (also identical to the structure
  doc's quoted sample, rates 0.1558/0.4327/0.2242/0.0754/0.0603/0.0516).
- Atlanta City SD (district 761 / SDU 00120), 2024: bronze sums 23,456 /
  55,616 / 47,964 / 17,766 / 117,869 / 92,314, universe 354,985 — all MATCH.
- Tract 13121011100 (Fulton), 2024: 153 / 397 / 291 / 86 / 716 / 412 — all
  MATCH (contract's example GEOID).

**4c Sentinel year-attribution**: N/A — no year-bearing strings inside bronze
files (structure doc: "No year column inside the files"); `year` comes solely
from the filename via `FILE_RE`. Grep hits for `20[0-2][0-9]` in transform.py
are docstrings, column descriptions, and the source URL only.

**4d Aggregate-row reconciliation** — aggregates COME FROM BRONZE (Census
publishes every level), so the feasibility screen ran instead:

- State == sum of 159 counties **exactly** (ratio 1.0000) for all 30
  year×bucket combinations and for the universe, all 5 vintages.
- State == sum of 2,796 tract universes **exactly** (ratio 1.0, all vintages).
- State − sum of 180 district universes = {2020: 10,266; 2021: 10,085; 2022:
  10,360; 2023: 10,190; 2024: 9,902} == exactly the two dropped SDUs' bronze
  universes (Fort Stewart SD `00003` + Remainder of Georgia `99999`: e.g. 2024
  3,460 + 6,442 = 9,902). The SDU drops fully account for the district-level
  gap — no garbling, no swaps.

**4e Dedup tie-break**: N/A — `files_processed` shows one era (`acs5`) per
(vintage, level); no overlap years. Tie-break documented as moot in
transform.py (pinned pull yields one row per key).

**4f Suppression semantics**:

- Bronze `acs5_2022_counties_b1.json` Clarke County (13/059):
  `B15003_001M = '-555555555'`, `B15003_001E = 73265` → gold: all 6 rows have
  `num_adults_25_plus_moe` NULL and `attainment_rate_moe` NULL, while
  `num_adults_25_plus = 73,265` and all six rates stay non-null (estimate side
  unaffected). PASS.
- Same sentinel on Clarke County School District (SDU 01170 → district_code
  629) in `acs5_2022/2023/2024_districts_b1.json` → identical NULL pattern at
  district level. PASS.
- Degenerate MOE mask (manifest: 1 event, 2023): the unique gold row with NULL
  `attainment_rate_moe` but present components is tract 13215000300 (Tract 3,
  Muscogee) less_than_hs 2023 (rate 0.3931, bucket MOE 982.68, universe 1,137,
  universe MOE 2,786). Recomputed raw ratio MOE = **1.294198 > 1** → NULL is
  the correct known-bad mask. PASS.
- Zero-universe tracts: exactly 12 tracts/yr × 6 rows = the 72 NULL
  `attainment_rate`/`attainment_rate_moe` per year in the manifest stats;
  counts are preserved as real zeros (`zero_is_real: true`). PASS.

## Validation Cross-Read

`_validation.json`: **22 pass / 0 fail / 0 warning** — including
`contract_parquet_schema` ("All 20 parquet file(s) match the contract"),
`contract_quality_sql` ("All 13 contract quality checks pass"),
`grain_uniqueness` (`['year','county_fips','district_code','tract_geoid',
'attainment_level']`), and `foreign_keys` (180 districts / 159 counties /
2,796 tracts all resolve). Zero warnings → no warning work items.

- **schema_hash**: `62385068845d564204537b99f2432acf35010365b1e06af23445d75da994826b`.
- **§4b masking audit**: PASS. Both `_null_*`-style helpers
  (`_acs.null_sentinels`, `_acs.null_moe_over_one`) record on the manifest;
  `null_aggregate_geography` is structural nulling, validator-covered, not a
  §4b mask. Manifest `masked_values` = 6 sentinel events (`B15003_001M`,
  count 1 each: 2022×2, 2023×2, 2024×2 — one county-level + one
  district-level per year) + 1 degenerate-MOE event (2023). Verified against
  bronze: exactly 6 sentinel cells exist (Clarke County ×3, Clarke County SD
  ×3), and the degenerate row recomputes to 1.294 > 1. Every masked column
  carries a contract `null_meaning` documenting the cause, and range guards
  (`proportion` [0,1], `count` ≥ 0 quality checks) keep the masks enforceable.
- **§15b coverage judgment**: PASS. The authored checks cover the topic's real
  invariants: exact bucket partition (`bucket_counts_sum_to_universe`),
  `rates_sum_to_one` (±0.001), `rate_reconciles_with_components` (1e-6),
  `level_count_within_universe`, and the `at_most_one_geography_fk_per_row`
  structural fact, plus the auto-derived range/enum checks. The two structural
  facts not authored as checks — exactly 6 bucket rows per geography and a
  single denominator per geography — were verified empirically: 0 violations
  across all 15,680 geography×year groups.
- **5d v1 parity**: N/A — no v1 baseline. Executed verbatim:
  `baseline entry exists: False` → `N/A — no v1 baseline` (`census/acs/educational_attainment`
  has no entry in `docs/rebuild/v1-baseline.yaml`; the baseline predates the
  census domain).

## Cross-Era Consistency

Single era (pinned API schema per level/batch, 2020–2024); no overlap years,
so no dedup-winner risk. Cross-year NULL sweep (3c): no column is ~100% NULL
in any subset of years, and none is 100% NULL in every year (sweep printed no
FLAG/INVESTIGATE lines). NULL patterns are small and stable across vintages
and fully explained: 72 rate NULLs/yr = 12 zero-universe tracts × 6 buckets;
+12 `*_moe` NULLs/yr in 2022–2024 = 2 Clarke-geography sentinels × 6 buckets;
+1 in 2023 = the degenerate MOE mask. State-level YoY bucket-count ratios
(3d): associate 1.02–1.03, bachelors 1.03, graduate 1.04–1.05, hs_grad
1.00–1.01, less_than_hs 0.97–0.99, some_college 1.00 — smooth drift consistent
with pooled 5-year estimates; no >10x jumps, no revert-pattern level shifts.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `_acs.require_columns(df, list(VARIABLES))` hard-fails on any missing pinned column; batch join asserts row-count parity + NAME equality before dropping the duplicate NAME |
| Era routing correctness | PASS | Single era; `FILE_RE` raises on unexpected file names; unknown level raises; all 40 bronze files processed |
| Filter logic logged+justified | PASS | Only filter is `sdu_to_district_code` drops: 10 `filtered_explicit` events with reason + codes (`00003` Fort Stewart SD, `99999` Remainder of Georgia), justified by the SDU mapping rule (no GCD standard district); ≤5-drop guard; documented in contract `limitations` |
| Normalization map completeness | PASS | `BUCKET_CELLS` partitions B15003_002–025 contiguously (24 cells, no gaps/overlaps); labels verified against Census `variables.json` |
| `strict=False` casts | PASS | None used — `strict=True` is deliberate and documented (source verified all-numeric; non-numeric = schema drift, must hard-fail); sentinel strings cast cleanly then NULL |
| Dedup keys + tie-break | PASS | `DEDUP_KEYS` = geography keys + `attainment_level` per level; `sort_col` documented moot (one row per key by construction); `assert_no_natural_key_collisions` precedes dedup |
| Year extraction | PASS | Vintage from filename only; correct per source design |
| §4b masks recorded + documented | PASS | See Validation Cross-Read — 7 events, counts verified against bronze, `null_meaning` present per masked column |

## Notes

- Validation summary: 22 pass / 0 fail / 0 warning; schema_hash
  `62385068845d564204537b99f2432acf35010365b1e06af23445d75da994826b`.
- Preconditions: FRESH (transform mtime 2026-08-04T13:31:39Z ≤ manifest
  generated_at 2026-08-04T13:34:44Z ≤ validation ts 2026-08-04T13:34:44Z);
  `read_loss`: 0 events.
- **Bronze-doc inaccuracy (no gold/contract impact)**: `bronze-data-structure.md`'s
  Suppression Markers table claims the `-555555555` sentinel appears "on
  exactly one county row per vintage in 2022–2024 … (3 cells total)" and that
  a full sentinel scan "found the three B15003_001M cells above and nothing
  else". In fact 6 sentinel cells exist: the same Clarke geography also at
  district level — `"Clarke County School District, Georgia"` (SDU 01170) in
  `acs5_2022/2023/2024_districts_b1.json` (verified by direct scan of all 40
  files: 6 files × 1 cell each). The transform masks all 6 correctly (manifest
  records 2 events/year in 2022–2024) and gold is right; only the doc's
  prose undercounts. Worth correcting the next time the bronze doc is
  regenerated.
- `attainment_rate_moe` maxima of 0.42–0.72 (tract level) are large-but-real
  small-sample margins, below the 1.0 known-bad threshold; the contract's
  `limitations` already warns that tract-level margins can be large relative
  to the estimate.
- The two dropped SDUs carry real population (~9,900–10,400 adults 25+ per
  vintage combined: Fort Stewart SD ~3.1–3.6k, Remainder of Georgia
  ~6.4–7.0k), so district-level coverage is ~99.86% of the state 25+
  universe — documented behavior under the SDU mapping rule, disclosed in the
  contract `limitations` ("few Census-only districts (e.g. the Fort Stewart
  military district) … are dropped").
- Review method note: the bucket-map verdict (2b) rests on the Census API's
  published variable labels fetched live from `api.census.gov`; all other
  verdicts rest on local bronze/gold/manifest/contract artifacts.
