# Data Review: medicare_dual_eligibles

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 253,440 gold rows exactly match an independent reconstruction from the seven shared bronze data pages; no incorrect loss, duplication, recode, metric value, or suppression handling was found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, limited to the dual-eligibility family of the shared CMS enrollment source.
- Artifact freshness: FRESH — all 10 profiled input checksums match and there are no unanalyzed files. Current transform predates the manifest; validation is later and passing. All expected partitions are present.
- Method: in-memory DuckDB SQL scans with explicit JSON column projections, plus lazy Polars Parquet schema inspection. The reconciliation projects the identifiers, total, nondual check count and nine dual counts; it does not load the entire shared 60-column source into a Python object matrix. A separate projected query checks all 53 count fields only for the Unknown-county exclusion guard.
- Independence: no existing Claude, Codex, or Kimi review report was read. No transform, contract, bronze, gold, or validation artifact was changed or regenerated.

## Files Reviewed

- Transform: `src/etl/health/cms/medicare_dual_eligibles/transform.py`
- Shared source implementation: `src/etl/health/cms/_medicare_enrollment.py`
- Contract: `contracts/health/medicare_dual_eligibles.odcs.yaml`
- Bronze directory: `data/bronze/health/cms/medicare_monthly_enrollment/`, resolved from this topic's `bronze:` tracker entry.
- Bronze data: `enrollment_county_p001.json` through `enrollment_county_p006.json`, and `enrollment_state_p001.json`; every data page was scanned.
- Bronze supporting inputs: `dataset_meta.json`, `Medicare Monthly Enrollment Data Dictionary.pdf`, and `MME_RY24_Methodology_20240627_508.pdf`. PDFs were read with `pdftotext` to stdout; the metadata identifies the July 2026 release. These three files support interpretation rather than contribute fact rows.
- Bronze profiling/provenance: `bronze-data-structure.md` and the provenance information it records. Its 10-file checksum inventory was checked using `scripts/check_bronze_freshness.py`.
- Gold files: all 28 files under `data/gold/health/medicare_dual_eligibles/year=2013/` through `year=2026/`, exactly `counties.parquet` and `states.parquet` per year.
- Manifest: `data/gold/health/medicare_dual_eligibles/_transform_manifest.json`
- Validation report: `data/gold/health/medicare_dual_eligibles/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet` and the county/tract ODCS dimension contracts. The tract FK is entirely NULL.
- Cross-topic comparison: the `num_beneficiaries` projection from current `data/gold/health/medicare_enrollment/year=*/*.parquet`.
- Supporting standards: repo and ETL `CLAUDE.md`/`AGENTS.md` instructions; `src/etl/health/CLAUDE.md`; `docs/codex-review-contract.md`; `docs/contract-creation.md`; `docs/health-data-sources.md` C3; the data-cleaning standards and code-review checklist; the bronze-profile, transform, Claude-review, fix-from-reviews and full-pipeline workflow skill instructions; relevant manifest, deduplication and contract-hash utilities.

## Contract Verification

- Schema/parquet column match: PASS — every file has the same eight columns in declared order: `year`, `county_fips`, `tract_geoid`, `month`, `dual_status`, `pct_of_beneficiaries`, `num_dual_eligible`, `num_beneficiaries`. Actual Polars types are Int32, String, String, String, String, Float64, Int64, Int64 respectively.
- Column roles and grain: PASS — year, two geography FKs, two categoricals, and three metrics. Natural grain is `(year, county_fips, tract_geoid, month, dual_status)`; nullable geography correctly identifies state rows. There are zero duplicate grain groups.
- Metric units and derived quality checks: PASS — the headline is a `proportion`; its numerator and denominator are `count` metrics with the appropriate `metric_component` roles. There is exactly one key metric. Derived range checks and the authored ratio/co-null check agree with actual values.
- Categorical enums: PASS — all 13 month values and all nine dual-status values match the source mapping, manifest and actual output exactly. Independently counted `value_coverage` and `total_row_years` have zero discrepancies, including no annual total in 2026.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition by `year`, path `health/medicare_dual_eligibles/year={year}/{detail}.parquet`, and local/S3 server patterns match the 28 nonempty files. No unexpected Parquet files exist.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties natural key; `tract_geoid` targets the global tracts natural key. Dimension contract PKs agree. All 159 populated county keys resolve.
- Schema hash/version consistency: PASS — version `1.0.0`; independent recomputation of the declared shape and grain reproduces `868dc73986ce7c8892950e26d0b22ea7a0a5908955fccb94e6f6f22f35768325`. Topic ID, domain, CMS subtopic and 2013–2026 year range agree with the transform.
- Interpretation: PASS — annual rows are explicitly described as person-years/average monthly enrollment; the 2026 partial year is documented. Both `month` and overlapping `dual_status` are declared `non_additive`; the repeated denominator must not be added across status values. The source dictionary supports the nine status definitions.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T10:22:16.341666+00:00`; validation timestamp `2026-10-28T10:26:49.909221+00:00`, `passed: true`, 22 passes, zero failures, zero warnings. Current transform mtime is `2026-10-28T10:22:04.521292+00:00`; the shared helper also predates the manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass, including both detail levels' geography and disclosure checks. Independently executed all 21 contract SQL assertions in an in-memory DuckDB connection: nonempty count 253,440; every violation-count query returned zero. The file-writing validator was not re-run.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage (cross-column invariants authored): PASS — ratio and co-null rules, full/partial reconciliation, both three-program subtotals, the six-program total, annual numerator averages, counter-suppression, published headline totals, constant denominator/nine statuses per place-period, state/159-county completeness and complete/partial-year shape are covered. Source checks additionally verify annual averages for the denominator and each dual count before export.

## Manifest Verification

- Files processed coverage: PASS — all seven data pages are recorded with correct row counts and the shared 60-column schema. Each page's recorded year is its newest year, as the reader documents; it is not a restriction to that year. Per-year accounting includes every year each page spans. Metadata and PDFs are supporting inputs, not missing fact pages.
- Categorical and recode coverage: PASS — the actual 13 `MONTH` labels match the explicit month map; all nine observed dual source-column names match `SOURCE_TO_STATUS`. Both manifest `unmapped_count` values are zero. There are no fallback categories.
- Row-count reconciliation: PASS — 28,336 bronze rows minus 176 explicitly filtered Unknown-county rows leaves 28,160 place-period rows; nine statuses each produce 253,440 gold rows, exactly the manifest total. `total_filtered: 0` is the tracker's non-expansion loss statistic; `total_filtered_explicit: 176` and reason `unknown_county_13999` correctly record the actual filter.
- Metric stats sanity: PASS — recomputed all recorded per-year count, NULL count, NULL share, minimum, maximum and rounded mean values for all three metrics; zero differences. The share range is 0–0.44424620874219445, denominator range 435–2,033,942, and all counts are nonnegative.
- Read loss: PASS — none recorded; independent raw-page counts reconcile exactly with `files_processed`.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one schema era, January 2013–July 2026. All rows in all seven pages are accounted for below. Supporting metadata and PDFs have no fact-row disposition.
- Filter accounting: PASS — exactly 176 rows with FIPS `13999`, county name `Unknown`, are excluded in shared `add_keys` (helper lines 459–474). All 53 count fields on every excluded row are `*`; no published count is discarded. There are 13 excluded rows in each 2013–2025 year and seven in 2026. No other filter removes served observations; source-check subsets and example selection do not replace the export frame.
- Join accounting: PASS — the county-name validation lookup (helper lines 363–384) has 159 distinct source county/name pairs and 159 unique dimension keys. No unmatched keys in either direction and no name disagreement after case normalization. Repeating the lookup at observation grain gives 27,984 input and 27,984 joined county rows, with zero unmatched or multiplied rows. The diagnostic state-minus-county join (helper lines 671–692) has 176 unique state period keys and 176 grouped-county period keys: inner join 176, unmatched left/right zero. It only supplies manifest/prose diagnostics and never replaces gold counts. No other data joins exist on this path.
- Deduplication accounting: PASS — zero duplicate `(YEAR, MONTH, BENE_FIPS_CD)` groups across source pages; zero duplicate natural-key groups after independent nine-way reshaping or in gold. `build_gold` lines 633–642 guard collisions and deduplicate with explicit `sort_col=num_dual_eligible`; deduplication removes zero rows on these inputs.
- Aggregation/unpivot accounting: PASS — `to_long`, lines 601–622, expands each retained row exactly nine times, preserving suppressed rows. Harmonization, concatenation, geography nulling and sorting leave 253,440 rows. No source observations are collapsed into synthesized gold aggregates: annual and subtotal values are published source cells. Formula-level reconciling examples are nevertheless provided below.

### File ledger

All filenames below are relative to the shared bronze directory. Year entries show `year: raw rows / excluded Unknown rows`; retained rows each produce nine gold rows.

| File | Year disposition | Raw | Excluded | Retained | Gold rows traced |
| --- | --- | ---: | ---: | ---: | ---: |
| `enrollment_county_p001.json` | 2013: 2080/13; 2014: 2080/13; 2015: 840/5 | 5,000 | 31 | 4,969 | 44,721 |
| `enrollment_county_p002.json` | 2015: 1240/8; 2016: 2080/13; 2017: 1680/10 | 5,000 | 31 | 4,969 | 44,721 |
| `enrollment_county_p003.json` | 2017: 400/3; 2018: 2080/13; 2019: 2080/13; 2020: 440/2 | 5,000 | 31 | 4,969 | 44,721 |
| `enrollment_county_p004.json` | 2020: 1640/11; 2021: 2080/13; 2022: 1280/8 | 5,000 | 32 | 4,968 | 44,712 |
| `enrollment_county_p005.json` | 2022: 800/5; 2023: 2080/13; 2024: 2080/13; 2025: 40/0 | 5,000 | 31 | 4,969 | 44,721 |
| `enrollment_county_p006.json` | 2025: 2040/13; 2026: 1120/7 | 3,160 | 20 | 3,140 | 28,260 |
| `enrollment_state_p001.json` | 2013–2025: 13/0 each; 2026: 7/0 | 176 | 0 | 176 | 1,584 |
| **Total** | | **28,336** | **176** | **28,160** | **253,440** |

### Year/detail ledger

| Year | Bronze, both levels | Excluded | Retained wide | States gold | Counties gold | Gold total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2013 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2014 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2015 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2016 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2017 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2018 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2019 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2020 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2021 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2022 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2023 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2024 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2025 | 2,093 | 13 | 2,080 | 117 | 18,603 | 18,720 |
| 2026 | 1,127 | 7 | 1,120 | 63 | 10,017 | 10,080 |

Each complete year has 13 periods and 2026 has seven; each period has 1,440 gold rows = 160 places × nine statuses. Each status has 13 state and 2,067 county rows per complete year, or seven state and 1,113 county rows in 2026. Thus category-by-year/detail accounting also reconciles exactly.

### Metric/categorical lineage and suppression ledger

`year` is a strict Int32 cast of `YEAR`. `month` maps January–December to `01`–`12` and `Year` to `all`. `county_fips` preserves `BENE_FIPS_CD` for real counties and becomes NULL for state FIPS `13`; `tract_geoid` is a documented all-NULL constant because CMS publishes no tract observations. Every status row repeats the original `TOT_BENES` as `num_beneficiaries`; the share is its published numerator divided by that denominator, or NULL when the numerator is `*`.

| Source numerator | `dual_status` | Gold rows | Suppressed numerator/share pairs |
| --- | --- | ---: | ---: |
| `DUAL_TOT_BENES` | `all` | 28,160 | 0 |
| `FULL_DUAL_TOT_BENES` | `full_dual` | 28,160 | 0 |
| `PART_DUAL_TOT_BENES` | `partial_dual` | 28,160 | 0 |
| `QMB_PLUS_BENES` | `qmb_plus` | 28,160 | 7,011 |
| `SLMB_PLUS_BENES` | `slmb_plus` | 28,160 | 6,889 |
| `OTHR_FULL_DUAL_MDCD_BENES` | `other_full_dual` | 28,160 | 122 |
| `QMB_ONLY_BENES` | `qmb_only` | 28,160 | 0 |
| `SLMB_ONLY_BENES` | `slmb_only` | 28,160 | 32 |
| `QDWI_QI_BENES` | `qdwi_qi` | 28,160 | 32 |
| **Total** | | **253,440** | **14,086** |

Every selected count token is digits or `*`, with zero invalid tokens. Only county program cells are suppressed; no denominator is NULL. Published positive dual counts start at 11, and published zero values survive. All 14,086 suppressed numerator/share pairs match the original source cells; none is recovered from totals.

`NODUAL_TOT_BENES` is used only for the total = dual + nondual source identity and is deliberately excluded from gold as the residual of two served counts. Geography labels belong to dimensions; delivery-system, age/sex/race/entitlement, Part A/B and Part D fields belong to other source families or documented optional breakdowns, so they are outside this topic's gold scope. All fact keys, metrics and categoricals belonging to the dual family survive.

## Reconciliation Checks

- Artifact freshness: PASS — checksum/inventory gate passes; current source, manifest and files reconcile. No unacknowledged read loss or unexplained output exists.
- Contract freshness: PASS — authored declaration, actual schema and recomputed schema hash agree; no legacy metadata dependency.
- Year coverage: PASS — complete 2013–2025; January–July 2026 with no fabricated annual row or August–December observations.
- Row preservation: PASS — an independent SQL reconstruction, without importing or calling transform functions, creates the expected eight-column result from projected bronze fields, the explicit status map and documented geography constants. `expected EXCEPT ALL gold` returns zero rows, and `gold EXCEPT ALL expected` returns zero rows. This compares all columns, metric values, NULLs and duplicate multiplicities, rather than only aggregate counts or samples.
- Column coverage: PASS — both forward and reverse lineage are accounted for above. No in-scope source measure is lost.
- Recode accuracy: PASS — explicit month/status maps exhaust observed inputs and output enums. No default `unknown`, `other`, or pass-through mapping is used.
- Asian-family demographic recodes (§5b): N/A — this topic has no demographic column or race metrics. Shared bronze's `API_TOT_BENES` is outside this family and is not recoded here.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — dual-program subtotals are topic categoricals with explicit non-additivity, not demographic recodes.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order matches the eight-column declaration.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only natural keys, categoricals and metrics are stored.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable count prefixes and `pct_of_<denominator>` naming are correct; validator reports no vocabulary violations.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject column. Both topics use the same explicit shared month map.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — nine dual categories are rows, with one numerator and one share metric.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS for applicable county FK — 159/159 resolve. School/district/demographic FKs do not apply; tract FK is all NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — month/status filters, source-backed annual totals, geography joins, metric components and non-additivity are coherent. Data-derived coverage correctly restricts annual total years to 2013–2025.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — types, suppression, real zeros, bounded shares, geography nulling, post-dedup manifest statistics and nonempty year/detail exports agree with standards. The same-source sibling has an identical denominator on every distinct place-period key; zero differences.

The four dual hierarchy residuals are exactly zero on all fully published monthly cells. Maximum absolute annual residuals are respectively 1, 1, 1 and 2, matching CMS whole-person-year rounding and the authored tolerances. Annual-vs-month-mean checks independently reproduce a maximum 0.5 difference for every numerator and the denominator: 2,080 eligible annual cells for each headline status and QMB Only, 2,058 for other full dual, 2,074 each for SLMB Only/QDWI-QI, 1,406 for QMB Plus and 1,408 for SLMB Plus. Partially suppressed monthly sets are excluded only from this diagnostic, never from gold.

State-minus-county gaps also reproduce the manifest: monthly `all` 0–3, full 0–2, partial 0–1; annual `all` −10–3, full −14–−1, partial −11–1. Published state values are preserved independently of county suppression/rounding; no state rollup is fabricated.

## Spot Checks

### Check 1: Earliest county row and subtotal arithmetic

- Bronze: `data/bronze/health/cms/medicare_monthly_enrollment/enrollment_county_p001.json`, `YEAR=2013`, `MONTH=January`, `BENE_FIPS_CD=13001`: total 3,348; dual 1,049; full 457; partial 592; QMB Plus 63, SLMB Plus 23, other full dual 371.
- Transform path: shared `add_keys`/`select_counts` (helper lines 431–558), topic source checks (lines 450–496), `to_long` (lines 594–622), and `build_gold` (lines 625–655).
- Gold: `data/gold/health/medicare_dual_eligibles/year=2013/counties.parquet`, month `01`, county `13001`: `all` count 1,049, denominator 3,348, share 0.31332138590203107; full 457, partial 592, with shares 0.13649940262843488 and 0.1768219832735962. Recomputed 63 + 23 + 371 = 457 and 457 + 592 = 1,049.
- Result: MATCH — source row reshaped into nine rows, published subtotals preserved, formulas correct.

### Check 2: Latest statewide row and aggregate geography

- Bronze: `data/bronze/health/cms/medicare_monthly_enrollment/enrollment_state_p001.json`, `YEAR=2026`, `MONTH=July`, FIPS `13`, county label `Total`: total 2,033,942, dual 371,685, full 152,600, partial 219,085.
- Transform path: shared `add_keys` nulls state county geography and sets month `07`; `to_long` computes each share; `build_gold` applies shared health nulling rules.
- Gold: `data/gold/health/medicare_dual_eligibles/year=2026/states.parquet`, month `07`, status `all`, both geography keys NULL: 371,685 / 2,033,942 = 0.1827411991099058. Full + partial = 371,685. There is no 2026 `month=all` row.
- Result: MATCH — preserved state observation, correct scale, no annual fabrication.

### Check 3: Suppression is preserved without losing rows

- Bronze: `data/bronze/health/cms/medicare_monthly_enrollment/enrollment_county_p001.json`, 2013 January, county `13003`: total 1,232; QMB Plus `*`, SLMB Plus `*`, other full dual 147.
- Transform path: shared `select_counts` explicitly converts `*` to NULL before strict Int64 casting; `to_long` retains the rows and leaves the corresponding shares NULL.
- Gold: `data/gold/health/medicare_dual_eligibles/year=2013/counties.parquet`, county `13003`, month `01`: `qmb_plus` and `slmb_plus` both have NULL numerator/share and denominator 1,232. `other_full_dual` is 147 with share 0.11931818181818182.
- Result: MATCH — two suppressed group rows retained, with no residual imputation.

### Check 4: Annual person-year formula and meaning

- Bronze: `data/bronze/health/cms/medicare_monthly_enrollment/enrollment_state_p001.json`, state FIPS `13`, 2013: the twelve monthly dual counts sum to 3,442,087; their mean is 286,840.5833333333. Published `MONTH=Year` dual count is 286,841. Monthly total enrollment averages 1,412,935.5; published annual total is 1,412,936. The methodology PDF defines annual enrollment as months enrolled divided by 12.
- Transform path: source annual-average checks (topic lines 921–923; helper lines 609–658), month `Year -> all`, then the ordinary source-count/share path. It does not synthesize this annual observation.
- Gold: `data/gold/health/medicare_dual_eligibles/year=2013/states.parquet`, month `all`, status `all`: numerator 286,841, denominator 1,412,936, share 0.20301061053013017. The annual count differs from the monthly mean by 0.4166666667, within CMS rounding.
- Result: MATCH — published person-years preserved, not a sum of monthly counts or a December headcount. No collapsed-row gold case exists; this is the independently recomputed annual formula check.

### Check 5: Negative disposition for Unknown county

- Bronze: `data/bronze/health/cms/medicare_monthly_enrollment/enrollment_county_p001.json`, 2013 January, FIPS `13999`: all 53 counts are `*`. Across every county page there are 176 such rows and zero published count cells.
- Transform path: shared helper lines 459–474 verifies full suppression, records `unknown_county_13999` by year and excludes it before reshaping.
- Gold: no row has county FIPS `13999`; there remain exactly 159 valid counties plus the separate state row per period/status. The source state count is retained.
- Result: MATCH — valid, explicitly accounted exclusion of a non-county code with no county dimension target.

### Check 6: Published zero remains a real zero

- Bronze: `data/bronze/health/cms/medicare_monthly_enrollment/enrollment_county_p001.json`, 2013 April, county `13053`: `SLMB_PLUS_BENES=0`, `TOT_BENES=552`.
- Transform path: only `*` is nulled by shared `select_counts`; `to_long` calculates the share from the numeric zero.
- Gold: `data/gold/health/medicare_dual_eligibles/year=2013/counties.parquet`, month `04`, county `13053`, status `slmb_plus`: numerator 0, denominator 552, share 0.0.
- Result: MATCH — consistent with contract `zero_is_real: true`.

## Notes

- This is a review of the current local July 2026 bronze snapshot and its generated gold, not a live CMS freshness check. CMS's later monthly releases may revise the series; no network fetch or new source snapshot was needed for this audit.
- The topic remains unapproved. A passing review does not approve, publish or deploy it.
- Only `src/etl/health/cms/medicare_dual_eligibles/data-review-codex.md` was written for this audit. No required fixes were identified.
