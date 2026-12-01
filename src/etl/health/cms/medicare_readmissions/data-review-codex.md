# Data Review: medicare_readmissions

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Every retained bronze observation matches gold exactly: 1,782 natural keys and 3,564 metric cells, including suppression NULLs. The only excluded observations are 11 fully suppressed GA-UNKNOWN rows.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all five bronze checksums match the structure report; the current transform and shared reader predate the manifest; validation is newer and passing. Independently reconstructed output and an in-memory execution of the current transformation both match every gold row.
- Coverage: the complete 2014–2024 release, both geographic levels, all three published state age groups, both readmission metrics, every source row and all 246 source fields.
- No confirmed transformation accuracy defects or unresolved material risks were found.

## Files Reviewed

- Transform: `src/etl/health/cms/medicare_readmissions/transform.py`
- Shared reader and key/value logic: `src/etl/health/cms/_geographic_variation.py`
- Contract: `contracts/health/medicare_readmissions.odcs.yaml`
- Bronze directory: `data/bronze/health/cms/geographic_variation/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze observation files: `gv_county_ga.json` (1,760 rows) and `gv_state_ga.json` (33 rows).
- Bronze supporting inputs: `dataset_meta.json`, `2014-2024 Original Medicare Geographic Variation Data Dictionary.pdf`, and `Original Medicare Geographic Variation Public Use File Methods Paper.pdf`. Both PDFs were inspected through text extraction to stdout.
- Bronze profiling/provenance: `data/bronze/health/cms/geographic_variation/bronze-data-structure.md` and its recorded provenance/checksums.
- Gold files: `data/gold/health/medicare_readmissions/year={2014..2024}/counties.parquet` and `states.parquet`, 22 files in total. Each county file has 159 rows; each state file has three.
- Manifest: `data/gold/health/medicare_readmissions/_transform_manifest.json`
- Validation report: `data/gold/health/medicare_readmissions/_validation.json`
- Dimensions and descriptors: `data/gold/_dimensions/counties.parquet`, `contracts/_dimensions/counties.odcs.yaml`, and the tract key descriptor in `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting references: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md` C4, root/domain ETL instructions, the required cleaning/workflow skills, and relevant implementations in `src/utils/transformers.py`, `metadata.py`, `contract_emitter.py`, `contract_reader.py`, and `validators.py`.
- Independence: no previous Claude, Codex, or Kimi review was used to form these findings.

## Contract Verification

- Schema/parquet column match: PASS — all 22 files have exactly `year`, `county_fips`, `tract_geoid`, `age_bracket`, `readmission_rate`, `num_readmissions`, in that order. Actual Polars types are Int32, String, String, String, Float64, Int64 and match the contract-derived type specification.
- Column roles and grain: PASS — roles are year, fk_county, fk_tract, categorical, metric, metric. The natural key is `(year, county_fips, tract_geoid, age_bracket)`, with 1,782 unique tuples and no duplicates. Year and age are non-null; county is NULL on state rows; tract is always NULL.
- Metric units and derived quality checks: PASS — `readmission_rate` is the sole key metric, unit `proportion`, on the source's existing 0–1 scale. `num_readmissions` is Int64, unit `count`, and the numerator component. CMS's methods paper defines the denominator as admissions with a live discharge; no such denominator is published in this release. Omitting beneficiary counts as a denominator, and omitting pooled-rate declarations, are correct.
- Categorical enums: PASS — `all`, `under_65`, `65_plus` match the entire bronze vocabulary, manifest and gold. The `all` total is declared correctly. Non-null key-metric coverage is 1,722 `all` rows and 11 rows for each age bracket, matching the contract's value-coverage entries.
- Detail levels and layout metadata: PASS — counties/states, county default, year partitioning, local/S3 patterns, sub-topic `cms`, year range and available years 2014–2024 all agree with disk. There are no unexpected or empty Parquet files.
- Foreign-key descriptors: PASS — county joins the global county dimension on its natural `county_fips` key; tract targets the global tract dimension but has no populated values. No education composite keys apply.
- Schema hash/version consistency: PASS — version 1.0.0 is appropriate for this new topic. Hashing both the current authored column declaration and the parsed contract yields `d96c0db2527e1c93eb7781393e450c77afd103d8bcc429872889f577b83f1982`, identical to the emitted hash.
- Source semantics: PASS — the bronze dictionary identifies planned and unplanned readmissions within 30 days; the methods paper defines readmissions divided by admissions with a live discharge. The contract preserves that definition, residential geography, Original Medicare scope and source age groups. Its usage explicitly prohibits averaging county rates or reconstructing suppressed counties.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-28T12:12:02.152507+00:00`, after manifest generation `2026-10-28T12:11:29.894594+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — the saved report has 22 passes, zero failures and zero warnings. All 15 contract quality SQL checks passed, including schema conformance, grain uniqueness, foreign keys and canonical vocabulary.
- Validator warnings explained: N/A — none. Metric NULL rates vary from 0 to 8/162 per year, entirely explained by the source's suppression markers.
- §15b quality-check coverage (cross-column invariants authored): PASS — the 11 authored checks cover co-suppression, the observed published-count floor, unsuppressed state rows, count/rate rounding consistency, the state age partition and rate bounds, state versus published county counts, release years, always-NULL tracts, all 159 counties, all three state age rows and state-only age brackets. All current authored SQL expressions match the contract. Four additional checks enforce nonempty data, the age enum and metric ranges. The inpatient-stay plausibility comparison needs excluded source columns and appropriately runs in the transform rather than gold-only SQL.

## Manifest Verification

- Files processed coverage: PASS — both observation files are recorded with their exact row counts and complete 246-column schemas. Their manifest `year: 2024` identifies the release end, not a claim that the files contain only 2024: the reader, release note and per-year ledger explicitly account for all 11 years. Metadata is read for release/schema checks; PDFs supply definitions rather than additional observations.
- Categorical and recode coverage: PASS — every effective age mapping is verified below; `unmapped_count` is zero. Geographic file levels are also checked against actual `BENE_GEO_LVL` values. No fallback category is introduced.
- Row-count reconciliation: PASS — 1,793 bronze rows minus 11 explicitly recorded `unknown_county_13000` exclusions equals 1,782 gold rows. Each year is 163 -> 162; expansion factor 162/163 = 0.9938650306748467.
- Metric stats sanity: PASS — all per-year counts, NULL fractions, minima, maxima and means for both metrics match actual gold at the manifest's four-decimal summary precision. Rates range from 0.0866 to 0.4167; published counts range from 11 to 43,307. Each metric has exactly 38 NULLs, on the same county rows; neither has an `NA` marker in retained bronze.
- Read-loss/masking events: PASS — no read-loss, masked-value or reclassification events. Actual JSON lengths equal parsed and recorded lengths. No impossible metric value requires a §4b mask.

| Bronze age label | Gold value | Retained bronze rows | Gold rows | Result |
|---|---|---:|---:|---|
| `All` | `all` | 1,760 | 1,760 | PASS |
| `<65` | `under_65` | 11 | 11 | PASS |
| `>=65` | `65_plus` | 11 | 11 | PASS |

## Row and Join Accounting

- Bronze file/year disposition: PASS — `gv_county_ga.json`: 1,760 -> 1,749 after 11 unknown-county exclusions. `gv_state_ga.json`: 33 -> 33; no age rows are discarded. Both use one identical schema in every year.
- Filter accounting: PASS — exactly one `13000` / `GA-UNKNOWN` row per year is removed by `gv.add_keys()` (`src/etl/health/cms/_geographic_variation.py:594`). All 241 non-identifier cells on each excluded row are `*` or `NA`, and 13000 is not a county dimension key. All 38 suppressed observations for real counties remain as gold rows.
- Join accounting: PASS — all joins are diagnostics; none supplies or modifies a served metric. Cardinalities and unmatched keys were checked directly in addition to reading the code.
- Deduplication accounting: PASS — zero duplicate groups in raw `(YEAR, BENE_GEO_CD, BENE_AGE_LVL)` or mapped gold natural keys. `assert_no_natural_key_collisions()` and the explicit rate-priority dedup at `transform.py:951`–`961` leave 1,782 rows. No tie-break actually fires.
- Aggregation/unpivot accounting: N/A for served rows — readmissions are already long format, with two same-family metrics. Projection, casting, harmonization, concatenation, deduplication and geography nulling leave the retained row count unchanged. State figures are copied from CMS, never calculated from counties or age rows. Diagnostic reductions are checked separately below.

| Year | County bronze | State bronze | Unknown excluded | County gold | State gold | Suppressed county rows, retained |
|---|---:|---:|---:|---:|---:|---:|
| 2014 | 160 | 3 | 1 | 159 | 3 | 2 |
| 2015 | 160 | 3 | 1 | 159 | 3 | 2 |
| 2016 | 160 | 3 | 1 | 159 | 3 | 1 |
| 2017 | 160 | 3 | 1 | 159 | 3 | 1 |
| 2018 | 160 | 3 | 1 | 159 | 3 | 0 |
| 2019 | 160 | 3 | 1 | 159 | 3 | 3 |
| 2020 | 160 | 3 | 1 | 159 | 3 | 5 |
| 2021 | 160 | 3 | 1 | 159 | 3 | 7 |
| 2022 | 160 | 3 | 1 | 159 | 3 | 4 |
| 2023 | 160 | 3 | 1 | 159 | 3 | 5 |
| 2024 | 160 | 3 | 1 | 159 | 3 | 8 |
| **Total** | **1,760** | **33** | **11** | **1,749** | **33** | **38** |

| Join/check | Left rows | Right rows | Result rows | Unmatched left/right | Multiplication |
|---|---:|---:|---:|---|---|
| Distinct source county FIPS/name -> county dimension (`gv._check_county_names`) | 159 | 159 | 159 | 0 / 0; zero name disagreements | None; dimension key unique |
| State all-age counts -> county yearly sums (`check_state_vs_counties`) | 11 | 11 | 11 | 0 / 0 | None; year unique on both sides |
| Readmission rows -> source inpatient-stay comparison (`check_inpatient_stays`) | 1,782 | 1,782 | 1,782 | 0 / 0 | None; full natural key unique, NULL keys matched explicitly |
| State all-age beneficiary counts -> county yearly sums (`gv.note_state_vs_counties`) | 11 | 11 | 11 | 0 / 0 | None; diagnostic context only |

All 1,744 published readmission cells have both inpatient comparison inputs. No readmission count exceeds the source-backed inpatient-stay estimate. The count/rate integer-rounding consistency check was independently recomputed for all 1,744 published observations: zero violations. All 44 year × detail × age count totals reconcile to bronze. In every year the state's all-age count is at least the sum of published county counts; no suppressed residual is reported or used to populate gold.

## Column Lineage and Disposition

| Gold field | Bronze lineage / documented constant | Transformation and result |
|---|---|---|
| `year` | `YEAR` | Strict Int32 cast, 2014–2024; no filename year substitution |
| `county_fips` | `BENE_GEO_CD`, qualified by file level and `BENE_GEO_LVL` | County codes preserved as strings; state `13` becomes NULL; unknown 13000 excluded |
| `tract_geoid` | Health domain standard key shape | Typed String NULL on every row; source has no tracts |
| `age_bracket` | `BENE_AGE_LVL` | Exact three-entry map above; counties only `all`, state all three groups |
| `readmission_rate` | `ACUTE_HOSP_READMSN_PCT` | Source decimal cast to Float64 without rescaling or recomputing; `*` -> NULL |
| `num_readmissions` | `ACUTE_HOSP_READMSN_CNT` | Source integer cast to Int64; `*` -> NULL |

The metric selection is `select_family()` (`transform.py:275`), followed by `gv.cast_values()` (`src/etl/health/cms/_geographic_variation.py:721`). The casts explicitly recognize markers and reject unexpected numeric syntax rather than silently nulling valid text. Independent reconstruction used the raw JSON directly, without those transformation functions, and found zero missing keys, extra keys or differing cells.

All 246 source columns have a disposition: five identifiers, two retained metrics and 239 uniquely classified exclusions. Excluded groups are 144 payment columns, 34 other-service user columns, 23 service-volume columns, 22 PQI columns, eight beneficiary-mix columns, five enrollment-context columns and three ER columns. Their full lists match `notes.source_columns_not_in_gold` and the classifier at `transform.py:253`. They measure other event families or provide non-denominator context; none is an omitted readmission metric. Geographic names and level labels are used for checks/prose or filenames and stay out of the fact table. The source's under-65 and 65-plus rows are deliberately preserved as useful state-only detail, an allowed choice explicitly described in the structure report and current transform.

## Reconciliation Checks

- Artifact freshness: PASS — five of five checksum matches; transform mtime `2026-10-28T12:11:28.968767+00:00`, shared reader mtime `2026-10-28T11:29:52.117814+00:00`, then manifest and passing validation. Current in-memory output equals disk exactly.
- Contract freshness: PASS — contract mtime `2026-10-28T12:11:29.974977+00:00`; current declarations reproduce the schema hash, authored SQL, limitations and usage. No `_metadata.json` dependency.
- Year coverage: PASS — every bronze year 2014–2024 has both expected files; no extra year or detail level.
- Row preservation: PASS — exact key/value equality for all retained rows, known disposition for every excluded row, and 44 grouped count-total reconciliations.
- Column coverage: PASS — all six gold columns have the lineage above, and every source field is accounted for within the split-source scope.
- Recode accuracy: PASS — all observed age labels have exact semantic mappings; geography codes/names match dimensions; no fallback values.
- Asian-family demographic recodes (§5b): N/A — no race rows or race metric columns are served; beneficiary race shares are explicitly out of family.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic FK. The separate age categorical correctly uses an `all` total plus the two disjoint published age groups.
- Demographic collision aggregation before dedup (§5): N/A — no demographic mapping or source key collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual file order matches the contract and health domain prefix.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only standard natural geography keys, age and metrics are stored.
- Canonical column vocabulary (§16 — count names, rate columns without redundant `_pct`, etc.): PASS — `num_readmissions`, `readmission_rate`, `age_bracket` and standard geography/year keys; education-specific names do not apply.
- Shared categorical utilities applied (§10a — grade/subject normalization): N/A — neither grade nor subject is present; age recoding uses the shared CMS helper.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one place/year/age observation per row; no unpivot needed.
- FK keys present in dimension tables (§13): PASS — all 159 county keys resolve; no populated tract key; school, district and demographic FKs do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — age is the sole non-geographic grain contributor, its total is correctly declared, county joins are one-to-one and the missing admissions denominator is explicit. This topic remains unapproved; no live serving change is part of the audit.
- Standards compliance (catch-all for §1–§16): PASS — types, scope, metric units, geography nulling, suppression, manifest provenance and required validation are consistent with source meaning. There are no synthesized observations, inferred suppressed values or impossible metrics. All-state rates vary smoothly from 0.1772 to 0.1886, without a scale break; falling counts are present in bronze rather than introduced by the transformation.

## Spot Checks

Source row numbers below are one-based positions in the JSON arrays, not text line numbers.

### Check 1: Earliest year, ordinary county observation

- Bronze: `data/bronze/health/cms/geographic_variation/gv_county_ga.json`, row 60: 2014, GA-Fulton, `13121`, `All`, rate `0.2026`, count `3488`.
- Transform path: `build_gold()` at `transform.py:923`, `gv.add_keys()` -> `select_family()` at line 275 -> `gv.cast_values()`; harmonization/dedup/geography nulling leave the observation intact.
- Gold: `data/gold/health/medicare_readmissions/year=2014/counties.parquet`: `(2014, '13121', NULL, 'all')`, `readmission_rate=0.2026`, `num_readmissions=3488`.
- Result: MATCH — preserved, with the source's already-decimal rate unchanged.

### Check 2: Latest year and state-only age mapping

- Bronze: `data/bronze/health/cms/geographic_variation/gv_state_ga.json`, row 32: 2024, State/GA/`13`, `<65`, rate `0.2619`, count `4494`.
- Transform path: `transform.py:931` keeps age brackets; `gv.add_keys()` maps `<65` -> `under_65`, nulls county and introduces the standard NULL tract key; lines 932–938 select/cast both metrics.
- Gold: `data/gold/health/medicare_readmissions/year=2024/states.parquet`: `(2024, NULL, NULL, 'under_65')`, rate `0.2619`, count `4494`.
- Result: MATCH — preserved and correctly recoded; no county age data fabricated.

### Check 3: Retained publisher-suppressed observation

- Bronze: `data/bronze/health/cms/geographic_variation/gv_county_ga.json`, row 1731: 2024, GA-Taliaferro, `13265`, `All`, both readmission fields `*`.
- Transform path: `gv.cast_values()` called at `transform.py:932` explicitly maps both markers to NULL; `check_suppression()` verifies co-suppression. The row does not satisfy the unknown-county filter.
- Gold: `data/gold/health/medicare_readmissions/year=2024/counties.parquet`: `(2024, '13265', NULL, 'all')`, both metrics NULL.
- Result: MATCH — suppressed cells nullified, observation retained. The same correspondence holds for all 38 suppressed county rows.

### Check 4: Negative/disposition trace

- Bronze: `data/bronze/health/cms/geographic_variation/gv_county_ga.json`, row 1744: 2024, GA-UNKNOWN, `13000`, `All`, both readmission fields `*`; all other non-key fields are `*`/`NA` as well.
- Transform path: `gv.add_keys()` at helper line 594, invoked at `transform.py:931`, verifies complete suppression and records `unknown_county_13000` before excluding the row.
- Gold: no `county_fips='13000'` row in `year=2024/counties.parquet`, or in any other partition; the three state rows remain the three independently published CMS rows.
- Result: MATCH — validly filtered, exactly once per year, without redistribution or a fabricated county.

### Check 5: Rate extremes

- Bronze: `gv_county_ga.json`, row 1444: Baker/`13007`, 2023, `All`, rate `0.4167`, count `20`. Row 1646: Dooly/`13093`, 2024, `All`, rate `0.0866`, count `11`.
- Transform path: source projection/casting at `transform.py:932`–`938`, rounding consistency at line 940, then unchanged values through final selection/dedup.
- Gold: corresponding 2023 and 2024 county rows have exactly `(0.4167, 20)` and `(0.0866, 11)`.
- Result: MATCH — global maximum and minimum rates are source-backed and within the possible domain. No unnecessary clipping or rescaling.

### Check 6: Count extremes

- Bronze: `gv_state_ga.json`, row 1: Georgia 2014 `All`, rate `0.1792`, count `43307`. `gv_county_ga.json`, row 26: Chattahoochee/`13053`, 2014 `All`, rate `0.1196`, count `11`.
- Transform path: the same projection/casting path; state geography keys are NULL and county codes stay strings.
- Gold: `year=2014/states.parquet` has `(NULL, NULL, 'all', 0.1792, 43307)` after year; the county file preserves `(13053, 'all', 0.1196, 11)` with NULL tract.
- Result: MATCH — maximum count and a minimum-count observation agree exactly with bronze.

### Check 7: Published state age-component reconciliation

- Bronze: `gv_state_ga.json`, 2024 Georgia rows: `<65` count `4494`, `>=65` count `23834`, `All` count `28328`; rates respectively `0.2619`, `0.1735`, `0.1833`.
- Transform path: `check_age_partition()` at `transform.py:365` checks the component sum and that the all-age rate lies between the component rates. It does not create an aggregate row.
- Gold: `year=2024/states.parquet` preserves all three; recomputation gives `4,494 + 23,834 = 28,328` and `0.1735 <= 0.1833 <= 0.2619`. Earliest-year cross-check: `13,143 + 30,164 = 43,307`; 2018: `12,361 + 30,926 = 43,287`. All 11 years pass.
- Result: MATCH — source aggregates and components reconcile. No served rows collapse or aggregate in this transform, so no derived-output aggregation formula requires a separate trace. The all-age rate is not an arithmetic mean of the bracket rates.

## Notes

- This review audits the frozen local CMS release. It does not assert that a newer source release has been acquired or approve this topic for serving.
- CMS's dictionary describes the suppression threshold in beneficiaries/service users. The audit treats each `*` as an unknown value and does not infer an event-count bound or fill it from another cell; 11 is the minimum observed published readmission count.
- The count/rate rounding check establishes compatibility with an integer denominator; it neither recovers nor publishes the actual admissions denominator. No derived denominator is stored or recommended for pooling.
- The first 484 characters of served limitations contain complete sentences covering Original Medicare scope, the contemporary Medicare Advantage caveat, planned/unplanned and unadjusted readmissions, and suppression. Current generated limitations and usage match the contract exactly.
- Only this report was created. The audit did not invoke transform `main()`, export, manifest writing, contract emission or validator-report writing. Read-only in-memory transformation functions were used only after independent raw-JSON reconciliation.
