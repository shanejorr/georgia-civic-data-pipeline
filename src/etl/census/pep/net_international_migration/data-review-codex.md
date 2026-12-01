# Data Review: net_international_migration

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The current Vintage 2025 transform, contract, validator output, and 800 gold rows faithfully reproduce every in-scope Georgia state/county observation in the bronze CSV; no must-fix accuracy defects were found.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both bronze checksums pass `check_bronze_freshness.py`; transform mtime is 2026-09-23T18:08:21Z, manifest `generated_at` is 2026-09-23T18:32:15.036487Z, and validation timestamp is 2026-09-23T18:33:22.014479Z.
- Exhaustive result: an independently reconstructed 800-row bronze projection joined one-to-one to gold with 0 bronze-only rows, 0 gold-only rows, and 0 mismatches in all three metrics.

## Files Reviewed

- Transform: `src/etl/census/pep/net_international_migration/transform.py`
- Contract: `contracts/census/net_international_migration.odcs.yaml`
- Bronze files: `data/bronze/census/pep/net_international_migration/co-est2025-alldata.csv` (3,195 data rows, 99 columns) and `data/bronze/census/pep/net_international_migration/CO-EST2025-ALLDATA.pdf` (source layout and rate definition)
- Gold files: 10 Parquet files — `counties.parquet` (159 rows) and `states.parquet` (1 row) for each year 2021-2025
- Manifest: `data/gold/census/net_international_migration/_transform_manifest.json`
- Validation report: `data/gold/census/net_international_migration/_validation.json`
- Supporting docs: `data/bronze/census/pep/net_international_migration/bronze-data-structure.md`, `data/bronze/census/pep/net_international_migration/_provenance.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, and `src/etl/census/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all 10 Parquet files have the exact seven contract columns in order: `year`, `county_fips`, `district_code`, `tract_geoid`, `net_international_migration`, `avg_population`, `net_international_migration_rate_per_1k`.
- Column roles and grain: PASS — roles are year, three geography FKs, and three metrics; the natural grain is `year` plus the three geography keys. Gold has 0 duplicate grain tuples.
- Metric units and derived quality checks: PASS — the source-backed negative flow uses `signed_count` and `signed_rate_per_population`; `avg_population` is the positive denominator component. The contract has 8 executable SQL checks, including row shape, county-to-state reconciliation, formula reconciliation, metric completeness, and always-NULL lower geography keys.
- Categorical enums: N/A — this topic has no demographic or topic categorical columns.
- Detail levels and layout metadata: PASS — detail levels are `counties` and `states`, default is `counties`, partitions are `year`, path is `census/net_international_migration/year={year}/{detail}.parquet`, and actual files cover exactly 2021-2025.
- Foreign-key descriptors: PASS — the descriptors match the Census key shape; validation confirms all 159 populated `county_fips` values resolve and the always-NULL district/tract keys require no matches.
- Schema hash/version consistency: PASS — contract version is `1.0.0`; recomputing the schema hash from the emitted properties and grain produced `bc7bc6880af9315870cabe7f4bf86ae46d47ad05b83889a0007e170d923142b2`, exactly matching the stored hash.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-23T18:33:22.014479Z is later than manifest generation at 2026-09-23T18:32:15.036487Z; `passed` is true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passed, 0 failed, 0 warnings; schema, grain uniqueness, all 8 contract quality SQL checks, foreign keys, canonical vocabulary, and geography nulling all passed.
- Validator warnings explained: N/A — the validator emitted no warnings, and every metric has a 0% null rate in every year.
- §15b quality-check coverage (cross-column invariants authored): PASS — the transform authors the material invariants: 159 counties plus one state row per year, exact county-count sum to the state count, published-rate reproduction from count and average population, non-null metrics, and always-NULL district/tract keys. No proportion partition, status co-null, or other applicable invariant is left unenforced.

## Manifest Verification

- Files processed coverage: PASS — the one data file, `co-est2025-alldata.csv`, is recorded as 3,195 rows and 99 columns for Vintage 2025. The PDF is source documentation, not tabular input, and is intentionally not ingested.
- Categorical and recode coverage: PASS — there are no categorical recodes; the empty `categorical_mappings` object is correct and there can be no unmapped categorical value.
- Row-count reconciliation: PASS — the national CSV contains 3,195 rows; the explicit Georgia filter retains 160 (one state plus 159 counties) and drops 3,035 out-of-scope rows. Unpivoting the 160 Georgia rows across five served years yields exactly 800 rows; manifest bronze and gold counts are 160 per year and 800 total, matching Parquet.
- Metric stats sanity: PASS — all metrics are complete. Signed counts span -17 to 86,526, signed rates span -1.839528215 to 23.22175732 per 1,000, and average population spans 1,563.5 to 11,253,478.0. Negative counts/rates occur in the same 14, 12, 7, 6, and 27 rows for 2021-2025 and are valid net out-migration.

## Row and Join Accounting

- Bronze file/year disposition: PASS — Vintage 2025 is the only ingested vintage. `INTERNATIONALMIG2021`-`2025`, `RINTERNATIONALMIG2021`-`2025`, and paired `POPESTIMATE` columns feed gold; the partial April-June `INTERNATIONALMIG2020` column is explicitly excluded, and all unrelated measure families remain out of scope.
- Filter accounting: PASS — `read_vintage()` records 3,195 national rows -> 160 Georgia rows and a 3,035-row exclusion in the manifest note. This is the correct Georgia product scope. The dropped partial 2020 period is separately recorded with its source-backed reason.
- Join accounting: N/A — the transform performs no data joins or lookup enrichment.
- Deduplication accounting: PASS — the 160 source geographies have 0 duplicate `(SUMLEV, STATE, COUNTY)` keys; the 800 pre-export year/geography rows have 0 duplicate natural keys, so the documented dedup tie-break removes nothing.
- Aggregation/unpivot accounting: PASS — one wide Georgia row becomes one row in each of five full estimate years (160 x 5 = 800). No source rows collapse. `avg_population` is independently recomputed as `(POPESTIMATE{Y-1} + POPESTIMATE{Y}) / 2`; across all 800 rows, the published rate differs from `count * 1000 / avg_population` by at most `5.405405900660298e-09`.

## Reconciliation Checks

- Artifact freshness: PASS — bronze inventory and SHA-256 values match the structure report; transform, manifest, contract, validation, and gold layout are mutually current.
- Contract freshness: PASS — authored column names exactly equal contract properties, contract properties exactly equal every Parquet schema, and the contract was emitted in the same run as the manifest; there is no `_metadata.json` dependency.
- Year coverage: PASS — gold contains every intended full estimate year 2021-2025 and no partial 2020 rows or unexpected years.
- Row preservation: PASS — exhaustive bronze reconstruction versus gold found 800 matched keys, 0 unmatched rows in either direction, and 0 value mismatches for the signed count, derived denominator, or published rate.
- Column coverage: PASS — every in-scope `fact_key` and `fact_metric` from the bronze classification is represented. `avg_population` follows the structure report's permitted derived-denominator option and traces directly to the two adjacent `POPESTIMATE` columns. Names and all unrelated component-of-change families are correctly excluded.
- Recode accuracy: PASS — county rows form five-digit `county_fips` as `STATE + COUNTY`; the state row maps `COUNTY=000` to NULL `county_fips`; `SUMLEV` 040/050 becomes state/county detail. All actual gold FIPS values begin with `13` and preserve zero padding.
- Asian-family demographic recodes (§5b): N/A — no demographic axis exists.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis exists.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collision is present.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet begins with `year`, then `county_fips`, `district_code`, `tract_geoid`, followed by the three metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet; `detail_level` is encoded by the filename and county/state names remain outside the fact table.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the topic uses descriptive Census flow names and the explicit `_rate_per_1k` scale suffix; no forbidden vocabulary variant is present.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, demographic, or other categorical normalization applies.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — the wide year suffixes are unpivoted to `year`; one row is one year-geography observation.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validator confirms all 159 county keys resolve in the counties dimension; district and tract keys are NULL by source design.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the key metric is `net_international_migration_rate_per_1k`; the count and average population are correctly tagged as numerator and denominator; there are no categorical filters; county joins are contract-declared.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — signed values are preserved, IDs and dtypes are correct, no suppression markers or fabricated defaults exist, geography nulling is correct, and source-complete numeric columns are cast fail-fast so schema drift raises rather than silently becoming NULL.

## Spot Checks

### Check 1

- Bronze: `co-est2025-alldata.csv`, Appling County (`STATE=13`, `COUNTY=001`), 2021: `POPESTIMATE2020=18376`, `POPESTIMATE2021=18419`, `INTERNATIONALMIG2021=2`, `RINTERNATIONALMIG2021=0.108710423`.
- Transform path: `read_vintage()` lines 463-479 builds `county_fips=13001`; `unpivot_years()` lines 491-518 derives average population and selects the published rate.
- Gold: year 2021, `county_fips=13001`, count 2, `avg_population=18397.5`, rate `0.108710423`.
- Result: MATCH

### Check 2

- Bronze: `co-est2025-alldata.csv`, Bacon County (`STATE=13`, `COUNTY=005`), 2025: `POPESTIMATE2024=11053`, `POPESTIMATE2025=11070`, `INTERNATIONALMIG2025=-2`, `RINTERNATIONALMIG2025=-0.180807305`.
- Transform path: `unpivot_years()` lines 491-518 preserves signed values and computes the denominator; lines 607-608 intentionally apply no negative-value mask.
- Gold: year 2025, `county_fips=13005`, count -2, `avg_population=11061.5`, rate `-0.180807305`.
- Result: MATCH

### Check 3

- Bronze: `co-est2025-alldata.csv`, Georgia state row (`SUMLEV=040`, `COUNTY=000`), 2024: beginning/end populations 11,063,669 and 11,204,208, count 86,526, published rate `7.771373984`.
- Transform path: `read_vintage()` lines 463-479 assigns state detail and NULL geography keys; `unpivot_years()` lines 491-518 derives `avg_population=11133938.5`; export writes the row to `year=2024/states.parquet`.
- Gold: year 2024 state row, all geography keys NULL, count 86,526, average population 11,133,938.5, rate `7.771373984`.
- Result: MATCH

### Check 4

- Bronze: Chattahoochee County (`STATE=13`, `COUNTY=053`), 2021 has the global minimum count/rate: population 9,468 -> 9,015, count -17, rate `-1.839528215`.
- Transform path: the standard county path in `read_vintage()` and `unpivot_years()`; no clipping or range mask is applied to signed flow values.
- Gold: year 2021, `county_fips=13053`, `avg_population=9241.5`, count -17, rate `-1.839528215`.
- Result: MATCH

### Check 5

- Bronze: Stewart County (`STATE=13`, `COUNTY=259`), 2022 has the global maximum rate: population 4,926 -> 4,634, count 111, published rate `23.22175732`.
- Transform path: `unpivot_years()` lines 491-518; rate is served from `RINTERNATIONALMIG2022`, not recomputed or percentage-scaled.
- Gold: year 2022, `county_fips=13259`, `avg_population=4780.0`, count 111, rate `23.22175732`.
- Result: MATCH

### Check 6

- Bronze: the Alabama state row (`STATE=01`) has `INTERNATIONALMIG2025=8946` and rate `1.727670234`; Georgia's partial 2020 state count is 732.
- Transform path: `read_vintage()` lines 434-455 excludes all 3,035 non-Georgia rows; `main()` lines 573-589 excludes the April-June 2020 partial-period column with an explicit manifest note.
- Gold: 0 populated FIPS outside state `13`, and no year 2020 partition; the in-scope 2021-2025 Georgia rows remain complete.
- Result: MATCH

## Notes

- There is one bronze schema era and no overlapping vintage, join, aggregate-collapse, suppression, masking, demographic, or categorical-recode case to audit.
- The source PDF independently confirms the July-to-June periods, the 2020 partial period, the rate denominator as the average of beginning/end July 1 population, the per-1,000 multiplier, and the 040/050 state/county summary levels.
- The manifest omits `read_loss`, `masked_values`, and `reclassified` sections because all 3,195 physical CSV data rows parsed, no value was masked, and no row was reclassified.
