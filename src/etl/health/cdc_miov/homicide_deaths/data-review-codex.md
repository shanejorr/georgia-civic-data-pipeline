# Data Review: homicide_deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,908 annual homicide observations match an independent reconstruction from bronze, with no missing keys, extra keys, or differences across 17,172 gold cells. Suppression, modeled rates, firearm subsets, and intentional exclusions reconcile completely.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both bronze checksums match profiling; transform and shared reader predate the manifest; validation follows the manifest and all six Parquet outputs.
- Method: Read the actual CSV with Python's independent CSV parser, reconstruct expected rows using decimal arithmetic without transform parsing helpers, and compare every gold field by natural key. Separately execute the current pipeline's read/filter/parse/map/dedup stages in memory, inspect contract arguments without writing, reproduce the schema hash, and execute all contract SQL against current Parquet.
- Result: All 6,678 source rows have a disposition. The 1,908 retained rows cover 159 counties × two methods × six calendar years. No metric cells were fabricated, improperly removed, or incorrectly NULLed. One presentation-only column-order deviation is recorded below.

## Files Reviewed

- Transform: `src/etl/health/cdc_miov/homicide_deaths/transform.py` (589 lines).
- Shared source implementation: `src/etl/health/cdc_miov/_miov.py` (snapshot selection, period filtering, metric parsing, recodes, schema declarations, and quality checks).
- Contract: `contracts/health/homicide_deaths.odcs.yaml`.
- Bronze data: `data/bronze/health/cdc_miov/miov_county/miov_county_psx4-wq38_2026-10-24.csv` (6,678 records, 12 columns).
- Bronze source metadata: `data/bronze/health/cdc_miov/miov_county/miov_county_metadata_psx4-wq38_2026-10-24.json` (publisher's description, column definitions, and update metadata).
- Bronze profiling and provenance: `data/bronze/health/cdc_miov/miov_county/bronze-data-structure.md` and `_provenance.md`.
- Gold files: `data/gold/health/homicide_deaths/year=2019/counties.parquet` through `year=2024/counties.parquet`, inclusive; all six files inspected, 318 rows each. No other Parquet files or partitions exist.
- Manifest: `data/gold/health/homicide_deaths/_transform_manifest.json`.
- Validation report: `data/gold/health/homicide_deaths/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `contracts/_dimensions/counties.odcs.yaml`, and `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting context: `CLAUDE.md` (`AGENTS.md` resolves to it), `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md` F1, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the required workflow/standards skills, and relevant functions in `src/utils/{readers,transformers,metadata,contract_emitter,contract_reader,validators,vocabulary}.py`.
- Independence: No existing Claude, Codex, or Kimi topic review was consulted.

## Contract Verification

- Schema/parquet column match: PASS — all files have the same nine columns, in the contract's exact order, with types `Int32`, `String`, `String`, `String`, `Float64`, `Float64`, `Float64`, `Int64`, `Boolean`.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, `method` categorical, four metrics, and `rate_modeled` boolean categorical. Natural grain is `(year, county_fips, tract_geoid, method)`; `tract_geoid` is always NULL. The functionally dependent modeled flag is deliberately excluded from the grain. All required columns have zero NULLs. Parquet's physical fields are nullable; actual values satisfy the contract's required constraints.
- Metric units and derived quality checks: PASS — rate and both credible-interval bounds use `rate_per_population`, preserving deaths per 100,000; `num_deaths` uses `count`. Exactly one key metric is declared: `death_rate_per_100k`. No population denominator is published, and modeled rates are not observed deaths/population; omitting `metric_component` and `pooled_rates` agrees with the explicit health-domain MIOV convention and prevents unsupported pooling.
- Categorical enums: PASS — the explicit `method` enum is exactly `all`, `firearm`. The modeled flag is a native Boolean, not a string enum; both values match the source flag and manifest.
- Detail levels and layout metadata: PASS — `counties` only, default `counties`, `partition_columns: [year]`, path `health/homicide_deaths/year={year}/{detail}.parquet`, matching local/S3 server paths. Identity is `health.homicide_deaths`, subtopic `cdc_miov`, version `1.0.0`, status `active`, available years 2019–2024 without gaps. Contract activity is distinct from topic approval; the tracker remains unapproved.
- Foreign-key descriptors: PASS — county and tract descriptors target their global dimensions' natural string keys. All 159 populated county keys resolve. There are no populated tract keys and no school/district joins.
- Schema hash/version consistency: PASS — current authored column declarations reproduce `7b61e1b6a35b9331c12f31d0044ec02f4c0591bab9695378f9f8a62a2a8b34f0`. Authored property definitions, purpose, usage, limitations, and quality SQL match the emitted contract. Initial version `1.0.0` is coherent.
- Consumer semantics: PASS — `method` declares its `all` total and measured value coverage (943 non-NULL all-method rates, 947 firearm rates; both span 2019–2024). All six years have total rows. `non_additive` explicitly prevents treating sums across the two death counts as totals. NULL descriptions distinguish withheld counts, unavailable modeled rates, absent observed-rate intervals, and the structural NULL tract key.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T09:42:37.306466+00:00`; validation timestamp `2026-10-28T09:43:16.851564+00:00`; `passed: true`, 20 passing checks, zero failures, zero warnings. Transform mtime is `09:42:20.439749+00:00`; shared-reader mtime is `08:56:25.244707+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — every recorded check passes, including `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, `canonical_vocabulary`, geography nulling, and disclosure control. Independently executing the 16 contract SQL statements in an in-memory DuckDB connection yields 1,908 for the positive nonempty check and zero violations for every other check.
- Validator warnings explained: N/A — no warnings. The high count/interval NULL shares are fully source-backed, not unexplained year-specific spikes.
- §15b quality-check coverage (cross-column invariants authored): PASS — ten authored checks enforce rate within interval; modeled flag exactly where count is withheld; both interval bounds exactly on available modeled rates; published counts 0 or ≥10; rate 0 exactly with zero deaths; complete county/method grid; year floor; county-only geography; firearm count subset relationships; and observed firearm rate ≤ observed all-method rate. Derived checks add nonempty data, enum membership, and four metric lower bounds. Modeled rates are correctly exempt from the observed-rate subset ordering.

## Manifest Verification

- Files processed coverage: PASS — the single CSV is recorded with its actual 6,678 rows and exact 12-column header. Its manifest file-level year 2026 identifies the latest period represented, not the annual gold year; per-year accounting separately preserves all six calendar years. The metadata JSON is explicitly documented as not ingested; no superseded snapshots exist.
- Categorical and recode coverage: PASS — every observed annual homicide intent and flag value is represented by the two exhaustive maps below. Both have `unmapped_count: 0`. The other four intents are accounted for by an explicit family filter, not missing recode entries.
- Row-count reconciliation: PASS — `6,678 = 1,908 gold + 4,452 other-topic rows + 318 homicide TTM rows`. Every per-year manifest count and explicit filter count matches independent source counting.
- Metric stats sanity: PASS — independently recalculated all 24 metric/year summaries (nonnull count, NULL count/share, minimum, maximum, mean) and matched the manifest exactly. Fresh in-memory pipeline execution also reproduces its processed-file inventory, categorical mappings, metric summaries, and every note. No `read_loss` events, masks, or reclassifications are present; independent CSV record count and physical line count both equal 6,678.

| Bronze value | Gold value | Verification |
|---|---|---|
| `All_Homicide` | `method = all` | 954 retained annual rows; all homicide deaths, including firearm |
| `FA_Homicide` | `method = firearm` | 954 retained annual rows; firearm homicide subset |
| `rate_m = 0.000000000000000` | `rate_modeled = false` | 748 annual rows, all with published counts and observed rates |
| `rate_m = 1.000000000000000` | `rate_modeled = true` | 1,160 annual rows, all with `count_sup = 1-9` |

The manifest serializes Boolean distinct values as strings `False`/`True`; Parquet remains Boolean and the map values remain JSON booleans. No fallback creates a category.

## Row and Join Accounting

- Bronze file/year disposition: PASS — both profiled files exist unchanged. CSV is the complete input; JSON is source documentation. Annual observations are retained; TTM observations have a code-backed, health-domain-approved exclusion.
- Filter accounting: PASS — `_miov.select_intents` (469–503), called at `transform.py:349`, removes 4,452 rows of `All_Suicide`, `FA_Suicide`, `Drug_OD`, and `FA_Deaths`, with explicit counts per year. `_miov.drop_trailing_window` (506–551), called at `transform.py:350`, removes exactly 318 homicide TTM rows, notes their June 2025–May 2026 window and analysis date, and accounts for them under window-end year 2026. No filter depends on a suppressed value.
- Join accounting: PASS — no relational join enriches or filters the fact pipeline. Intent and flag mappings are total, one-to-one lookups over observed values. For downstream FK usability, independently tested the county join: right side has 159 unique keys, unmatched left rows 0, unmatched right keys 0, left-join output 1,908 for 1,908 input rows. All source county names agree with dimension names after removing the source's ` County` suffix.
- Deduplication accounting: PASS — zero duplicate `(geoid, intent, period)` keys among all 6,678 raw rows; zero duplicate annual homicide keys before dedup; zero after dedup. `transform.py:360–368` uses the natural-key guard and explicit rate tie-break; it removes zero rows, and pre/post frames are equal after sorting. There is no overlapping source snapshot or arbitrary retained winner to audit.
- Aggregation/unpivot accounting: N/A — source is already long and no observation is collapsed, aggregated, exploded, or unpivoted. Therefore no collapsed-row formula example applies. The diagnostic pivot in `note_modeled_subset` compares methods and only writes manifest notes; it does not replace or aggregate the served fact rows.

| Pipeline stage | Rows entering | Rows leaving | Disposition |
|---|---:|---:|---|
| CSV read/header and source guards | 6,678 | 6,678 | Zero parser loss |
| Select homicide intents | 6,678 | 2,226 | Remove 4,452 sibling-topic observations |
| Exclude provisional TTM | 2,226 | 1,908 | Remove 318 observations; record window/end year |
| Parse rates/counts/intervals and flag | 1,908 | 1,908 | Cell-level sentinel handling; retain every row |
| Map methods; select/harmonize/concatenate | 1,908 | 1,908 | No extra rows or missing columns |
| Collision guard/dedup | 1,908 | 1,908 | Zero duplicate groups |
| Geography nulling | 1,908 | 1,908 | Frame unchanged; county rows already have NULL tract |
| Export by year/county detail | 1,908 | 1,908 | Six files of 318 rows; drop only `detail_level` |

| Source period | All-intent bronze | Other-topic exclusions | Homicide TTM exclusions | Gold county rows |
|---|---:|---:|---:|---:|
| 2019 | 954 | 636 | 0 | 318 |
| 2020 | 954 | 636 | 0 | 318 |
| 2021 | 954 | 636 | 0 | 318 |
| 2022 | 954 | 636 | 0 | 318 |
| 2023 | 954 | 636 | 0 | 318 |
| 2024 | 954 | 636 | 0 | 318 |
| TTM (accounted under 2026) | 954 | 636 | 318 | 0 |
| **Total** | **6,678** | **4,452** | **318** | **1,908** |

Every period × intent cell contains exactly 159 unique counties. Annual gold retains exactly 159 rows for each method in each year.

| Year | Method | Bronze = gold rows | Withheld counts | Unavailable rates | Real zero counts | Published count subtotal, bronze = gold |
|---|---|---:|---:|---:|---:|---:|
| 2019 | all | 159 | 98 | 1 | 46 | 592 |
| 2019 | firearm | 159 | 90 | 1 | 56 | 476 |
| 2020 | all | 159 | 98 | 1 | 43 | 787 |
| 2020 | firearm | 159 | 91 | 0 | 52 | 649 |
| 2021 | all | 159 | 100 | 4 | 36 | 925 |
| 2021 | firearm | 159 | 93 | 0 | 46 | 771 |
| 2022 | all | 159 | 105 | 1 | 32 | 913 |
| 2022 | firearm | 159 | 106 | 1 | 37 | 743 |
| 2023 | all | 159 | 96 | 1 | 42 | 799 |
| 2023 | firearm | 159 | 85 | 1 | 56 | 657 |
| 2024 | all | 159 | 101 | 3 | 42 | 696 |
| 2024 | firearm | 159 | 97 | 4 | 49 | 558 |

These sums verify conservation of published counts only. They omit withheld deaths and are not Georgia totals; the two methods overlap and must not be added together.

## Column Coverage and Reverse Lineage

| Bronze field or documented constant | Gold disposition | Verified handling |
|---|---|---|
| `period` | `year` | Annual string cast to Int32; never use the filename's retrieval year. TTM window-end year is for filter accounting only. |
| `geoid` | `county_fips` | Preserve exact five-character source code, no name lookup or numeric conversion. |
| County-only source/domain key shape | `tract_geoid` | Explicit typed NULL on every row, not a failed join. |
| `intent` | `method` | Strict mapping `All_Homicide -> all`, `FA_Homicide -> firearm`; other intents excluded with counts. |
| `rate` | `death_rate_per_100k` | Preserve per-100,000 scale; `-999 -> NULL`; round only decimal serialization noise to 0.1. |
| `rate_m_ci` | `death_rate_per_100k_ci_lower`, `_ci_upper` | Split validated positive `lo-hi`; observed blank and sentinel `-999` become two NULLs. |
| `count_sup` | `num_deaths` | Integer counts preserved exactly; `1-9 -> NULL`, never a midpoint, zero, or residual. |
| `rate_m` | `rate_modeled` | Exactly 0/1 converted to native Boolean; source pattern guarded before export. |
| `name` | Correctly excluded | County dimension attribute, not a fact label. |
| `st_geoid`, `st_name` | Correctly excluded | Constant `13`/`Georgia`, validated over all source rows. |
| `data_as_of` | Correctly excluded from facts | Source provenance retained by period in the manifest. |
| `ttm_date_range` | Correctly excluded from facts | Window retained in manifest and contract prose; no TTM facts are served. |
| County-only source | Internal `detail_level = county` | Export routing only; correctly removed from Parquet. |

Thus every source field classified as a fact key, metric, or categorical is either retained faithfully or has the explicit TTM/family disposition above. No demographic column, population denominator, state total, non-firearm residual, or missing-county placeholder is synthesized.

## Reconciliation Checks

- Artifact freshness: PASS — the bronze freshness gate reports `PASS: all 2 bronze file checksums match; no unanalyzed files`. Source snapshot CSV SHA-256 is `8e319472330714d89bf7ce7b71b05c22ad00d636ca185dee4b573f0bea29c20d`; metadata SHA-256 is `0e1c7eedd231eca4259e0735947652bf78cfb9d65000baeb6712a585f7ae8c1c`.
- Contract freshness: PASS — current declarations, prose, quality queries, schema hash, actual schema, and layout agree; no `_metadata.json` dependency or stale artifact fallback was used.
- Year coverage: PASS — actual annual periods 2019–2024 are all present; there is no annual 2025/2026 source observation being lost. Manifest year 2026 explicitly accounts for the excluded TTM window.
- Row preservation: PASS — all 1,908 expected annual keys present exactly once; zero unexplained exclusions, multiplication, or extra rows.
- Column coverage: PASS — all nine gold columns independently reconstructed; all 17,172 cells match, including all 7,632 metric cells. Source field exclusions are accounted for in the lineage table.
- Recode accuracy: PASS — all four meaningful method/flag map entries checked against actual distinct source values and output; no unknown/other/default fallback values.
- Asian-family demographic recodes (§5b): N/A — neither source nor gold has race or other demographic breakdowns.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis. The method subset overlap is declared separately through `non_additive`.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): FAIL, presentation only — `year`, both geography keys, and `method` precede the metrics, but the Boolean `rate_modeled` (contract role `categorical`) follows `num_deaths`. Authored and actual order agree exactly; this does not change values, grain, or joining. See follow-up; no accuracy fix required.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet. County FIPS is the permitted health geography FK, not a redundant crosswalk attribute.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — universal naming rules and the recorded vocabulary check pass; education-specific examples do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, or demographic columns.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one observation per county/year/method; interval endpoints describe one metric, not separate categorical observations.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — relevant county FK resolves for every row, dimension key cardinality is 1, and all tract keys are structurally NULL. Education/demographic FKs are absent.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — method total/enum, actual value coverage, modeled flag, metric units, county FK, and nonadditivity metadata agree with source meaning. This audit does not approve or expose the topic.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for accuracy — keys remain strings; year/count/rate/flag types are correct; suppression is inherited without reverse-engineering; explicit parsing guards prevent unknown markers from silently NULLing; source rates preserve per-100,000 units; impossible values are absent; explicit filters and pre-export checks precede final-frame manifest statistics and export; generic contract-driven validation is last. The cosmetic ordering exception is disclosed above.

The 1,160 withheld counts are exactly the 1,160 true modeled flags. Their 18 unavailable rates become NULL; the other 1,142 modeled rows retain both credible-interval bounds. The 748 observed rows have no source interval, so each interval column has `748 + 18 = 766` NULLs. All 537 published zeros retain count 0, rate 0.0, and false flag. No other metric NULL has appeared.

Actual metric ranges are rate 0.0–47.0, interval lower bound 0.5–21.3, upper bound 3.0–103.7, and count 0–205 (positive published counts ≥10). Independent decimal inspection finds at most `1e-15` serialization noise relative to one decimal, below the reader's `1e-9` guard. Natural rate scale is preserved across all six years. Every metric's global minimum and maximum was traced to bronze, including Forsyth/Cherokee 2020 interval minima and Terrell 2023 interval maxima.

## Spot Checks

CSV line numbers below are one-based including the header. All examples use `data/bronze/health/cdc_miov/miov_county/miov_county_psx4-wq38_2026-10-24.csv`; gold paths use `data/gold/health/homicide_deaths/year={year}/counties.parquet`.

### Check 1: Latest annual observed homicide row

- Bronze: Line 4806, Fulton (`13121`), `All_Homicide`, period `2024`, count `181`, rate `16.80000000000000`, flag `0.000000000000000`, interval blank.
- Transform path: `transform.py:344–375`, `_miov.parse_values` (570–621), and `_miov.map_intents` (765–788); export at `transform.py:574–579`.
- Gold: `(2024, 13121, NULL, all)`, rate 16.8, count 181, false flag, both interval bounds NULL. Retrieval year 2026 is not used as the observation year.
- Disposition: Preserved with numeric typing and method recode.
- Result: MATCH.

### Check 2: Modeled firearm maximum and apparent subset inversion

- Bronze: Line 4424, Terrell (`13273`), `FA_Homicide`, `2023`, count `1-9`, rate `47.00000000000000`, flag 1, interval `21.3-103.7`. Companion line 3947 is `All_Homicide`, count `1-9`, rate `45.50000000000000`, interval `21.0-98.8`, also flag 1.
- Transform path: `transform.py:351–354` invokes source parsing and method recoding; `note_modeled_subset` at 378–438 checks and records the difference without changing rates; contract prose is emitted at 481–546.
- Gold: Firearm `(2023, 13273, NULL, firearm)` retains rate 47.0, interval 21.3–103.7, count NULL, true flag; the `all` row retains 45.5 and 21.0–98.8. Both are independent model estimates, not subset-ordered observed ratios. Across 954 paired county-years, 938 have both rates; the 337 both-observed pairs have zero inversions. This is the sole inversion among the 529 both-modeled pairs and matches the manifest and served caveat.
- Disposition: Preserve both source estimates; no unsupported §4b mask or residual.
- Result: MATCH.

### Check 3: Earliest-year suppression with no available modeled rate

- Bronze: Line 18, Effingham (`13103`), `All_Homicide`, `2019`, count `1-9`, rate `-999.0000000000000`, flag 1, interval `-999`.
- Transform path: `transform.py:351–354` delegates to `_miov.parse_values` (598–612), the count-withheld expression (626–633), and CI extraction (642–646).
- Gold: `(2019, 13103, NULL, all)` remains present with NULL count, NULL rate, NULL lower/upper bounds, and true modeled flag.
- Disposition: Preserve row; source sentinel cells become NULL.
- Result: MATCH.

### Check 4: Real zero and metric minima

- Bronze: Line 37, Appling (`13001`), `All_Homicide`, `2019`, count `0`, rate `0.000000000000000`, flag 0, interval blank.
- Transform path: `transform.py:351–354`, `_miov.parse_values` (598–612); zero/observed source guards at `_miov.py:675–703` do not suppress a true zero.
- Gold: `(2019, 13001, NULL, all)`, count 0, rate 0.0, false flag, NULL interval bounds.
- Disposition: Preserved; no default-filled or masked zero.
- Result: MATCH.

### Check 5: Ordinary modeled estimate with interval splitting

- Bronze: Line 3, Bryan (`13029`), `All_Homicide`, `2019`, count `1-9`, rate `6.400000000000000`, flag 1, interval `2.7-15.0`.
- Transform path: `transform.py:351–354`, `_miov._stage_values` (636–672) extracts endpoints and `parse_values` emits typed fields.
- Gold: `(2019, 13029, NULL, all)`, rate 6.4, interval lower 2.7, upper 15.0, count NULL, true flag.
- Disposition: Preserve rate; reshape one interval string into two same-event metrics; withhold count.
- Result: MATCH.

### Check 6: Published extreme counts and observed rate

- Bronze: Line 2898, Fulton 2022 all homicides, count `205`, rate `19.10000000000000`; line 2910, Bibb (`13021`) 2022 all homicides, count `59`, rate `37.80000000000000`. Both flags are 0 and intervals blank.
- Transform path: `transform.py:351–375` preserves both; `check_documented_values` at 441–477 pins the highest observed rate used in prose.
- Gold: Fulton count 205/rate 19.1 and Bibb count 59/rate 37.8; both observed, with NULL intervals. These match the count maximum and highest observed rate. No aggregation or clipping occurs.
- Disposition: Preserved.
- Result: MATCH.

### Check 7: Negative disposition — provisional trailing period

- Bronze: Line 5760, Fulton, `All_Homicide`, `TTM`, count `145`, rate `13.40000000000000`, flag 0, window `June, 2025 to May, 2026`, analysis date `2026-10-13T00:00:00.000`.
- Transform path: `transform.py:350` invokes `_miov.drop_trailing_window` (506–551), explicitly records the exclusion and window-end year.
- Gold: No TTM row and no 2026 partition. The 145 deaths are not misrepresented as calendar-2026 deaths; annual Fulton observations remain intact. Manifest accounts for 159 all-homicide and 159 firearm-homicide TTM exclusions, including 110 and 101 withheld counts, respectively.
- Disposition: Intentionally filtered by the documented annual-only source policy.
- Result: MATCH.

### Check 8: Negative disposition — sibling measure family

- Bronze: Line 161, Fulton, `All_Suicide`, `2019`, count `117`, rate `11.00000000000000`, flag 0.
- Transform path: `transform.py:349` invokes `_miov.select_intents` (469–503); this intent belongs to the suicide family.
- Gold: No suicide observation or suicide-derived value in homicide facts; this row is one of 636 other-topic exclusions for 2019.
- Disposition: Intentionally filtered into sibling-topic scope, not lost from the homicide family.
- Result: MATCH.

## Needs Follow-up

- Presentation only: `_miov.standard_columns` and its matching contract declarations put the non-grain Boolean `rate_modeled` after the metrics. Universal §1 places categorical columns before metrics. The current declaration and Parquet agree and no data semantics are affected; any later ordering cleanup would need coordinated contract regeneration. This is not a required accuracy fix.

## Notes

- No collapsed-row formula trace applies: the complete accounting proves a one-to-one mapping for every retained observation. Published-count subtotals and source-to-gold metric comparisons were nevertheless reconciled for every year/method group.
- Source metadata explicitly says county of residence and describes Bayesian modeling for areas with 1–9 deaths. This is an audit of faithful transformation of the frozen publisher snapshot, not a re-estimation of CDC's model or a guarantee about underlying death-certificate completeness.
- The exclusion of provisional TTM rows and the absence of state totals are disclosed in both code and served metadata and match the health-domain decisions. No population is invented and no withheld count is reconstructed.
- Only this review report was written. Transform, shared utilities, bronze, contract, manifest, validation report, and Parquet were not regenerated or edited. Audit calculations ran in memory; neither the transform's `main()` nor the validator's file-writing entry point was called.
