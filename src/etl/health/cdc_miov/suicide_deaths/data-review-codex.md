# Data Review: suicide_deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,908 annual suicide observations and all nine gold columns match an independent reconstruction from bronze; no accuracy fixes are required.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both bronze checksums match; the current transform and shared helper predate the manifest; all six gold files precede the passing validation report.
- Coverage: exhaustive comparison of all retained source rows, natural keys, metric cells, suppression dispositions, categorical recodes and per-year manifest statistics; additional named traces below.
- One nonblocking column-order deviation is recorded under Needs Follow-up. It does not affect values, keys, joins or contract/parquet agreement.

## Files Reviewed

- Transform: `src/etl/health/cdc_miov/suicide_deaths/transform.py`
- Shared implementation: `src/etl/health/cdc_miov/_miov.py`; source snapshot conventions in `src/etl/health/cdc_miov/download.py`.
- Contract: `contracts/health/suicide_deaths.odcs.yaml`
- Bronze directory: `data/bronze/health/cdc_miov/miov_county/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze data: `miov_county_psx4-wq38_2026-10-24.csv` — all 6,678 records inspected with Python's CSV reader independently of the transform reader.
- Bronze documentation: `miov_county_metadata_psx4-wq38_2026-10-24.json`, `bronze-data-structure.md`, `_provenance.md`. The metadata JSON describes this dataset and its fields; it contains no additional observations.
- Gold: all six `data/gold/health/suicide_deaths/year=2019/counties.parquet` through `year=2024/counties.parquet` files.
- Manifest: `data/gold/health/suicide_deaths/_transform_manifest.json`
- Validation report: `data/gold/health/suicide_deaths/_validation.json`
- Dimension: `data/gold/_dimensions/counties.parquet`; FK descriptors and types were also checked against the county and tract dimension contracts.
- Supporting instructions: root `AGENTS.md`/`CLAUDE.md` (the same file), `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` F1, and the cleaning standards, code-review checklist and pipeline/review skill context required by this review skill.
- Shared utility paths inspected: `src/utils/readers.py`, `src/utils/transformers.py`, `src/utils/metadata.py`, `src/utils/contract_emitter.py`, `src/utils/contract_reader.py`, and `src/utils/validators.py`.
- Independence: no prior Claude or Codex review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all six files have the same nine columns in precisely the declared and contracted order. Types are `Int32`, string geography keys, string `method`, three `Float64` rate/interval columns, `Int64` deaths and a Boolean flag. Required columns have no NULLs; optional metric NULLs have source-backed meanings.
- Column roles and grain: PASS — grain is `(year, county_fips, tract_geoid, method)`; `tract_geoid` is always NULL. The source has one row per county, intent and period. `rate_modeled` is correctly excluded from the grain as an attribute of the observation. Its Boolean type is preserved.
- Metric units and derived quality checks: PASS — the rate and its two bounds are `rate_per_population`, preserving deaths per 100,000; `num_deaths` is `count`. No percentage conversion is appropriate. Exactly one key metric is declared. No invented population denominator, pooled rate or count-based component interpretation is attached to the modeled headline rate.
- Categorical enums: PASS — `method` is exactly `all` and `firearm`, from the two explicit source labels. The Boolean flag has its native two-value domain rather than a string enum. Non-NULL headline coverage reproduces the contract's 880 `all` and 914 `firearm` rows.
- Detail levels and layout metadata: PASS — county detail only, default `counties`, partition `[year]`, path `health/suicide_deaths/year={year}/{detail}.parquet`, correct local gold server, available years 2019–2024, and no year gaps. Contract identity is `health.suicide_deaths`, subtopic `cdc_miov`, version `1.0.0`, status `active`; approval remains false in the topic tracker.
- Foreign-key descriptors: PASS — county and tract descriptors target the corresponding global dimensions. All 159 county keys resolve; no tract key is populated.
- Schema hash/version consistency: PASS — recomputed hash is `7b61e1b6a35b9331c12f31d0044ec02f4c0591bab9695378f9f8a62a2a8b34f0`. Capturing the current transform's contract arguments and projecting them with `build_contract()` in memory reproduces the entire saved contract after normalizing YAML string wrappers, including prose, checks and coverage metadata.
- Additivity and source interpretation: PASS — firearm suicides are explicitly a subset of all suicides, with `non_additive` scoped to deaths. The contract names crude rates, modeled estimates, withheld counts, unavailable estimates and the excluded trailing window. It does not serve a fabricated statewide total or non-firearm residual.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T08:56:54.016596+00:00`; validation timestamp `2026-10-28T08:58:09.194888+00:00`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 20 saved checks pass, with zero failures and warnings. All 16 saved contract SQL checks were additionally executed against the current parquet through an in-memory DuckDB view: the non-empty check returned 1,908; each violation query returned zero.
- Validator warnings explained: N/A — none recorded. Metric NULL counts and variation were independently reconciled to source markers, rather than inferred from the passing validator.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover interval ordering and rate containment; count suppression versus modeling; paired interval NULLs and availability; published counts outside 1–9; true zero/rate consistency; the complete county/method grid; the year floor; geography structure; firearm count containment; and rate containment where both rates are observed. Separate modeled fits are appropriately not constrained to the observed-rate subset relationship by SQL.

## Manifest Verification

- Files processed coverage: PASS — the sole observational CSV is processed once, with its exact 12-column header and 6,678 rows. The accompanying metadata JSON is explicitly documented as not read for observations. There are no older snapshots or unaccounted bronze data files.
- Categorical and recode coverage: PASS — reviewed every entry: `All_Suicide -> all`, `FA_Suicide -> firearm`, `0.000000000000000 -> false`, `1.000000000000000 -> true`. Actual source distinct values agree with `bronze_values_seen`; actual gold values agree with the mappings and contract. Both unmapped counts are zero. No catch-all recode is used.
- Row-count reconciliation: PASS — 6,678 source rows = 4,452 other-intent rows + 318 suicide TTM rows + 1,908 annual gold rows. Each annual year has 954 source rows, 636 other-intent exclusions and 318 gold rows. Manifest year 2026 records the TTM window's end year for accounting, not a gold partition.
- Metric stats sanity: PASS — independently recomputed all 24 metric/year summaries, including non-NULL counts, NULL counts, NULL shares, extrema and means; all match. Rate range is 0–53.8; count range is 0–163, with no published counts 1–9. Lower bounds range 4.1–16.9 and upper bounds 10.4–38.1. There are no read-loss events.

## Row and Join Accounting

The one CSV is a single schema era covering six annual periods and one TTM period. All source rows have state `13`/`Georgia`. The metadata JSON and two Markdown files are documentation, not unprocessed fact data.

| Stage | Rows in | Rows out | Disposition |
|---|---:|---:|---|
| CSV read and shape/year guards | 6,678 | 6,678 | No parser loss; no duplicate `(geoid, intent, period)` keys |
| Select the two suicide intents | 6,678 | 2,226 | 4,452 rows belong to the four other intents |
| Exclude provisional TTM | 2,226 | 1,908 | 159 rows per suicide intent, June 2025–May 2026 |
| Parse values and recode method | 1,908 | 1,908 | Suppressed cells NULLed; no rows removed |
| Harmonize and concatenate | 1,908 | 1,908 | One frame; no missing-column fills |
| Collision guard and deduplicate | 1,908 | 1,908 | Zero duplicate groups; tie-break never exercised |
| Apply shared geography rules | 1,908 | 1,908 | County FIPS retained; tract key remains NULL |
| Export six county files | 1,908 | 1,908 | 318 rows per year; `detail_level` removed |

- Bronze file/year disposition: PASS — all rows have a code-backed disposition; no unexplained omissions or additions.
- Filter accounting: PASS — `transform.py:282-283` invokes the two explicit source-family/window filters in `_miov.py:469-551`; removed counts match manifest reasons and source groups exactly. Annual years are taken from `period`, not from the retrieval date or `data_as_of`.
- Join accounting: PASS — the transform performs no relational joins or external lookups. Method mapping is one-to-one over the retained intents and preserves 1,908 rows. An audit-only left join to the counties dimension verified 159 unique right-side keys, zero unmatched left keys, zero unused Georgia county keys and 1,908 rows both before and after joining. No row multiplication occurs.
- Deduplication accounting: PASS — both bronze source keys and pre-dedup gold keys have zero duplicate groups. The county dedup key is `(year, county_fips, method)`; omitting the always-NULL tract column changes no equivalence class. The explicit rate tie-break discards no source observation.
- Aggregation/unpivot accounting: N/A for gold facts — bronze is already long and there is no observation aggregation, unpivot, rollup or synthetic output row. Diagnostic pivots compare existing method pairs and never feed exported metric values. No collapsed-row metric formula exists to recompute.

Every row below has matching bronze and gold observations, withheld-count counts, unavailable rates, real zeros and published-count sums. Published sums are partial sums within one method, not county-wide totals inferred through suppression and not sums across methods.

| Year | Method | Bronze rows | Gold rows | Withheld counts | Unavailable rates | Real zeros | Sum of published counts, bronze = gold |
|---|---|---:|---:|---:|---:|---:|---:|
| 2019 | all | 159 | 159 | 92 | 17 | 23 | 1,240 |
| 2019 | firearm | 159 | 159 | 101 | 8 | 29 | 614 |
| 2020 | all | 159 | 159 | 100 | 9 | 15 | 1,118 |
| 2020 | firearm | 159 | 159 | 110 | 7 | 25 | 537 |
| 2021 | all | 159 | 159 | 98 | 11 | 17 | 1,304 |
| 2021 | firearm | 159 | 159 | 95 | 4 | 30 | 792 |
| 2022 | all | 159 | 159 | 94 | 13 | 20 | 1,277 |
| 2022 | firearm | 159 | 159 | 103 | 4 | 23 | 725 |
| 2023 | all | 159 | 159 | 102 | 12 | 17 | 1,245 |
| 2023 | firearm | 159 | 159 | 107 | 10 | 24 | 742 |
| 2024 | all | 159 | 159 | 102 | 12 | 16 | 1,250 |
| 2024 | firearm | 159 | 159 | 102 | 7 | 25 | 772 |

## Reconciliation Checks

- Artifact freshness: PASS — transform mtime `2026-10-28T08:56:48.342556+00:00` and shared helper mtime `08:56:25.244707+00:00` precede the manifest. Bronze CSV SHA-256 `8e319472330714d89bf7ce7b71b05c22ad00d636ca185dee4b573f0bea29c20d` and metadata JSON SHA-256 `0e1c7eedd231eca4259e0735947652bf78cfb9d65000baeb6712a585f7ae8c1c` match profiling. The repository freshness gate also passes with no unanalyzed files.
- Contract freshness: PASS — exact in-memory reproduction from the current code and current gold; no `_metadata.json` dependency. Contract emission falls between the manifest and validation timestamps.
- Year coverage: PASS — every annual source period 2019–2024 is present, with all 159 counties and both methods. Neither the retrieval year nor a provisional window creates a false annual observation.
- Row preservation: PASS — independent CSV-to-dictionary reconstruction and actual parquet have exactly the same 1,908 unique keys. Comparison of every gold column yields zero cell differences, missing keys or unexpected keys. The current pipeline's in-memory stages reproduce the saved parquet too.
- Column coverage: PASS — complete field-level lineage below; no fact key, fact metric or retained categorical is lost.
- Recode accuracy: PASS — all four explicit mappings are semantically correct and exhaustive for this topic; no fallback generates a category.
- Asian-family demographic recodes (§5b): N/A — no demographics in this source or topic.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis. The intentional method subset is declared non-additive.
- Demographic collision aggregation before dedup (§5): N/A — no demographics or recode collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): FAIL, nonblocking — year/geography/method precede metrics, but the Boolean `rate_modeled`, classified as categorical, follows them. Contract and parquet agree exactly; see Needs Follow-up.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only domain geography keys, method, metrics and the source's Boolean flag remain. `tract_geoid` is the required geography FK, not an extraneous descriptive/crosswalk identifier.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable universal count/rate names conform; education-only names do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grades, subjects or demographics.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — method is a row axis; rate and interval bounds are statistics of that observation.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS for county keys — all 159 resolve uniquely; the listed education/demographic keys are absent and all tract keys are NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — declared grain, method total, Boolean annotation, headline metric, units, NULL semantics, county join and non-additive count declaration agree with the actual facts. This assesses contract semantics; the unapproved topic was not enabled or served.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for accuracy — string identifiers retain their full FIPS, counts and years have the required integer types, rates retain their published population scale, suppression never becomes zero, and extreme but possible rates survive. The shared geography rules, collision guard, explicit dedup tie-break, pre-export validation/null checks and final contract-driven validation are present. The nonblocking order exception is disclosed above.

### Field-level lineage

| Bronze field | Gold disposition | Verified behavior |
|---|---|---|
| `geoid` | `county_fips` | Exact five-character source key, validated against all 159 counties |
| `period` | `year` | Annual four-digit period cast to Int32; TTM explicitly excluded |
| `intent` | `method` or other-family filter | `All_Suicide -> all`; `FA_Suicide -> firearm`; remaining intents excluded |
| `count_sup` | `num_deaths` | Integer count preserved; `1-9` becomes NULL on all 1,206 affected annual rows |
| `rate` | `death_rate_per_100k` | Natural per-100,000 scale retained; `-999` becomes NULL on 114 rows; rounding removes only binary float noise |
| `rate_m_ci` | Lower/upper interval metrics | Positive `lo-hi` split and preserved; empty observed intervals and `-999` become two NULLs |
| `rate_m` | `rate_modeled` | Source 0/1 mapped exactly to Boolean false/true; excluded from natural grain |
| `name` | Excluded dimension attribute | County names obtained through the counties dimension |
| `st_geoid`, `st_name` | Excluded constants | All source rows verified as `13`, `Georgia` |
| `data_as_of` | Manifest provenance | Annual analysis `2026-05-14`; TTM analysis `2026-10-13` |
| `ttm_date_range` | Filter/provenance/contract prose | Suicide window read as June 2025–May 2026; no annual metric fabricated |
| No source tract field | `tract_geoid = NULL` | Documented county-only health schema constant, all 1,908 rows |

NULL accounting also reconciles exactly: 1,206 withheld counts correspond to 1,206 true flags; 1,092 have published modeled intervals and 114 have no estimate. The 702 observed-rate rows have no interval, so each interval column has 702 + 114 = 816 NULLs. There are 264 genuine zero counts, all with observed rate 0.0. No valid source value was coerced unexpectedly to NULL.

## Spot Checks

CSV line numbers below count the header as line 1. All bronze traces refer to `data/bronze/health/cdc_miov/miov_county/miov_county_psx4-wq38_2026-10-24.csv`.

### Check 1: Earliest year, withheld count with modeled estimate

- Bronze: line 196, Appling `13001`, `All_Suicide`, 2019: `count_sup=1-9`, `rate=15.20000000000000`, `rate_m=1.000000000000000`, interval `10.4-22.4`.
- Transform path: `transform.py:280-303`; source parsing `_miov.py:570-621`, count expression `630-633`, method map `765-788`.
- Gold: `year=2019/counties.parquet`, method `all`: count NULL, rate 15.2, bounds 10.4 and 22.4, flag true, county key unchanged and tract NULL. Row preserved; no count inferred from the rate.
- Result: MATCH

### Check 2: Latest year, observed total

- Bronze: line 4965, Fulton `13121`, `All_Suicide`, 2024: 157 deaths, rate 14.5, flag 0, empty interval.
- Transform path: `transform.py:280-303`; `_miov.py:598-621`, `630-647`; documented-value guard `transform.py:344-361`.
- Gold: `year=2024/counties.parquet`, method `all`: 157 deaths, rate 14.5, flag false and both bounds NULL. Row preserved.
- Result: MATCH

### Check 3: Firearm subset and binary float noise

- Bronze: line 5442, Fulton `13121`, `FA_Suicide`, 2024: 95 deaths, rate `8.800000000000001`, flag 0, empty interval.
- Transform path: `transform.py:284-285`; `_miov.py:603-611`, precision guard `705-718`, strict method mapping `781-788`.
- Gold: `year=2024/counties.parquet`, method `firearm`: 95 deaths, rate 8.8, flag false and NULL bounds. Both the source label and the rate are represented correctly; 95 is not added to the 157 total.
- Result: MATCH

### Check 4: Missing model estimate remains an observation

- Bronze: line 251, Atkinson `13003`, `All_Suicide`, 2019: count `1-9`, rate `-999.0000000000000`, flag 1, interval `-999`.
- Transform path: `_miov.py:598-611`, `630-647`, source-pattern checks `675-703`, invoked at `transform.py:284-285`.
- Gold: `year=2019/counties.parquet`, method `all`: count, rate and both bounds NULL; flag true. The county-year-method row remains present.
- Result: MATCH

### Check 5: Real zero is preserved

- Bronze: line 791, Bacon `13005`, `FA_Suicide`, 2019: count `0`, rate `0.000000000000000`, flag 0, empty interval.
- Transform path: `_miov.py:598-611`, `630-633`, zero-pattern guard `689-694`, invoked at `transform.py:284-285`.
- Gold: `year=2019/counties.parquet`, method `firearm`: count 0, rate 0.0, flag false, NULL bounds. No suppressed count is converted to this zero pattern.
- Result: MATCH

### Check 6: Highest published rate survives

- Bronze: line 3117, Worth `13321`, `All_Suicide`, 2022: 11 deaths, rate 53.8, flag 0.
- Transform path: `transform.py:344-361` verifies the documented maximum; `_miov.py:598-611` preserves the rate.
- Gold: `year=2022/counties.parquet`, method `all`: 11 deaths, rate 53.8, flag false. The matching firearm observation also has 11 deaths and rate 53.8. This possible high rate is preserved and documented, rather than clipped or dropped.
- Result: MATCH

### Check 7: Published modeled firearm interval

- Bronze: line 4536, Stephens `13257`, `FA_Suicide`, 2023: count `1-9`, rate 12.4, flag 1, interval `7.1-21.9`.
- Transform path: `_miov.py:598-621`, `630-647`, `765-788`, invoked at `transform.py:284-285`.
- Gold: `year=2023/counties.parquet`, method `firearm`: count NULL, rate 12.4, bounds 7.1 and 21.9, flag true. Preserved interval encloses the published estimate.
- Result: MATCH

### Check 8: Negative disposition traces for both filters

- Bronze: Fulton `13121`, `All_Suicide`, `TTM`: 147 deaths, rate 13.6, June 2025–May 2026. Separately, Fulton `All_Homicide`, 2024: 181 deaths, rate 16.8.
- Transform path: `transform.py:282-283`; `_miov.py:469-551`.
- Gold: the TTM observation produces no 2026 annual row or partition and contributes to the 318-row window exclusion. The homicide observation produces no suicide row and contributes to the 4,452-row family exclusion; Fulton's actual 2024 all-suicide count remains 157.
- Result: MATCH — both are explicit, appropriate exclusions, not unexplained missing observations.

### Check 9: Diagnostic aggregation and formula accounting

- Bronze: exhaustive annual rows contain 1,206 withheld counts among 1,908 suicide observations. Fulton 2024 supplies the observed method pair 157/14.5 and 95/8.8.
- Transform path: `transform.py:307-341` compares paired method rates without producing facts; `_miov.py:coverage` derives the manifest/contract summary.
- Gold: `round(100 * 1206 / 1908) = 63`, matching the contract's 63% modeled-count share. Recomputed comparison groups match the manifest: 288 both observed, 77 firearm modeled/all observed, 453 both modeled, and 42 firearm observed/all modeled; none has firearm rate above all-suicide rate. These 860 pairs have both estimates available; the other 94 county-year pairs have a missing rate. No gold observation is collapsed by this diagnostic.
- Result: MATCH — no derived gold metric or collapsed-row formula is present; all summary arithmetic was checked against actual rows.

## Needs Follow-up

- Nonblocking layout only: `rate_modeled` is declared a categorical annotation but appears after the metric columns (`transform.py:150` obtains `_miov.standard_columns`, whose order is defined at `_miov.py:800-810`). The literal §1 category-before-metrics convention is therefore not fully met. The contract uses the same order, the flag is correctly excluded from the grain, and exhaustive comparison proves no data loss or semantic discrepancy. This is not a required accuracy fix.

## Notes

- Only this report was written. The transform, shared helper, contracts, bronze, gold, validation report and topic approval state were not changed. Pipeline execution for verification stopped in memory before any export, manifest write or contract write.
- This audit establishes fidelity to the supplied snapshot and its metadata; it does not independently certify CDC death registration or refit CDC's Bayesian model. The actual rates and credible intervals are preserved as published.
- The topic remains unapproved. This report does not approve or publish it.
