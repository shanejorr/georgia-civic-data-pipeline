# Data Review: prevention_services

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 21,714 prevention source rows reconcile to 20,601 gold rows through the documented county crude/age-adjusted pivot; all 65,142 published metric values match, with no missing keys, extra keys, or incorrect recodes.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, restricted to the shared source's `categoryid = PREVENT` family.
- Artifact freshness: FRESH — all four bronze checksums match the structure report; the topic transform precedes gold, manifest, contract, and passing validation. Validation timestamp `2026-10-28T08:16:41.137939+00:00` follows manifest `2026-10-28T08:15:09.103068+00:00`. Another process refactored the shared helper at `08:19:18 UTC`; a subsequent read-only replay proves its current output and complete contract projection still exactly equal disk (see Notes).
- Method: Polars lazy CSV scans with `infer_schema=False`, projected columns, and the `PREVENT` predicate pushed into the scan; separate narrow aggregate scans account for excluded categories. Independent reconstruction uses explicit source-to-gold mappings and a cardinality-checked join. An additional in-memory replay checks the refactored helper; neither verification invokes an export or validation-report writer. DuckDB quality checks execute against an in-memory relation.
- Coverage: both files, both source years, every prevention row, every gold key, all six metric columns, all seven measure recodes, and all relevant lookup/geography joins. There is one release/schema era, not an annual series.

## Files Reviewed

- Transform: `src/etl/health/cdc_places/prevention_services/transform.py`
- Shared transformation logic: `src/etl/health/cdc_places/_places.py`
- Contract: `contracts/health/prevention_services.odcs.yaml`
- Bronze data: `data/bronze/health/cdc_places/places/places_tract_2025_release_cwsq-ngmh.csv` and `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`.
- Bronze metadata: `data/bronze/health/cdc_places/places/places_tract_2025_release_metadata_cwsq-ngmh.json` and `data/bronze/health/cdc_places/places/places_county_2025_release_metadata_swc5-untb.json`.
- Gold: `data/gold/health/prevention_services/year=2022/{counties,tracts}.parquet` and `data/gold/health/prevention_services/year=2023/{counties,tracts}.parquet` — four files, no unexpected Parquet outputs.
- Manifest: `data/gold/health/prevention_services/_transform_manifest.json`
- Validation report: `data/gold/health/prevention_services/_validation.json`
- Dimensions: `data/gold/_dimensions/{counties,tracts}.parquet` and `contracts/_dimensions/{counties,tracts}.odcs.yaml`.
- Supporting docs: `CLAUDE.md` (also exposed through `AGENTS.md`), `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the data-cleaning standards and checklist, the bronze/transform/review/fix/pipeline skill instructions, and the shared bronze directory's `bronze-data-structure.md` and provenance context. Read the relevant reader, transformer, contract-emitter, and validation behavior. Prior review reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly ten columns in declared order: `year`, `county_fips`, `tract_geoid`, `measure`, `pct_adults`, `pct_adults_ci_lower`, `pct_adults_ci_upper`, `pct_adults_age_adjusted`, `pct_adults_age_adjusted_ci_lower`, `pct_adults_age_adjusted_ci_upper`.
- Column roles and grain: PASS — `year` is Int32; geography IDs and `measure` are strings; six metrics are Float64. Primary-key positions identify `year × county_fips × tract_geoid × measure`, with exactly one geography populated. `year` and `measure` are required; geography nullability accommodates the other detail level. Authored property types, required flags, and enum match the contract.
- Metric units and derived quality checks: PASS — all six metrics declare `proportion` with derived [0,1] checks. Exactly `pct_adults` is the key metric. Confidence bounds and age-adjusted estimates describe the same measure. Modeled estimates have no published event counts or valid population denominator components; omitting `metric_component` and `pooled_rates` is appropriate.
- Categorical enums: PASS — all seven observed measure IDs map to the seven contracted values, with no fallback, unmapped value, or `all` total. Each value has 2,943 rows in its one source year; contract `value_coverage` agrees.
- Detail levels and layout metadata: PASS — `counties` and `tracts`, default `counties`, year partitioning, path template `health/prevention_services/year={year}/{detail}.parquet`, local/S3 server paths, and available years 2022–2023 agree with disk. No state rows are manufactured.
- Foreign-key descriptors: PASS — global `county_fips -> counties.county_fips` and `tract_geoid -> tracts.tract_geoid` agree with dimension contracts and actual natural keys.
- Schema hash/version consistency: PASS — current authored columns and grain independently project to the same hash as the current contract: `68d33ef8f31870670bba9480844b526360be19a0fc92a88bf02d01eddc3af537`; version `1.0.0`.
- Consumer semantics: PASS — `year_meaning` distinguishes BRFSS 2022/2023 from release 2025, says the years are not a trend, and warns that filtering to 2023 omits three measures. Measure descriptions identify restricted populations, including uninsured adults 18–64, medication among adults with high blood pressure, colorectal screening ages 45–75, and mammography among women 50–74. `non_additive` correctly prohibits treating measures as disjoint shares; prose cautions against geographic averages and treating model output as survey counts.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 22 passing checks, zero failures, zero warnings; timestamp follows manifest generation and the topic transform. The later shared-helper refactor reproduces the exact same gold and all 17 contract quality declarations in memory, with no stale-output discrepancy.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all are explicitly present and passing. Independent checks also find no duplicate grain tuples, no unresolved geography keys, and exact schema/order agreement.
- Validator warnings explained: N/A — no warnings. Age-adjusted metrics' approximately 94.6% NULL rate is structural: all 19,488 tract rows lack those three statistics in bronze; all 1,113 county rows carry them.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce both estimates inside their intervals, crude trio completeness, adjusted trio on county rows only, exactly one geography, correct year per measure, full county/tract measure grids, and the domain year floor. No source-backed partition sum or component identity exists across these overlapping measures.
- Independent SQL execution: all 17 contract quality entries are `type: sql`; `non_empty` returns 20,601 and every zero-violation query returns 0 against current gold.

## Manifest Verification

- Files processed coverage: PASS — the two CSV filenames, complete column inventories, release era, and file totals match actual lazy scans: tract 111,359 rows/24 columns and county 12,720 rows/22 columns. File-level year 2023 records the latest year; both 2022 and 2023 are retained in per-year accounting. The two metadata JSONs describe the release and contain no observation rows; the pinned CSV-only reader correctly excludes them.
- Categorical and recode coverage: PASS — actual prevention IDs equal `bronze_values_seen`, all seven `map_used` entries preserve their source labels' meanings, actual gold values equal `gold_values_produced` and the contract enum, and `unmapped_count` is 0.
- Row-count reconciliation: PASS — `124,079 = 102,365 other-category rows + 1,113 age-adjusted rows pivoted into columns + 20,601 gold rows`. Both per-year ledgers match the manifest exactly; details follow.
- Metric stats sanity: PASS — independently recomputed non-NULL counts, NULL counts, minima, maxima, and means rounded to four decimals agree with every manifest metric/year entry. Crude estimates span 0.228–0.872 in 2022 and 0.036–0.960 in 2023. All six metrics stay within [0,1]; estimates lie inside their intervals. Every source value has at most one decimal place in percent, so rounding to three decimal places after /100 loses no published precision. No impossible values, suppression markers, or unexpected NULLs occur in this family.
- Read loss: PASS — the manifest contains no read-loss events; scanned source counts equal its complete file counts. No unexplained read loss is being accepted.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every CSV row has a category/year disposition, and all four checksummed input files are accounted for.
- Filter accounting: PASS — only sibling categories are excluded; age-adjusted county rows retain their three values in companion columns. Nothing in the prevention family is lost.
- Join accounting: PASS — label/pin lookups are many-to-one; dimension keys are unique; county crude/adjusted pairs are one-to-one. No unexplained unmatched left key or row multiplication exists.
- Deduplication accounting: PASS — zero duplicate groups before the pivot at `year × locationid × measureid × datavaluetypeid` within each file; zero duplicates after it at the gold natural key. `deduplicate_by_levels` at `transform.py:284` is a no-op on these inputs; all 20,601 unique crude rows survive.
- Aggregation/unpivot accounting: PASS — 2,226 county rows become 1,113 rows through a two-statistic pivot, retaining all six published values per county/measure. All 19,488 tract rows remain one-to-one. No sums, weighted averages, synthesized prevalence, or population-derived counts are calculated. Check 3 below recomputes a concrete two-row collapse.

### File and year ledger

| Source file/detail | BRFSS year | All source rows | Other categories excluded | PREVENT rows | Adjusted rows moved to columns | Gold rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Tract CSV / tracts | 2022 | 13,919 | 5,567 | 8,352 | 0 | 8,352 |
| Tract CSV / tracts | 2023 | 97,440 | 86,304 | 11,136 | 0 | 11,136 |
| County CSV / counties | 2022 | 1,590 | 636 | 954 | 477 | 477 |
| County CSV / counties | 2023 | 11,130 | 9,858 | 1,272 | 636 | 636 |
| **Total** | | **124,079** | **102,365** | **21,714** | **1,113** | **20,601** |

Per year: 2022 `15,509 = 6,203 other categories + 477 pivoted + 8,829 gold`; 2023 `108,570 = 96,162 other categories + 636 pivoted + 11,772 gold`. These reproduce manifest filtered counts 6,680 and 96,798. Output partitions contain exactly the four gold counts above. Concatenating the two selected frames gives 21,714 rows; crude selection gives 20,601; the adjusted left join, harmonization, collision guard, deduplication, geography nulling, and final write each retain 20,601.

Excluded categories are explicitly the five sibling families, not unrecognized values:

| Excluded category | 2022 rows, both files | 2023 rows, both files |
| --- | ---: | ---: |
| HLTHOUT | 3,101 | 34,122 |
| RISKBEH | 3,102 | 9,306 |
| DISABLT | 0 | 21,714 |
| HLTHSTAT | 0 | 9,306 |
| SOCLNEED | 0 | 21,714 |

### Join cardinalities and unmatched keys

`_places._check_measure_pins` uses lookup tables with 40/40 distinct measure IDs, 2/2 value-type IDs, and 6/6 category IDs. Independently replaying each of these three joins on every prevention row preserves 19,488 tract rows and 2,226 county rows, with zero unmatched left keys and zero label/year mismatches. The unused 33 measure pins and five categories belong to sibling topics; the unused age-adjusted type in tract data is the expected county-only variant.

`_places._check_geography` joins 2,784 unique source tracts against 2,796 unique dimension keys and 159 unique counties against 159 unique dimension keys. Left-join counts stay 2,784 and 159. There are zero unresolved source keys, incorrect county names, tract-to-county disagreements, or tract display-ID mismatches. The 12 unused tract keys exactly equal `TRACTS_WITHOUT_ESTIMATES`: `13029980000`, `13039990000`, `13051980000`, `13051990000`, `13063980000`, `13089980000`, `13121980000`, `13127990000`, `13179990000`, `13183980000`, `13191980000`, `13191990000`. They are absent from bronze, rather than discarded by this transform.

`_places.to_gold` pairs on `level × geo_id × year × measureid`. There are 1,113 unique county crude keys and 1,113 unique adjusted keys; anti-joins in both directions return 0. The 19,488 unmatched tract crude rows are intentional and receive three structural NULLs. The complete crude left join remains 20,601 rows. Diagnostic anti-joins and the cross-joined expected-grid sets do not create fact observations.

## Reconciliation Checks

- Artifact freshness: PASS — `scripts/check_bronze_freshness.py health cdc_places prevention_services` reports all four checksums match with no unanalyzed files; source, manifest, contract, validation, and gold agree.
- Contract freshness: PASS — current authored columns reproduce the emitted schema/hash and actual data; no legacy metadata artifact is used.
- Year coverage: PASS — 2022 contains colorectal screening, dental visits, and mammography; 2023 contains insurance, blood-pressure medication, checkup, and cholesterol screening. No 2025 data-year rows are fabricated from the release filename.
- Row preservation: PASS — independent expected-vs-actual anti-joins find 0 missing gold keys and 0 extra gold keys. Exact, NULL-aware comparison of six columns finds 0 mismatches, covering all 65,142 non-NULL source metric cells and 58,464 structural adjusted NULLs.
- Column coverage: PASS — every profiled fact key, categorical, and metric has lineage below, including the prevalence-type categorical preserved through companion metric columns. No valid source statistic is dropped.
- Recode accuracy: PASS — all seven source labels, IDs, pinned years, manifest mappings, and gold values agree; no default fill is involved.
- Asian-family demographic recodes (§5b): N/A — no race or demographic breakdown.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column or synthesized subgroup rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — exact order verified in all four Parquet files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the required county and tract geography FKs, year, measure, and six statistics are stored. No labels, populations, centroids, redundant tract county, or release metadata leak into the fact table.
- Canonical column vocabulary (§16): PASS — geography keys and `pct_` proportion columns use the declared vocabulary; education-specific names do not apply.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject column. `measure` uses an exhaustive source-specific `replace_strict` map.
- Tidy long format (§9): PASS — `measure` remains a row categorical; the wide statistics are crude/adjusted variants and their own confidence bounds, rather than categorical levels, years, or demographics.
- FK keys present in dimension tables (§13): PASS — all 159 county IDs and 2,784 tract IDs resolve, with no duplicate dimension keys. Education and demographic FKs do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, enum, single key metric, geography joins, detail default, per-value year coverage, non-additivity, and structural NULL meanings are coherent.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — one documented preventive-service family with same-measure statistical variants; correct types, units, explicit excluded-category accounting, collision/dedup order, shared geography nulling, validation before export, final-frame statistics, nonempty year/detail files, and final contract-driven validation. Source PREVENT rows have only GA/Georgia/BRFSS/% constants, no missing metrics, and no footnotes; preserving all values without suppression masks is correct for these inputs.

### Field lineage and complete recode inventory

| Gold field | Bronze lineage and disposition |
| --- | --- |
| `year` | CSV `year`, explicitly cast to Int32; source BRFSS year, never the release filename. |
| `county_fips` | County-file `locationid` as a five-character string; NULL on tract rows under shared health rules. |
| `tract_geoid` | Tract-file `locationid` as an eleven-character string; NULL on county rows. Tract `countyfips`/`countyname` validate against the dimension but are not additional fact keys. |
| `measure` | Exhaustive map of `measureid`; source `measure` and `short_question_text` verify the semantics and become contract documentation. |
| `pct_adults`, `pct_adults_ci_lower`, `pct_adults_ci_upper` | `CrdPrv` rows' `data_value`, `low_confidence_limit`, `high_confidence_limit`, each divided by 100 and rounded to three decimals. |
| `pct_adults_age_adjusted`, `pct_adults_age_adjusted_ci_lower`, `pct_adults_age_adjusted_ci_upper` | The same source fields on `AgeAdjPrv` county rows; joined into the corresponding crude row. No such tract source rows exist. |
| No additional fact fields | `categoryid`/`category` select the topic; `datavaluetypeid`/`data_value_type` select the statistic trio; state/source/unit constants are guarded; empty footnotes are checked. Names, centroids, and context populations are intentionally excluded. Census population context is not a published numerator or denominator for these modeled proportions. |

| Source ID | Gold measure | BRFSS year | County gold rows | Tract gold rows |
| --- | --- | ---: | ---: | ---: |
| ACCESS2 | lack_of_health_insurance | 2023 | 159 | 2,784 |
| BPMED | taking_blood_pressure_medication | 2023 | 159 | 2,784 |
| CHECKUP | annual_checkup | 2023 | 159 | 2,784 |
| CHOLSCREEN | cholesterol_screening | 2023 | 159 | 2,784 |
| COLON_SCREEN | colorectal_cancer_screening | 2022 | 159 | 2,784 |
| DENTAL | dental_visit | 2022 | 159 | 2,784 |
| MAMMOUSE | mammography | 2022 | 159 | 2,784 |

## Spot Checks

### Check 1: Tract cholesterol screening, 2023, percentage scaling

- Bronze: `data/bronze/health/cdc_places/places/places_tract_2025_release_cwsq-ngmh.csv`, `locationid=13025960101`, `year=2023`, `measureid=CHOLSCREEN`, `CrdPrv`: estimate 83.8, lower 81.4, upper 86.0.
- Transform path: `transform.py:261` selects PREVENT; `transform.py:269` calls `_places.to_gold` (`_places.py:888` in the current helper), which scales and recodes; `transform.py:287` applies shared geography rules.
- Gold: `data/gold/health/prevention_services/year=2023/tracts.parquet`, `tract_geoid=13025960101`, `measure=cholesterol_screening`: `pct_adults=0.838`, bounds 0.814/0.860; `county_fips` and adjusted trio NULL. One source row preserved.
- Result: MATCH.

### Check 2: Earlier-year tract mammography and restricted population

- Bronze: the same tract CSV, `locationid=13233010500`, `year=2022`, `measureid=MAMMOUSE`, `CrdPrv`: 76.2, lower 69.0, upper 82.7; source label specifies women aged 50–74.
- Transform path: `transform.py:246` verifies measure/year pins; `transform.py:269` maps the measure and scales the three source fields without re-dating it.
- Gold: `data/gold/health/prevention_services/year=2022/tracts.parquet`, `tract_geoid=13233010500`, `measure=mammography`: 0.762, bounds 0.690/0.827, adjusted trio NULL. Contract retains the source's population restriction. One source row preserved.
- Result: MATCH.

### Check 3: County medication, complete two-row collapse and formula trace

- Bronze: `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, Fulton `locationid=13121`, `year=2023`, `measureid=BPMED`: crude 76.5 with bounds 73.6/79.0; adjusted 62.7 with bounds 58.6/66.5. Source label says the denominator is adults with high blood pressure.
- Transform path: `transform.py:269` invokes `_places.to_gold` to pair the two unique source keys; `transform.py:284` leaves the resulting unique row intact. Calculation is `(76.5,73.6,79.0,62.7,58.6,66.5)/100`, rounded to three decimals; neither prevalence is averaged or recomputed from population.
- Gold: `data/gold/health/prevention_services/year=2023/counties.parquet`, `county_fips=13121`, `measure=taking_blood_pressure_medication`, `tract_geoid=NULL`: crude trio `(0.765,0.736,0.790)`, adjusted trio `(0.627,0.586,0.665)`. Two bronze rows reshaped into one gold row with all six values preserved.
- Result: MATCH.

### Check 4: Uninsured is not insured, and adjusted is not crude

- Bronze: the county CSV, Appling `locationid=13001`, `year=2023`, `measureid=ACCESS2`: crude 17.9 with bounds 15.0/21.1; adjusted 18.7 with bounds 15.6/22.0. Source label explicitly names current lack of insurance among ages 18–64.
- Transform path: `transform.py:269` uses the exhaustive `ACCESS2 -> lack_of_health_insurance` map and puts each value type in its own columns.
- Gold: `data/gold/health/prevention_services/year=2023/counties.parquet`, `county_fips=13001`, `measure=lack_of_health_insurance`: crude `(0.179,0.150,0.211)`, adjusted `(0.187,0.156,0.220)`. The share is not complemented to insured status; contract explains that higher is worse. Two rows reshaped correctly.
- Result: MATCH.

### Check 5: Negative/disposition trace for an excluded sibling category

- Bronze: tract CSV, `year=2023`, `locationid=13001950100`, `categoryid=HLTHOUT`, `measureid=ARTHRITIS`, `CrdPrv`, value 34.0; county CSV also has `locationid=13001`, `ARTHRITIS`, crude 31.3.
- Transform path: `transform.py:261` calls `_places.select_category`, which explicitly excludes non-PREVENT rows and records `other_places_category`; `transform.py:263` logs the excluded categories.
- Gold: no arthritis measure exists in either prevention detail file or its enum. These observations belong to the chronic-conditions sibling family, not prevention. Both are included in the excluded-category ledger rather than silently lost.
- Result: MATCH — intentionally filtered.

## Notes

- The first report was written within the requested 12-minute limit. No early-stop condition was needed.
- Concurrent helper edit: the initial helper SHA-256 was `d1669a5fffd2316f598cc0f49d2d7c18501ee9741a2e2deece343b2210502daf`; the refactored helper is `4a9c24964a38a663b8014f9fbf08d4b3820c820dd7d32727fcec5237e9375aa3`. It extracts shared column/quality-check helpers and the tract-gap calculation. Fresh lazy scans followed by its current guards, `build_gold`, and coverage checks reproduce all 20,601 on-disk rows exactly, including NULLs. Capturing the current `emit_contract` arguments without writing, then calling the pure contract builder, reproduces the entire on-disk contract exactly, including descriptions, units, enums, coverage, layout, examples, and quality SQL. This proves the later refactor creates no stale-data or stale-contract difference for this topic.
- Audit conclusions apply to the current local 2025-release bronze and gold artifacts. This review does not refresh upstream data, approve the topic, or evaluate CDC's underlying statistical model.
- Only this report was created or edited by this review. Transform, helper, contracts, dimensions, bronze, gold, and validation artifacts were not modified by the audit; no transform or validator write pipeline was run.
