# Data Review: new_permanent_residents

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Current bronze, transform, contract 1.1.0, passing validator, manifest, and gold agree; the added FY2024 state-region lane is source-faithful and non-crossed, and the FY2022 zero-semantics boundary is supported by the source disclosure eras.

## Summary

- Review date: 2026-09-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 19 bronze workbook checksums match `bronze-data-structure.md`; there are no unanalyzed bronze files; manifest generation was 2026-09-26T03:05:07.043175+00:00 and the passing validation followed at 2026-09-26T03:06:54.300912+00:00.
- Focused re-review: PASS — contract 1.1.0 adds `region_of_birth` as an additive grain categorical, and `null_semantics.zero_is_real_until_year: 2022` correctly distinguishes exact pre-rounding zeros from FY2023+ rounded zeros.

## Files Reviewed

- Transform: `src/etl/immigration/dhs_ohss/new_permanent_residents/transform.py`
- Contract: `contracts/immigration/new_permanent_residents.odcs.yaml`
- Bronze files: all 19 XLSX files (18 annual Top 200 Counties workbooks, FY2007-FY2024, plus the FY2024 Yearbook workbook); direct projected inspection covered C1 FY2007, C2 FY2022, C3 FY2024, `Table 4`, and `LPRSuppTable 1`.
- Gold files: all 28 Parquet files under `data/gold/immigration/new_permanent_residents/year=*` (18 county partitions and 10 state partitions).
- Manifest: `data/gold/immigration/new_permanent_residents/_transform_manifest.json`
- Validation report: `data/gold/immigration/new_permanent_residents/_validation.json`
- Supporting docs: `data/bronze/immigration/dhs_ohss/new_permanent_residents/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, and `src/etl/immigration/CLAUDE.md`.

## Contract Verification

- Schema/parquet column match: PASS — every Parquet file has `year, county_fips, country_of_birth, region_of_birth, class_of_admission, num_new_lprs, num_new_lprs_estimated` in contract order; the validator independently reports all 28 files match.
- Column roles and grain: PASS — `year` + nullable county FK + three categoricals form the five-column natural grain; a projected lazy scan found zero duplicate grain tuples across 46,880 rows.
- Metric units and derived quality checks: PASS — both metrics are `Int64`, `unit: count`, non-negative, and covered by emitted range SQL plus topic-specific source, partition, estimate, region, and era invariants.
- Categorical enums: PASS — actual and manifest values agree with the contract: country 29 values including `all`, region 8 including `all`, and class 17 including `all`; every manifest `unmapped_count` is 0.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `states`, year partitioning, and `immigration/new_permanent_residents/year={year}/{detail}.parquet` match the 28-file layout.
- Foreign-key descriptors: PASS — `county_fips` points to the global counties dimension; validation resolved all 7 observed county keys.
- Schema hash/version consistency: PASS — version 1.1.0 is the correct additive bump for `region_of_birth`; emitted `schema_hash: 4e75525b8038922ad88f2b95a488125e1a79bfabc9aab37e63473f36a6eff092`, the five-column grain, contract, and current Parquet schema are mutually consistent.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 22 passes, 0 failures, 0 warnings; timestamp is 107 seconds after manifest generation.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain uniqueness, all 28 contract quality checks, all 7 county FKs, and canonical vocabulary pass.
- Validator warnings explained: N/A — no warnings were emitted.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce the 493-row county grid, exact county-year set, both county partitions, state totals, separate complete country/region lanes, region reconciliation, shared `unknown`, disclosure-era value rules, the FY2022 zero boundary, and estimate placement/bounds.

## Manifest Verification

- Files processed coverage: PASS — all 18 annual county workbooks occur once and the Yearbook occurs twice for its two in-scope sheets; current inventory checksums pass and no source workbook is unaccounted for.
- Categorical and recode coverage: PASS — class, country, county FIPS, and region mappings exhaust the observed bronze values; region labels map strictly to `africa, asia, europe, north_america, oceania, south_america, unknown`.
- Read-loss/masking/reclassification accounting: PASS — every whole-sheet read reconciles its expected and actual row count; the manifest has no `read_loss`, `masked_values`, or `reclassified` section because there were no such events, and no unexplained lossy coercion was found.
- Row-count reconciliation: PASS — 1,423,479 recorded source observations (1,423,295 county-workbook rows plus 184 Yearbook observations) resolve to the 95 Georgia county-years expanded/aggregated into 46,835 county grid rows plus 45 state rows, totaling the manifest and actual 46,880 gold rows.
- Metric stats sanity: PASS — both count metrics are non-negative; year-level null patterns match withholding/inexact-sum rules, and FY2023-FY2024 have the expected lower null rates after `D` withholding gives way to rounding.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every annual county file supplies its corresponding fiscal year; the Yearbook supplies ten Table 4 state totals and FY2024's 28 served country rows plus 7 region rows. Supplemental `Total` rows are verified cross-checks and are not duplicated into gold.
- Filter accounting: PASS — county inputs retain only `State of Residence == 'Georgia'`; non-Georgia removals are recorded per file/year. A county absent from a year's national top-200 table is intentionally not fabricated as a zero row.
- Join accounting: PASS — the only enrichment join maps the 7 distinct Georgia county names to unique county FIPS values; the transform hard-fails unmatched names, validation resolves all 7 keys, and no row multiplication is present.
- Deduplication accounting: PASS — source lanes have disjoint keys after the country/region design; collision detection runs first, the safety-net dedup must remove zero rows, and actual gold has zero duplicate natural keys.
- Aggregation/unpivot accounting: PASS — 95 county-years become complete 29 x 17 country/class grids (493 rows each); absent leaf combinations become exact zero, `D` cells and inexact multi-cell sums become NULL, and source countries outside the served list aggregate to `other`. The 7 region cells are neither aggregated nor crossed.

The projected source-to-gold ledger is:

| FY | Era | National county rows | Georgia source rows | Georgia counties | `D` cells | Raw `0` cells | Gold county rows | Gold state rows |
|---:|:---:|---:|---:|---:|---:|---:|---:|---:|
| 2007 | C1 | 80,222 | 2,657 | 6 | 1,605 | 0 | 2,958 | 0 |
| 2008 | C1 | 81,701 | 2,497 | 5 | 1,498 | 0 | 2,465 | 0 |
| 2009 | C1 | 81,881 | 2,493 | 5 | 1,466 | 0 | 2,465 | 0 |
| 2010 | C1 | 80,292 | 2,400 | 5 | 1,453 | 0 | 2,465 | 0 |
| 2011 | C1 | 79,360 | 2,280 | 4 | 1,384 | 0 | 1,972 | 0 |
| 2012 | C1 | 77,324 | 2,214 | 4 | 1,341 | 0 | 1,972 | 0 |
| 2013 | C1 | 80,512 | 2,208 | 4 | 1,338 | 0 | 1,972 | 0 |
| 2014 | C1 | 79,332 | 2,153 | 4 | 1,311 | 0 | 1,972 | 0 |
| 2015 | C1 | 77,893 | 2,482 | 6 | 1,540 | 0 | 2,958 | 1 |
| 2016 | C1 | 82,103 | 2,662 | 6 | 1,642 | 0 | 2,958 | 1 |
| 2017 | C1 | 80,732 | 2,379 | 5 | 1,474 | 0 | 2,465 | 1 |
| 2018 | C1 | 79,514 | 2,314 | 5 | 1,451 | 0 | 2,465 | 1 |
| 2019 | C1 | 80,199 | 2,385 | 5 | 1,426 | 0 | 2,465 | 1 |
| 2020 | C2 | 70,183 | 2,182 | 6 | 1,416 | 0 | 2,958 | 1 |
| 2021 | C2 | 67,364 | 2,177 | 7 | 1,475 | 0 | 3,451 | 1 |
| 2022 | C2 | 82,458 | 2,499 | 6 | 1,596 | 0 | 2,958 | 1 |
| 2023 | C3 | 83,440 | 2,620 | 6 | 0 | 1,807 | 2,958 | 1 |
| 2024 | C3 | 78,785 | 2,524 | 6 | 0 | 1,732 | 2,958 | 36 |
| **Total** |  | **1,423,295** | **43,126** | **95 county-years** | **23,416** | **3,539** | **46,835** | **45** |

The 1,380,169 non-Georgia county-workbook rows are therefore explicit, accounted-for filter loss (`1,423,295 - 43,126`), not unexplained loss. The Yearbook's 184 observations are separately accounted for as 10 Table 4 state totals, 167 COUNTRY cells, and 7 REGION cells.

## Reconciliation Checks

- Artifact freshness: PASS — bronze freshness gate passes; manifest, gold, contract, and later validation are from the same current run.
- Contract freshness: PASS — the transform emitted contract 1.1.0 from current gold with no `_metadata.json` dependency.
- Year coverage: PASS — county rows cover FY2007-FY2024; state totals cover FY2015-FY2024; country and region state breakdowns occur only in FY2024.
- Row preservation: PASS — all 95 published Georgia county-years are present as exactly 493 rows, and state rows reconcile to their source lanes without collision or dedup loss.
- Column coverage: PASS — every gold key/categorical/metric traces to source data, the county dimension, an explicit `all` aggregate, or the documented county-grid zero rule; no untraceable field was found.
- Recode accuracy: PASS — all mappings are strict; whitespace-normalized class aliases, country vocabulary/buckets, seven county FIPS codes, and seven region labels match observed bronze values and gold outputs.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, county FK, country, region, class, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none occur in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — topic count names use `num_`; unrelated education vocabulary does not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither categorical exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — region and country are long categorical rows, not columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — the applicable county FK check resolves all 7 codes.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — `region_of_birth` is a filterable grain contributor; country and region are separate axes, with zero crossed non-`all` rows.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — fiscal-year semantics, source suppression/rounding, nullable aggregate geography, integer typing, partition layout, manifest completeness, and validation order conform.

## Focused Change Verification

### Region of birth (contract 1.1.0)

- Bronze `LPRSuppTable 1` Georgia REGION cells are Africa 5,360; Asia 12,120; Europe 1,390; North America 12,110; Oceania 90; South America 3,980; Unknown 50. Their sum is 35,100, equal to the source REGION total and Table 4 FY2024 Georgia total.
- Gold has exactly 7 `region_of_birth != 'all'` rows, all FY2024 state rows with `county_fips = NULL`, `country_of_birth = all`, and `class_of_admission = all`; their values and sum match bronze exactly.
- Gold has 0 country-region crossed rows and 0 county region rows. FY2024 state shape is exactly 1 total row + 28 country rows + 7 region rows; the country lane sums to 35,190 due to source rounding and the region lane sums to 35,100.
- The two `unknown` axis rows both equal the same source cell, 50, as documented and quality-checked.

### Zero semantics boundary

- The county source eras are C1/C2 through FY2022: the smallest published cell is 4, values 1-3 are `D`, and an absent country/class combination is therefore an exact zero. The C3 FY2023-FY2024 workbooks instead publish rounded multiples of 10, including explicit 0 for 0-4 people.
- Direct projected source inspection found no explicit zero cells in any Georgia C1/C2 workbook, but 1,807 and 1,732 explicit rounded-zero source cells in FY2023 and FY2024 respectively. Gold has 21,488 exact grid zeros through FY2022 and 4,201 conservative inexact zeros in FY2023-FY2024, all at county grain. The latter includes transformed source-listed rounded zeros and zeros produced for absent served-grid combinations; mapping and aggregation mean raw-cell and gold-row counts are not one-to-one. Gold has no state zero through FY2022.
- `zero_exact_through()` derives 2022 from detected workbook eras, rejects interleaving, and hard-fails any state zero at or before the boundary. The emitted conservative boolean remains `zero_is_real: false` for legacy consumers while `zero_is_real_until_year: 2022` supplies the precise era semantics.

## Spot Checks

### Check 1

- Bronze: `LPR_USA_Counties_2007_Top_200_D.xlsx`, Georgia/Gwinnett/India/Immediate Relatives - Spouses = 67.
- Transform path: `read_county_file()` -> strict country/class/FIPS mapping -> `build_county_grid()` at `transform.py:818-1021`.
- Gold: FY2007 / `13135` / `india` / region `all` / `immediate_relative_spouse` = 67 in both metrics.
- Result: MATCH

### Check 2

- Bronze: `plcy_lpr_counties_top_200_fy2022_d.xlsx`, Georgia/Gwinnett/India/Employment Preference 4th = `D`.
- Transform path: `_parse_admissions()` makes `D` NULL; the one-cell leaf remains NULL through `build_county_grid()`.
- Gold: FY2022 / `13135` / `india` / region `all` / `employment_preference_4th` is NULL in both metrics.
- Result: MATCH

### Check 3

- Bronze: `2026_0604_ohss_lpr_counties_top_200_fy2024.xlsx`, Georgia/Gwinnett/India/Immediate Relatives - Spouses = 120.
- Transform path: rounded-era parse -> strict mappings -> single-cell county leaf.
- Gold: FY2024 / `13135` / `india` / region `all` / `immediate_relative_spouse` = 120 in both metrics.
- Result: MATCH

### Check 4

- Bronze: FY2024 Yearbook `LPRSuppTable 1` Georgia REGION block, North America = 12,110.
- Transform path: `_supp_blocks()` -> `_assert_supp()` -> strict `serve_regions()` mapping at `transform.py:1595-1717`.
- Gold: FY2024 state / country `all` / `north_america` / class `all` = 12,110 in both metrics.
- Result: MATCH

### Check 5

- Bronze: FY2007 Georgia/Gwinnett/India has no Diversity Program row, while the source's exact-count era withholds 1-3 as `D`; absence therefore means no admissions.
- Transform path: the complete county grid left-joins source aggregates and fills a missing leaf with exact 0 at `transform.py:970-1021`.
- Gold: FY2007 / `13135` / `india` / region `all` / `diversity` = 0 in both metrics.
- Result: MATCH

### Check 6

- Bronze: projected FY2024 Yearbook COUNTRY block contains 167 Georgia country cells; 140 source labels map to the served `other` bucket and sum to 7,290.
- Transform path: strict shared country mapping -> group by served country -> sum with source rounding semantics.
- Gold: FY2024 state / country `other` / region `all` / class `all` = 7,290 in both metrics.
- Result: MATCH

## Notes

- Gold inspection used projected `pl.scan_parquet()` lazy queries so predicate and column projection reached the Parquet scan. XLSX has no lazy scan interface; those reads projected only the needed columns and applied the Georgia predicate immediately.
- No collapsed region-row formula exists: each REGION source cell maps one-to-one. County rollups and the country `other` bucket are the transform's collapsed-row cases; their partition equality and NULL propagation are enforced by contract SQL and passed on current gold. Check 6 independently recomputes the material `other` collapse from bronze.
- Focused regression coverage passed: 10 region/zero-semantics/contract-emitter tests and 52 shared DHS country-mapping tests (62 total).
