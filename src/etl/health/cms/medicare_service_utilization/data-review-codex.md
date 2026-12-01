# Data Review: medicare_service_utilization

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: An independent reconstruction from every bronze data row and all 23 utilization columns matches all 40,986 gold rows and both metrics exactly; no unexplained loss, duplication, recoding, or nullification was found.

## Summary

- Review date: 2026-10-30 (America/New_York; audit started at 03:54 UTC on 2026-10-30, before local midnight).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `health/cms/medicare_service_utilization` only.
- Artifact freshness: FRESH — all five source-file SHA-256 checksums match the bronze profile; the current transform and shared helper predate the manifest, contract and passing validation; actual output matches current authored columns, mappings and layout.
- Coverage: 1,793 bronze observations, 11 valid exclusions, 1,782 retained observations, 23 service/unit columns per observation, 40,986 gold observations across 22 Parquet files and 2014–2024.
- Independent verification: Built expected natural keys and metric values directly from JSON using a separate service-prefix/unit interpretation, without calling the transform's reader, reshaper, casting, deduplication or export functions. Compared every expected key, rate, denominator and null to actual Parquet. Missing keys: 0; extra keys: 0; duplicate keys: 0; rate/denominator mismatches: 0.
- No prior Claude or Codex review was read. Only this report was written; transformation, contract, validation, bronze and gold artifacts were not changed.

## Files Reviewed

- Transform: `src/etl/health/cms/medicare_service_utilization/transform.py`.
- Shared reader, keys, service vocabulary and checks: `src/etl/health/cms/_geographic_variation.py`.
- Contract: `contracts/health/medicare_service_utilization.odcs.yaml`.
- Bronze directory: `data/bronze/health/cms/geographic_variation/`, resolved through this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze data: `gv_state_ga.json` (33 rows) and `gv_county_ga.json` (1,760 rows), both inspected in full; one consistent 246-column schema throughout.
- Bronze metadata/documentation: `dataset_meta.json`, `2014-2024 Original Medicare Geographic Variation Data Dictionary.pdf`, `Original Medicare Geographic Variation Public Use File Methods Paper.pdf`, `bronze-data-structure.md`, and source inventory/provenance context. The metadata and PDFs document the release and measures rather than supply additional fact rows.
- Gold files: every `data/gold/health/medicare_service_utilization/year={2014..2024}/{counties,states}.parquet` file.
- Manifest: `data/gold/health/medicare_service_utilization/_transform_manifest.json`.
- Validation report: `data/gold/health/medicare_service_utilization/_validation.json`.
- Dimension: `data/gold/_dimensions/counties.parquet` (159 unique county FIPS).
- Supporting instructions: root/domain/ETL instructions, `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md` C4, cleaning standards and checklist, and the bronze-structure, transform, review, fix-loop and full-pipeline workflow skills. Read the schema-hash implementation in `src/utils/contract_emitter.py` and independently recomputed the contract hash.

## Contract Verification

- Schema/parquet column match: PASS — all 22 files have exactly the eight contract properties in order: `year`, `county_fips`, `tract_geoid`, `age_bracket`, `service`, `volume_unit`, `volume_per_1000_beneficiaries`, `num_om_beneficiaries`. The transform's current in-memory `build_columns()` declaration agrees with the contract's names, order and enums.
- Column roles and grain: PASS — `year`, two geography FKs, three categoricals and two metrics. Natural grain is `(year, county_fips, tract_geoid, age_bracket, service, volume_unit)`; primary-key positions are 1–6. State geography keys are null, county rows carry their original five-character FIPS, and `tract_geoid` is always null. Nullable geography therefore represents detail level rather than an unmatched lookup.
- Metric units and derived quality checks: PASS — headline rate is `Float64`, `rate_per_population`, per 1,000 Original Medicare beneficiaries; denominator is `Int64`, `count`, with `metric_component: denominator`. The source publishes no utilization numerator count, and none is fabricated. Rates retain their published scale and are not divided by 100. Nonnegative checks are authored; no finite maximum is appropriate for repeated events per 1,000 people.
- Categorical enums: PASS — exact agreement between source-derived categories, explicit maps, manifest, authored declarations and Parquet: 3 age brackets, 17 services, 5 volume units and 23 valid service/unit pairs. Independently recalculated all categorical `value_coverage` entries and found no disagreement.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning, `health/medicare_service_utilization/year={year}/{detail}.parquet`, and coherent `local_gold` and S3 server paths. Available years are exactly 2014–2024 with no gaps. Contract identity is `health.medicare_service_utilization`, domain `health`, sub-topic `cms`, status `active`.
- Foreign-key descriptors: PASS — `county_fips` targets global counties on `county_fips`; `tract_geoid` targets global tracts on `tract_geoid`. All 159 populated county keys resolve; there are no populated tract keys. No education/composite school keys apply.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the current properties plus grain gives `0870c5205bdab185fc494ca90d6483b5d0cd96edd28ee0c19c41473481f7ada5`, exactly the recorded hash.
- Consumer semantics: PASS — `age_bracket` declares `all` as its total; service and unit have no totals and both carry `non_additive` declarations explaining overlapping care and repeated denominators. The dependent filter documents valid unit/service combinations. Usage instructs consumers to fix one service/unit, pin all ages for county comparisons, and pool only published county rates with beneficiary weights.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T02:53:16.028185+00:00`; validation timestamp `2026-10-30T02:53:16.183576+00:00`; `passed: true`. Current transform modification precedes both artifacts.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — recorded summary is 22 pass, 0 fail, 0 warning. Required schema/grain/quality/FK/vocabulary checks are present and pass. Actual schema, unique keys, geography and county FK resolution were also checked independently.
- Validator warnings explained: N/A — none recorded. Independent year-level null counts match source suppression, not era-specific parse or mapping failures.
- §15b quality-check coverage (cross-column invariants authored): PASS — 21 contract SQL checks cover allowed categories, nonnegative metrics, days versus stays, co-suppression of service units, valid service/unit pairs, per-year shape, state versus published county implied volume, state publication, age-bracket reconciliation, denominator completeness/minimum/consistency, release years, state/county-only geography and state-only age splits. Executed every contract query in an in-memory DuckDB connection over current Parquet: `non_empty = 40986`; all other 20 violation counts = 0. No validation output was rewritten.

## Manifest Verification

- Files processed coverage: PASS — exactly the two fact-bearing JSON files, recorded as 33 state and 1,760 county rows with the same 246 source headers. Their manifest file-level year `2024` labels the multi-year release, not the only year processed: the separate yearly ledger and actual data contain all 11 years. `dataset_meta.json` is read for release/header metadata; the PDFs are documentary inputs.
- Categorical and recode coverage: PASS — inspected every age mapping and all 23 source-column mappings for both service and unit, including irregular `PRCDR_EVNTS_PER_1000_BENES`. Every categorical has `unmapped_count = 0`, no unmapped values, and exact gold-value agreement. No fallback categories are introduced.
- Row-count reconciliation: PASS — `total_bronze = 1793`, `total_gold = 40986`, `total_filtered_explicit = 11`, reason `unknown_county_13000`. Each year is `(163 - 1) * 23 = 3726` gold rows. Manifest `total_filtered = 0` is its derived bronze-minus-gold field for this expanding transform; explicit removals are correctly recorded separately and are not zero.
- Metric stats sanity: PASS — independently recalculated all 22 metric/year summaries, including non-null count, null count/share, min, max and mean: 0 mismatches. Rate range is 0–21,062.4093; denominator range is 137–948,452. There are 3,830 null rates, all source `*`, and no null denominators. The source rate columns contain no `NA` on retained rows.
- Read-loss accounting: PASS — raw JSON array lengths equal parsed/file counts and independent observations. No read-loss event is recorded; no unexplained or unacknowledged loss exists.

## Row and Join Accounting

- Bronze file/year disposition: PASS — 33 state observations survive; 1,760 county observations contain 11 fully suppressed unknown-county rows, leaving 1,749 real-county observations. All five non-profile source files have a disposition: two data arrays, one release/header metadata file, two source-definition PDFs.
- Filter accounting: PASS — only 11 `BENE_GEO_CD = 13000` / `GA-UNKNOWN` observations are excluded, exactly one per year. Each has 217 `*` and 24 `NA` metric cells and is not one of Georgia's 159 counties. No valid real-county row or state age bracket is removed. Filters used for diagnostic checks and prose do not filter the exported fact frame.
- Join accounting: PASS — the county-name check has 159 distinct left FIPS/name pairs and 159 unique right dimension keys; 159 matches, 0 missing keys, 0 name mismatches, 0 unused dimension counties, no multiplication. It is a verification join, not a source of fact metrics. The users cross-check joins 32,076 non-day rate rows to 30,294 unique place/year/age/service user keys: every left key matches, every right key is used, and the expected many-to-one relationship preserves 32,076 rows. Two home-health units legitimately reuse one users row. The dialysis prose join has unique years 2020 and 2024 on both sides, 2 matches and no loss. The state-versus-county diagnostic join has 11 unique years on each side, 11 matches and no loss. None of these joins introduces or replaces exported rates.
- Deduplication accounting: PASS — source `(YEAR, BENE_GEO_CD, BENE_AGE_LVL)` duplicate groups = 0 in each file and combined. Reshaping creates one unique natural key per original row/source column; all 40,986 expected pre-dedup keys and actual post-dedup keys are unique. The documented published-rate/larger-rate tie-break therefore removes 0 rows. No legitimate subgroup is collapsed.
- Aggregation/unpivot accounting: PASS — each retained source row expands into exactly 23 published service/unit pairs; no cartesian service/unit grid is fabricated. State age brackets produce 69 rows per year and 159 counties produce 3,657. No source observations are aggregated into new gold totals. Diagnostic pivots/sums check existing published state and unit rows only; the formula trace below recomputes an age partition independently.

| Year | Bronze state | Bronze county | Unknown excluded | Retained wide | Gold states | Gold counties | Gold total | Null rates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2014 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 304 |
| 2015 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 308 |
| 2016 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 316 |
| 2017 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 314 |
| 2018 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 322 |
| 2019 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 332 |
| 2020 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 356 |
| 2021 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 382 |
| 2022 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 402 |
| 2023 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 390 |
| 2024 | 3 | 160 | 1 | 162 | 69 | 3,657 | 3,726 | 404 |
| Total | 33 | 1,760 | 11 | 1,782 | 759 | 40,227 | 40,986 | 3,830 |

Every service/unit below has 1,782 gold rows: 33 state rows and 1,749 county rows, including rows whose rate is suppressed. Each pair has exactly 3 state rows and 159 county rows in every year. All suppressed cells below are county cells; every row's denominator is preserved.

| Bronze rate column | Gold service | Gold volume_unit | Null rates |
| --- | --- | --- | ---: |
| `IP_CVRD_STAYS_PER_1000_BENES` | inpatient | stays | 0 |
| `IP_CVRD_DAYS_PER_1000_BENES` | inpatient | days | 0 |
| `OP_VISITS_PER_1000_BENES` | outpatient | visits | 0 |
| `ASC_EVNTS_PER_1000_BENES` | ambulatory_surgery_center | events | 3 |
| `SNF_CVRD_STAYS_PER_1000_BENES` | skilled_nursing_facility | stays | 53 |
| `SNF_CVRD_DAYS_PER_1000_BENES` | skilled_nursing_facility | days | 53 |
| `IRF_CVRD_STAYS_PER_1000_BENES` | inpatient_rehabilitation_facility | stays | 524 |
| `IRF_CVRD_DAYS_PER_1000_BENES` | inpatient_rehabilitation_facility | days | 524 |
| `LTCH_CVRD_STAYS_PER_1000_BENES` | long_term_care_hospital | stays | 1,167 |
| `LTCH_CVRD_DAYS_PER_1000_BENES` | long_term_care_hospital | days | 1,167 |
| `HH_EPISODES_PER_1000_BENES` | home_health | episodes | 9 |
| `HH_VISITS_PER_1000_BENES` | home_health | visits | 9 |
| `HOSPC_CVRD_STAYS_PER_1000_BENES` | hospice | stays | 52 |
| `HOSPC_CVRD_DAYS_PER_1000_BENES` | hospice | days | 52 |
| `EM_EVNTS_PER_1000_BENES` | evaluation_and_management | events | 0 |
| `PRCDR_EVNTS_PER_1000_BENES` | procedures | events | 0 |
| `TESTS_EVNTS_PER_1000_BENES` | tests | events | 0 |
| `IMGNG_EVNTS_PER_1000_BENES` | imaging | events | 0 |
| `DME_EVNTS_PER_1000_BENES` | durable_medical_equipment | events | 0 |
| `OP_DLYS_VISITS_PER_1000_BENES` | outpatient_dialysis_facility | visits | 202 |
| `FQHC_RHC_VISITS_PER_1000_BENES` | fqhc_and_rural_health_clinic | visits | 14 |
| `AMBLNC_EVNTS_PER_1000_BENES` | ambulance | events | 1 |
| `TRTMNTS_EVNTS_PER_1000_BENES` | treatments | events | 0 |

## Field Lineage and Source-column Disposition

| Gold field | Source or constant | Verified transformation |
| --- | --- | --- |
| `year` | `YEAR` | Strict `Int32` conversion of calendar years 2014–2024. |
| `county_fips` | `BENE_GEO_CD`, qualified by `BENE_GEO_LVL` | Original string on County rows; null on State rows. Unknown `13000` is excluded. |
| `tract_geoid` | Documented domain constant | Typed string null on every row; this release has no tract observations. |
| `age_bracket` | `BENE_AGE_LVL` | `All -> all`, `<65 -> under_65`, `>=65 -> 65_plus`; county rows are all ages only. |
| `service` | Source rate column's CMS service prefix | Explicit 17-service mapping, exhaustively listed above. |
| `volume_unit` | Source rate column's stays/days/visits/episodes/events suffix | Explicit source-column mapping; only the 23 actually published pairs exist. |
| `volume_per_1000_beneficiaries` | Corresponding rate column in table above | Numeric value preserved exactly as `Float64`; `*`/`NA` become null. No inferred numerator, zero fill, rescaling or recalculation. |
| `num_om_beneficiaries` | `BENES_OM_CNT` | Original integer denominator preserved as `Int64` and repeated across that source row's 23 service/unit observations. |

All 246 source columns are accounted for: 5 identifiers, 23 volume rates, 1 denominator and 217 explicitly classified out-of-family columns. The latter are 4 enrollment-context, 8 beneficiary-mix, 144 payment, 34 service-user, 2 readmission, 3 ER and 22 PQI columns. These exclusions match `source_columns_not_in_gold()` and manifest classifications. Service-user counts/share measure people rather than care volume and are explicitly left for a separate family; no payment, ER, readmission, demographic-mix or PQI figure is silently substituted into this topic. The original bronze classification's proposed age exclusion is superseded by the current transform's explicit decision to retain state age brackets, not by an unexplained artifact change.

## Reconciliation Checks

- Artifact freshness: PASS — source inventory and all five profile checksums match; 22 expected nonempty files, no unexplained Parquet output; source-to-gold reconciliation is exact.
- Contract freshness: PASS — current authored columns/enums, current Parquet, contract schema hash and passing validation agree; no `_metadata.json` dependency.
- Year coverage: PASS — all years 2014–2024 at both served levels; no unexpected years or missing source era. Every row in both arrays has the same 246-key schema, so there is only one schema era.
- Row preservation: PASS — exact key-set equality for `(1793 - 11) * 23 = 40986`, including every suppressed observation.
- Column coverage: PASS — complete lineage above and explicit source-family exclusions account for all 246 headers.
- Recode accuracy: PASS — all three age recodes and all service/unit maps match actual source values and column meanings; no unknown/default/pass-through branch.
- Asian-family demographic recodes (§5b): N/A — no racial demographic is served; source beneficiary-mix percentages remain in bronze as another family.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A for `demographic`; no such column. The applicable age categorical explicitly identifies `all` as the total, and the two state brackets partition it without an additional synthesized bucket.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization/collisions; no source-key collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified actual order and dtypes in all 22 files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — eight declared columns only; county geography uses the required FIPS FK, and no label/crosswalk/dimension attribute leaks into facts.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS for applicable health/count/rate naming; education-specific cases are N/A. Count uses `num_`; rate states its per-1,000 scale.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — utilization columns become service/unit rows; years are values, not wide columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS for applicable `county_fips`; all 159 resolve. `tract_geoid` is entirely null; school/district/demographic FKs are N/A.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — exactly one headline metric, correct component designation, enums, totals, non-additivity, dependent filters and FK descriptors. No public-serving approval is implied by this review.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — source suppression inherited; zeros preserved; no impossible negative values, unacknowledged read loss or unexplained nullification. Shared geography nulling, collision guard, explicit dedup sort, final-frame manifest stats, null-spike checks, output validation and final contract-driven validation are present. JSON source reading is audited directly rather than assumed to be safe from a CSV-reader convention.

## Spot Checks

### Check 1: Earliest-year statewide rate

- Bronze: `data/bronze/health/cms/geographic_variation/gv_state_ga.json`, `(YEAR=2014, BENE_GEO_CD=13, BENE_AGE_LVL=All)`: `IP_CVRD_STAYS_PER_1000_BENES=276.1637`, `BENES_OM_CNT=948452`.
- Transform path: `build_gold()` at `transform.py:1315`, `VOLUME_COLUMNS` at `transform.py:221`, `to_long()` at `transform.py:392`, shared `add_keys()` and `cast_values()`.
- Gold: `data/gold/health/medicare_service_utilization/year=2014/states.parquet`, `(county_fips=NULL, tract_geoid=NULL, age_bracket=all, service=inpatient, volume_unit=stays)`: rate `276.1637`, denominator `948452`.
- Result: MATCH — preserved and reshaped; source statewide value is not recomputed from counties.

### Check 2: Latest-year statewide rate

- Bronze: `gv_state_ga.json`, `(2024, 13, All)`: inpatient stays `224.0577`, Original Medicare beneficiaries `716088`.
- Transform path: same source-column reshape/cast as Check 1, with `YEAR` retained.
- Gold: `year=2024/states.parquet`, all-age inpatient/stays: `224.0577`, `716088`.
- Result: MATCH — latest and earliest years share the same verified schema and natural scale.

### Check 3: Irregular procedure column and state age mapping

- Bronze: `gv_state_ga.json`, `(2024, 13, <65)`: `PRCDR_EVNTS_PER_1000_BENES=1974.6281`, `BENES_OM_CNT=66491`.
- Transform path: `volume_sources()` at `transform.py:343`, shared `source_column()` exception for `PRCDRS_EVNTS_... -> PRCDR_EVNTS_...`, `to_long()`, and strict age map `<65 -> under_65`.
- Gold: `year=2024/states.parquet`, `(under_65, procedures, events)`: `1974.6281`, `66491`, null county/tract keys.
- Result: MATCH — irregular source spelling does not cause a missing metric or skipped age row.

### Check 4: Suppressed value stays null on a retained row

- Bronze: `gv_county_ga.json`, `(2014, GA-Atkinson, 13003, All)`: `IRF_CVRD_STAYS_PER_1000_BENES=*`, `BENES_OM_CNT=917`.
- Transform path: `build_gold()` rate `cast_values()` call; shared marker handling at `_geographic_variation.py:721`.
- Gold: `year=2014/counties.parquet`, `(13003, all, inpatient_rehabilitation_facility, stays)`: rate `NULL`, denominator `917`; corresponding days rate is also null.
- Result: MATCH — suppression is preserved; the observation and its valid denominator survive.

### Check 5: Published zero is distinct from suppression

- Bronze: same Atkinson 2014 source row: `LTCH_CVRD_STAYS_PER_1000_BENES=0`, `BENES_LTCH_CNT=0`, denominator `917`.
- Transform path: marker-only nulling in `cast_values()` and `check_users()` at `transform.py:484`.
- Gold: `year=2014/counties.parquet`, `(13003, all, long_term_care_hospital, stays)`: `0.0`, `917`.
- Result: MATCH — a real zero is not nulled. Across all 129 non-day zero-rate observations, source service users are also zero; suppression-status mismatches are 0 across the users join.

### Check 6: Large valid rate is not clipped or percentage-scaled

- Bronze: `gv_county_ga.json`, `(2024, GA-Miller, 13201, All)`: `FQHC_RHC_VISITS_PER_1000_BENES=6000`, `BENES_OM_CNT=559`.
- Transform path: FQHC/RHC service mapping, visits unit, unscaled `Float64` cast; denominator is not all Medicare enrollment.
- Gold: `year=2024/counties.parquet`, `(13201, all, fqhc_and_rural_health_clinic, visits)`: `6000.0`, `559`.
- Result: MATCH — implied volume is `6000 * 559 / 1000 = 3354` visits; repeated visits can exceed the beneficiary count.

### Check 7: Explicit excluded-row disposition

- Bronze: `gv_county_ga.json`, `(2014, GA-UNKNOWN, 13000, All)`: all 241 metric fields are markers (217 `*`, 24 `NA`). Exactly one such row occurs in each of the 11 years.
- Transform path: `build_gold()` invokes shared `add_keys()`; `_geographic_variation.py:609–624` verifies complete suppression and records the `unknown_county_13000` filter.
- Gold: no `county_fips=13000` observation exists in any partition; all 159 valid counties remain each year.
- Result: MATCH — valid documented exclusion, 11 rows before the 23-fold expansion, not silent loss of a real county.

### Check 8: Formula-level age-partition reconciliation

- Bronze: `gv_state_ga.json`, 2024 inpatient stays: all ages `224.0577 / 716088`; under 65 `262.622 / 66491`; age 65+ `220.1103 / 649597` (rate / beneficiaries).
- Transform path: shared age map and `check_age_partition()` at `transform.py:589`; output retains published rows, while the diagnostic compares rounded implied volumes and denominator sums.
- Gold: all three source pairs match exactly in `year=2024/states.parquet`. Denominators reconcile: `66491 + 649597 = 716088`. Rounded implied stays reconcile: `round(262.622 * 66491 / 1000) = 17462`; `round(220.1103 * 649597 / 1000) = 142983`; sum `160445 = round(224.0577 * 716088 / 1000)`.
- Result: MATCH — the beneficiary-weighted rate from rounded published subgroup rates is `224.05764368499405`, within `0.0001` of the published all-age rate. All 253 year/service/unit age partitions pass the authored contract check. There is no collapsed-row gold calculation; these are source totals independently reconciled to source components.

### Check 9: Home-health trend break is preserved and disclosed

- Bronze: statewide all-age home health in `gv_state_ga.json`: 2019 episodes `149.8303`, visits `2444.2639`; 2020 episodes `243.1989`, visits `2152.3354`, each per 1,000 beneficiaries.
- Transform path: distinct home-health episode/visit mappings, `home_health_pdgm_facts()` at `transform.py:658`, and contract unit/usage/limitations declarations.
- Gold: the corresponding two unit rows in each year's `states.parquet` retain all four published values; visits per episode are approximately `16.31` and `8.85`, matching the manifest.
- Result: MATCH — the break is neither normalized away nor mislabeled as percentage scaling. CMS confirms the 2020 change from 60-day payment episodes to 30-day periods; the contract warns against comparing episode rates across that break and directs trend users to visits. [CMS Home Health PPS](https://www.cms.gov/medicare/payment/prospective-payment-systems/home-health).

## Notes

- All five bronze SHA-256 values match the profile, including both JSON arrays, release metadata and both source PDFs. No source refresh or transformation rerun is required to make this review current.
- The full-cell comparison includes 37,156 published rates plus 3,830 source-suppressed null rates, and all 40,986 denominator cells. Numeric ranges, null shares and schema-coverage metadata were independently reconciled, rather than accepted from the passing validator alone.
- The 30,042 published non-day rates with published source users have no implied rounded event count below the users count, and no rate/user suppression disagreement. The 32,076-row users diagnostic does not alter served data.
- The original bronze profile contains proposed age filtering and the source catalog includes older build row totals. Current code explicitly keeps state age brackets, and current bronze/manifest/contract/Parquet agree on 40,986 rows. These older descriptive statements do not demonstrate stale data or an accuracy defect in the transformation.
- Home-health payment-policy verification is supplemental; the bronze methods paper and dictionary establish the service/unit and Original Medicare denominator meanings. This audit does not independently prove the proposed causal explanation for the dialysis trend; the contract labels that explanation as likely and unconfirmed by CMS.
- No source observations collapse into newly calculated gold aggregates. Formula checks in this report verify the source's already-published totals and the transform's diagnostic logic. No numerator counts or suppressed residuals were added to gold.
- The review covers local artifacts and transformation accuracy. It does not approve the topic for serving, verify an R2 upload, or change any unrelated working-tree edits.
