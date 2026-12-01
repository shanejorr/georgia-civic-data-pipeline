# Data Review: medicare_er_visits

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,782 served rows and all 5,346 metric cells match the current bronze exactly; the 11 excluded rows are fully suppressed GA-UNKNOWN records. No transformation accuracy fixes are required. A shared MCP pooling scale defect is documented separately below.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all five source-file checksums match the bronze profile; the current transform and shared helper predate the manifest; validation follows manifest generation and passes.
- Method: independently decoded both complete source JSON arrays, constructed expected natural keys and metric values without calling the transform, and compared every expected row with every current Parquet row. Re-executed all 17 contract SQL checks in an in-memory DuckDB connection. No transform, validator-output, bronze, gold, contract or supporting-document writes were performed.
- One schema era, 2014–2024; 33 state and 1,749 county rows survive. Age brackets are state-only and faithfully preserve the source, including both state age splits.

## Files Reviewed

- Transform: `src/etl/health/cms/medicare_er_visits/transform.py`
- Shared source/key/casting helper: `src/etl/health/cms/_geographic_variation.py`
- Contract: `contracts/health/medicare_er_visits.odcs.yaml`
- Bronze directory: `data/bronze/health/cms/geographic_variation/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze observations: `data/bronze/health/cms/geographic_variation/gv_state_ga.json` (33 rows) and `data/bronze/health/cms/geographic_variation/gv_county_ga.json` (1,760 rows).
- Bronze release metadata: `data/bronze/health/cms/geographic_variation/dataset_meta.json` (246 ordered headers, 2014–2024 release).
- Bronze definitions: `data/bronze/health/cms/geographic_variation/2014-2024 Original Medicare Geographic Variation Data Dictionary.pdf` and `data/bronze/health/cms/geographic_variation/Original Medicare Geographic Variation Public Use File Methods Paper.pdf`, inspected with `pdftotext` streamed to stdout.
- Bronze profile/provenance: `data/bronze/health/cms/geographic_variation/bronze-data-structure.md` and the checksum inventory checked by `scripts/check_bronze_freshness.py`.
- Gold files: all 22 files under `data/gold/health/medicare_er_visits/year=2014/` through `year=2024/`, exactly `states.parquet` and `counties.parquet` in each partition; no unexpected Parquet files.
- Manifest: `data/gold/health/medicare_er_visits/_transform_manifest.json`
- Validation report: `data/gold/health/medicare_er_visits/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet`, `contracts/_dimensions/counties.odcs.yaml`, and `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting context: `CLAUDE.md` / its `AGENTS.md` symlink, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` C4, the cleaning standards/checklist and workflow skills specified by the review skill; relevant manifest, deduplication, contract-emission and serving code.
- Independence: no previous Claude, Codex or Kimi topic review was read to establish these findings.

## Contract Verification

- Schema/parquet column match: PASS — all 22 files have the same seven columns in contract order: `year`, `county_fips`, `tract_geoid`, `age_bracket`, `er_visits_per_1000_beneficiaries`, `num_er_visits`, `num_om_beneficiaries`.
- Column roles and grain: PASS — year, two geography FKs, one categorical, then three metrics. Natural grain is `(year, county_fips, tract_geoid, age_bracket)`; state geography keys are NULL and every tract key is NULL. Zero duplicate source keys or gold grain tuples.
- Metric units and derived quality checks: PASS — the rate is `rate_per_population`, retained on CMS's per-1,000 scale; visit and beneficiary counts are `count`. Exactly one key metric; the visit and beneficiary counts are correctly declared numerator and denominator. All three non-negative checks exist. A rate above 1,000 is possible because one person can visit repeatedly.
- Categorical enums: PASS — source `All`, `<65`, `>=65` map exhaustively to `all`, `under_65`, `65_plus`; these match the contract enum, manifest and actual gold. Counts are 1,760 / 11 / 11 respectively. The categorical has its declared `all` total and matching value coverage for every year.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning and `health/medicare_er_visits/year={year}/{detail}.parquet` match disk. Years 2014–2024 are complete. Source release and calendar-year semantics agree with actual observations.
- Foreign-key descriptors: PASS — county and tract descriptors point to the global dimensions' respective single-column primary keys. All 159 populated county keys resolve; there are no populated tract keys.
- Schema hash/version consistency: PASS — independently reconstructed the emitter's canonical schema serialization and obtained `070f9032c0a1465350f3a8b30cc6e3a597e7d9d5dee0a5f08c0895b93c2b7a14`, exactly the contract hash. Version is `1.0.0`; the authored schema and current files agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T02:53:14.586806+00:00`; validation timestamp `2026-10-30T02:53:14.698248+00:00`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing validator checks, zero failures or warnings. All 17 contract SQL checks were independently re-executed against all gold rows and passed; each violation-count query returned zero and `non_empty` returned 1,782.
- Validator warnings explained: N/A — none. Direct inspection also found no metric NULLs, negative values, zeros or era-specific null-rate spikes.
- §15b quality-check coverage (cross-column invariants authored): PASS — published rate/count arithmetic, co-null rate/visit pairs, state publication, state at least published county sums, age-bracket count partition and rate bounds, beneficiary availability/threshold, release-year range, no tract rows, county coverage and state-only age splits are enforced. Checks comparing age rows pivot with conditional aggregation.

## Manifest Verification

- Files processed coverage: PASS — both observation files appear with exact counts and 246-column header inventories. Their manifest `year: 2024` is the release-end bookkeeping value, not loss of earlier years; all eleven years are recorded separately in `row_counts`. Metadata and the two definition PDFs provide release/schema/methods context rather than additional observations.
- Categorical and recode coverage: PASS — the only fact categorical, `age_bracket`, has all three actual source labels in `bronze_values_seen`, the correct exhaustive map, matching produced values and `unmapped_count: 0`. Geography labels are used only to validate keys and select detail files.
- Row-count reconciliation: PASS — 1,793 bronze rows minus 11 explicitly recorded `unknown_county_13000` filters equals 1,782 gold rows. Per-year manifest counts match actual source and Parquet counts exactly.
- Metric stats sanity: PASS — recomputed every per-year metric count, NULL count, minimum, maximum and mean; all match manifest values to its displayed precision. Metric stats are computed after deduplication and geography nulling.
- Read loss: PASS — zero events; raw JSON array lengths equal parsed/file-record counts. Empty `read_loss` is omitted by the manifest implementation, which is appropriate here.

## Row and Join Accounting

- Bronze file/year disposition: PASS — both complete arrays are accounted for. State rows remain 33 -> 33; county rows are 1,760 -> 1,749 after excluding exactly one unknown county per year. The release metadata and both PDFs are intentionally contextual inputs, not skipped observations.
- Filter accounting: PASS — the only active observation filter drops `BENE_GEO_CD == '13000'`. All 11 records are named `GA-UNKNOWN`; every non-key cell is `*` or `NA`, and all three served metrics are `*`. No named county, age bracket or year is filtered. `KEEP_AGE_BRACKETS = True` disables the helper's alternative age-row filter.
- Join accounting: PASS — no join enriches or changes the fact rows. The diagnostic county-name left join has 159 distinct source key/name pairs and 159 unique dimension keys, producing 159 matches, zero unmatched keys, zero name mismatches and zero unused Georgia keys. The state-vs-county diagnostic joins 11 state totals to 11 unique year aggregates, one-to-one, without feeding new values into gold.
- Deduplication accounting: PASS — zero duplicate `(YEAR, BENE_GEO_CD, BENE_AGE_LVL)` source groups; zero duplicate normalized grain groups. Harmonization/concatenation leaves 1,782 rows; deduplication retains all 1,782; geography nulling retains all 1,782. The explicit tie-break is the published rate, but no tie occurs.
- Aggregation/unpivot accounting: N/A — the fact transform performs a one-to-one projection; it never collapses or expands source observations. The age pivot and county sums are diagnostics only. A concrete independent age-partition/rate recomputation appears in Spot Check 6.

| Year | State bronze | County bronze | Unknown filtered | State gold | County gold | Total gold |
|---|---:|---:|---:|---:|---:|---:|
| 2014 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2015 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2016 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2017 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2018 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2019 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2020 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2021 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2022 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2023 | 3 | 160 | 1 | 3 | 159 | 162 |
| 2024 | 3 | 160 | 1 | 3 | 159 | 162 |
| **Total** | **33** | **1,760** | **11** | **33** | **1,749** | **1,782** |

Field lineage was checked in both directions:

| Gold field | Source / documented constant | Transformation and exhaustive result |
|---|---|---|
| `year` | `YEAR` | Strict integer cast in helper `add_keys`; matches all 1,782 source years; gold Int32. |
| `county_fips` | `BENE_GEO_CD` + `BENE_GEO_LVL` | Preserve five-character county code; NULL for State; exactly 1,749 county values and 33 NULL state keys. |
| `tract_geoid` | Documented health-domain structural column | Typed string NULL throughout; source publishes no tracts. |
| `age_bracket` | `BENE_AGE_LVL` | Exhaustive three-value strict recode in helper; exact source-to-gold agreement. |
| `er_visits_per_1000_beneficiaries` | `ER_VISITS_PER_1000_BENES` | Rename and Float64 cast, no rescaling/recomputation; all 1,782 cells equal source. |
| `num_er_visits` | `BENES_ER_VISITS_CNT` | Rename and Int64 cast; all 1,782 cells equal source. Dictionary explicitly defines visits despite the source prefix. |
| `num_om_beneficiaries` | `BENES_OM_CNT` | Rename and Int64 cast; all 1,782 cells equal source. Uses Original Medicare beneficiaries, not all Medicare enrollees. |

All 246 source columns have a disposition: five identifiers, three selected metrics and 238 explicitly classified non-selected columns. The latter comprise enrollment context (4), beneficiary mix (8), payments (144), other service users (34), other service volumes (23), readmissions (2), ER users share (1) and PQI admissions (22). Source geography names/levels do not belong as fact attributes. The dictionary defines `BENES_ER_VISITS_PCT` as the share of people with at least one visit, whereas this topic measures visits; its deliberate exclusion follows the one-measure-family rule and is recorded in code and manifest.

## Reconciliation Checks

- Artifact freshness: PASS — the transform mtime is `2026-10-30T02:53:13.303466+00:00`, before the manifest; the shared helper and relevant utility/dimension inputs also predate it. Both JSON files and metadata predate the run, and the bronze checksum gate reports all five matches with no unanalyzed inputs.
- Contract freshness: PASS — contract written after manifest generation and before validation; schema, hash, years, enums and metrics agree with current transform and gold. No legacy metadata dependency was used.
- Year coverage: PASS — exactly 2014–2024 in both arrays and gold, with 162 served rows per year and no extra partitions.
- Row preservation: PASS — independent full-key comparison found zero missing expected rows, zero extra gold rows and zero duplicates. Every retained source row has exactly one gold row.
- Column coverage: PASS — all seven gold fields have explicit lineage above; every selected metric cell matches. Excluded source columns are assigned to explicit families rather than silently discarded.
- Recode accuracy: PASS — all three age mappings verified exhaustively. County codes and state geography NULLs match actual source levels; the county names agree with the dimension case-insensitively.
- Asian-family demographic recodes (§5b): N/A — no race demographic rows are transformed; source beneficiary race-share columns belong to a different family and stay in bronze.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no `demographic` column. The separate `age_bracket` categorical has disjoint under-65/65-plus components plus the explicitly declared `all` total.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recoding or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order matches the seven-field schema above in every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no source labels, geography sentinels, redundant crosswalk IDs, `topic` or `detail_level` persist. The standard `tract_geoid` geography FK is correctly retained as NULL.
- Canonical column vocabulary (§16): PASS — snake_case, count `num_` prefixes and explicit per-1,000 rate name. No education-specific vocabulary applies.
- Shared categorical utilities applied (§10a): N/A — no grade or subject columns; the shared CMS helper performs strict recorded age normalization.
- Tidy long format (§9): PASS — year and age levels are rows; three columns are the rate and its two components, not wide categorical buckets.
- FK keys present in dimension tables (§13): PASS — all 159 county keys resolve uniquely; no tract keys are populated. School/district/demographic dimensions are inapplicable.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS for the authored contract — geography FKs, age filter/total, components, scale, usage formula and coverage are correct. The shared MCP aggregation scale limitation below is outside this transform verdict.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for transformation accuracy — correct types, suppression-aware numeric casts, inherited publisher suppression, no impossible current values, no fabricated defaults, explicit filter counts, shared dedup/nulling/export helpers, null-spike check and `validate_output` before export, final validation after contract emission. The JSON-specific reader checks every row's header/types and records actual raw-versus-parsed counts directly; zero read loss makes its use accurate despite not going through the generic tabular reader.

Metric reconciliation across the entire output:

| Metric | Non-NULL cells | NULL cells | Minimum | Maximum |
|---|---:|---:|---:|---:|
| `er_visits_per_1000_beneficiaries` | 1,782 | 0 | 315.2896 | 1,394.3809 |
| `num_er_visits` | 1,782 | 0 | 69 | 673,896 |
| `num_om_beneficiaries` | 1,782 | 0 | 137 | 948,452 |

For every row, `num_er_visits * 1000 / num_om_beneficiaries` reproduces the published rate within 0.00005, its four-decimal rounding precision. For every year, state age-component counts sum exactly to the published state total; county sums never exceed the published state total. State-minus-county differences remain 0–2 visits and 0–3 beneficiaries, consistent with the excluded unknown-county population; those residuals are not written as gold observations or used to fill suppressed cells.

## Spot Checks

Source row numbers below are one-based positions in the JSON array, excluding no header.

### Check 1: Earliest year, named county

- Bronze: `data/bronze/health/cms/geographic_variation/gv_county_ga.json`, row 1: 2014, GA-Appling, `13001`, `All`; rate `752.9691`, visits `1902`, beneficiaries `2526`.
- Transform path: `src/etl/health/cms/medicare_er_visits/transform.py:959–1000`; helper `add_keys` recodes `All` and preserves county FIPS; source selection/renaming and `cast_values` preserve the three values.
- Gold: `data/gold/health/medicare_er_visits/year=2014/counties.parquet`, key `(2014, '13001', NULL, 'all')`, values `(752.9691, 1902, 2526)`. Recomputed `1902 * 1000 / 2526 = 752.9691211401425`.
- Disposition: preserved one-to-one.
- Result: MATCH

### Check 2: Latest year, state total

- Bronze: `data/bronze/health/cms/geographic_variation/gv_state_ga.json`, row 31: 2024, GA, code `13`, `All`; rate `563.9321`, visits `403825`, beneficiaries `716088`.
- Transform path: the same selection/casting path; helper `add_keys` turns State geography into NULL county/tract keys, followed by shared geography nulling.
- Gold: `data/gold/health/medicare_er_visits/year=2024/states.parquet`, key `(2024, NULL, NULL, 'all')`, values `(563.9321, 403825, 716088)`. It is the published state row, not a county rollup.
- Disposition: preserved with domain-standard state keys.
- Result: MATCH

### Check 3: State age split retained

- Bronze: `data/bronze/health/cms/geographic_variation/gv_state_ga.json`, row 32: 2024, GA, `<65`; rate `862.4024`, visits `57342`, beneficiaries `66491`.
- Transform path: `KEEP_AGE_BRACKETS = True`; helper `add_keys` maps `<65` to `under_65`; `transform.py:965–975` selects and casts without filtering it out.
- Gold: `data/gold/health/medicare_er_visits/year=2024/states.parquet`, key `(2024, NULL, NULL, 'under_65')`, values `(862.4024, 57342, 66491)`.
- Disposition: preserved and categorically recoded.
- Result: MATCH

### Check 4: Extreme rate is real, not an impossible proportion

- Bronze: `data/bronze/health/cms/geographic_variation/gv_county_ga.json`, row 192: 2015, GA-Clinch, `13065`; visits `1340`, beneficiaries `961`, rate `1394.3809`.
- Transform path: source rate is cast as Float64 and declared `rate_per_population`, without clipping, dividing by 100 or masking the observation (`transform.py:968–977`, metric declaration at lines 708–730).
- Gold: `data/gold/health/medicare_er_visits/year=2015/counties.parquet`, `(2015, '13065', NULL, 'all')` has `(1394.3809, 1340, 961)`. `1340 * 1000 / 961 = 1394.3808532778355`.
- Disposition: correctly preserved; repeated visits allow more than 1,000 visits per 1,000 beneficiaries.
- Result: MATCH

### Check 5: Negative disposition / suppressed unknown geography

- Bronze: `data/bronze/health/cms/geographic_variation/gv_county_ga.json`, row 144: 2014, `GA-UNKNOWN`, code `13000`; rate, visits and beneficiaries are all `*`. The same fully suppressed geography appears once in every source year.
- Transform path: helper `add_keys`, `src/etl/health/cms/_geographic_variation.py:609–625`, confirms the name and that all non-key cells are suppression/unavailable markers, records `unknown_county_13000`, then removes the row.
- Gold: no key with county `13000` exists in any partition; all 159 named counties remain. No suppressed metric is replaced by zero or reconstructed from state totals.
- Disposition: explicitly and validly filtered, 11 rows total.
- Result: MATCH

### Check 6: Formula and component accounting

- Bronze: `data/bronze/health/cms/geographic_variation/gv_state_ga.json`, rows 31–33 (2024): under 65 has 57,342 visits / 66,491 beneficiaries; 65-plus has 346,483 / 649,597; published all ages has 403,825 / 716,088 and rate 563.9321.
- Transform path: `_state_brackets` / `trend_facts`, `transform.py:443–474`, checks the count partition; `check_rate_arithmetic`, lines 323–374, checks the published rate; `_age_partition_check`, lines 832–859, emits the corresponding contract invariant. These are checks, not transformations synthesizing the all-ages row.
- Gold: all three source rows remain in `data/gold/health/medicare_er_visits/year=2024/states.parquet`. Independent recomputation: `57342 + 346483 = 403825`; `66491 + 649597 = 716088`; `403825 * 1000 / 716088 = 563.9320865591939`, rounding to 563.9321. Also checked the earliest-year partition: `232820 + 439785 = 672605` visits and `185914 + 762538 = 948452` beneficiaries; pooled rate rounds to 709.1608.
- Disposition: published components and totals preserved. No collapsed-row fact case exists in this transform.
- Result: MATCH

## Needs Follow-up

- **Shared serving scale defect, outside `transform.py`:** `src/mcp/tools.py:1817–1835` computes `weighted_rate` as `SUM(numerator) / SUM(denominator)` without this topic's factor of 1,000. Verified example from 2024 bronze and gold: Appling has 1,050 visits / 1,431 beneficiaries and Atkinson has 278 / 408; the expression returns `1328 / 1839 = 0.7221315933`, while this topic's per-1,000 rate is `722.1315933`. The transform's usage text states the correct formula and its component tags are required by the standards. Address scaling in shared aggregation/analysis before relying on pooled answers. This is not evidence that the source-to-gold transform should alter its accurately published values or omit valid components.

## Notes

- This verdict covers the current local source release, contract and gold, not a live-source refresh or production-serving certification. The topic remains unapproved.
- No must-fix transformation finding met the bronze + transform + gold evidence threshold. No early-stop condition occurred.
- No existing review informed the findings. Only this report was created or overwritten; existing work in other files was left alone.
