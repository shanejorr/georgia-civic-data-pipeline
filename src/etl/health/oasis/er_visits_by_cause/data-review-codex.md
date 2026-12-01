# Data Review: er_visits_by_cause

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 2,025,280 gold rows reconcile to bronze, but the transform emits an incompatible pooled-rate declaration that makes aggregation return a rate 100,000 times too small.

## Summary

- Review date: 2026-10-30 (UTC).
- Review mode: Contract-and-manifest-first; independent raw-response reconstruction, without calling the transform's build, mask, residual, or export functions.
- Scope: bronze -> transform.py and shared helpers -> contract -> validator -> actual gold.
- Artifact freshness: FRESH — both shared bronze checksum gates pass; manifest and gold reconcile; validation follows the manifest. The shared hospital helper has a later refactor timestamp; current row-selection and masking behavior was independently reconciled against every gold row rather than inferring freshness from modification times alone.
- Resource use: gold read through lazy Parquet scans with projected columns and pushed filters; gzipped JSON read one response at a time, retaining only the three relevant ER measures and population. No transform or validator was rerun, and no data was written.

## Files Reviewed

- Transform: `src/etl/health/oasis/er_visits_by_cause/transform.py`.
- Shared logic: `src/etl/health/oasis/_hospital.py`, `_rate_topic.py`, `_dtt.py`; schema hashing and pooled-rate validation in `src/utils/contract_emitter.py`; pooled-rate interpretation in `src/api/registry.py` and `src/mcp/tools.py`.
- Contract: `contracts/health/er_visits_by_cause.odcs.yaml`.
- Bronze: the shared `data/bronze/health/oasis/dtt_er/` and `data/bronze/health/oasis/dtt_population/` directories, resolved from the topic's shared-bronze configuration. Direct reconstruction read all 282 in-scope ER responses and all 72 population responses for 2002–2025, plus their requests and saved page/geography configuration. These include earliest, latest, pre-2016, and post-2016 cases.
- Bronze profiles: each shared directory's `bronze-data-structure.md`; checksum gates covered 1,595 ER files and 271 population files, with no changed or unanalyzed files.
- Gold: all 48 `data/gold/health/er_visits_by_cause/year={2002..2025}/{states,counties}.parquet` files.
- Manifest: `data/gold/health/er_visits_by_cause/_transform_manifest.json`.
- Validation: `data/gold/health/er_visits_by_cause/_validation.json`.
- Supporting standards: `docs/codex-review-contract.md`, `docs/contract-creation.md`, repository and ETL instructions, health domain conventions, and the bronze/transform/review/fix/pipeline skills and cleaning checklist. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly the same nine ordered columns and types: `year` Int32; `county_fips`, `tract_geoid`, `demographic`, `cause` String; adjusted and crude rates Float64; visits and population Int64.
- Column roles and grain: PASS — natural key is `(year, county_fips, tract_geoid, demographic, cause)`; state geography is NULL and tract geography is always NULL. No duplicate keys exist.
- Metric units and derived quality checks: FAIL — the stored units are correct (`rate_per_population` for both rates; `count` for visits/population), but `pooled_rates` declares an unscaled ratio for a per-100,000 column. See Fix 1. The age-adjusted headline correctly has no metric-component pair.
- Categorical enums: PASS — all 84 cause values and 11 demographics match actual gold and manifest, with no unmapped values. The post-2015 absence of one cause is reflected in value coverage rather than removing its historical enum.
- Detail levels and layout: PASS — states/counties, counties default, year partitions, path template, calendar years 2002–2025, no gaps, no unexpected Parquet outputs.
- Foreign-key descriptors: PASS — county, tract, and demographic targets agree with their dimensions; no school or district keys apply.
- Schema hash/version consistency: PASS — independently recomputing `_schema_hash(properties, grain)` reproduces `89a8e4de280bed6c24e3b92108da738cffdd711942024cc121d2e5d779c0503e`; version is `1.0.0`. The erroneous pooled declaration is outside the schema hash, so hash consistency does not validate that formula.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, timestamp `2026-10-30T03:42:47.112515+00:00`, after manifest `2026-10-30T03:42:46.557261+00:00`.
- Contract-driven checks: PASS — 21 passes, zero failures, one warning; schema, grain uniqueness, all 33 contract quality queries, FKs, and vocabulary pass.
- Validator warnings explained: PASS — ten adjusted-rate null-rate warnings cover 2016–2025. The new race rows include unknown-race rows without rates, small-cell and unavailable age-adjusted rates, zero-population cases, and the documented county race mask. Reconstructing each row's source codes and masks reproduces all NULLs. This is not an era-specific lost-column defect.
- §15b quality-check coverage: FAIL for the pooled declaration — authored checks cover crude-rate arithmetic with the correct `* 100000`, small cells, zero population, nesting, sex/race/county sums, full grids, structural NULLs, dropped causes, and masks. They do not check the formula consumed by pooled aggregation; the correct row-level arithmetic check therefore coexists with the incompatible declaration.

## Manifest Verification

- Files processed coverage: PASS — all 282 in-scope ER response paths match the manifest's file/year entries. Population is accounted separately in `notes.derived_rows`: 8,050 decoded rows per year, 193,200 overall, from 72 responses.
- Categorical and recode coverage: PASS — cause mapping has 84 explicit entries; demographic mapping distinguishes Hispanic ethnicity from six non-Hispanic race groups, and male/female. Both manifest unmapped counts are zero. Actual header values were used in reconstruction, including distinct Asian and Native Hawaiian/Pacific Islander labels.
- Row-count reconciliation: PASS — 9,264,906 decoded ER rows lead to 2,025,280 gold rows by the ledger below. Manifest net filtered count 7,239,626 differs from explicit exclusions 7,374,026 by the 134,400 derived unknown-race rows; this is fully explained.
- Metric stats sanity: PASS — independently recomputed every year's row count and each metric's NULL count, minimum and maximum; no differences from the manifest. No unexplained read-loss event exists.

## Row and Join Accounting

All in-scope responses were read directly, using their request measure order and page-defined header dimensions. The response value length was checked against headers × measures. Bronze counts were taken before row selection. Each selected source key occurred once before derived rows; no deduplication was needed.

| Step | Each year 2002–2015 | Each year 2016–2025 | All years |
|---|---:|---:|---:|
| ER response files | 3 | 24 | 282 |
| Decoded ER rows | 69,069 | 829,794 | 9,264,906 |
| Remove summary rows | 15,309 | 345,954 | 3,673,866 |
| Remove duplicate breakdown totals | 13,440 | 26,880 | 456,960 |
| Exclude non-platform race/ethnicity cells | 0 | 322,560 | 3,225,600 |
| Add unknown-race residuals | 0 | 13,440 | 134,400 |
| Drop unavailable ICD-10-CM cause rows | 0 | 1,760 | 17,600 |
| Final gold rows | 40,320 | 146,080 | 2,025,280 |
| State rows | 252 | 913 | 12,658 |
| County rows | 40,068 | 145,167 | 2,012,622 |

Thus `9,264,906 - 3,673,866 - 456,960 - 3,225,600 + 134,400 - 17,600 = 2,025,280`. No other geography filter removed a selected row.

| Year | Gold rows | Masked county-years | Reconstructed value mismatches |
|---|---:|---:|---:|
| 2002 | 40,320 | 0 | 0 |
| 2003 | 40,320 | 0 | 0 |
| 2004 | 40,320 | 0 | 0 |
| 2005 | 40,320 | 0 | 0 |
| 2006 | 40,320 | 0 | 0 |
| 2007 | 40,320 | 0 | 0 |
| 2008 | 40,320 | 0 | 0 |
| 2009 | 40,320 | 0 | 0 |
| 2010 | 40,320 | 0 | 0 |
| 2011 | 40,320 | 0 | 0 |
| 2012 | 40,320 | 0 | 0 |
| 2013 | 40,320 | 0 | 0 |
| 2014 | 40,320 | 0 | 0 |
| 2015 | 40,320 | 0 | 0 |
| 2016 | 146,080 | 35 | 0 |
| 2017 | 146,080 | 24 | 0 |
| 2018 | 146,080 | 20 | 0 |
| 2019 | 146,080 | 15 | 0 |
| 2020 | 146,080 | 13 | 0 |
| 2021 | 146,080 | 12 | 0 |
| 2022 | 146,080 | 10 | 0 |
| 2023 | 146,080 | 7 | 0 |
| 2024 | 146,080 | 4 | 0 |
| 2025 | 146,080 | 6 | 0 |

- Bronze file/year disposition: PASS — detailed `none` and `sex` responses are used throughout; detailed race/ethnicity responses from 2016. Earlier race responses are explicitly outside gold because ethnicity was unrecorded; their non-read counts are recorded by year. Other cause lists, payer, SES, deduplicated-person measures, flags and percentages are outside this topic's authored scope; payer observations belong to the sibling topic. Request/config/provenance files provide decoding metadata rather than observations.
- Filter accounting: PASS — every selected response's summary, redundant-total and unused race/ethnicity rows counted directly. All 17,600 dropped `lack_of_oxygen_to_the_fetus` rows had zero visits in bronze, matching the dated project rule for 2016 onward. The mask changes cells, not row counts.
- Join accounting: PASS — independently built population lookups have unique `(place, demographic)` keys in every year. Every non-unknown-race output row matches one population; unknown race intentionally has none. The 160-place geography mapping is complete; the validator independently resolves all 159 county keys. Selecting eight race/ethnicity pairs uses a unique pair lookup; no key multiplication occurs. Population race rows before 2016 are validly unused by the ER topic.
- Deduplication accounting: PASS — zero duplicate selected source keys, zero duplicate gold natural keys. Duplicate `All Sexes` and race/ethnicity total observations are excluded by explicit breakdown selection before concatenation; final dedup is a no-op.
- Aggregation/unpivot accounting: PASS — no wide-to-long metric expansion; one row already carries the three ER measures. Only unknown race collapses multiple source groups into a residual. Each residual was recomputed; a concrete example follows. No undocumented synthetic cause or aggregate exists.

## Reconciliation Checks

- Artifact freshness: PASS — both checksum gates pass; all selected file paths and all gold rows reconcile.
- Contract freshness: PASS for schema/layout — hash and every Parquet schema match; no legacy metadata dependency. The declaration in Fix 1 is reproduced by current transform code rather than stale output.
- Year coverage: PASS — exactly 2002–2025.
- Row preservation: PASS — exact row ledger and exact reconstructed natural-key coverage for all years.
- Column coverage: PASS — request year -> `year`; Geography -> county FIPS or state NULLs; constant absent tract -> NULL; sex/race/ethnicity -> demographic; Cause -> cause; three source measures -> visits and two rates; Population -> `num_population`. Other source measure families and breakdowns have explicit exclusions.
- Recode accuracy: PASS — raw labels map through explicit cause and demographic conventions with no fallback category.
- Asian-family demographic recodes (§5b): PASS — source separately publishes Asian and Native Hawaiian or Other Pacific Islander; gold keeps `asian` and `pacific_islander`, with no combined rollup.
- Demographic mutual exclusivity (§5a): PASS — Hispanic of any race plus non-Hispanic race groups and unknown residual form the race lane; male/female form the separate gender lane; no overlapping synthesized within-category rollup.
- Demographic collision aggregation before dedup (§5): N/A — no selected aliases collide at the natural grain.
- Fact-table column order (§1): PASS — year -> geography -> demographic -> cause -> metrics in every file.
- Forbidden columns absent (§11/§12): PASS — no topic/detail marker, place labels or extraneous crosswalk attributes in facts.
- Canonical column vocabulary (§16): PASS — descriptive `num_` counts and per-population rate names.
- Shared grade/subject utilities (§10a): N/A — neither column exists.
- Tidy long format (§9): PASS — cause and demographic are values, not wide measure columns.
- FK keys (§13): PASS — validator resolves all 159 county keys and 11 demographic keys; tract keys are unpopulated. No education composite keys apply.
- Contract-driven API semantics: FAIL — grain, categorical filters and FK joins are coherent, but pooled-rate arithmetic is incompatible with the column's served scale (Fix 1).
- Standards compliance: FAIL only for the formula declaration — stored values, types, year layout, geography nulling, suppression decoding and documented masks otherwise reconcile.

## Spot Checks

### Check 1: Earliest year and direct measure lineage

- Bronze: `data/bronze/health/oasis/dtt_er/2002/er_2002_detailed_c01_none.json.gz`, headers `Georgia / All Causes`: visits `2,663,540`, crude `31,305.357995810184`, adjusted `31,103.679706400006`. Population response gives `8,508,256`.
- Transform path: `build_gold` -> hospital early-year builder -> cause map, population join, `finish_year`.
- Gold: `year=2002/states.parquet`, demographic/cause `all/all`: exactly these four numbers; both geography keys NULL.
- Result: MATCH — preserved, with state geography standardized.

### Check 2: Withheld rates with a valid count

- Bronze: `data/bronze/health/oasis/dtt_er/2013/er_2013_detailed_c01_sex.json.gz`, `Clinch / All Causes / Female`: `[3470, -3, -3]`; matching population `3,466`.
- Transform path: decoder converts negative cell codes to NULL; explicit Clinch pins; geography lookup.
- Gold: `year=2013/counties.parquet`, FIPS `13065`, `female/all`: visits `3,470`, population `3,466`, both rates NULL.
- Result: MATCH — count preserved; withholding preserved.

### Check 3: Separate Pacific Islander group at the era boundary

- Bronze: `data/bronze/health/oasis/dtt_er/2016/er_2016_detailed_c01_race-eth.json.gz`, `Georgia / Native Hawaiian or Other Pacific Islander / All Causes / Not Hispanic`: visits `1,396`, crude `23,340.57849857883`, adjusted `25,655.9487311`.
- Transform path: race/ethnicity pair lookup -> canonical `pacific_islander`; population join gives `5,981`.
- Gold: `year=2016/states.parquet`, `pacific_islander/all`: these exact metrics and population. Asian is a separate row.
- Result: MATCH — selected and recoded without conflation.

### Check 4: Unknown-race formula

- Bronze: `data/bronze/health/oasis/dtt_er/2024/er_2024_detailed_c01_none.json.gz` gives Georgia total `4,030,949`; that year's detailed race/ethnicity response gives Hispanic `255,704`, non-Hispanic white `1,666,715`, black `1,685,587`, Asian `42,698`, American Indian/Alaska Native `8,247`, Pacific Islander `1,953`, multiracial `131,093`.
- Transform path: `add_race_unknown`: total minus those seven counts, before the county-quality mask.
- Gold: seven groups sum to `3,791,997`; `4,030,949 - 3,791,997 = 238,952`, exactly Georgia's `race_unknown/all` visit count. Its population and both rates are NULL.
- Result: MATCH — aggregated residual, with no rates fabricated.

### Check 5: Latest year and negative disposition

- Bronze: `data/bronze/health/oasis/dtt_er/2025/er_2025_detailed_c01_none.json.gz`, `Georgia / All Causes`: `[4066803, 35980.65709330156, 36031.15670199999]`. The same response's `County Summary / All Causes` is a redundant publisher summary.
- Transform path: keep Georgia's ordinary row; summary flag filter removes County Summary. Population is `11,302,748`.
- Gold: `year=2025/states.parquet`, `all/all`: exact Georgia numbers and population; no extra summary observation exists.
- Result: MATCH — ordinary state row preserved; redundant summary filtered.

### Check 6: Small-cell withholding

- Bronze: `data/bronze/health/oasis/dtt_er/2025/er_2025_detailed_c01_none.json.gz`, `Appling / Alcoholic Liver Disease`: one visit, both rates coded `-5`.
- Transform path: source-code decoding retains count and NULLs withheld rates; county FIPS lookup and population join.
- Gold: `year=2025/counties.parquet`, `13001/all/alcoholic_liver_disease`: visits `1`, population `19,100`, both rates NULL.
- Result: MATCH — publisher withholding preserved in stored data.

### Check 7: Pooled formula consumed by the API

- Bronze: Georgia 2024 all-cause total is `4,030,949` visits; population is `11,204,208`.
- Transform path: `emit_contract`, line 1145, declares the crude-rate column as visits/population without a multiplier.
- Gold: summing all 159 counties at `year=2024`, `demographic='all'`, `cause='all'` gives those exact two totals. Their ratio is `0.3597709896139022`; the source and stored Georgia crude rate is `35,977.09896139022` per 100,000.
- Result: MISMATCH — the emitted aggregation formula has the wrong scale, despite correct source-to-Parquet values.

## Required Fixes

### Fix 1: Remove the unscaled pooled declaration for a per-100,000 rate

- **Severity**: HIGH
- **Issue**: `emit_contract()` declares `er_visit_rate_per_100k = num_er_visits / num_population` through `pooled_rates`. The supported declaration means exactly an unscaled ratio of sums; the actual column equals that ratio times 100,000. Consumers therefore compute and label a figure 100,000 times too small. This is a contract accuracy defect, not a problem with the stored Parquet values.
- **Evidence**: Bronze `data/bronze/health/oasis/dtt_er/2024/er_2024_detailed_c01_none.json.gz`, `Georgia / All Causes`, publishes `4,030,949` visits and crude rate `35,977.09896139022`; `data/bronze/health/oasis/dtt_population/2024/population_2024_none.json.gz` gives `11,204,208` residents. Gold `data/gold/health/er_visits_by_cause/year=2024/states.parquet` preserves all three. Summing that year's 159 gold county rows for `all/all` yields the same visits/population; the declared ratio is `0.3597709896139022`. The emitted ODCS `pooled_rates` has only `column`, `numerator`, `denominator`. `src/utils/contract_emitter.py:_build_pooled_rates` accepts exactly those keys, `src/api/registry.py:PooledRate` has no scale field, and `src/mcp/tools.py:1803-1815` computes `SUM(num) / NULLIF(SUM(den), 0)` without scaling. The contract's own `crude_rate_is_visits_over_population` SQL correctly includes `* 100000`, proving the internal inconsistency.
- **Location**: `src/etl/health/oasis/er_visits_by_cause/transform.py:1145` (`emit_contract`).
- **Suggested fix**: Remove this `pooled_rates` declaration from the transform until the shared contract and aggregation machinery can represent and apply the 100,000 multiplier. Preserve the correctly scaled raw rates, visits, population, and explicit manual pooling formula already given in the column description/usage; update transform prose that claims the unsupported declaration proves correct pooling. Do not rescale the source rate or falsify population to fit the declaration. Regenerate the contract through the transform and validate. If scaled pooling is introduced in a separate shared change, only restore this declaration using its supported scaled representation and verify the 2024 example returns `35,977.09896139022`.

## Notes

- Reconstruction compared all four metrics on every natural key, with NULL equality and relative floating tolerance `1e-8 × max(1, abs(expected))`; zero mismatches. Counts and population are integral. All expected keys were unique, all gold keys were unique, and yearly row counts agreed.
- Whole-gold metric ranges: adjusted rate `0–75,122.3374338`, crude rate `0–100,000`, visits `0–4,159,155`, population `0–11,302,748`. NULL counts respectively `775,078`, `509,047`, `84,826`, `132,800`. All visit NULLs are the 146 county-years × 83 causes × seven known race groups mask: `84,826`. Population NULLs are 10 years × 160 places × 83 causes of unknown race: `132,800`.
- The original bronze profile discusses multiple cause lists and measure families; its broad totals are not the row count expected for this detailed-cause rate topic. Only the explicitly authorized visit family was audited for gold inclusion.
- No code, contracts, bronze, gold, validation outputs, or other review reports were changed. The report is the only audit output. The finding concerns a concrete existing consumer formula; no live public serving or GUI verification was attempted.
