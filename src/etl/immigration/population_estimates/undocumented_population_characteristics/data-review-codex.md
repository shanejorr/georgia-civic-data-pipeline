# Data Review: undocumented_population_characteristics

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The shared CMS bronze inputs are checksum-current, all 55 Georgia margin cells trace exactly to the 2024 CSV/codebook, and the fresh contract-driven validation passes with no accuracy defects.

## Summary

- Review date: 2026-09-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all three shared-bronze checksums match the topic's inventory; manifest `2026-09-26T03:07:42.519479+00:00` and passing validation `2026-09-26T03:07:42.717940+00:00` are from the same completed run.

## Files Reviewed

- Transform: `src/etl/immigration/population_estimates/undocumented_population_characteristics/transform.py`
- Contract: `contracts/immigration/undocumented_population_characteristics.odcs.yaml`
- Bronze files: shared `data/bronze/immigration/population_estimates/undocumented_population_estimates/cms_undoc_2024.csv` (52 rows x 144 columns), `cms_undoc_2024.json` (153 codebook entries), and cited-but-not-parsed `cms_about_2026-09-23.html`
- Gold files: `data/gold/immigration/undocumented_population_characteristics/year=2024/states.parquet` (55 rows)
- Manifest: `data/gold/immigration/undocumented_population_characteristics/_transform_manifest.json`
- Validation report: `data/gold/immigration/undocumented_population_characteristics/_validation.json`
- Supporting docs: topic `bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the immigration domain guide, and the data-cleaning standards/review checklist

## Contract Verification

- Schema/parquet column match: PASS — both expose, in order, `year`, `county_fips`, `demographic`, `estimator`, `region_of_birth`, `country_of_birth`, `years_in_us`, `age_bracket`, `estimated_population`.
- Column roles and grain: PASS — the declared natural grain matches the eight keys used by the transform and validator; the actual parquet has zero duplicate grain tuples.
- Metric units and derived quality checks: PASS — `estimated_population` is nullable `int64`, the sole key metric, and `unit: count`; all 55 current values are non-negative multiples of 1,000 (range 1,000–502,000).
- Categorical enums: PASS — actual gold values equal the contract enums; all six manifest mappings have `unmapped_count: 0`.
- Detail levels and layout metadata: PASS — `states`, default `states`, year partitioning, and `immigration/undocumented_population_characteristics/year={year}/{detail}.parquet` match the sole current output.
- Foreign-key descriptors: PASS — `county_fips` targets counties and is correctly NULL on every statewide row; all three demographic keys (`all`, `female`, `male`) resolve.
- Schema hash/version consistency: PASS — contract version is `1.0.0`, schema hash is `8bef27a49d9fbd3708ec8dcf02d72163335f8e2c64cb2114fd347f5bd529d22d`, and the validator confirms the current parquet schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-26T03:07:42.717940+00:00` follows manifest generation by 0.198 seconds; `passed: true` with 20 pass, 0 fail, 0 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass, including all 20 contract SQL checks.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce state-only geography, non-crossed margins, one total, complete category sets, partition reconciliation, countries within total/region, thousand-rounding, and NULL placement.

## Manifest Verification

- Files processed coverage: PASS — the parsed shared CSV and JSON appear with 52 and 153 bronze rows respectively; the methodology HTML is explicitly cited, not parsed, and unrelated CMS population files are out of scope.
- Categorical and recode coverage: PASS — 2 sex, 8 age, 8 region, 31 country, 5 years-in-U.S., and 1 estimator source values are exhaustively recorded and correctly tokenized; no fallback or unmapped value exists.
- Row-count reconciliation: PASS — 52 CSV rows minus 51 explicitly filtered non-Georgia rows leaves one Georgia source row, which unpivots to `1 + 2 + 8 + 8 + 31 + 5 = 55` gold rows; manifest `total_gold` equals parquet count.
- Metric stats sanity: PASS — manifest reports 55 non-NULL values, 0 NULLs, min 1,000, max 502,000, mean 54,200, matching final parquet.

## Row and Join Accounting

- Bronze file/year disposition: PASS — only the 2024 undocumented CMS CSV/codebook are data inputs; all 52 CSV rows are inspected by the country-region assertion, then Georgia FIPS `13` alone is published.
- Filter accounting: PASS — exactly 51 rows (50 other states/DC plus `NATIONWIDE`) are explicitly logged as removed; the surviving Georgia row is unique and named `Georgia`.
- Join accounting: N/A — no data join is performed; codebook keys and labels are asserted directly, and the country-to-region lookup is a fixed validation mapping rather than a row-producing join.
- Deduplication accounting: PASS — the pre-dedup collision assertion passes, the safety-net dedup uses the true state grain and `_source_rank`, removes zero rows, and final duplicate count is zero.
- Aggregation/unpivot accounting: PASS — no bronze observations collapse or metrics are recomputed; one wide Georgia row becomes one published total plus 54 independently published margin cells. Formula reconciliation is exact for sex, region, and years-in-U.S. (502,000 each), within rounding for age (501,000 vs 502,000), and correctly incomplete for listed countries (472,000 vs 502,000).

## Reconciliation Checks

- Artifact freshness: PASS — shared CSV, JSON, and methodology SHA-256 values exactly match the structure document; gold, manifest, contract, and validation agree.
- Contract freshness: PASS — the current transform emits the contract after parquet export and validation passes against it; there is no `_metadata.json` dependency.
- Year coverage: PASS — source filename, manifest, contract, and sole partition all identify data year 2024.
- Row preservation: PASS — each of the 55 expected Georgia cells appears once; non-Georgia rows and excluded source families have documented dispositions.
- Column coverage: PASS — every gold key/categorical/metric has direct source or documented-constant lineage; excluded `entry`, race, overlapping liminal, redundant `yrimmig`, and different-universe socioeconomic families are explicitly accounted for.
- Recode accuracy: PASS — JSON labels are asserted before reading; direct bronze-to-gold traces confirm sex, age, region, country, and years-in-U.S. mappings.
- Asian-family demographic recodes (§5b): N/A — race is deliberately excluded because CMS does not document whether Pacific Islanders are included in its Asian bucket.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — the only demographic breakdown is mutually exclusive sex (`female`, `male`), plus `all` on total/other-margin rows.
- Demographic collision aggregation before dedup (§5): N/A — `Female` and `Male` normalize one-to-one with no alias collision.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual parquet order follows the standard.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the topic uses canonical `estimated_population`; education-only vocabulary is inapplicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject columns; sex uses `normalize_demographic_column` and the shared aliases.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — wide CMS families are unpivoted into 55 margin rows.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validator resolves all populated demographic keys; `county_fips` is structurally NULL at statewide grain.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, enums, key metric, and foreign-key descriptors accurately represent the current table.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — types, geography nulling, suppression semantics, one-measure-family scope, manifest provenance, validation order, and disclosure exemption are coherent.

## Spot Checks

### Check 1

- Bronze: shared `cms_undoc_2024.csv`, Georgia row: `yrsusa_tot=502000`; all four universe totals are 502,000.
- Transform path: `georgia_rows()` lines 519–573 creates one total; `build_gold()` lines 598–646 assigns documented constants and state geography.
- Gold: 2024/cms row with every breakdown `all`, `county_fips=NULL`, `estimated_population=502000`.
- Result: MATCH

### Check 2

- Bronze: shared CSV Georgia row: `sex_catp1=223000`; JSON label `sex_catp1=Female`.
- Transform path: `BREAKDOWNS` lines 152–156 and `georgia_rows()` lines 537–559 normalize `Female` through the shared demographic mapping.
- Gold: `demographic=female`, every other breakdown `all`, `estimated_population=223000`.
- Result: MATCH

### Check 3

- Bronze: shared CSV Georgia row: `bpl_cat_ctryp17=168000`; JSON label is `Mexico`.
- Transform path: country map lines 183–217, then `georgia_rows()` unpivot and `build_gold()` margin construction.
- Gold: `country_of_birth=mexico`, every other breakdown `all`, `estimated_population=168000`.
- Result: MATCH

### Check 4

- Bronze: shared CSV Georgia row: `age_catp5=122000`, `bpl_cat_contp6=169000`, and `yrsusa_catp1=184000`.
- Transform path: asserted codebook maps and independent margin construction in `georgia_rows()`/`build_gold()`.
- Gold: separate `age_bracket=25_34` (122,000), `region_of_birth=north_america` (169,000), and `years_in_us=under_5` (184,000) rows, with all other breakdowns `all`.
- Result: MATCH

## Notes

- The negative/disposition trace also matches: the 51 non-Georgia CSV rows are filtered before publication but remain covered by the all-row country-to-region validation; Georgia's `entry_tot=130000`, `race_tot=502000`, and `lim_tot=193000` are intentionally excluded under documented different-universe, ambiguity, or overlap rules.
- No collapsed-row formula exists. The required formula-level audit therefore reconciled the independently published margin sums rather than recomputing any gold cell.
