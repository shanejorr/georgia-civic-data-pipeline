# Data Review: deaths

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is a faithful copy of the source. All 800 rows (5 estimate years x 160 Georgia geographies) match `co-est2025-alldata.csv` exactly on every trace, including the global extremes. The county counts sum exactly to the state row, every published rate reproduces from count / mean(POPESTIMATE) to 5.5e-9, and validation passes 22/22. v1 parity: N/A (no v1 baseline; the census domain postdates it).

Two prose fixes, no data fixes:
- **MEDIUM:** the `limitations` text understates how modeled the county values are. For estimate year 2025, each county's deaths are Georgia's provisional statewide total spread by the county's 2023 pattern. County 2025/2024 ratios have a stdev of 0.009, against 0.07-0.12 in every other pair of years, and 23 counties publish the identical count in both years. A county's 2024-to-2025 change is therefore not a local trend, and the prose ("Small counties' rates swing from year to year on a few deaths") implies the opposite.
- **LOW:** one sentence says a combined rate "cannot be computed from this table", which is not true.

The numerator-only `metric_component` choice is sound against §4c and the current serving code. It diverges from the sibling `births` topic, so it is raised as a judgment call (sibling consistency), not a fix.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| (none) | 0 | 0 | 0 | N/A: no categorical columns (`categorical_mappings: {}`) |

The only recoding is structural:

| Bronze | Gold | Correct? |
|--------|------|----------|
| `SUMLEV` `040` (`COUNTY` `000`) | `detail_level = state`, `county_fips` NULL | Yes (layout PDF: 040 = state) |
| `SUMLEV` `050` | `detail_level = county`, `county_fips = STATE + COUNTY` | Yes: all 159 keys resolve in the counties dimension (`_validation.json` foreign_keys) |
| any other `SUMLEV` in Georgia rows | hard `ValueError` | Yes (bronze doc: Georgia has only 040 + 050) |
| `DEATHS{Y}` / `RDEATH{Y}` (column suffix Y) | `year = Y`, `num_deaths`, `death_rate_per_1k` | Yes: layout PDF line 78, "Deaths in period 7/1/2023 to 6/30/2024" = `DEATHS2024`; traces below |

**Row-count reconciliation**

| Year | Bronze (Georgia rows) | Filtered | Gold | Expansion |
|------|----------------------|----------|------|-----------|
| 2021 | 160 | 0 | 160 | 1.0 |
| 2022 | 160 | 0 | 160 | 1.0 |
| 2023 | 160 | 0 | 160 | 1.0 |
| 2024 | 160 | 0 | 160 | 1.0 |
| 2025 | 160 | 0 | 160 | 1.0 |
| **Total** | 800 | 0 | **800** | |

- The national file has 3,195 rows. The manifest note `georgia_filter` records 3,035 non-Georgia rows dropped and 160 kept, which matches the bronze doc ("160 Georgia rows: 1 state row + 159 counties").
- The actual parquet count is 800 (`year=*/states.parquet` + `counties.parquet`, 10 files), equal to `total_gold` 800.
- 2020 (`DEATHS2020`, the partial April-June period, Georgia 24,705) is dropped and recorded in the manifest note `dropped_partial_period_columns`, as the domain guide and the addendum direct.
- Expected years 2021-2025 are all present.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| `DEATHS2021`-`DEATHS2025` | `num_deaths` (Int64) | MAPPED |
| `RDEATH2021`-`RDEATH2025` | `death_rate_per_1k` (Float64, verbatim) | MAPPED |
| column suffix 2021-2025 | `year` (Int32) | MAPPED |
| `STATE` + `COUNTY` | `county_fips` | MAPPED |
| (none) | `district_code`, `tract_geoid` | MAPPED as always-NULL key shape (two quality checks enforce it) |
| `SUMLEV` | `detail_level` (drives file split; not exported) | CORRECTLY EXCLUDED |
| `DEATHS2020` | (none) | CORRECTLY EXCLUDED (partial period, no rate published) |
| `POPESTIMATE2020`-`2025` | (none) | CORRECTLY EXCLUDED: read only for the build-time rate check (see the metric_component assessment) |
| `REGION`, `DIVISION`, `STNAME`, `CTYNAME` | (none) | CORRECTLY EXCLUDED (constant / dimension attributes) |
| `BIRTHS*`, `NATURALCHG*`, `*MIG*`, `NPOPCHG*`, `RESIDUAL*`, `GQ*`, `ESTIMATESBASE2020`, `RBIRTH*`, `RNATURALCHG*`, `R*MIG*` | (none) | CORRECTLY EXCLUDED: other families (addendum §2a table: births is family 1, deaths is family 2, natural change is a derived net of two events) |
| non-Georgia rows | (none) | CORRECTLY EXCLUDED (filter `STATE == '13'`, logged + manifest note) |

No gold column lacks a bronze origin, and `require_columns` hard-fails on any missing pinned column.

### Contract prose fidelity (vs bronze doc, layout PDF, methods statement)

| Claim in served prose | Verdict | Evidence |
|---|---|---|
| Estimate year = July 1 Y-1 to June 30 Y; 2020 partial period not served | Holds | PDF: "Deaths in period 7/1/2024 to 6/30/2025" |
| Rate = count / mean of the two July 1 estimates x 1,000 | Holds | PDF: "dividing by the average of the July 1 beginning and ending resident total populations ... multiplying by one thousand"; reproduced to 5.5e-9 every year (manifest) |
| Counties as of January 1, 2025; released March 2026 | Holds | PDF: "All geographic boundaries for the 2025 population estimates series are as of January 1, 2025"; "Release date: March 2026" |
| No MOE, no suppression, no NULLs, zeros real | Holds | Bronze doc: zero nulls, zero blanks, no markers; gold null_count 0 for both metrics |
| 159 county counts sum exactly to the state row | Holds | Manifest `county_sum_vs_state_row` matches in all 5 years; quality SQL passes |
| "county values for estimate years 2024 and 2025 are partly estimated"; "Small counties' rates swing from year to year on a few deaths" | **Understated / contradicted for 2024 to 2025** | See Fix 1 |
| "a rate for several counties together cannot be computed from this table" | **Inaccurate** | See Fix 2 |

### Assessment: the `limitations` statements comparing PEP deaths to OASIS

The OASIS mortality bronze is local (`data/bronze/health/oasis/dtt_mortality/{year}/mortality_{year}_detailed_c01_none.json.gz`, Georgia + 159 counties, "All Causes" row, calendar years). I compared the two sources directly.

| Statement | Verdict | Evidence |
|---|---|---|
| "These are the deaths [PEP] uses to estimate population change, not Georgia's official death statistics." | **Accurate** | The methods statement (V2025) describes NCHS death data plus the Census's own "short-term projections". |
| "year is the ESTIMATE year ... never a calendar year, so the counts differ from calendar-year deaths in ... OASIS and CDC WONDER." | **Accurate, and well placed** (inside Data Talk's 500-character limitations window) | PEP estimate year Y against the mean of OASIS calendar years Y-1 and Y, statewide: 2021 109,407 vs 107,733.5 (x1.016); 2022 110,519 vs 107,392 (x1.029); 2023 98,375 vs 99,562 (x0.988); 2024 97,476 vs 96,789.5 (x1.007); 2025 97,815 vs 97,344 (x1.005). The 2022 gap is the Delta/Omicron winter falling inside July 2021-June 2022. County ratios span 0.67-1.31 (median 0.99-1.03). |
| "PEP takes deaths by county of residence from NCHS records, whose residence assignment can differ from the state's" | **Unsourced** (hedged with "can", so low risk) | The cited methods statement says only that "Death data include residence, age, sex, race, and Hispanic origin". It says nothing about residence assignment differing from the state's, and NCHS final files are built from the states' own certificates. Consider dropping the clause or sourcing it (folded into Fix 1's suggested rewrite as optional). |
| "for recent months it uses NCHS provisional state totals and its own short-term projections instead of final records" | **Accurate** | Methods statement: "We distribute the monthly state provisional totals for 2024 and 2025 using characteristic and geographic distributions from the last year of final data (2023)"; "Vital events data in the population estimates also include the results of our own short-term projections." |
| "Vintage 2025's full-detail death records end with calendar 2023" | **Accurate (verbatim)** | Methods statement: "the most current full-detail birth and death data used in Vintage 2025 are from calendar year 2023." |
| "so county values for estimate years 2024 and 2025 are partly estimated" | **Understated** | Fix 1. Estimate year 2025 county values are wholly the 2023 county pattern applied to provisional statewide totals. |
| "use age-adjusted rates (OASIS) to compare mortality risk" | **Accurate** | OASIS publishes an "Age-Adjusted Death Rate" measure (dtt_mortality bronze doc, Era 3 column table). Note OASIS rates are per 100,000 and this table is per 1,000; the column name already carries the scale. |

## Value-Level Spot Checks

All bronze lines are from `data/bronze/census/pep/net_international_migration/co-est2025-alldata.csv` (line numbers include the header). Gold values were read from `data/gold/census/deaths/year=*/`.

**Extreme rows (4a)**

| Trace | Bronze (line: values) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max `num_deaths`: state 2022 | l.401 `Georgia` `DEATHS2022=110519` | 110519 (state row, `county_fips` NULL) | (2022, NULL, 110519) | MATCH |
| Global min `num_deaths`: Webster 13307, 2024 and 2025 | l.553 `Webster County` `DEATHS2024=21 DEATHS2025=21`, `RDEATH2024=8.957133717 RDEATH2025=8.936170213` | 21 / 8.957133717; 21 / 8.936170213 | (2024, 21, 8.957133717), (2025, 21, 8.936170213) | MATCH (recompute: 21000/((2358+2331)/2) = 8.957133717) |
| County max `num_deaths`: Fulton 13121, 2021 | l.461 `DEATHS2021=8528 RDEATH2021=7.997561719` | 8528 / 7.997561719 | (2021, 8528, 7.997561719) | MATCH |
| Global max rate: Taliaferro 13265, 2022 | l.532 `DEATHS2022=39 RDEATH2022=24.59791864`, POP2021=1569, POP2022=1602 | 24.59791864 (= 39000/1585.5) | (2022, 39, 24.59791864) | MATCH. Pop 1,602, the smallest county; extreme but real. |
| Global min rate: Chattahoochee 13053, 2021 | l.427 `DEATHS2021=33 RDEATH2021=3.570848888`, POP2020=9468, POP2021=9015 | 3.570848888 | (2021, 33, 3.570848888) | MATCH. Fort Moore's young military population; minimum in every year (4.26-4.96 later). Extreme but real. |
| 2021 rate max: Miller 13201 | l.501 `DEATHS2021=136 RDEATH2021=22.95552367` | same | (2021, 136, 22.95552367) | MATCH |
| 2024/2025 rate max: Twiggs 13289 | l.544 `DEATHS2024=143 RDEATH2024=18.64528327 DEATHS2025=146 RDEATH2025=19.11495156` | same | (2024, 143, 18.64528327), (2025, 146, 19.11495156) | MATCH |

**Ordinary rows (4b, single era: Vintage 2025)**

| Entity | Bronze | Gold (all 5 years) | Verdict |
|---|---|---|---|
| Appling 13001 | l.402 `DEATHS2021..2025 = 262, 271, 200, 193, 195`; `RDEATH = 14.24106536, 14.69432018, 10.81139521, 10.34381113, 10.29431173` | (262, 14.24106536) (271, 14.69432018) (200, 10.81139521) (193, 10.34381113) (195, 10.29431173) | MATCH (also the contract examples 195 / 10.29431173) |
| Gwinnett 13135 | l.468 `DEATHS = 6041, 5758, 5335, 5366, 5381`; `RDEATH2025=5.306802935` | (6041, 6.281803515) ... (5381, 5.306802935) | MATCH (addendum sample: 6,041 / 5,381 / 5.307) |
| Georgia state | l.401 `RDEATH = 10.16527598, 10.17528402, 8.945759417, 8.75485346, 8.691979493` | identical | MATCH (addendum: 109,407 / 97,815 / 8.692) |
| Stewart 13259 | addendum: DEATHS2021 73, DEATHS2025 75, RDEATH2025 16.186 | (2021, 73, 14.2843166), (2025, 75, 16.18646811) | MATCH |

**4c Sentinel year attribution:** no year is parsed from a string. `year` comes from the loop variable that also builds `DEATHS{year}` / `RDEATH{year}` (`unpivot_years`). Taliaferro gold 2022 = `DEATHS2022` (39) and Webster 2024 = `DEATHS2024` (21) confirm it. The build-time rate check pairs `POPESTIMATE{Y-1}` / `{Y}` and passes at 5.5e-9 in every year, so a one-year shift would have failed it. PASS.

**4d Aggregate rows:** the state row comes from bronze (not derived). County sum vs state row is equal in every year (manifest: 109,407 / 110,519 / 98,375 / 97,476 / 97,815). Implied-population partition gap: at most 0.004 person (quality SQL). PASS.

**4e Dedup tie-break:** N/A. One pinned vintage, no overlapping years; `assert_no_natural_key_collisions` runs first.

**4f Suppression:** N/A. The source has no suppression markers; the validator's `no_suppression_markers` passes.

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (10 checks), `grain_uniqueness`, `foreign_keys` (159 county keys resolve; no district or tract keys populated), and geography nulling for both levels all pass. No null-rate spike warnings.
- Contract `schema_hash`: `4eff596e705a4ec0cdaf4d162faa5e2874814c9374b25adf6f8fd9ea0a9acc3a` (version 1.0.0).
- Freshness: transform mtime 03:24:07Z < manifest 03:24:38Z < validation 03:25:15Z (FRESH). `read_loss`: 0 events. `scripts/check_bronze_freshness.py census pep deaths`: "PASS: all 2 bronze file checksums match; no unanalyzed files".
- **§4b masking audit:** no `_null_*` helper, no `masked_values` section, and nothing impossible in the source (county counts 21-8,528, rates 3.57-24.60). The unit-derived `>= 0` checks stay enforceable. PASS.
- **§15b coverage:** strict county-to-state partition, the shape check (1 + 159 per year), the implied-population partition (rate/count coherence without the unserved denominator: a good substitute for component reconciliation), rate=0 iff count=0, metrics never NULL, and the always-NULL district and tract columns. The rate-reproduction check, which needs POPESTIMATE, is a build-time hard-fail recorded on the manifest. No obvious invariant is missing. PASS.
- **v1 parity** (output verbatim):
  ```
  entry present: False
  DIFFERS from v1
    v1:  None
    now: 09e9babb9b4bbb8c31c816037ddd53674c6fe2111d88d72f89084c4e4a5439f0
  ```
  N/A: no v1 baseline. The baseline predates the census domain, so "DIFFERS" here only means no entry exists.

### Assessment: key metric and numerator-only `metric_component` (§4c, NIM precedent)

- **Key metric = `death_rate_per_1k`: PASS.** §4c: "Prefer a score/proportion over a count ... a count is rarely the key metric (only when the topic *is* a headcount)". The rate is the source's own published RDEATH (verbatim). Unit `rate_per_population` is correct (§ unit table: "deaths per 100,000, cases per 1,000 ... one unit covers per-1,000 and per-100,000 alike").
- **`num_deaths` as `numerator` only: PASS (compliant and, today, the safer choice).** §4c: "flag only the components the source actually publishes: a per-100k rate whose population denominator is unpublished flags the numerator alone, which is honest and downgrades the statistical analysis". The mean of the two July 1 estimates is not a source column; it is derivable, which is why the NIM precedent and the sibling `births` serve it as `avg_population`. I verified the transform's two scale claims in code:
  1. **Data Talk.** `src/datatalk/analysis/catalog.py` dispatches `rate_per_population` + numerator + denominator to `FAMILY_POISSON_RATE`. `stats.compare_poisson_rate` / `trend_poisson_rate` default to `per: float = 100_000`, no caller threads a different `per`, and `script.py` pins `"per": 100_000`. The catalog's own SCALE CAVEAT says a per-1,000 metric "would come back 100x the column's own scale". With a denominator, every deaths analysis would state rates 100x the column's values.
  2. **MCP `aggregate(weighted_rate)`.** `src/mcp/tools.py` emits `SUM(num) / NULLIF(SUM(den), 0) AS death_rate_per_1k_weighted_rate` with no per-N factor, and `serializers.aggregate_column_meta` labels it with the metric's unit. A denominator would serve, for example, 0.0087 for a statewide figure whose column reads 8.69.
- **Why the NIM precedent does not transfer.** NIM's key metric is `signed_rate_per_population`, which `catalog.py` deliberately keeps out of `_RATE_OVER_EXPOSURE_UNITS`, so its denominator never reaches the Poisson fit. The MCP weighted_rate issue (2) applies to NIM today: a latent 1/1000-scale figure on an approved topic. It is outside this review's scope, but worth a platform ticket.
- **Cost of numerator-only:** no pooled multi-county rate from MCP/Data Talk, and Data Talk analyses use unweighted WLS (`engine.py` line 581: weight 1.0 without a denominator). The contract states both limits honestly, except the one inaccurate phrase in Fix 2.
- **Sibling divergence:** `contracts/census/births.odcs.yaml` (same file, being built concurrently) currently tags `avg_population` as `denominator` on a `rate_per_population` per-1,000 key metric. That is exactly the 100x Poisson path above. See Judgment Call 1.

## Cross-Era Consistency

- Single era (Vintage 2025, one file), so there are no overlap years and no era boundaries.
- Cross-year NULL sweep: no column is ~100% NULL in any year (`county_fips` NULL only on the 5 state rows by design; `district_code` / `tract_geoid` NULL on all 800 rows by design, enforced by quality SQL).
- Year-over-year continuity (state row):

  | Pair | Count ratio | Rate ratio |
  |---|---|---|
  | 2021 to 2022 | 1.010 | 1.001 |
  | 2022 to 2023 | 0.890 | 0.879 |
  | 2023 to 2024 | 0.991 | 0.979 |
  | 2024 to 2025 | 1.003 | 0.993 |

  There are no >10x jumps and no reverting 1.5-2x shift. The 2023 drop matches OASIS calendar 2022 to 2023 (102,431 to 96,693, the end of COVID excess deaths).
- **Within-series county modeling discontinuity (feeds Fix 1).** County count ratios, standard deviation across the 159 counties:

  | Pair | PEP stdev | PEP range | OASIS stdev |
  |---|---|---|---|
  | 2022/2021 | 0.125 | 0.51-1.56 | 0.097 |
  | 2023/2022 | 0.093 | 0.56-1.19 | 0.105 |
  | 2024/2023 | 0.073 | 0.70-1.28 | 0.110 |
  | **2025/2024** | **0.009** | **0.988-1.034** | 0.109 |

  OASIS is calendar years, for comparison. 23 counties publish identical 2024 and 2025 counts (Webster 21/21, Miller 92/92, Chattahoochee 36/36, ...). PEP's 2024 and 2025 county shares of the state total match OASIS's calendar-2023 shares best: median relative difference 2.1%, against 5.7-6.2% for OASIS 2024/2025 and 3.6% for PEP 2023 vs OASIS 2023. That is the methods statement's "distribute the monthly state provisional totals for 2024 and 2025 using ... geographic distributions from ... 2023", visible in the data.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `require_columns` over the geography columns, `POPESTIMATE2020-2025`, `DEATHS2021-2025`, `RDEATH2021-2025` |
| Era routing | N/A | One pinned file (`CSV_FILE` imported from NIM's `download.py`); never a `co-est*` glob |
| Filter logic logged + justified | PASS | Georgia filter logged + manifest note; unknown `SUMLEV` raises; 2020 drop logged + manifest note |
| Normalization map completeness | N/A | No categoricals |
| `strict=False` casts | PASS | All casts `strict=True` (verified all-numeric source; drift hard-fails) |
| Dedup keys + tie-break | PASS | `DEDUP_KEYS` state `[year]`, county `[year, county_fips]`; collision assert first; tie-break a documented no-op |
| Year extraction | PASS | Column-suffix loop; rate check pairs Y-1/Y populations to 5.5e-9 |
| §4b masks (5b) | PASS | None needed; none applied |
| Contract prose: county 2024/2025 modeling | MEDIUM | Fix 1 |
| Contract prose: "cannot be computed" | LOW | Fix 2 |

## Required Fixes

### Fix 1: Limitations understate that county values for estimate year 2025 (and half of 2024) are the statewide total spread by each county's 2023 pattern
- **Severity**: MEDIUM
- **Issue**: The served `limitations` say only that "county values for estimate years 2024 and 2025 are partly estimated". They then add "Small counties' rates swing from year to year on a few deaths", which invites reading every year-to-year county change as local. Per the V2025 methods statement, deaths from January 2024 on are NCHS provisional *state* totals distributed to counties "using characteristic and geographic distributions from the last year of final data (2023)". So a county's estimate-year-2025 value carries no county-specific information, and 2024 is half modeled (its January-June 2024 half). A grounded answer such as "deaths in Webster County held steady at 21 in 2024 and 2025", or a Data Talk county trend test over 2021-2025, would present a modeling artifact as a local fact.
- **Evidence**: County 2025/2024 count ratios: stdev 0.0090, range 0.988-1.034, against 0.073-0.125 for PEP's other year pairs and 0.097-0.110 for OASIS calendar years. 23 of 159 counties have identical `DEATHS2024` and `DEATHS2025` (bronze l.553 Webster `DEATHS2024=21 DEATHS2025=21`; l.501 Miller `92 / 92`; l.427 Chattahoochee `36 / 36`). PEP 2024 and 2025 county shares match OASIS calendar-2023 shares (median relative difference 2.07% / 2.08%) far better than OASIS calendar 2024 or 2025 (5.7%-6.2%). Methods statement (methods-statement-v2025.pdf, already cited in the transform docstring): "We distribute the monthly state provisional totals for 2024 and 2025 using characteristic and geographic distributions from the last year of final data (2023)."
- **Location**: `LIMITATIONS` constant in `src/etl/census/pep/deaths/transform.py` (optionally the `num_deaths` description in `COLUMNS`)
- **Suggested fix**: Replace "Vintage 2025's full-detail death records end with calendar 2023, so county values for estimate years 2024 and 2025 are partly estimated and the next vintage will revise them most." with something like: "Vintage 2025's full-detail death records end with calendar 2023. From January 2024 on, the Census spread NCHS provisional statewide totals across counties using each county's 2023 pattern, so county values for estimate year 2025 (and the January-June 2024 half of 2024) follow the statewide trend, not local deaths. Never read a county's 2024-to-2025 change as a local trend. The next vintage will revise these years most." Also scope "Small counties' rates swing from year to year on a few deaths" to 2021-2024. Optionally drop or source the unsourced clause "whose residence assignment can differ from the state's". Prose only: outside `schema_hash`, no version bump; re-run the transform to re-emit the contract. Data Talk sees only the first 500 characters (the two leading sentences). If the fixer can tighten the opening to fit a short form ("county figures for 2025 are modeled from the state total"), that is better still, but the July-June caveat must stay first.

### Fix 2: Limitations say a multi-county rate "cannot be computed from this table"; it can
- **Severity**: LOW
- **Issue**: The rate is published to ~10 significant digits and reproduces count / average population to 5.5e-9. So each row's average population is exactly `num_deaths * 1000 / death_rate_per_1k`, and a pooled rate for several counties is `SUM(num_deaths) * 1000 / SUM(num_deaths * 1000 / death_rate_per_1k)`. The contract's own quality check `implied_population_partitions_to_state_row` relies on that identity (county sum within 0.004 person of the state's). "Cannot be computed" is a false statement in served grounding text. The `usage` text ("the population a combined rate needs is not served here") and the rate description ("which this table does not serve") are accurate.
- **Evidence**: The manifest's `rate_reproduces_from_count_and_avg_population` max deviation is 5.47e-09 (2021) ... 5.27e-09 (2025). The quality SQL `implied_population_partitions_to_state_row` passes with tolerance 1.0 (observed max gap 0.004).
- **Location**: `LIMITATIONS` in `transform.py`
- **Suggested fix**: Change "That average population is not served here, so a rate for several counties together cannot be computed from this table, and county rates must never be averaged." to "That average population is not served as a column (each row's is num_deaths x 1,000 / death_rate_per_1k), and county rates must never be averaged: a rate for several counties together is their summed deaths over their summed average populations." Or simply "is not served directly" if the formula is not wanted in served prose. Prose only; no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: births and deaths, built from the same file, make opposite `metric_component` choices
- **Severity if confirmed**: MEDIUM (for whichever topic ends up inconsistent; HIGH-impact for births as currently built, because its analyses would read 100x)
- **Suspicion**: `census/pep/deaths` tags `num_deaths` numerator only and serves no denominator. `census/pep/births` (current `contracts/census/births.odcs.yaml`, mtime 23:17) tags `avg_population` as `denominator` beside a `rate_per_population` per-1,000 key metric. Two sibling PEP topics from one file will behave differently on every serving surface: births gets Poisson analyses and MCP `weighted_rate`, deaths gets neither. Births' figures from both paths would be mis-scaled under today's code (Poisson `per=100_000`, 100x; weighted_rate without the x1,000, 1/1000).
- **Evidence available**: The code paths are cited in "Assessment: key metric and numerator-only metric_component" above. The deaths transform docstring documents the reasoning; the births docstring (lines 46-54) argues the opposite and cites NIM. NIM avoids the Poisson path only through its signed unit.
- **Why uncertain**: §4c's "flag only the components the source actually publishes" is ambiguous for a denominator derived exactly from two published columns plus the layout PDF's formula. Both readings are defensible, and choosing between them is a cross-topic convention call (and the births pipeline is running concurrently, so its final state is unknown to this review).
- **Location**: `src/etl/census/pep/deaths/transform.py` (`COLUMNS`, docstring) / `src/etl/census/pep/births/transform.py`; platform: `src/datatalk/analysis/catalog.py` + `stats.py` (`per`), `src/mcp/tools.py` (weighted_rate).
- **If confirmed, suggested fix**: Recommended: (a) keep deaths numerator-only (no change here) and align births to numerator-only until the platform is per-N aware. Later: (b) teach the platform the per-N factor (a contract property, or parsed from the `_per_1k` / `_per_100k` column name), threaded into `compare_poisson_rate` / `trend_poisson_rate` / `script.py` and multiplied into MCP `weighted_rate`. Then restore `avg_population` as the denominator on births, deaths and NIM alike. Either way the two siblings should match.

### Judgment Call 2: declare `year_meaning` for the PEP estimate year
- **Severity if confirmed**: LOW
- **Suspicion**: `year` 2024 means July 2023-June 2024, but Data Talk's narrator will still write "in 2024". The limitations prefix it sees says the year is not a calendar year, but no per-result line stops the phrasing. Once the planned OASIS calendar-year death topics (`health/oasis/deaths_*` in `topic-status.yaml`) are served, "how many people died in Fulton County in 2024?" can be answered from either dataset with different numbers.
- **Evidence available**: `year_meaning` is served to the narrator as a per-result line with "never write 'in <year>'" handling (`src/datatalk/answerer.py` `_year_meaning_line`). Neither this topic nor NIM declares it. State-level PEP vs OASIS gaps are up to 2.9% (2022).
- **Why uncertain**: `year_meaning` was introduced for a year that labels something other than the measurement period (school-zone ACS figures). Whether a July-June estimate year qualifies is a convention call that would apply to NIM, births and deaths together.
- **Location**: `emit_contract()` in `transform.py` (`write_data_dictionary(..., year_meaning=...)`), and the same in births and NIM
- **If confirmed, suggested fix**: Pass `year_meaning="year is the Census estimate year: 2025 = July 1, 2024 to June 30, 2025, not calendar 2025."` on all three PEP topics (schema custom property outside `schema_hash`; no version bump).

## Notes

- `schema_hash` `4eff596e705a4ec0cdaf4d162faa5e2874814c9374b25adf6f8fd9ea0a9acc3a`. Validation 22 pass / 0 fail / 0 warning. Gold 800 rows in 10 parquet files. Gold sha256 (approve_topic hash) `09e9babb9b4bbb8c31c816037ddd53674c6fe2111d88d72f89084c4e4a5439f0`.
- Risk hypotheses: (1) Asian/PI conflation: N/A, no demographic column. (2) Column-rename typo: N/A, single era; NULL sweep clean. (3) Sentinel year attribution: PASS (§4c above). (4) Derived-row aggregation: N/A, state row from bronze; partition exact. (5) Dedup tie-break: N/A, one vintage. (6) Demographic mutual exclusivity: N/A. (7) Semantically wrong mapping: PASS (only the SUMLEV to level/FIPS mapping, verified; all 159 FKs resolve).
- External evidence: the OASIS comparison used local bronze (`data/bronze/health/oasis/dtt_mortality`, retrieved 2026-10-24; 2024-2025 OASIS figures may themselves still be provisional). The methods statement was read from census.gov via Tavily. Comparison scripts live in this session's scratchpad only. Nothing was edited except this report.
- The same 2023-pattern distribution almost certainly applies to `births` (the methods statement covers both events); its reviewer may want the same Fix 1 language.
