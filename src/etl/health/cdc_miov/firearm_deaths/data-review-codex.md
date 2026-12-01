# Data Review: firearm_deaths

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 954 annual firearm observations and all 7,632 output field values reconcile to bronze. One medium-severity correction is required to the contract's explanation of the 43 rates withheld as unstable; their numeric NULL handling is correct.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both bronze checksums pass; current transform and shared input helpers predate the manifest; validation follows the manifest; the current transformation reproduced gold in memory without writing artifacts.
- Exhaustive reconciliation: independently decoded every annual `FA_Deaths` CSV record using Python's CSV reader, then compared every key, metric, interval bound and boolean against actual Parquet. Missing keys: 0; extra keys: 0; duplicate keys: 0; mismatched fields: 0.
- Accounting: 6,678 input records minus 5,565 other-intent records minus 159 provisional firearm TTM records equals 954 gold records. No unexplained loss, expansion, invented observations or reconstructed suppressed counts.
- Validation: the saved report and an independent `run_topic_validation(..., write_report=False)` both report 20 pass, 0 fail, 0 warning. All 13 contract SQL checks pass. Those checks do not verify the publisher's explanation of a missing value.

## Files Reviewed

- Transform: `src/etl/health/cdc_miov/firearm_deaths/transform.py`.
- Shared implementation: `src/etl/health/cdc_miov/_miov.py`; the imported `implied_population_check` in `src/etl/health/cdc_miov/overdose_deaths/transform.py:288`.
- Contract: `contracts/health/firearm_deaths.odcs.yaml`.
- Shared bronze, resolved from `topic-status.yaml`: `data/bronze/health/cdc_miov/miov_county/`.
- Bronze data: `data/bronze/health/cdc_miov/miov_county/miov_county_psx4-wq38_2026-10-24.csv` — all 6,678 records, all 12 columns, one schema era.
- Bronze metadata: `data/bronze/health/cdc_miov/miov_county/miov_county_metadata_psx4-wq38_2026-10-24.json` — publisher descriptions and the attachment identifier for its data dictionary.
- Bronze documentation: `data/bronze/health/cdc_miov/miov_county/bronze-data-structure.md` and `_provenance.md`.
- Gold: `data/gold/health/firearm_deaths/year=2019/counties.parquet`, `year=2020/counties.parquet`, `year=2021/counties.parquet`, `year=2022/counties.parquet`, `year=2023/counties.parquet`, `year=2024/counties.parquet` — 159 rows each. All six files were inspected directly; no other gold Parquet exists.
- Manifest: `data/gold/health/firearm_deaths/_transform_manifest.json`.
- Validation report: `data/gold/health/firearm_deaths/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `data/gold/_dimensions/tracts.parquet`; FK declarations and contract-reader logic.
- Supporting context: `CLAUDE.md`/its `AGENTS.md` symlink, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md` F1, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the standards, checklist and workflow skill files required by the review skill.
- Relevant utilities: `src/utils/readers.py`, `transformers.py`, `metadata.py`, `contract_emitter.py`, `contract_reader.py`, and `validators.py`.
- Publisher verification: [CDC MIOV methods, dated February 23, 2026](https://www.cdc.gov/injury-violence-data/about/index.html), and [Injury_DataDictionary.xlsx](https://data.cdc.gov/api/views/psx4-wq38/files/4cd4fb74-439d-434e-8363-912cb84d1bcc?download=true&filename=Injury_DataDictionary.xlsx), attachment identifier recorded in the bronze metadata. The workbook was fetched and inspected in memory only; no source file was added or changed.
- Independence: no prior Claude, Codex or Kimi review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all six files exactly match the eight contract properties, in order, and the current transform's declarations.
- Column roles and grain: PASS — `year` + `county_fips` + nullable `tract_geoid`; one observation per county/calendar year. The boolean `rate_modeled` is an annotation explicitly excluded from the grain. All 954 grain tuples are unique.
- Metric units and derived quality checks: PASS — the rate and both interval bounds use `rate_per_population`, preserving deaths per 100,000; `num_deaths` uses `count`. Exactly one key metric, `death_rate_per_100k`. No population is published and modeled rates are not a ratio of published counts, so the health-domain decision to omit `metric_component` and `pooled_rates` is appropriate. All four nonnegative guards are present.
- Metric NULL semantics: FAIL — the inherited text describes `-999` as the model producing no estimate, whereas CDC identifies an unstable rate withheld from publication. See Fix 1. This changes the served explanation, not the numeric conversion.
- Categorical enums: N/A — no string categorical survives selection of this single intent. The sole categorical-role annotation has the native boolean domain, observed as exactly false/true; its two recodes are exhaustive.
- Detail levels and layout metadata: PASS — `counties` only, default `counties`, partition `year`, path `health/firearm_deaths/year={year}/{detail}.parquet`, matching local and S3 servers; 2019–2024 available, no gaps or state/tract outputs.
- Foreign-key descriptors: PASS — global `county_fips -> counties.county_fips`, `tract_geoid -> tracts.tract_geoid`. All counties resolve; the tract FK is intentionally NULL on every row.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22` equals the contract hash. Current declaration types/order match Parquet. The prose correction does not require a schema/version change.

Actual schema, in file order:

| Column | Polars type | Role / lineage |
|---|---|---|
| year | Int32 | Calendar `period`, not snapshot date |
| county_fips | String | `geoid` unchanged |
| tract_geoid | String | Explicit NULL, county-only domain shape |
| death_rate_per_100k | Float64 | `rate`, sentinel to NULL, otherwise rounded to published 0.1 precision |
| death_rate_per_100k_ci_lower | Float64 | First bound of `rate_m_ci`, or NULL |
| death_rate_per_100k_ci_upper | Float64 | Second bound of `rate_m_ci`, or NULL |
| num_deaths | Int64 | Integer `count_sup`, with `1-9` to NULL |
| rate_modeled | Boolean | `rate_m` 0/1 to false/true; outside grain |

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-28T09:46:33.784174+00:00`; validation `2026-10-28T09:47:28.987589+00:00`, `passed: true`. Transform mtime `09:46:24.479884+00:00`; shared `_miov.py` mtime `08:56:25.244707+00:00`; imported sibling mtime `09:12:26.546656+00:00`. Contract emission and all gold writes precede validation.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — every saved check passed, independently confirmed with report writing disabled. No changes were made to the saved validation report.
- Validator warnings explained: N/A — no warnings. High count-NULL and interval-NULL fractions match explicit source markers in every year, rather than a parsing/rename failure.
- §15b quality-check coverage (cross-column invariants authored): PASS — eight authored checks enforce rate-in-interval, count suppression iff modeled, paired interval bounds exactly on published modeled rates, observed-rate presence, published counts zero or at least ten, zero-count/rate equivalence, 159 counties per year, year floor and county-only geography. Together with nonempty and four automatic unit checks, the contract has 13 SQL checks. Cross-intent subset checks appropriately run on bronze because those intents belong to separate gold topics. Fix 1 also applies to the explanatory text of the interval check, whose SQL is correct.

## Manifest Verification

- Files processed coverage: PASS — the sole data CSV's filename, row count and exact 12-column header match the manifest. Metadata JSON is expressly documented as not read as observations. There are no superseded snapshots or unanalyzed bronze files.
- Categorical and recode coverage: PASS — actual annual firearm raw flags `0.000000000000000 -> false` (357 rows) and `1.000000000000000 -> true` (597 rows) match both manifest map entries, bronze distincts and gold values. `unmapped_count: 0`. Rebuilding the map in memory exactly reproduced the saved entry.
- Row-count reconciliation: PASS — total bronze 6,678, explicit filters 5,724, gold 954; every annual year is 954 - 795 = 159. The TTM end year 2026 is accounting-only: 954 - 795 - 159 = 0. `files_processed.year: 2026` labels the multi-period snapshot's maximum attributed year, not the annual gold's observation year.
- Metric stats sanity: PASS — all counts, NULL counts, minima and maxima reconcile. Summary means agree to the manifest's four-decimal reporting precision subject to floating summation order: 2019 upper-CI mean is exactly 29.68125 in decimal arithmetic; the saved 29.6813 versus a sorted-Parquet reduction of 29.6812 differs only at the final rounding digit. No cell differs and no transform fix is warranted for this summary artifact.
- Read loss: PASS — 6,678 physical CSV data lines, 6,678 independently parsed records, 6,678 shared-reader records; no read-loss events, masks or reclassifications.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one county-only snapshot, six intents with 1,113 records each, seven periods with 954 records each. Every intent/period has exactly 159 counties.
- Filter accounting: PASS — `select_intents` removes the five sibling-intent observations for every county/period, 5,565 total. `drop_trailing_window` removes 159 `FA_Deaths` TTM observations for June 2025–May 2026; these are provisional and not calendar years. Both removals have per-year manifest counts and explicit reasons. No rate/count-NULL rows are filtered.
- Join accounting: PASS — no gold-producing merge, dimension enrichment or crosswalk lookup occurs. `geoid` is copied directly. A read-only downstream county join has right-side cardinality 159 rows/159 unique keys, zero unmatched keys on either side, and preserves 954 rows. The tract dimension has 2,796 unique keys; no populated tract FK is present to join.
- Deduplication accounting: PASS — raw `(geoid, intent, period)` duplicate groups: 0; annual firearm `(county_fips, year)` duplicate groups before and after dedup: 0. The explicit highest-published-rate tie-break never selects between competing rows. Harmonization, collision guard, dedup and geography nulling all preserve 954 rows.
- Aggregation/unpivot accounting: PASS — bronze is already long. Each retained input observation produces exactly one gold row; interval-string splitting adds columns, not rows. No aggregate, residual or synthesized row is written. The separate source check groups 2,862 firearm total/subset records into 954 county-years only to validate consistency and produce manifest notes; source uniqueness proves each `.first()` selects exactly one record. One-frame concatenation preserves 954 rows.

| Source period | Read, all intents | Other intents removed | Firearm TTM removed | Annual gold | Detail |
|---|---:|---:|---:|---:|---|
| 2019 | 954 | 795 | 0 | 159 | counties |
| 2020 | 954 | 795 | 0 | 159 | counties |
| 2021 | 954 | 795 | 0 | 159 | counties |
| 2022 | 954 | 795 | 0 | 159 | counties |
| 2023 | 954 | 795 | 0 | 159 | counties |
| 2024 | 954 | 795 | 0 | 159 | counties |
| TTM, end year 2026 | 954 | 795 | 159 | 0 | excluded |
| **Total** | **6,678** | **5,565** | **159** | **954** | |

Observed annual output accounting, independently reconciled to the source:

| Year | Withheld counts / modeled flag true | Rate NULL | Each CI bound NULL | Real zero counts | Sum of published counts only |
|---|---:|---:|---:|---:|---:|
| 2019 | 101 | 5 | 63 | 17 | 1,315 |
| 2020 | 98 | 9 | 70 | 13 | 1,532 |
| 2021 | 96 | 8 | 71 | 18 | 1,809 |
| 2022 | 101 | 7 | 65 | 8 | 1,798 |
| 2023 | 101 | 4 | 62 | 15 | 1,679 |
| 2024 | 100 | 10 | 69 | 14 | 1,599 |
| **Total** | **597** | **43** | **400** | **85** | **9,732** |

The last column is a preservation check, not a Georgia total: each year omits withheld counts. Of 597 modeled-regime rows, 554 publish a rate with both bounds and 43 publish `-999`. Of 357 observed-rate rows, every interval is absent in bronze. Thus each bound's 400 NULLs are exactly 357 absent observed intervals + 43 unstable intervals. All 85 published zero counts retain rate 0 and flag false.

## Reconciliation Checks

- Artifact freshness: PASS — both SHA-256 checksums match the profile/provenance; no current inventory drift. CSV `8e319472330714d89bf7ce7b71b05c22ad00d636ca185dee4b573f0bea29c20d`; metadata JSON `0e1c7eedd231eca4259e0735947652bf78cfb9d65000baeb6712a585f7ae8c1c`.
- Contract freshness: PASS — in-memory current declarations and current transformation match contract/Parquet, and recomputed schema hash matches. No `_metadata.json` dependency.
- Year coverage: PASS — exactly 2019–2024, 159 counties every year; no snapshot-date or TTM year becomes an annual observation. Earliest and latest years share one schema era and were both traced.
- Row preservation: PASS — all 954 annual firearm rows preserved; all 5,724 exclusions have an explicit source/domain rationale. No missing/extra key or unexpected output file.
- Column coverage: PASS — every source fact key/metric/annotation has a traceable disposition; see the lineage table below.
- Recode accuracy: PASS — flag recodes are exhaustive and semantically exact; `FA_Deaths` is explicitly selected, not confused with its suicide/homicide subsets. No fallback labels or default numeric values.
- Asian-family demographic recodes (§5b): N/A — no demographic source breakdown or gold demographic column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows or synthesized subgroup rollups.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization/collision occurs.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): FAIL, cosmetic only — `rate_modeled` follows the metrics rather than preceding them. The emitted contract and all six files consistently use that order, and the flag is outside the grain; no value, key or downstream positional schema mismatch results. Not a required accuracy fix.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the eight declared fields survive. The health geography GEOIDs are permitted FKs, not redundant descriptive identifiers.
- Canonical column vocabulary (§16): PASS — `num_deaths`, `death_rate_per_100k` and the interval names agree with the shared MIOV schema and preserve the same units.
- Shared categorical utilities applied (§10a): N/A — no academic subject or grade column.
- Tidy long format (§9): PASS — one county-year observation per row; no years, demographics or intent levels embedded as metric columns. Interval bounds describe the same statistic.
- FK keys present in dimension tables (§13): PASS — all 159 county keys resolve, the county dimension is unique, tract FK always NULL; no school/district/demographic keys apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL only for the missing-rate explanation in Fix 1. Grain, boolean filter type, FK targets, key metric and per-100k scale are otherwise coherent.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for values and row handling — strict source-format guards recognize every actual marker before casts; counts are Int64, year Int32, rates Float64 and FIPS String. County geography nulling uses the shared health rules. Pre-export validation and NULL-spike checks precede manifest/export, and generic validation follows contract emission. No impossible value is preserved: negatives are only the explicitly decoded source sentinel. The high observed rate 65.4 is possible and is preserved/documented.

Field-level disposition covers the entire 12-column bronze schema:

| Bronze field | Disposition |
|---|---|
| geoid | Copied unchanged into county_fips; 159 valid county-dimension keys |
| name | County name belongs in the dimension; not written to facts |
| st_geoid, st_name | Constants 13 / Georgia on all 6,678 records; source checks enforce them; excluded |
| intent | Exactly FA_Deaths retained; constant implied by topic; five sibling intents explicitly filtered |
| period | Annual value becomes year; TTM explicitly filtered and recorded under window end year |
| count_sup | num_deaths, with 1-9 decoded to NULL; no residual or invented count |
| rate | death_rate_per_100k, preserving per-100k scale; -999 to NULL |
| rate_m | Boolean rate_modeled; no null flags, default values or unmapped cases |
| rate_m_ci | Two numeric bounds; source absence and -999 become paired NULLs |
| data_as_of | Provenance, checked against the pinned annual date and recorded in manifest/contract |
| ttm_date_range | Defines the excluded provisional window and its manifest accounting year; no annual fact field needed |

Reverse lineage is complete: `tract_geoid = NULL` and internal `detail_level = county` are explicit domain constants; all other gold values come from the fields above. The internal detail column is removed at export.

Independent formula reconciliation of source checks: 172 county-years publish all three firearm counts; 85 are all zero, 107 have firearm total equal to suicide + homicide, and 65 exceed the sum by 1–10. Published totals are 6,603 versus 6,413, agreeing with the manifest. Fulton 2024 is 250 versus 95 + 148 = 243. No residual is served. Separately, for all 261 county-years with at least two observed positive intent counts, the implied population intervals `count * 100000 / (rate ± 0.05)` intersect; no disagreement. These corroborate the crude-rate interpretation without deriving or publishing a population denominator.

## Spot Checks

All source references below are to `data/bronze/health/cdc_miov/miov_county/miov_county_psx4-wq38_2026-10-24.csv`; line numbers include its header. Every matching gold observation is in `data/gold/health/firearm_deaths/year={year}/counties.parquet` with `tract_geoid = NULL`.

### Check 1: Latest annual observed rate

- Bronze: line 5124, Fulton `13121`, `FA_Deaths`, period 2024, count `250`, rate `23.20000000000000`, flag `0.000000000000000`, interval empty.
- Transform path: `build_gold` at `transform.py:436–472`; `_miov.parse_values` at `_miov.py:570–620` copies the key, decodes metrics and flag, and preserves the observation.
- Gold: `(2024, 13121)`, count 250, rate 23.2, both bounds NULL, flag false.
- Result: MATCH — preserved, no percentage rescaling or count aggregation.

### Check 2: Earliest-year modeled rate and withheld count

- Bronze: line 321, Bryan `13029`, `FA_Deaths`, period 2019, count `1-9`, rate `16.40000000000000`, flag `1.000000000000000`, interval `10.0-26.8`.
- Transform path: `build_gold` -> `_miov.parse_values`; count-range recognition and interval parsing at `_miov.py:570–673`.
- Gold: `(2019, 13029)`, count NULL, rate 16.4, bounds 10.0 and 26.8, flag true.
- Result: MATCH — suppression preserved; no midpoint, zero or back-calculated count.

### Check 3: Unstable-rate sentinel

- Bronze: line 5102, Washington `13303`, `FA_Deaths`, period 2024, count `1-9`, rate `-999.0000000000000`, flag `1.000000000000000`, interval `-999`.
- Transform path: `_miov.parse_values` converts the rate sentinel and unparseable-as-interval sentinel into NULLs after checking their joint occurrence; `column_specs`/`limitations_text` subsequently inherit the missing-rate explanation.
- Gold: `(2024, 13303)`, count NULL, rate NULL, both bounds NULL, flag true.
- Result: MATCH for every value and key; MISMATCH in the contract's explanation of the rate/interval NULLs, as detailed in Fix 1. The row remains present.

### Check 4: Real zero

- Bronze: line 327, Baker `13007`, `FA_Deaths`, period 2019, count `0`, rate `0.000000000000000`, flag `0.000000000000000`, interval empty.
- Transform path: `_miov.parse_values`; only `1-9` counts and `-999` rates are nulled.
- Gold: `(2019, 13007)`, count 0, rate 0.0, flag false, both interval bounds NULL.
- Result: MATCH — zero is real and retained, as `null_semantics.zero_is_real: true` states.

### Check 5: Extreme published rate and count

- Bronze: line 3240, Jefferson `13163`, period 2022, count `10`, rate `65.40000000000001`, flag 0 and no interval; line 2262, Fulton `13121`, period 2021, count `258`, rate `24.30000000000000`, flag 0 and no interval.
- Transform path: `_miov.parse_values` rounds only floating representation noise; `check_documented_values` at `transform.py:475–501` pins the maximum-rate observation.
- Gold: Jefferson rate 65.4/count 10; Fulton rate 24.3/count 258. These are respectively the maximum rate and count in current gold.
- Result: MATCH — neither high value is impossible; neither row is dropped or masked.

### Check 6: Interval extrema

- Bronze: line 1404, Barrow `13013`, period 2020, count `1-9`, rate `9.699999999999999`, interval `6.1-15.5`; line 4265, Terrell `13273`, period 2023, count `1-9`, rate `39.20000000000000`, interval `22.4-68.8`; both flags 1.
- Transform path: `_miov.parse_values` splits the source interval and checks lower <= rate <= upper, retaining per-100k units.
- Gold: Barrow rate 9.7, bounds 6.1/15.5; Terrell rate 39.2, bounds 22.4/68.8; both counts NULL and flags true.
- Result: MATCH — global minima/maxima of both bounds trace to source, with no swap or 100-fold scale error.

### Check 7: Provisional-period disposition

- Bronze: line 6078, Fulton `13121`, `FA_Deaths`, period `TTM`, count `197`, rate `18.30000000000000`, window `June, 2025 to May, 2026`, analysis date 2026-10-13.
- Transform path: `_miov._add_years` attributes end year 2026 for accounting; `_miov.drop_trailing_window` at `_miov.py:506–550` explicitly filters it.
- Gold: no TTM observation, no 2025/2026 annual partition, and Fulton 2024 retains its actual annual count 250/rate 23.2. Manifest records all 159 firearm TTM exclusions under 2026.
- Result: MATCH — validly filtered, not misdated as a calendar-year observation.

### Check 8: Other-intent disposition and subset formula

- Bronze: line 4806, Fulton `13121`, `All_Homicide`, 2024, count `181`, rate `16.80000000000000`. The same county/year's firearm total is 250; firearm suicide 95 and firearm homicide 148.
- Transform path: `compare_with_firearm_subsets` at `transform.py:374–433` validates the three firearm values; `_miov.select_intents` filters `All_Homicide` and the other sibling intents before gold construction.
- Gold: firearm total stays 250/23.2; no homicide observation or derived other-intent residual is inserted here. The source-check formula 95 + 148 = 243 <= 250 holds and its summary agrees with the manifest.
- Result: MATCH — sibling-family record validly filtered; grouping is check-only. There is no collapsed-row gold aggregate requiring a rate/weighted-average recomputation.

## Needs Follow-up

- Nonblocking standards detail: `rate_modeled` is a categorical-role boolean after the metrics rather than before them. It is consistently declared/exported there and excluded from row identity. This is an order-only deviation, with no accuracy or join consequence, so it is not included in Required Fixes.
- The inaccurate missing-rate wording originates in the shared MIOV declarations. This report requires correction in this topic's authored contract surface only; the corresponding descriptions in other MIOV topics should be reviewed separately before serving them. Their data accuracy is outside this review's scope.

## Required Fixes

### Fix 1: Describe -999 as an unstable rate withheld by CDC

- **Severity**: MEDIUM
- **Issue**: The emitted contract assigns an unsupported model-failure explanation to missing rates. Its `limitations` says CDC's model gave none, and the rate/interval `null_meaning` fields say the model gave no estimate. CDC identifies these cells as unstable rates suppressed from publication. Downstream REST/MCP/Data Talk consumers receive the inaccurate explanation for 43 county-years even though the NULL values and suppression itself are correct.
- **Evidence**: Bronze CSV line 5102 is Washington County `13303`, 2024, `FA_Deaths`, `count_sup=1-9`, `rate=-999.0000000000000`, `rate_m=1.000000000000000`, `rate_m_ci=-999`. Gold `data/gold/health/firearm_deaths/year=2024/counties.parquet` correctly retains that county-year with all four metrics NULL and flag true. There are 43 such rate/interval pairs across 2019–2024. The data dictionary attached by identifier in the bronze metadata, County sheet rows 12 and 14, defines `-999: Unstable Rate`. [CDC's MIOV methods](https://www.cdc.gov/injury-violence-data/about/index.html) explains that modeled rates are withheld when smoothing moves them too far between map percentile categories. That is a publication/stability rule, not evidence that the model generated no estimate. `transform.py:271` inserts `_miov.MODEL_SENTENCE`; `column_specs` imports the shared NULL explanations unchanged; `emit_contract` also imports an interval-check description with the same unsupported explanation. The local module docstring already acknowledges the dictionary's unstable-rate label but leaves the served contradiction in place.
- **Location**: `src/etl/health/cdc_miov/firearm_deaths/transform.py:271`, `src/etl/health/cdc_miov/firearm_deaths/transform.py:504–520`, `src/etl/health/cdc_miov/firearm_deaths/transform.py:546–548`.
- **Suggested fix**: In this topic's `limitations_text` and `column_specs`, override the inherited wording so the rate's NULL meaning states that CDC withholds an unstable modeled rate (`-999`), and the bounds' NULL meanings distinguish an observed rate with no published interval from an unstable modeled rate with its interval withheld. Clarify that flag true identifies the modeled-rate regime even when the rate is withheld; update the imported interval-quality-check description and the module explanation consistently. Keep the existing sentinel-to-NULL conversion, counts, flags, SQL predicates, grain and schema unchanged. Re-run the transform and validation to regenerate the contract, then verify Washington 2024 and all 43 sentinel rows retain identical values while their served explanation names instability suppression. No shared-helper edit or gold patch is required to make this topic accurate.

## Notes

- This audit does not establish whether CDC's underlying death records are correct; it verifies faithful transformation and the accuracy of this topic's served source explanations.
- External checks confirmed the all-intent firearm definition and the instability code; they did not replace or refresh the frozen bronze snapshot. Tavily was unavailable, so the available web tool and an in-memory workbook fetch were used.
- No early-stop condition triggered. All source periods, source marker types, gold partitions and output fields were audited.
- Numeric ranges: rate 0–65.4; lower interval 6.1–22.4; upper interval 15.5–68.8; published count 0–258. The one observed summary-rounding difference is not a data mismatch.
- Hash checks around the read-only current-build and validator checks confirmed the reviewed transform, shared helper, bronze files, contract, manifest, validation report and Parquet files were unchanged. Only this review report was created.
