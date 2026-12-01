# Data Review: overdose_deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 954 annual overdose rows match an independent reconstruction from bronze across all 7,632 gold cells. No transformation accuracy defect was found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both bronze checksums match profiling; current code reproduces disk gold in memory; validation is newer than the manifest and passes every check.
- One source layout, annual 2019–2024, 159 counties per year. Provisional trailing twelve months are explicitly excluded.
- No prior Claude, Codex, or Kimi review report was read. Only this report was written.

## Files Reviewed

- Transform: `src/etl/health/cdc_miov/overdose_deaths/transform.py`
- Shared implementation: `src/etl/health/cdc_miov/_miov.py`
- Contract: `contracts/health/overdose_deaths.odcs.yaml`
- Resolved bronze: `data/bronze/health/cdc_miov/miov_county/`, as declared by this topic's `bronze:` entry in `topic-status.yaml`.
- Observations: `data/bronze/health/cdc_miov/miov_county/miov_county_psx4-wq38_2026-10-24.csv` — all 6,678 rows and 12 columns.
- Source metadata: `data/bronze/health/cdc_miov/miov_county/miov_county_metadata_psx4-wq38_2026-10-24.json`; source structure report in the same directory. JSON is documentation, not another observations file.
- Gold: all six `data/gold/health/overdose_deaths/year=2019/counties.parquet` through `year=2024/counties.parquet`, 159 rows each; no unexpected parquet files.
- Manifest: `data/gold/health/overdose_deaths/_transform_manifest.json`
- Validation: `data/gold/health/overdose_deaths/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet` and contract FK descriptors.
- Supporting context: root and ETL/domain instructions; `docs/contract-creation.md`; `docs/codex-review-contract.md`; source catalog F1 in `docs/health-data-sources.md`; cleaning standards/checklist; bronze, transform, review, fix, and pipeline skill instructions; relevant reader, transformer, emitter, contract-reader, validator, and registry behavior.

## Contract Verification

- Schema/parquet column match: PASS — all six files and current declarations agree on eight columns, in order: year, county_fips, tract_geoid, death_rate_per_100k, death_rate_per_100k_ci_lower, death_rate_per_100k_ci_upper, num_deaths, rate_modeled.
- Column roles and grain: PASS — year, two geography FKs, four metrics, boolean categorical attribute. Grain `(year, county_fips, tract_geoid)` is unique. The always-NULL tract key preserves the health domain shape; dependent flag `rate_modeled` is explicitly excluded from grain.
- Types/nullability: PASS — Int32 year; string county/tract; three Float64 rates; Int64 count; boolean flag. Required year/county/flag fields have zero NULLs. All 954 tract keys are intentionally NULL.
- Metric units and derived quality checks: PASS — three `rate_per_population` fields retain deaths per 100,000; count has `unit: count`. Exactly one key metric. No population or pooled-rate denominator is invented; modeled rates are not count ratios, so a metric-component pair is not claimed.
- Categorical enums: N/A for string enums — sole categorical is intrinsically boolean; actual false/true values match source and manifest. No fallback category exists.
- Detail levels and layout metadata: PASS — county-only, default counties, year partitioning, correct local/S3 paths, year range 2019–2024 without gaps.
- Foreign-key descriptors: PASS — county and tract target global dimensions; all 159 county keys resolve; no populated tract key.
- Schema hash/version consistency: PASS — version 1.0.0; recomputed emitter hash equals stored `60815cc0b3fff72f6c09a94ecdd6e46c83e862ba271741fc3df4af38826bde22`. Current column declarations agree with contract types, names, units and grain exclusion.
- Semantics: PASS — catalog F1 and bronze classification support the unintentional/undetermined overdose family. Contract describes modeled estimates, withheld counts, true zeros, unavailable rates, excluded provisional window, and absence of population/state totals.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-28T09:03:15.542340+00:00`; validation `2026-10-28T09:03:15.634572+00:00`; passed true, 20 passes, zero failures/warnings. Current topic/shared code predates these outputs.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — every recorded check passes. Independently executed all 13 contract SQL queries against current gold in memory: 954 rows for non-empty, zero violations for every other check.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage: PASS — rate within interval, suppression/flag equivalence, interval co-nullness and modeled-rate availability, observed-rate availability, published counts outside 1–9, zero-count/rate equivalence, full county grid, year floor, county-only geography, and all metric nonnegative bounds are enforced. No missing subset/partition total applies.
- Both emitted example queries execute; the observed-rate example returns 67 rows in 2024.

## Manifest Verification

- Files processed coverage: PASS — single observations CSV recorded with exact header and 6,678 rows. Metadata JSON explicitly excluded as documentation. No superseded or unprofiled observations file exists. File-level year 2026 is the maximum accounting year including excluded TTM, not a fabricated annual gold period.
- Categorical and recode coverage: PASS — exact flag map `0.000000000000000 -> false`, `1.000000000000000 -> true`; 370 observed and 584 modeled rows. Manifest unmapped count is zero. Manifest strings False/True describe boolean output, not string cells.
- Row-count reconciliation: PASS — 6,678 = 5,565 other-intent exclusions + 159 overdose TTM exclusions + 954 gold rows.
- Metric stats sanity: PASS — independently recomputed every metric/year non-null count, null count/fraction, minimum, maximum and mean; every manifest statistic matches. Rates range 0–76.4, published counts 0 or at least 10, maximum 302.
- Read loss: PASS — raw CSV and parsed counts both 6,678; no unacknowledged read-loss event.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one snapshot, six intents, seven periods, 159 rows in every intent-period cell. Tract-group data is a separate deferred source outside declared inputs and county grain.
- Filter accounting: PASS — exact other-intent filter removes 795 per period, 5,565 overall. Overdose TTM filter removes 159, including 107 withheld counts, with window April 2025–March 2026 recorded in provenance/limitations.
- Join accounting: PASS — no table join in the transform. Window lookup has one entry for every known intent and no unmatched key; flag map covers both observed inputs. Counties dimension has 159 rows/unique keys, zero unmatched source/gold keys and zero unused keys. No multiplication.
- Deduplication accounting: PASS — zero duplicate source `(geoid, intent, period)` tuples; zero repeated annual county keys before dedup; zero rows removed by explicit rate-based tie-break; zero duplicate gold grain tuples.
- Aggregation/unpivot accounting: N/A — no rollup, aggregation, unpivot or exploded row. Interval splitting creates fields on the same row. One-frame concatenation and geography nulling preserve 954 rows. No collapsed-row gold formula exists to recompute.

| Period | All-intent bronze | Other intents filtered | Overdose TTM filtered | Gold |
|---|---:|---:|---:|---:|
| 2019 | 954 | 795 | 0 | 159 |
| 2020 | 954 | 795 | 0 | 159 |
| 2021 | 954 | 795 | 0 | 159 |
| 2022 | 954 | 795 | 0 | 159 |
| 2023 | 954 | 795 | 0 | 159 |
| 2024 | 954 | 795 | 0 | 159 |
| TTM (accounting year 2026) | 954 | 795 | 159 | 0 |
| Total | 6,678 | 5,565 | 159 | 954 |

Observed stage sizes: read 6,678 -> topic selection 1,113 -> annual selection 954 -> parsing 954 -> harmonization/dedup/geography nulling 954 -> exported 954. Current `build_gold()` output equals disk gold after removing the internal detail marker and sorting.

## Reconciliation Checks

- Artifact freshness: PASS — freshness script reports both checksums matching and no unanalyzed files. CSV SHA-256 `8e319472330714d89bf7ce7b71b05c22ad00d636ca185dee4b573f0bea29c20d`; metadata `0e1c7eedd231eca4259e0735947652bf78cfb9d65000baeb6712a585f7ae8c1c`.
- Contract freshness: PASS — current declarations and in-memory output agree with contract/disk gold; no legacy metadata dependency.
- Year coverage: PASS — every annual year 2019–2024 survives; retrieval year is not mistaken for observation year.
- Row preservation: PASS — independent Python scalar parsing of every annual source row reconstructed all eight fields with zero mismatches across 7,632 cells; no missing/extra key.
- Column coverage: PASS — complete lineage below.
- Recode accuracy: PASS — exact intent and boolean mapping; explicit suppression parsing; no fallback swallows real values.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a): N/A — no demographic rows or synthesized subgroups.
- Demographic collision aggregation before dedup (§5): N/A — no normalization/collisions.
- Fact-table column order (§1): FAIL, cosmetic only — ancillary categorical rate_modeled follows metrics. Year/geography prefix and contract/parquet order agree; see follow-up.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, names or auxiliary crosswalk attributes exported. tract_geoid is the domain's required FK.
- Canonical column vocabulary (§16): PASS — snake_case, num_ count prefix, descriptive rate names without redundant _pct; education-specific vocabulary N/A.
- Shared categorical utilities applied (§10a): N/A — no grade/subject.
- Tidy long format (§9): PASS — one county/year observation per row; no category/year columns encoding levels.
- FK keys present in dimensions (§13): PASS — all county keys match; tract NULL by design; education/demographic FKs N/A.
- Contract-driven API semantics: PASS — reader derives correct types, four metrics, dependent boolean attribute and rate exemptions. Natural grain and county joins are coherent. Topic remains unapproved; no deployed endpoint claim is made.
- Standards compliance (other §1–§16 items): PASS for accuracy — natural string IDs, correct numeric types, one measure family, explicit NULL meanings, real zeros, health geography rules, complete manifest, post-contract validation, no manufactured counts/populations/totals. Cosmetic ordering exception noted separately.

### Field lineage

| Bronze field / constant | Disposition |
|---|---|
| geoid | Unchanged string county_fips, all dimension keys matched. |
| name | Excluded county-name dimension attribute. |
| st_geoid, st_name | Checked constants 13/Georgia, excluded. |
| intent | Exact Drug_OD selection, then dropped as topic constant. |
| period | Annual Int32 year; TTM explicitly excluded/accounted. |
| count_sup | Int64 num_deaths; 1-9 becomes NULL, never inferred. |
| rate | Published per-100,000 value; -999 becomes NULL; only checked float noise rounded to one decimal. |
| rate_m | Exact boolean rate_modeled, outside grain. |
| rate_m_ci | Split positive lo-hi into two bounds; blank/-999 become NULL. |
| data_as_of | Manifest/contract provenance, excluded from facts. |
| ttm_date_range | Excluded window parsed and retained in provenance. |
| NULL tract constant | Health-domain county shape, not failed lookup. |
| Internal detail_level=county | Routes counties.parquet; removed on export. |

### Annual metric reconciliation

| Year | Withheld counts = gold count NULLs | Missing rates = gold rate NULLs | Observed CI blanks | Gold NULLs per bound | Known count sum, bronze = gold |
|---|---:|---:|---:|---:|---:|
| 2019 | 103 | 13 | 56 | 69 | 967 |
| 2020 | 100 | 6 | 59 | 65 | 1,438 |
| 2021 | 93 | 4 | 66 | 70 | 2,016 |
| 2022 | 96 | 1 | 63 | 64 | 2,201 |
| 2023 | 100 | 2 | 59 | 61 | 2,086 |
| 2024 | 92 | 4 | 67 | 71 | 1,583 |

Overall: 584 count NULLs, 30 rate NULLs, 400 NULLs per interval bound = 370 observed-rate rows without intervals + 30 unavailable modeled estimates. The remaining 554 modeled rows retain intervals. Known-cell sums are audit reconciliations, not Georgia totals.

## Spot Checks

Source record numbers count the CSV header as record 1; all refer to the observations CSV listed above.

### Check 1 — Latest observed annual row

- Bronze: record 5601, Fulton 13121, Drug_OD, 2024: count 222, rate 20.60000000000000, flag 0, blank interval.
- Transform path: `transform.py:337–372`, exact intent selection and shared parse_values.
- Gold: year=2024/counties.parquet, 13121: 222, 20.6, false, both bounds NULL, tract NULL.
- Result: MATCH — preserved.

### Check 2 — Suppression and float noise

- Bronze: record 798, Bryan 13029, 2019: count 1-9, rate 9.699999999999999, flag 1, interval 5.3-17.9.
- Transform path: `transform.py:348–350`, explicit count suppression, noise rounding and interval parsing.
- Gold: year=2019/counties.parquet, 13029: count NULL, rate 9.7, true, bounds 5.3/17.9.
- Result: MATCH — model estimate preserved without recovering count.

### Check 3 — Unavailable model estimate

- Bronze: record 804, Baker 13007, 2019: count 1-9, rate -999.0000000000000, flag 1, interval -999.
- Transform path: `transform.py:348–350`, explicit sentinel handling.
- Gold: county row retained, count/rate/both bounds NULL, flag true.
- Result: MATCH — no row loss or invented zero.

### Check 4 — Real zero

- Bronze: record 803, Warren 13301, 2019: count 0, rate 0, flag 0, blank interval.
- Transform path: `transform.py:348–350`, shared typed conversion.
- Gold: count 0, rate 0.0, false, NULL bounds.
- Result: MATCH — zero_is_real semantics correct.

### Check 5 — Earliest year and extreme valid value

- Bronze: record 797, Fulton 2019: 143/13.4; record 4713, Crisp 13081, 2023: 15/76.40000000000001.
- Transform path: `transform.py:348–350`; documented-value check at `transform.py:375–406` pins the highest rate.
- Gold: Fulton 2019 143/13.4; Crisp 2023 15/76.4; flags false, bounds NULL.
- Result: MATCH — earliest coverage and extreme-but-valid rate preserved.

### Check 6 — Filtered provisional window

- Bronze: record 6555, Fulton Drug_OD TTM: 181/16.8, April 2025–March 2026.
- Transform path: `transform.py:346–347`, drop_trailing_window, 159 exclusions recorded under accounting year 2026.
- Gold: no 2025/2026 partition or provisional row; Fulton final 2024 remains 222/20.6.
- Result: MATCH — explicit negative disposition, no calendar-year mislabeling.

### Check 7 — Filtered other intent

- Bronze: Fulton 2024 All_Suicide is 157/14.5, distinct from Drug_OD 222/20.6.
- Transform path: `transform.py:345`, exact intent filter; exclusion belongs to 5,565 other-intent rows.
- Gold: only overdose 222/20.6 at that county/year; no suicide value is substituted or aggregated.
- Result: MATCH — valid topic-family exclusion.

### Check 8 — Supporting crude-rate calculation

- Bronze: published annual count/rate pairs with at least 10 deaths, all six intents.
- Transform path: `transform.py:288–334`, implied population intervals count*100000/(rate +/- 0.05).
- Independent recalculation: 261 county-years have multiple observed intents; zero interval intersections are empty. Fulton 2024's six intervals intersect at approximately 1,079,037.80–1,079,913.61 residents.
- Gold: original overdose 222/20.6 remains unchanged; no population or suppressed count is created.
- Result: MATCH — corroborates crude-rate interpretation and manifest diagnostic. No collapsed-row gold formula exists.

## Needs Follow-up

- Cosmetic §1 ordering departure: rate_modeled is a categorical attribute but follows the metrics in the shared standard_columns() and all parquet files (`transform.py:169`). Resolve the convention consistently across MIOV topics if desired. This does not affect values, keys, joins or contract/parquet alignment and is not a required accuracy fix.

## Notes

- Verdict covers current local source snapshot and artifacts, not later CDC revisions or deferred tract-group data. Separate OASIS source values quoted for context were not independently re-audited here.
- Current build was exercised only in memory. No main(), export, contract emission or validator report-writing function was run. SQL used an in-memory connection.
- No critical-failure early stop occurred. No required transform accuracy fixes.
