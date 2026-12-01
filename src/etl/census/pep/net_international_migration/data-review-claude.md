# Data Review: net_international_migration

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is an exact reproduction of the pinned Vintage 2025 bronze: a full-table
reconciliation of all 800 rows (5 years x 160 Georgia geographies) against an
independently rebuilt long frame shows **0 mismatches** on all three metrics,
the published rate reproduces from `net_international_migration * 1000 /
avg_population` to a max deviation of 5.4e-9 (the two alternative denominators,
`POPESTIMATE{Y}` alone and `POPESTIMATE{Y-1}` alone, miss by ~0.7), and the
county partition of both the count and the derived denominator is exact in every
year. No Required Fixes. **v1 parity: N/A — no v1 baseline** (`docs/rebuild/
v1-baseline.yaml` has no census entries). Two LOW judgment calls remain, neither
a data defect: the auto-derived `foreign_keys` block advertises districts/tracts
joins on columns that are NULL by construction (a shared-emitter design
question), and the served `limitations` could scope the EOIR county-placement
change to estimate years 2022-2024 and the emigration change to 2025, per the
Census Vintage 2025 release notes. The four judgment items the transform author
deferred (derived `avg_population`, `strict=True` casts, the FK block, and the
limitations facts) are each resolved below with evidence.

## Manifest Verification

**Categorical mappings: none.** The manifest's `categorical_mappings` is `{}`
and gold has no categorical or `demographic` column (the bronze doc's
"Categorical Columns" table lists only geography identifiers — `SUMLEV`,
`REGION`, `DIVISION`, `STATE`, `COUNTY`, `STNAME`, `CTYNAME` — every one of
which is consumed as a key or excluded). Steps 2a-2d, 2e and 2f are therefore
N/A; the 2e script printed `SKIP: no demographic column`. Risk hypotheses 1
(Asian/PI conflation), 6 (mutual exclusivity) and 7 (semantically wrong map
entry) are ruled out structurally.

| column | entries | bronze seen | unmapped | status |
|--------|---------|-------------|----------|--------|
| (none) | — | — | — | N/A — no categoricals in this topic |

**Row-count reconciliation** (manifest `row_counts` vs bronze doc vs parquet):

| year | bronze (Georgia rows) | filtered | gold (manifest) | gold (parquet, counted) | expansion |
|------|-----------------------|----------|-----------------|-------------------------|-----------|
| 2021 | 160 | 0 | 160 | 160 | 1.0 |
| 2022 | 160 | 0 | 160 | 160 | 1.0 |
| 2023 | 160 | 0 | 160 | 160 | 1.0 |
| 2024 | 160 | 0 | 160 | 160 | 1.0 |
| 2025 | 160 | 0 | 160 | 160 | 1.0 |
| total | 800 | 0 | 800 | 800 | — |

Assessment: consistent. The wide national file has 3,195 rows / 99 columns
(bronze doc: "3,195 rows nationally (51 state rows incl. DC + 3,144
counties)"; manifest `files_processed[0].bronze_rows: 3195`), the Georgia
filter keeps 160 (`notes.georgia_filter`: `national_rows 3195, georgia_rows
160, dropped_other_state_rows 3035`), and each of the five served estimate-year
column groups unpivots to one row per Georgia geography. The 2020 partial-period
column is dropped before any row exists (`notes.dropped_partial_period_columns`)
and so appears as neither bronze nor filtered — correct per the bronze doc
("**Drop the 2020 column** (April 1 - June 30, 2020 only; no rate published)")
and the domain guide. Expected years 2021-2025 all present; contract
`available_years` = `[2021..2025]`, `year_gaps: []`.

## Column Coverage

| bronze column | gold column | status |
|---------------|-------------|--------|
| column suffix 2021-2025 | `year` (Int32) | MAPPED |
| `STATE` + `COUNTY` (SUMLEV 050) | `county_fips` | MAPPED — 159 distinct 5-digit values, all prefixed `13`; NULL on the SUMLEV 040 row |
| — | `district_code` | MAPPED as structural NULL (800/800 NULL; bronze doc: "always NULL (no district geography)") |
| — | `tract_geoid` | MAPPED as structural NULL (800/800 NULL) |
| `INTERNATIONALMIG{Y}` | `net_international_migration` (Int64, `signed_count`) | MAPPED |
| `RINTERNATIONALMIG{Y}` | `net_international_migration_rate_per_1k` (Float64, `signed_rate_per_population`, key metric) | MAPPED — bronze doc proposed `net_international_migration_rate`; the `_per_1k` suffix carries the per-N factor in the name per the contract rule for population-scaled rates |
| `POPESTIMATE{Y-1}`, `POPESTIMATE{Y}` | `avg_population` (Float64, `count`, `metric_component: denominator`) | MAPPED (derived) — bronze doc ETL note 8 offered exactly this option |
| `INTERNATIONALMIG2020` | — | CORRECTLY EXCLUDED — partial April-June 2020 period, no rate; `POPESTIMATE2020` is still read as the 2021 denominator input (bronze state row: `POPESTIMATE2020 = 10732595`, `POPESTIMATE2021 = 10793038` -> gold 2021 state `avg_population = 10762816.5`) |
| `SUMLEV` | — | CORRECTLY EXCLUDED — consumed as `detail_level` / `county_fips` NULL pattern; transform hard-fails on any SUMLEV other than 040/050 |
| `REGION`, `DIVISION` | — | CORRECTLY EXCLUDED — constant (`3`, `5`) for Georgia |
| `STNAME`, `CTYNAME` | — | CORRECTLY EXCLUDED — names live in the counties dimension (FK check: "all 159 keys resolve") |
| `ESTIMATESBASE2020`, `NPOPCHG*`, `BIRTHS*`, `DEATHS*`, `NATURALCHG*`, `DOMESTICMIG*`, `NETMIG*`, `RESIDUAL*`, `GQ*`, `RBIRTH*`, `RDEATH*`, `RNATURALCHG*`, `RDOMESTICMIG*`, `RNETMIG*` | — | CORRECTLY EXCLUDED — other measure families (§2a different-event test; bronze doc measure-family table) |
| non-Georgia rows | — | CORRECTLY EXCLUDED — 3,035 rows, logged + manifest note |

No gold column lacks a bronze origin. `detail_level` is used only to route
rows to `counties.parquet` / `states.parquet` and is not in the parquet
(validator `star_schema_compliance` pass).

**Measure-family re-check (§2a).** Single family confirmed: the rate is a
same-event variant of the count (criterion 4) and `avg_population` is its
`metric_component` denominator (criterion 2). The key-metric choice (rate over
count) is the §4c default ("prefer a score/proportion over a count") and the
emitter's rule that a signed rate's numerator is a `signed_count` is exactly
what the contract declares.

**Contract prose fidelity** (contradictions only): none found against
`bronze-data-structure.md`. Spot-checked the served `limitations` facts the
transform author flagged as unverified:

| claim in `limitations` | source | verdict |
|------------------------|--------|---------|
| "released March 2026" | `CO-EST2025-ALLDATA.pdf` p.1: "Release date: March 2026" | CONFIRMED |
| "boundaries as of January 1, 2025" | PDF p.4: "All geographic boundaries for the 2025 population estimates series are as of January 1, 2025." | CONFIRMED |
| rate = count / mean(beginning, ending July 1 pop) x 1,000 | PDF p.4: "dividing by the average of the July 1 beginning and ending resident total populations for the estimate year (e.g., POPESTIMATE2024 and POPESTIMATE2025), and then multiplying by one thousand" | CONFIRMED (and reproduced numerically, below) |
| component covers non-U.S.-born, U.S.-born, Puerto Rico, Armed Forces | PDF p.4 items (a)-(d) | CONFIRMED |
| "Vintage 2024 first added humanitarian migrants" | Census Vintage 2024 Release Notes: "we utilized new ... administrative data on these humanitarian migrant cases ... The adjustment is applied at the national level by adding 75% of the humanitarian migrants ... (July 1, 2021 - June 30, 2022; ... July 1, 2023 - June 30, 2024)" | CONFIRMED |
| "Vintage 2025 changed the emigration inputs and places humanitarian migrants by county using EOIR immigration-court address records" | Census Vintage 2025 Release Notes (`www2.census.gov/.../2020-2025/2025-est-relnotes.pdf`): "In Vintage 2025, we improve the geographic distribution applied to that flow of humanitarian migrants by utilizing immigration court records from the Executive Office of Immigration Review (EOIR). We calculate the proportion of cases that correspond to states and counties ..." and "we adjusted our July 1, 2024, to June 30, 2025 national estimate upward to ENOE levels for the following emigration groups" | CONFIRMED — with a scope nuance (Judgment Call 2): the Census blog states "This method change only impacts the 2022 to 2024 periods of the Vintage 2025 time series", and the emigration adjustment applies to the 2025 period only |
| "occur in 6 to 27 counties per year" | gold county rows with negative count: 14 / 12 / 7 / 6 / 27 (2021-2025); bronze doc "negative rows" row: 14 / 12 / 7 / 6 / 27 | CONFIRMED |
| "Bacon County 2025: -2 people, -0.18 per 1,000" | bronze `INTERNATIONALMIG2025 = '-2'`, `RINTERNATIONALMIG2025 = '-0.180807305'` | CONFIRMED |
| "the 159 county values sum exactly to it in every year" | manifest `county_sum_vs_state_row`: match true in all 5 years | CONFIRMED |
| `eoir_case_outcomes` topic exists | `topic-status.yaml`: `immigration/deportation_data/eoir_case_outcomes: approved: true` | CONFIRMED |

Contract `examples` are real gold cells: `52` / `18942.5` / `2.745149795` all
resolve to Appling County (13001), 2025.

## Value-Level Spot Checks

**Full-table reconciliation (strongest evidence).** Rebuilt the expected long
frame directly from bronze (`STATE == '13'`, five suffix years, `county_fips =
STATE + COUNTY` on SUMLEV 050, denominator = mean of `POPESTIMATE{Y-1}` and
`POPESTIMATE{Y}`), full-outer-joined to gold on `(year, county_fips)` with
NULL-equal keys: 800 joined rows, **0 mismatches** on exact equality of
`net_international_migration`, `avg_population`, and
`net_international_migration_rate_per_1k`. Max `|count*1000/avg_population -
published rate|` over all 800 rows = **5.405e-09**; with `POPESTIMATE{Y}` alone
the max deviation is 0.732 and with `POPESTIMATE{Y-1}` alone 0.688, so the
Y-1/Y pairing is the only denominator that reproduces the source.

**4a Extreme-row traces** (bronze `co-est2025-alldata.csv`, values quoted as
read):

| metric / extreme | bronze row | bronze values | gold | verdict |
|------------------|-----------|---------------|------|---------|
| `net_international_migration` GLOBAL MAX | `Georgia` SUMLEV 040 COUNTY 000, year 2024 | `INTERNATIONALMIG2024='86526'`, `POPESTIMATE2023='11063669'`, `POPESTIMATE2024='11204208'`, `RINTERNATIONALMIG2024='7.771373984'` | cnt 86526, avgpop 11133938.5, rate 7.771373984, county_fips NULL | MATCH |
| `net_international_migration` GLOBAL MIN | `Chattahoochee County` COUNTY 053, 2021 | `INTERNATIONALMIG2021='-17'`, `POPESTIMATE2020='9468'`, `POPESTIMATE2021='9015'`, `RINTERNATIONALMIG2021='-1.839528215'` | cnt -17, avgpop 9241.5, rate -1.839528215 | MATCH (negative served as published) |
| `avg_population` GLOBAL MAX | `Georgia` 040, 2025 | `POPESTIMATE2024='11204208'`, `POPESTIMATE2025='11302748'`, `INTERNATIONALMIG2025='42579'`, `RINTERNATIONALMIG2025='3.78363027'` | avgpop 11253478.0, cnt 42579, rate 3.78363027 | MATCH |
| `avg_population` GLOBAL MIN | `Taliaferro County` COUNTY 265, 2021 | `POPESTIMATE2020='1558'`, `POPESTIMATE2021='1569'`, `INTERNATIONALMIG2021='0'`, `RINTERNATIONALMIG2021='0'` | avgpop 1563.5, cnt 0, rate 0.0 | MATCH (real zero, `zero_is_real: true`) |
| `net_international_migration_rate_per_1k` GLOBAL MAX | `Stewart County` COUNTY 259, 2022 | `INTERNATIONALMIG2022='111'`, `POPESTIMATE2021='4926'`, `POPESTIMATE2022='4634'`, `RINTERNATIONALMIG2022='23.22175732'` | rate 23.22175732, cnt 111, avgpop 4780.0 | MATCH (111/4780*1000 = 23.2218) |
| `net_international_migration_rate_per_1k` GLOBAL MIN | `Chattahoochee County` 053, 2021 | as above | rate -1.839528215 | MATCH |

Per-year gold max/min agree with the manifest `metric_stats` and with the bronze
doc's county statistics table (e.g. 2022 rate max 23.222 = Stewart; 2025 count
min -13 = Banks County 13011; 2025 rate min -0.717 = Talbot County 13271).

**4b Ordinary traces** (single era; one county across all years, the flagged
negative row, and the state row):

| entity, year | bronze | gold | verdict |
|--------------|--------|------|---------|
| Appling County (13001), 2021 | `INTERNATIONALMIG2021='2'`, `POPESTIMATE2020='18376'`, `POPESTIMATE2021='18419'`, `RINTERNATIONALMIG2021='0.108710423'` | 2 / 18397.5 / 0.108710423; district NULL, tract NULL | MATCH |
| Appling, 2022 | `'43'`, `'18419'`, `'18466'`, `'2.331571099'` | 43 / 18442.5 / 2.331571099 | MATCH |
| Appling, 2023 | `'58'`, `'18466'`, `'18532'`, `'3.135304611'` | 58 / 18499.0 / 3.135304611 | MATCH |
| Appling, 2024 | `'140'`, `'18532'`, `'18785'`, `'7.503282686'` | 140 / 18658.5 / 7.503282686 | MATCH |
| Appling, 2025 | `'52'`, `'18785'`, `'19100'`, `'2.745149795'` | 52 / 18942.5 / 2.745149795 | MATCH (bronze doc sample row) |
| Bacon County (13005), 2025 | `INTERNATIONALMIG2025='-2'`, `POPESTIMATE2024='11053'`, `POPESTIMATE2025='11070'`, `RINTERNATIONALMIG2025='-0.180807305'` | -2 / 11061.5 / -0.180807305 | MATCH (negative preserved) |
| Georgia state row, 2021 | `INTERNATIONALMIG2021='10163'`, `POPESTIMATE2020='10732595'`, `POPESTIMATE2021='10793038'`, `RINTERNATIONALMIG2021='0.94426956'` | 10163 / 10762816.5 / 0.94426956; county_fips NULL | MATCH |

**4c Sentinel year-attribution (Risk 3): PASS.** Year-bearing literals in
`transform.py` are the `PARTIAL_PERIOD_YEAR = 2020` constant and the
`{year}`-suffixed column selectors; gold `year` is taken from the column
suffix (`SERVED_YEARS` -> `INTERNATIONALMIG{year}`), never from the file's
vintage (manifest `files_processed[0].year: 2025` is the vintage, and gold
2021 rows carry the `...2021` columns — proven by the reconciliation join on
suffix-derived year).

**4d Aggregate-row reconciliation (Risk 4): PASS — aggregates come from bronze;
feasibility screen exact.** Per year, sum of the 159 county rows vs the state
row: count `10163 / 42619 / 52726 / 86526 / 42579` = state row in every year
(manifest `county_sum_vs_state_row`, `match: true` x5). Derived denominator:
state `avg_population` equals the sum of county `avg_population` exactly in
every year (`10762816.5`, `10861515.0`, `10996830.5`, `11133938.5`,
`11253478.0`), which follows from bronze `POPESTIMATE{Y}` state = sum of counties
for 2020-2025 (verified exact). Pooled county rate `sum(count)*1000 /
sum(avg_population)` reproduces the published state rate to <= 4.9e-10 in every
year. No `.mean()` on a rate anywhere in the transform.

**4e Dedup tie-break (Risk 5): N/A** — one pinned vintage, no overlap years;
`assert_no_natural_key_collisions` runs before the documented no-op
`deduplicate_by_levels`.

**4f Suppression semantics: N/A** — bronze doc "Suppression Markers: None";
zero NULLs in any gold metric (manifest `null_count: 0` on all 15
column-years; contract `metrics_never_null` passes).

## Validation Cross-Read

`_validation.json` 2026-09-23T18:33:22Z: **passed = true; 22 pass / 0 fail /
0 warning**. `contract_parquet_schema` (10 files), `contract_quality_sql` (8
checks), `grain_uniqueness` (`['year','county_fips','district_code',
'tract_geoid']`), and `foreign_keys` (`county_fips -> counties: all 159 keys
resolve`; district/tract "no populated keys") all pass. Freshness: transform
mtime 18:08:21Z < manifest 18:32:15Z <= validation 18:33:22Z (FRESH). No
`read_loss`, `masked_values`, or `reclassified` sections (zero events).

**schema_hash**: `bc7bc6880af9315870cabe7f4bf86ae46d47ad05b83889a0007e170d923142b2`

**§4b masking audit: PASS — no masks.** `grep -n '_null_' transform.py`
finds no helper; the manifest has no `masked_values` section; the transform
docstring justifies the absence ("nothing in the file is impossible on a
signed scale"). Consistent with the data: `avg_population` min 1563.5 (> 0),
all rates finite and reproducible, negatives are documented real values.

**§15b coverage judgment: adequate.** Authored checks cover the count
partition (`county_counts_sum_to_state_row_per_year`, pivot-style), the shape
the partition assumes (`one_state_row_and_159_county_rows_per_year`), component
reconciliation (`rate_reproduces_from_count_and_avg_population`, which also
pins the Y-1/Y denominator pairing), completeness (`metrics_never_null`), and
two structural facts (`district_code_always_null`, `tract_geoid_always_null`);
the emitter adds `non_empty` and `avg_population_non_negative`. The one
unauthored invariant — state `avg_population` = sum of county `avg_population`
— is implied by the rate-reproduction check plus the count partition and is a
property of the source rather than a transform-defect class, so it is noted
here, not required.

**v1 parity** (executed verbatim):
```
DIFFERS from v1
  v1:  None
  now: f94dcc1e30878d88f20f6b95e41c4aca4f3c5c33ff059e93a228f98094d33821
```
`docs/rebuild/v1-baseline.yaml` contains no `census/*` entries -> **N/A — no
v1 baseline** (the baseline predates every non-education domain).

## Cross-Era Consistency

Single era (`vintage_2025`); no overlap years; no era boundaries. Cross-year
NULL sweep (Step 3c): no metric column is >= 95% NULL in any year (all 0%);
`district_code` / `tract_geoid` are 100% NULL in every year **by design**
(bronze doc + contract quality checks), so Risk 2 (rename typo) is ruled out.

State-level year-over-year continuity (Step 3d): count 10163 -> 42619 -> 52726
-> 86526 -> 42579 (ratios 4.19, 1.24, 1.64, 0.49); rate 0.944 -> 3.924 ->
4.795 -> 7.771 -> 3.784 (same ratios); `avg_population` grows 0.9-1.2% per
year. No >10x jump and no revert-next-year 1.5-2x level shift; the 2021->2022
4.2x rise and the 2024->2025 halving are both the source's own series (bronze
doc: "Georgia's statewide series: ... 10,163 (2021), 42,619 (2022), 52,726
(2023), 86,526 (2024), 42,579 (2025)") and match the nationally reported
pandemic rebound and the Vintage 2025 "historic decline" narrative — not a
scale or cumulative-publication artefact.

## Transform Logic Risks

| risk | severity | details |
|------|----------|---------|
| Silent column drops | PASS | `require_columns` hard-fails on any missing pinned `POPESTIMATE`/`INTERNATIONALMIG`/`RINTERNATIONALMIG` column; every other bronze column is a documented `not_in_gold` exclusion |
| Era routing | PASS | Exactly one pinned file (`download.CSV_FILE`, never a `co-est*` glob); vintage named in contract prose |
| Filter logic logged + justified | PASS | Georgia filter logged (3,035 rows dropped) + manifest note; unknown `SUMLEV` raises |
| Normalization map completeness | N/A | No categoricals |
| `strict=False` casts | PASS | All casts `strict=True` (lines 502/506/507/514); justified — bronze doc "Every value column is fully numeric ... no suppression codes, sentinels, or blanks"; same convention as the ACS siblings (`population_by_age`, `employment`, `population_by_race`). A future vintage with a non-numeric cell fails loudly instead of silently NULLing (judgment item b: resolved, keep) |
| Dedup keys + tie-break | PASS | No-op by construction; collision assert precedes it |
| Year extraction | PASS | From column suffix via `SERVED_YEARS`; 2020 partial period excluded, its population still used as the 2021 denominator |
| §4b masking (Step 5b) | PASS | No masks; none warranted |
| Derived `avg_population` (judgment item a) | PASS | Exactly the Census denominator (PDF p.4), reproduces the rate to 5e-9 vs ~0.7 for either single-year alternative; Float64 is required because 392 of 800 rows end in .5; `unit: count` + `metric_component: denominator` is what the emitter requires for a component (`COUNT_UNITS`), and the description warns against summing it as a headcount. Data Talk analysis: `signed_rate_per_population` is in `_NUMERIC_UNITS` but not `_RATE_OVER_EXPOSURE_UNITS` (`src/datatalk/analysis/catalog.py`), so the key metric dispatches to WLS on the rate values — the Poisson-offset path that could misuse a signed numerator is not reachable |

## NEEDS_JUDGMENT

### Judgment Call 1: Auto-derived `foreign_keys` advertises districts/tracts joins on always-NULL columns
- **Severity if confirmed**: LOW
- **Suspicion**: The contract's `foreign_keys` block lists `district_code -> districts` (with `district_name`, `district_census_id`, `district_type` attributes) and `tract_geoid -> tracts`, so REST/MCP consumers may be offered a districts/tracts join and the enum-bearing `district_type` dimension filter for a topic where both columns are NULL on all 800 rows — any such filter returns zero rows.
- **Evidence available**: `_build_foreign_keys` in `src/utils/contract_emitter.py` emits a descriptor for every FK column present in the schema with no per-topic opt-out; the sibling `population_by_race` contract carries the identical block (there populated). Validator `foreign_keys` reports "district_code -> districts: no populated keys" / "tract_geoid -> tracts: no populated keys" and passes. The transform already overrides `usage` ("district_code and tract_geoid are always NULL") and authors `district_code_always_null` / `tract_geoid_always_null` quality checks, and the column descriptions say "Always NULL".
- **Why uncertain**: Whether always-NULL FK descriptors should be suppressed is a shared-emitter/serving-surface design decision, not a transform-level data question; the descriptors are structurally truthful (the columns exist in the census key shape) and the served prose already states they are NULL.
- **Location**: `src/utils/contract_emitter.py::_build_foreign_keys` (shared); no change in `transform.py`.
- **If confirmed, suggested fix**: Recommend **accept as-is** (domain-standard key shape; nothing in gold is wrong). If the served surface should hide them, add an emitter-level opt-out (e.g. skip descriptors for columns whose contract quality list asserts `{col}_always_null`) — a shared-code change outside this topic's fix loop.

### Judgment Call 2: `limitations` could scope the Vintage 2025 method changes to the estimate years they affect
- **Severity if confirmed**: LOW
- **Suspicion**: The served `limitations` says Vintage 2025 "places humanitarian migrants by county using EOIR immigration-court address records ..., so county values partly reflect where court filings list an address", which reads as applying to all served years. The Census states the EOIR-based placement affects only the 2022-2024 periods, and the emigration-input change affects only the 2025 period.
- **Evidence available**: Census Vintage 2025 Release Notes: the humanitarian adjustment covers "July 1, 2021 to June 30, 2024" and EOIR is used to distribute that flow; Census blog "New Population Estimates Show Historic Decline in Net International Migration" (2026-01): "This method change only impacts the 2022 to 2024 periods of the Vintage 2025 time series"; the emigration adjustment is applied to "our July 1, 2024, to June 30, 2025 national estimate". Nothing in `bronze-data-structure.md` (ETL note 9) or the layout PDF states the year scope, so this is a precision improvement, not a contradiction of bronze.
- **Why uncertain**: The current wording is not false (every stated fact is confirmed) and the domain guide's own wording is equally unscoped; whether to add the year scoping is an editorial call on served grounding text.
- **Location**: `LIMITATIONS` constant in `src/etl/census/pep/net_international_migration/transform.py`.
- **If confirmed, suggested fix**: In `LIMITATIONS`, change "... and Vintage 2025 changed the emigration inputs and places humanitarian migrants by county using EOIR immigration-court address records ..., so county values partly reflect where court filings list an address" to "... and Vintage 2025 changed the emigration inputs for the 2025 estimate year and, for estimate years 2022-2024, places humanitarian migrants by county using EOIR immigration-court address records ..., so county values for those years partly reflect where court filings list an address". Prose only — no `version`/`schema_hash` bump.

## Notes

- schema_hash `bc7bc6880af9315870cabe7f4bf86ae46d47ad05b83889a0007e170d923142b2`; contract `version 1.0.0`; validation 22 pass / 0 fail / 0 warning; manifest 800 bronze -> 800 gold, 0 filtered, 0 read-loss, 0 masked.
- Judgment items deferred by the transform author, resolved here: (a) derived `avg_population` — PASS (see Transform Logic Risks); (b) `strict=True` casts — PASS, keep; (c) FK block for always-NULL columns — Judgment Call 1, recommend accept; (d) limitations facts — "released March 2026", "boundaries as of January 1, 2025", the rate formula and the component definition are all confirmed verbatim in `CO-EST2025-ALLDATA.pdf`; the humanitarian-migrant / EOIR / emigration wording is confirmed against the Census Vintage 2024 and 2025 release notes, with the year-scope refinement in Judgment Call 2.
- Negative values were checked against bronze and are served as published (Chattahoochee 2021 -17 / -1.8395; Bacon 2025 -2 / -0.1808); the `signed_count` / `signed_rate_per_population` units derive no range check by design (`SIGNED_UNITS` in the emitter). Never flag them.
- Risk hypotheses: 1 N/A, 2 PASS, 3 PASS, 4 PASS, 5 N/A, 6 N/A, 7 N/A — each with executed evidence above.
- The single-vintage design means a Vintage 2026 refresh replaces this gold wholesale; the reconciliation script pattern used here (rebuild the long frame from the wide CSV and full-outer-join to gold) is the cheapest way to re-review it.
