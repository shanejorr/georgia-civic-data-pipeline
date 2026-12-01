# Data Review: births

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a byte-faithful reproduction of the bronze: all 800 gold rows (160 Georgia rows x estimate years 2021-2025) were independently re-derived from `co-est2025-alldata.csv` with Python's `csv` module (Latin-1) and match exactly on `num_births`, `avg_population` and `birth_rate_per_1k` (0 mismatches), the rate reproduces from count / mean(POPESTIMATE{Y-1}, POPESTIMATE{Y}) x 1,000 to 5.4e-9 on every row, and the 159 counties partition the state row exactly in every year. The one required fix is in how the contract's components drive serving, not in the values. The `avg_population` `metric_component: denominator` tag routes this topic to two serving paths that assume a different scale. Executed against this gold, MCP `aggregate(weighted_rate)` returns 0.011601 as the "Birth Rate per 1,000" (1,000x too small), and Data Talk's analysis picks its Poisson fit, which reports per 100,000 (1,142 for Fulton against the column's 11.42). The sibling `census/pep/deaths` transform, built from the same bronze, tags the numerator alone for exactly this reason. v1 parity: N/A (census domain; `docs/rebuild/v1-baseline.yaml` has no census entries).

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| (none) | 0 | — | — | N/A: `categorical_mappings` is `{}`; the topic has no categorical columns (no demographic, no breakdown) |

- 2a-2d (completeness, semantic correctness, contract cross-check, unmapped): N/A, no recode maps exist. The only interpretive mappings are structural and are verified below: `SUMLEV` 040 -> state row (all geography NULL) and 050 -> county row with `county_fips = STATE + COUNTY`; the column suffix -> `year`.
- 2e Asian/PI conflation (Risk 1): N/A. There is no `demographic` column (`_validation.json`: "No demographic column (skipped)").
- 2f Demographic mutual exclusivity (Risk 6): N/A, same reason.

Row-count reconciliation (manifest `row_counts`, plus an actual parquet count):

| year | bronze (Georgia rows) | filtered | gold | expansion |
|---|---|---|---|---|
| 2021 | 160 | 0 | 160 | 1.0 |
| 2022 | 160 | 0 | 160 | 1.0 |
| 2023 | 160 | 0 | 160 | 1.0 |
| 2024 | 160 | 0 | 160 | 1.0 |
| 2025 | 160 | 0 | 160 | 1.0 |
| total | 800 | 0 | 800 | |

Assessment: correct. The national file has 3,195 rows. The Georgia filter keeps 160 and drops 3,035, which is recorded as a manifest note (`georgia_filter`) rather than a per-year filter event, because it acts on the wide file. An independent read gives the same result: 160 rows with `STATE == '13'`, 160 with `STNAME == 'Georgia'`, SUMLEV values only `040`/`050`. The actual parquet row count is 800, equal to `total_gold`. All expected years (2021-2025) are present. 2020 is dropped as the partial April-June period, recorded in `dropped_partial_period_columns`, with the Georgia state row at 29,838, matching the bronze addendum. `read_loss` is absent, meaning zero events.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| column suffix 2021-2025 | `year` | MAPPED (estimate year; layout PDF: "BIRTHS2025 Births in period 7/1/2024 to 6/30/2025") |
| `STATE` + `COUNTY` | `county_fips` | MAPPED (NULL on the SUMLEV 040 row) |
| — | `district_code`, `tract_geoid` | MAPPED as always NULL (no sub-county geography; quality checks enforce) |
| `BIRTHS2021`-`BIRTHS2025` | `num_births` | MAPPED (Int64, strict cast) |
| `RBIRTH2021`-`RBIRTH2025` | `birth_rate_per_1k` | MAPPED (Float64, verbatim) |
| `POPESTIMATE2020`-`POPESTIMATE2025` | `avg_population` | MAPPED as derived mean of Y-1 and Y (see Fix 1 on its component tag) |
| `BIRTHS2020` | — | CORRECTLY EXCLUDED (partial April-June 2020, no rate; addendum and domain guide) |
| `SUMLEV` | — | CORRECTLY EXCLUDED (becomes `detail_level` and the NULL pattern) |
| `REGION`, `DIVISION`, `STNAME`, `CTYNAME` | — | CORRECTLY EXCLUDED (constant or dimension attributes) |
| `DEATHS*`, `RDEATH*`, `NATURALCHG*`, `RNATURALCHG*`, migration, residual, GQ, `NPOPCHG*`, `ESTIMATESBASE2020` | — | CORRECTLY EXCLUDED (other measure families per the addendum's family table) |
| non-Georgia rows | — | CORRECTLY EXCLUDED |

No fabricated gold column. Every gold column traces to bronze.

Contract prose fidelity: no contradiction with `bronze-data-structure.md` or the layout PDF. The following checks agree:
- Year meaning: "2025 = July 1, 2024 to June 30, 2025".
- 2020 dropped.
- Vintage 2025, "released March 2026" (PDF: "Release date: March 2026").
- No suppression, no NULLs (addendum: "zero nulls, zero blanks").
- "boundaries as of January 1, 2025" (PDF).
- Rate definition (PDF p. 4: "dividing by the average of the July 1 beginning and ending resident total populations ... multiplying by one thousand").
- "the 159 county values sum exactly" (addendum).

The claim "the newest full-detail records Vintage 2025 uses are for calendar year 2023" is not in the bronze doc, but the V2025 methods statement confirms it: "the most current full-detail birth and death data used in Vintage 2025 are from calendar year 2023". It is accurate, though understated for county 2025 figures (Judgment Call 2).

## Value-Level Spot Checks

All bronze values below are quoted from `co-est2025-alldata.csv` (Latin-1, read with `csv.DictReader`). The expected transform is: `num_births = BIRTHS{Y}`, `avg_population = (POPESTIMATE{Y-1} + POPESTIMATE{Y}) / 2`, `birth_rate_per_1k = RBIRTH{Y}`.

Extreme rows first (from the manifest's per-year max/min, county rows):

| trace | bronze | expected | gold | verdict |
|---|---|---|---|---|
| global max `num_births`, county (Fulton 13121, 2025) | `BIRTHS2025=12501`, `POPESTIMATE2024=1090468`, `POPESTIMATE2025=1098791`, `RBIRTH2025=11.42030249` | 12501 / 1094629.5 / 11.42030249 | (2025, '13121', 12501, 1094629.5, 11.42030249) | MATCH |
| max of all rows (state row, 2025) | `BIRTHS2025=126446`, `POPESTIMATE2024=11204208`, `POPESTIMATE2025=11302748`, `RBIRTH2025=11.23617072` | 126446 / 11253478.0 / 11.23617072 | (2025, None, 126446, 11253478.0, 11.23617072) | MATCH |
| global min `num_births` and min `avg_population` (Taliaferro 13265, 2022 / 2021) | `BIRTHS2022=12`, `BIRTHS2021=16`, `POPESTIMATE2020=1558`, `2021=1569`, `2022=1602`, `RBIRTH2022=7.56859035`, `RBIRTH2021=10.23345059` | 2022: 12 / 1585.5 / 7.56859035; 2021: 16 / 1563.5 / 10.23345059 | (2022, '13265', 12, 1585.5, 7.56859035); (2021, '13265', 16, 1563.5, 10.23345059) | MATCH |
| global max `birth_rate_per_1k` (Chattahoochee 13053, 2022) | `BIRTHS2022=194`, `POPESTIMATE2021=9015`, `2022=8718`, `RBIRTH2022=21.88011053` | 194 / 8866.5 / 21.88011053 | (2022, '13053', 194, 8866.5, 21.88011053) | MATCH (extreme but plausible: the Fort Moore county, young military population) |
| global min `birth_rate_per_1k` (Crawford 13079, 2021) | `BIRTHS2021=54`, `POPESTIMATE2020=12093`, `2021=12112`, `RBIRTH2021=4.46188804` | 54 / 12102.5 / 4.46188804 | (2021, '13079', 54, 12102.5, 4.46188804) | MATCH (low against Crawford's 88/70/81/81 later, but published as is; small-county variation, preserved correctly) |
| 2025 min rate (Hancock 13141) | `BIRTHS2025=46`, `POPESTIMATE2024=8734`, `2025=8682`, `RBIRTH2025=5.282498852` | 46 / 8708.0 / 5.282498852 | (2025, '13141', 46, 8708.0, 5.282498852) | MATCH |

Ordinary traces (single era, so one per geography level):

| trace | bronze | gold | verdict |
|---|---|---|---|
| Gwinnett 13135, 2023 | `BIRTHS2023=11060`, `POPESTIMATE2022=979814`, `2023=992058`, `RBIRTH2023=11.21776667` | (2023, '13135', 11060, 985936.0, 11.21776667) | MATCH |
| State row, 2021 (first served year; denominator uses POPESTIMATE2020) | `BIRTHS2021=121375`, `POPESTIMATE2020=10732595`, `2021=10793038`, `RBIRTH2021=11.27725257` | (2021, None, 121375, 10762816.5, 11.27725257) | MATCH (matches the addendum's worked example) |

Full reconciliation (executed): `compared 800 gold rows 800 mismatches 0`; `max |count*1000/avgpop - RBIRTH| = 5.44e-09`. Alternative denominators fit far worse (POPESTIMATE{Y} alone: max deviation 0.80; Y-1 alone: 0.71; ESTIMATESBASE2020 in place of POPESTIMATE2020 for 2021: 0.083), so the Y-1/Y pairing is the source's own.

- 4c Sentinel year attribution (Risk 3): PASS. Year comes only from the column suffix in a `for year in SERVED_YEARS` loop. `BIRTHS{Y}`, `RBIRTH{Y}` and `POPESTIMATE{Y-1..Y}` are paired by construction, and every row's rate reproduction would fail on a mispair. The year-bearing literals in `transform.py` are prose and the `PARTIAL_PERIOD_YEAR = 2020` constant only.
- 4d Aggregate reconciliation (Risk 4): PASS. The state row comes from bronze (SUMLEV 040), not derived. County sum vs state row for births: 121375/125747/126265/125708/126446, county sum = state row in all 5 years. For `avg_population`: 10762816.5 / 10861515.0 / 10996830.5 / 11133938.5 / 11253478.0, equal in all 5 years (manifest `county_sum_vs_state_row`, all `match: true`). No `.mean()` over rates anywhere.
- 4e Dedup tie-break (Risk 5): N/A. There is one file and one vintage, so no overlap years. `assert_no_natural_key_collisions` passes, and the dedup is a documented no-op.
- 4f Suppression semantics: N/A. Bronze has no suppression markers (bronze doc: "None. Every value column is fully numeric"). The strict casts would hard-fail on a non-numeric cell. Minimum county births is 12, with no zeros.

## Validation Cross-Read

- `_validation.json`: `passed: true`, 22 pass / 0 fail / 0 warning. Passing checks include `contract_parquet_schema` (10 files), `contract_quality_sql` (11 checks), `grain_uniqueness`, and `foreign_keys` (`county_fips -> counties: all 159 keys resolve`; district/tract unpopulated). No warnings to explain.
- Freshness: transform mtime 03:17:54Z is before manifest `generated_at` 03:17:55Z, which is before validation 03:21:30Z. FRESH. Bronze freshness gate: "PASS: all 2 bronze file checksums match; no unanalyzed files". CSV sha256 `4f5a499d...f35d5` matches the checksum table.
- Contract `schema_hash`: `96b6d091efcc8c7355d007db3a4c34721e2a3f2bd3e9dccecf7565d0c845c041`, version 1.0.0.
- §4b masking audit: PASS. There are no `_null_*` helpers, no `record_masked`, and no `masked_values` section. Births are non-negative counts, and the derived `>= 0` checks on all three metrics keep any future impossible value enforceable.
- §15b coverage: PASS. The authored checks cover the real invariants:
  - the strict county->state partition for both `num_births` and `avg_population`;
  - the 1 state + 159 county shape;
  - rate = count x 1000 / avg_population within 1e-6, with avg_population > 0;
  - metrics never NULL;
  - district/tract always NULL.

  No obvious invariant is missing. If Fix 1 drops `avg_population`, the rate-reproduction check needs a replacement, as noted in the fix.
- v1 parity: `v1 baseline has census/pep/births: False | any census keys: []`. N/A, no v1 baseline.

## Cross-Era Consistency

- One era (Vintage 2025), no overlap years.
- Cross-year NULL sweep (3c, Risk 2): `sweep done` with no FLAG or INVESTIGATE lines. Every metric is 0% NULL in every year (manifest `null_count: 0` throughout).
- Year-over-year continuity (3d), state row:
  - Births: 121,375 / 125,747 / 126,265 / 125,708 / 126,446.
  - Rates: 11.28 / 11.58 / 11.48 / 11.29 / 11.24.
  - `avg_population` grows about 1% a year.

  No jump above 10x and no revert pattern. The 2021 low is the July 2020-June 2021 pandemic period.
- County-level 2024->2025 movement is artificially flat:

  | year pair | county counts unchanged | median relative change | counties with rate change under 1% |
  |---|---|---|---|
  | 2021->2022 | 2/159 | 6.3% | 10.7% |
  | 2022->2023 | 2/159 | 7.2% | 5.7% |
  | 2023->2024 | 5/159 | 3.8% | 15.1% |
  | 2024->2025 | 31/159 | 0.66% | 51.6% |

  This is not a transform defect, since gold equals bronze. It is how the Census builds the newest year: the V2025 methods statement says it distributes "the monthly state provisional totals for 2024 and 2025 using characteristic and geographic distributions from the last year of final data (2023)". See Judgment Call 2.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | `require_columns` hard-fails on any missing `POPESTIMATE2020-2025`, `BIRTHS2021-2025` or `RBIRTH2021-2025` |
| Era routing | N/A | One pinned vintage file (`CSV_FILE` imported from NIM's `download.py`), never a glob |
| Filter logic logged + justified | PASS | Georgia filter logged and noted; an unknown SUMLEV in Georgia rows raises |
| Normalization map completeness | N/A | No categoricals |
| `strict=False` casts | PASS | All metric casts `strict=True` (none lax) |
| Dedup keys + tie-break | PASS | Two level-keyed dedup maps; documented no-op; collision guard runs first |
| Year extraction | PASS | Suffix loop over `SERVED_YEARS = 2021..2025`; denominator uses Y-1 and Y |
| §4b masks (Step 5b) | PASS | None needed or present |
| §4c component tagging -> serving scale | HIGH | `avg_population` as `denominator` routes the topic to `weighted_rate` (no per-1,000 factor) and the Poisson fit (per 100,000); see Fix 1 |

## Required Fixes

### Fix 1: The avg_population denominator tag makes MCP and Data Talk serve the birth rate at the wrong scale
- **Severity**: HIGH
- **Issue**: The contract tags `num_births` as `numerator` and the derived `avg_population` as `denominator` of the per-1,000 key metric. Two consumers read that pair and neither applies the per-1,000 factor that sits only in the column name:
  - **MCP `aggregate(agg='weighted_rate')`** returns SUM(num) / SUM(den), which is births per person, labeled as the key metric `birth_rate_per_1k` with `unit: rate_per_population`. The Data Talk planner can emit `agg: weighted_rate` (`digest.py` agg enum), so a "combined birth rate of these counties" answer would show 0.0116 under "Birth Rate per 1,000".
  - **Data Talk analysis** dispatches `rate_per_population` + numerator + denominator to `FAMILY_POISSON_RATE` (`catalog.model_family`). `stats.compare_poisson_rate` and `trend_poisson_rate` then report per 100,000 (`per=100_000` default; the engine never passes `per`). Group values come back at 100x the column's own scale, tagged only `unit: rate_per_population`. Nothing in `answerer.py`, `system_prompt.txt` or the frontend states the scale.

  `catalog.py` names this hazard directly: "A per-1,000 metric would need `per` threaded through from the topic before it could be dispatched here, or the fit would report 100x the column's own scale." Births would be the first served topic to reach it. NIM's rate is `signed_rate_per_population`, which goes to WLS, so the precedent the transform cites never exercised the Poisson path.

  Against §4c the choice is arguable at best ("flag only the components the source actually publishes"; the mean population is not a published column). It is also inconsistent with the sibling `census/pep/deaths`, built from the same bronze in the same batch, which tags `num_deaths` as numerator ALONE for exactly this reason (its docstring, "metric_component decision (§4c)").
- **Evidence**: Executed in-process against this gold (local preview registry, `PREVIEW_UNAPPROVED_TOPICS=census/pep/births`, usage logging off):
  - `tools.aggregate(topic='births', main_topic='census', metric='birth_rate_per_1k', agg='weighted_rate', filters={'county_fips': ['13121','13089','13067']}, year=2025, detail='counties')` returned `{"num_births_sum": 30851, "avg_population_sum": 2659230.5, ..., "birth_rate_per_1k_weighted_rate": 0.011601}`, with column meta `"unit": "rate_per_population", "is_key_metric": true`. The correct pooled rate is 11.601 per 1,000.
  - `catalog.topic_family(births spec)` returned `family: poisson_rate`.
  - `stats.compare_poisson_rate(['Fulton','DeKalb'], [12501, 9000], [1094629.5, 770000.0])` returned `[('Fulton', 1142.03), ('DeKalb', 1168.83)]`, against Fulton's served `birth_rate_per_1k` of 11.42030249.
- **Location**: `src/etl/census/pep/births/transform.py`: the `COLUMNS` entries for `num_births` / `avg_population` (`metric_component`), `QUALITY_CHECKS` (`county_avg_population_sums_to_state_row_per_year`, `birth_rate_reproduces_from_count_and_avg_population`), the `usage=` text in `emit_contract`, and the module docstring's "Key metric + components (§4c)" bullet.
- **Suggested fix**: Match the deaths sibling.
  1. Keep `num_births` as `metric_component: numerator`. Drop the `avg_population` column (STANDARD_COLUMNS, TARGET_TYPES, METRIC_COLUMNS, COLUMNS) so the topic stays one measure family with no orphan metric.
  2. Keep the denominator at build time only. Hard-fail if any row's `|RBIRTH - BIRTHS*1000/mean(POPESTIMATE{Y-1},POPESTIMATE{Y})| > 1e-6`, and record the max deviation as a manifest note.
  3. Replace the two `avg_population` quality checks with deaths' "implied population partitions to the state row" check (num_births * 1000 / rate summed over counties ≈ the state row's, within 1 person).
  4. Rewrite `usage`. Pooling across counties then needs a population from another topic, and county rates are never averaged.
  5. Re-run the transform. With no denominator, MCP returns `WEIGHTED_RATE_UNAVAILABLE` and Data Talk uses WLS on the published rates, as for deaths.

  If Shane prefers keeping the denominator, see Judgment Call 1. In that case the fix is platform code, and deaths should add the denominator too. Either way, the two PEP siblings must end up with the same convention.

## NEEDS_JUDGMENT

### Judgment Call 1: Keep the derived denominator for all PEP rates and fix the platform's per-N scale instead
- **Severity if confirmed**: MEDIUM
- **Suspicion**: Fix 1's transform-level remedy gives up Data Talk's Poisson rate model and the published pooling formula for births. The alternative is to thread a per-N factor from the contract into MCP `weighted_rate` and the Data Talk Poisson fit (`stats.py` `per`, `engine.py` call sites, `script.py` PARAMS), then keep `avg_population` on births and add it to deaths. The approved NIM topic is already exposed to the `weighted_rate` half of this problem in production.
- **Evidence available**: The same probe on the served NIM topic: `tools.aggregate(topic='net_international_migration', agg='weighted_rate', filters={'county_fips': ['13121','13135']}, year=2025, detail='counties')` returned `net_international_migration_rate_per_1k_weighted_rate: 0.007665`, a per-person figure labeled per 1,000. A grep of `src/mcp`, `src/datatalk` and `src/api` for any per-N handling (`per_1k`, `per_100k`, scale factor) finds none outside `stats.py`'s default.
- **Why uncertain**: This is a product and architecture choice: transform-level consistency now, versus a platform change that preserves richer analysis. It is outside a data review's remit to pick, and the platform change touches shared serving code.
- **Location**: `src/mcp/tools.py` (`aggregate`, weighted_rate branch), `src/datatalk/analysis/{catalog,engine,stats,script}.py`, `contracts/census/net_international_migration.odcs.yaml`.
- **If confirmed, suggested fix**: Add a per-N contract property for `rate_per_population` / `signed_rate_per_population` columns, or parse it from the `_per_1k` / `_per_100k` name suffix. Apply it in `weighted_rate` and pass it as `per` to the Poisson fits and the reproduction script. Then births keeps its denominator, deaths adds one, and NIM's live `weighted_rate` is corrected. Regardless of the births decision, NIM's production `weighted_rate` mis-scale deserves its own ticket.

### Judgment Call 2: County 2025 births are the state's provisional total spread by 2023 county shares; the caveat understates it and Data Talk never sees it
- **Severity if confirmed**: MEDIUM
- **Suspicion**: Users comparing a county's 2024 and 2025 births (or running a trend through 2025) will read a model artifact as an observed change, or as "no change". `limitations` says 2024 and 2025 "rest partly on provisional NCHS data and the Census Bureau's own short-term projections". For estimate year 2025 at county level, the figures contain no county-observed births at all, and about half of 2024 is the same. That sentence starts at character 729 of `limitations`, while Data Talk's narrator receives only a sentence-truncated 500-character prefix. Executed: `_truncate_at_sentence(LIMITATIONS, 500)` returns 471 characters ending at "...differenced against an earlier vintage." So the provisional caveat is dropped, despite the transform comment saying the provisional years lead.
- **Evidence available**:
  - V2025 methods statement: "We distribute the monthly state provisional totals for 2024 and 2025 using characteristic and geographic distributions from the last year of final data (2023)... The final county data are controlled to resulting state values."
  - Data signature: 2024->2025 has 31 of 159 county counts unchanged (2 to 5 in earlier pairs) and a median |relative change| of 0.66% (3.8% to 7.2% earlier). The county rate changes less than 1% for 51.6% of counties (5.7% to 15.1% earlier).
  - Example: Baker 25 -> 25, Chattahoochee 159 -> 159, Crawford 81 -> 81, Stewart 39 -> 39.
- **Why uncertain**: The data is served exactly as the Census publishes it, and the contract does not contradict the bronze doc. Whether to sharpen served prose, and how to fit it into the 500-character window, is an editorial call.
- **Location**: `LIMITATIONS` and the `num_births` / `year` descriptions in `transform.py`.
- **If confirmed, suggested fix**: Shorten the first two sentences so a compact caveat lands inside 500 characters. For example: "County figures for 2025, and for January-June 2024, are Georgia's provisional total split by each county's 2023 pattern, so a county's change from 2024 to 2025 is not an observed change." Mirror it in the `num_births` description. The deaths sibling likely needs the same line, since the methods statement treats deaths the same way.

### Judgment Call 3: Declare `year_meaning` for the July-June estimate year
- **Severity if confirmed**: LOW
- **Suspicion**: The narrator's `year_meaning:` line is the mechanism that stops Data Talk writing "in 2025" for a figure that covers July 2024-June 2025. `limitations` states the year meaning, but only `year_meaning` produces the per-result narrator line, the Excel "What the year means" row and the Data Explorer "About the year" note.
- **Evidence available**: `grep -rl year_meaning contracts/` lists only the four school-zone contracts. NIM and deaths do not declare it either, so this is a PEP-wide convention question, not a births defect.
- **Why uncertain**: The CLAUDE.md wording ("a topic whose `year` labels something other than when its figures were measured") arguably fits a period-end label only loosely, and the precedent omits it.
- **Location**: `emit_contract()` in `transform.py` (and the two sibling PEP transforms).
- **If confirmed, suggested fix**: Pass `year_meaning="year is the Census estimate year ending June 30: 2025 covers July 1, 2024 to June 30, 2025."` on all three PEP topics together.

## Notes

- `schema_hash`: `96b6d091efcc8c7355d007db3a4c34721e2a3f2bd3e9dccecf7565d0c845c041`. Validation: 22 pass / 0 fail / 0 warning, `contract_quality_sql` 11/11.
- Risk hypotheses:
  1. Asian/PI conflation: N/A.
  2. Rename typo: PASS (no NULL columns).
  3. Sentinel year: PASS.
  4. Derived aggregation: PASS (state row published; exact partition).
  5. Dedup inversion: N/A.
  6. Mutual exclusivity: N/A.
  7. Semantic mapping: PASS (SUMLEV and suffix mappings verified on all 800 rows).
- §4c verdict on the key metric itself: PASS. `birth_rate_per_1k` (`rate_per_population`) is the right headline (comparable across counties, published verbatim), with `num_births` as its numerator. Only the denominator tag is at issue (Fix 1 / Judgment Call 1).
- Methodology sources consulted: the layout PDF in bronze; the Census V2025 methods statement (`www2.census.gov/.../methods-statement-v2025.pdf`); the Census blog "Annual Updates to the Data and Methodology Used to Produce Population Estimates" (January 2026), which says "final, full birth and death records are two years behind ... for Vintage 2025, we will use data from 2023".
- The serving probes used a local preview registry with `USAGE_LOG_ENABLED=false` and `USAGE_SINK=none`. Nothing was written to the usage log, and no repo file other than this report was modified.
