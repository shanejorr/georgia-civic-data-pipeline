# Data Review: health_center_sites

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: Every current gold metric reconciles, but the transform discards the required site_type breakdown, merging service-only and administrative/service sites irreversibly.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both bronze checksums match the profiling inventory; current transform predates the manifest; validation follows the manifest and passes.
- Independently reconstructed every gold key and all 23,040 metric values across 7,680 rows from Python CSV records and decimal arithmetic. Zero value mismatches; maximum floating-point hours difference was 0.00000000000002.
- Separately evaluated the transform's pure reading/aggregation helpers in memory, without export or artifact writes: their output matches the saved gold exactly. The finding concerns lost source granularity, which the current contract and validator do not test.

## Files Reviewed

- Transform: `src/etl/health/hrsa/health_center_sites/transform.py` (1,361 lines).
- Contract: `contracts/health/health_center_sites.odcs.yaml`.
- Bronze CSV: `data/bronze/health/hrsa/health_center_sites/Health_Center_Service_Delivery_and_LookAlike_Sites_2026-10-24.csv` — all 19,476 national records, all 467 Georgia records, all 55 fields.
- Bronze dictionary: `data/bronze/health/hrsa/health_center_sites/Health_Center_Service_Delivery_and_LookAlike_Sites_Data_Download_Metadata.xlsx` — both sheets inspected; site-type, program, setting, location, status, hours and snapshot-date definitions checked directly.
- Bronze profiling/provenance: `data/bronze/health/hrsa/health_center_sites/bronze-data-structure.md` and `_provenance.md`.
- Gold: `data/gold/health/health_center_sites/year=2026/counties.parquet` (7,632 rows) and `states.parquet` (48 rows); no additional Parquet files.
- Manifest: `data/gold/health/health_center_sites/_transform_manifest.json`.
- Validation report: `data/gold/health/health_center_sites/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `contracts/_dimensions/counties.odcs.yaml` and `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting code: `src/etl/health/hrsa/download.py`; relevant paths in `src/utils/readers.py`, `transformers.py`, `crosswalks.py`, `metadata.py`, `contract_emitter.py`, `contract_reader.py`, `validators.py` and `vocabulary.py`.
- Supporting instructions: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/health-data-sources.md` C6.1, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the required cleaning/checklist, bronze, transform, review, fix and pipeline skill references.
- Independence: no existing Claude, Codex or Kimi review report was read.

## Contract Verification

- Schema/parquet column match: PASS — both files have the same nine columns, in contract order. Types: year Int32; county_fips, tract_geoid and the three categoricals String; the two site counts Int64; hours Float64. The current transform's authored column definitions reproduce contract types, nullability, descriptions, enums, roles, units, headline and null meanings.
- Column roles and grain: PASS — the declared grain is `(year, county_fips, tract_geoid, program, location_type, setting)`; geography FKs are nullable for state rows, other grain fields are populated, and all 7,680 tuples are unique. This accurately describes the narrower current output; the omitted source categorical is Fix 1.
- Metric units and derived quality checks: PASS — both site headcounts and additive weekly hours carry `count`; fractional hours remain Float64, with explicit hours descriptions. All three get non-negative checks. There is exactly one headline, `num_service_delivery_sites`, and no inappropriate metric components. All metrics describe the same site population/event.
- Categorical enums: PASS — program `{all, awardee, look_alike}`; location_type `{all, permanent, mobile_van, seasonal}`; setting `{all, other_clinic, school, unknown}`. Actual values equal the contract enums and source recodes plus the documented synthetic `all`. No `site_type` property is emitted (Fix 1).
- Detail levels and layout metadata: PASS — `counties`/`states`, default `counties`, year partition, local/S3 Parquet paths, year_range `2026-2026`, available_years `[2026]`, no gaps. Every categorical's value_coverage and total_row_years agree with the complete cube. Snapshot semantics explicitly name October 23, 2026, built, and October 24, retrieved.
- Foreign-key descriptors: PASS — county_fips -> global counties.county_fips and tract_geoid -> global tracts. Their targets and key types match the dimension contracts. State rows have both keys NULL; tract_geoid is NULL everywhere.
- Schema hash/version consistency: PASS — independently recomputed `7a209515a9efa1e13c19c5a58386ac2a7536ec1a5983d9e6579fd82867faeedc`; version `1.0.0`, appropriate for this unapproved initial topic.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-28T07:28:24.357795+00:00`; validation timestamp `2026-10-28T07:29:07.277786+00:00`; passed=true, 22 passes, 0 failures, 0 warnings. Transform mtime is `2026-10-28T07:28:20.144190+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — each named check passes. All 18 literal contract SQL queries were also executed read-only against the actual gold in an in-memory DuckDB connection: non_empty=7,680; all 17 violation counts=0.
- Validator warnings explained: N/A — none. No metric NULLs or year-to-year spike to explain; only one snapshot year exists.
- §15b quality-check coverage (cross-column invariants authored): PASS for the current three-axis cube — partition reconciliation on every axis, counties -> state, cube completeness, service subset bound, zero hours without service sites, 168 hours/site ceiling, non-null counts, always-null tracts and earliest snapshot year are enforced. Preserving site_type requires extending the partition/cube checks with that axis (Fix 1).

## Manifest Verification

- Files processed coverage: PASS — the one observation CSV is recorded with 19,476 rows and the exact 55-field header. The XLSX is a definitions-only workbook, deliberately excluded by discover_snapshots (lines 520-538), not skipped observations. The two Markdown files are documentation. One build year, one selected snapshot, no superseded snapshots or unexplained source files.
- Categorical and recode coverage: PASS for all applied recodes — source distinct values and every map entry inspected; zero unmapped values across program, location_type, setting and intermediate site_type. The recorded site_type values are real intermediate values, not served gold values; its ultimate omission is Fix 1.
- Row-count reconciliation: PASS — total_gold=7,680 exactly. Explicit non-Georgia filter=19,009. The manifest's derived total_filtered=11,796 is the shared tracker's national bronze-minus-gold calculation, not a count of source sites excluded; expansion and aggregation explain the difference in the ledger below.
- Metric stats sanity: PASS — recomputed stats agree with the manifest's four-decimal rounding. Site counts range 0-448 and 0-467; hours 0-17,610.14; all 7,680 entries of each metric are non-null. Means are 0.9333333333, 0.9729166667 and 36.6877916667 respectively. No suppression, impossible values, fabrication or unacknowledged read-loss event was found.

### Exhaustive recode disposition

| Source field | Georgia raw values/counts -> canonical values | Disposition |
|---|---|---|
| Health Center Type | FQHC 462 -> awardee; FQHC Look-Alike 5 -> look_alike | Both categories preserved; awardee is correctly distinguished from Look-Alike, while all includes both. |
| Health Center Location Type Description | Permanent 384 -> permanent; Mobile Van 43 -> mobile_van; Seasonal 40 -> seasonal | Preserved. Dictionary Unknown -> unknown is mapped but unobserved; it is not fabricated into gold. |
| Health Center Service Delivery Site Location Setting Description | All Other Clinic Types 374 -> other_clinic; School 84 -> school; Unknown 9 -> unknown | Preserved. Unknown is an explicit HRSA label on nine administrative-only sites, not a fallback. |
| Other national/dictionary settings | Hospital -> hospital; Nursing Home -> nursing_home; Domestic Violence -> domestic_violence; Correctional Facility -> correctional_facility; Transitional Care in Carceral Setting -> transitional_care_in_carceral_setting; Tribal -> tribal | Semantically correct mappings; no Georgia records in these categories. Their omission and zero counts are documented. |
| Health Center Type Description | Service Delivery Site 418 -> service_delivery; Administrative/Service Delivery Site 30 -> administrative_service_delivery; Administrative 19 -> administrative | Mapping is correct, but only a delivers_services boolean survives into aggregation. Pure-service and combined-use categories cannot be recovered (Fix 1). |

## Row and Join Accounting

- Bronze file/year disposition: PASS — the CSV's one build date `10/23/2026` determines year 2026; the filename is the next day's retrieval date. Both methods select the same current year. There is no historical reconstruction from a site's scope-added date.
- Filter accounting: PASS — 19,009 national records are outside Georgia; all 467 retained rows agree on county prefix 13, state abbreviation GA and state FIPS 13. Independent disagreement counts are both zero. All retained sites are Active and have unique site IDs. Administrative-only sites are retained in num_sites, not filtered away.
- Join accounting: PASS — 137 distinct source county/name pairs join to 159 unique dimension keys, yielding 137 matched pairs, zero missing keys or name mismatches, and no multiplication. The 22 dimension counties with no source site appropriately seed zeros. Cross joins produce 1 year x 160 places x 3 programs x 4 locations x 4 settings = 7,680 unique scaffold keys. The aggregate right side has 1,470 unique keys, all present in the scaffold. The null-equal left join matches every aggregate once and leaves 6,210 legitimate empty cells, filled with zeros; output stays 7,680.
- Deduplication accounting: PASS — 0 duplicated Georgia site IDs; 0 duplicate scaffold/final natural keys. Direct in-memory before/after dedup counts are both 7,680. Only one snapshot exists, so snapshot tie-breaking excludes nothing. No legitimate source observation is lost through dedup.
- Aggregation/unpivot accounting: PASS arithmetically; FAIL for retained categorical granularity (Fix 1). Each site contributes to its own value or `all` on three axes, at two geography levels: 467 x 8 x 2 = 7,472 contributions, collapsed to 1,470 populated cells, then scaffolded to 7,680. There is no source-wide unpivot, percentage calculation or weighted average. Concrete collapsed-row recomputations appear below.

| 2026 step | Rows | Explanation |
|---|---:|---|
| CSV records read | 19,476 | Independent CSV records, physical lines and native reader counts agree. |
| Outside-Georgia records removed | 19,009 | Exact state/county filter, recorded explicitly. |
| Typed Georgia sites | 467 | 418 service-only + 30 administrative/service + 19 administrative-only. |
| Expanded county/state contributions | 7,472 | Each site enters 8 subtotal cells at each of 2 geography levels. |
| Populated aggregate cells | 1,470 | Grouping by the current gold axes. |
| Empty scaffold cells added | 6,210 | No matching source site; counts and service hours are real zero. |
| Complete cube before/after dedup | 7,680 / 7,680 | No rows removed. |
| County / state Parquet output | 7,632 / 48 | All 159 counties, 48 cells each; same 48 state cells. |

### Metric reconciliation at state level

The other two categorical axes are pinned to `all` in each breakdown; these are alternative subtotal views, not rows to add together.

| Breakdown | Service sites | All sites | Service-site hours/week |
|---|---:|---:|---:|
| All | 448 | 467 | 17,610.14 |
| Awardee | 443 | 462 | 17,412.64 |
| Look-Alike | 5 | 5 | 197.50 |
| Permanent | 365 | 384 | 15,501.14 |
| Mobile van | 43 | 43 | 931.50 |
| Seasonal | 40 | 40 | 1,177.50 |
| Other clinic | 364 | 374 | 14,797.87 |
| School | 84 | 84 | 2,812.27 |
| Unknown setting | 0 | 9 | 0.00 |

Hours from the actual service-only records sum to 16,314.77; combined administrative/service records add 1,295.37, yielding 17,610.14. The nine administrative-only records with listed hours total 371.00 and ten administrative-only records have blank hours. Excluding those office hours is consistent with the explicitly defined service-hours metric; no patient-service site has missing hours. The raw listed hours over every Georgia site are 17,981.14, so the 371.00 difference is fully accounted for.

## Reconciliation Checks

- Artifact freshness: PASS — both profiled SHA-256 checksums match actual bronze bytes. CSV `9d1a6c342ee2121b6690e42dcedc7c4e779c0b7626eda362ffde73106000e0a9`; dictionary `46b2f638489b4058aa36a802ba16d5935f4d0961ed99b127e9185f18744cfa3f`. Source/transform/contract/manifest/validation/gold fingerprints were checked again before completing the report.
- Contract freshness: PASS — current authored definitions and saved Parquet agree, with no legacy metadata dependency. No gold README is expected: current write_data_dictionary explicitly retired it.
- Year coverage: PASS — exactly 2026 from the one actual HRSA build date; no unsupported earlier years or extra partitions.
- Row preservation: PASS — every Georgia site contributes once per intended subtotal/geography cell; every non-Georgia record is intentionally excluded. All 7,680 expected keys and every metric value were reconciled independently.
- Column coverage: FAIL — the bronze report classifies Health Center Type Description as fact_categorical site_type (line 156); pure-service versus combined administrative/service use is lost (Fix 1). Other required source fields have the lineage shown below.
- Recode accuracy: PASS — all observed mappings and unobserved explicit map entries agree with the raw labels/dictionary. No uncontrolled fallback or label silently assigned to other/unknown.
- Asian-family demographic recodes (§5b): N/A — no demographic source axis or gold column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization/collisions.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — year, county_fips, tract_geoid, program, location_type, setting, num_service_delivery_sites, num_sites, site_hours_per_week.
- Forbidden columns absent (topic, detail_level, names, census IDs, §11/§12): PASS — no names, site identifiers, contact details, coordinates, organization attributes, geography labels or redundant structural columns in Parquet.
- Canonical column vocabulary (§16): PASS — snake_case and descriptive num_* headcounts; no forbidden variants. Fractional weekly hours describe a quantity, not a site headcount.
- Shared categorical utilities applied (§10a): N/A — no grade_level, academic subject or demographic column.
- Tidy long format (§9): PASS for the emitted breakdowns — categorical values are rows; the two counts are a subset hierarchy and hours are a same-site statistic. Loss of an additional source axis is tracked separately as Fix 1.
- FK keys present in dimension tables (§13): PASS — every one of the 159 served county keys resolves; 137 are observed in bronze and 22 represent real zeros. No populated tract, district, school or demographic keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL for source coverage — the three emitted filters and county joins are accurate, but consumers cannot filter or break down site_type despite real source distinctions. See Fix 1.
- Standards compliance (remaining §1-§16 items): FAIL only for Fix 1's categorical loss. Native reader suppression conversions affect excluded fields only; all used Georgia fields are free of suppression markers. Header/era checks, explicit maps, collision guard, typed IDs, geography nulling, final-frame manifest statistics, null-spike check, pre-export validation and final contract-driven validation are present. All 1,071,180 parsed field values match independent CSV records after documented blank/suppression normalization.

### Field-level lineage and exclusions

| Gold field / bronze classification | Actual lineage and disposition |
|---|---|
| year / fact_key | Single Data Warehouse Record Create Date -> parsed build year 2026; documented override of the profile's filename-date suggestion. |
| county_fips / fact_key | State and County Federal Information Processing Standard Code, preserved as five-character string; NULL on derived state rows. |
| tract_geoid / standard domain FK | Typed NULL constant; this topic aggregates by county, not tract. |
| program / fact_categorical | Health Center Type -> explicit two-value map; `all` is the declared total. |
| location_type / fact_categorical | Health Center Location Type Description -> explicit map; `all` total. |
| setting / fact_categorical | Health Center Service Delivery Site Location Setting Description -> explicit map; `all` total. |
| site_type / fact_categorical | Health Center Type Description -> correct intermediate map, then discarded in site_rows.select; only a two-class boolean remains (Fix 1). |
| num_service_delivery_sites / derived metric | Sum of membership in the service-only or administrative/service site types; 418 + 30 = 448 statewide. |
| num_sites / fact_metric | Count of all source site records; 467 statewide. No population or size weights. |
| site_hours_per_week / optional fact_metric | Sum of Operating Hours per Week over service-delivering sites; decimals preserved; propagate NULL if a service site's hours are missing. Empty cells are 0. Administrative-only hours are explicitly outside this metric. |
| Site and organization IDs, labels, addresses, coordinates, congressional fields | Excluded as site-level/organization attributes or public-official names; facility grain is explicitly deferred by the health domain. Site ID is still used to establish input uniqueness. |
| County/state names and state FIPS | County names/FIPS are validated; labels live in the county dimension. State codes are cross-checks for the Georgia filter. |
| Operator, grantee type, schedule, calendar, border flags, added-to-scope date, status, code columns, blank trailing column | Optional operator classification is explicitly deferred; schedule/calendar are mostly unknown; others are organization descriptors, redundant metadata or constants. All 467 Georgia statuses are Active. Their exclusion is code-backed and does not change the defined current metrics. |

## Spot Checks

CSV line numbers include the header as line 1. All examples refer to `data/bronze/health/hrsa/health_center_sites/Health_Center_Service_Delivery_and_LookAlike_Sites_2026-10-24.csv`. County results are in `data/gold/health/health_center_sites/year=2026/counties.parquet`; state results are in `states.parquet`. Every example has year=2026 and tract_geoid=NULL.

### Check 1: Look-Alike collapsed-row formula

- Bronze: Seminole 13253, Look-Alike, Permanent, All Other Clinic Types: line 6170 BPS-LAL-024884 is Administrative/Service Delivery Site with 41.50 hours; line 6454 BPS-LAL-036250 is Service Delivery Site with 40.00; line 10881 BPS-LAL-035194 is Administrative/Service Delivery Site with 40.00.
- Transform path: site_rows (684-740) -> _expand (748-771) -> build_cube (783-832).
- Gold: `(13253, look_alike, permanent, other_clinic)` has 3 service sites, 3 all sites and 121.50 hours = 41.50 + 40.00 + 40.00. All three source records are preserved in counts/hours; their two site types are no longer distinguishable.
- Result: MATCH for metrics; lost categorical distinction is Fix 1.

### Check 2: Blank administrative hours, explicit Unknown setting

- Bronze: line 393, BPS-H80-039744, Dougherty 13095, awardee, Permanent, Unknown setting, Administrative, blank operating hours. This is the sole source record in that full cell.
- Transform path: explicit Unknown -> unknown map and service-type boolean at 723-734; service-only hours aggregation and empty-service sum at 791-832.
- Gold: `(13095, awardee, permanent, unknown)` = 0 service sites, 1 all site, 0.0 service hours. The record is retained as an office; the blank office-hours field does not null a service-hours sum.
- Result: MATCH.

### Check 3: Mobile-site aggregation

- Bronze: lines 279 and 2877, BPS-H80-027160 and BPS-H80-029761, Long 13183, awardee, Mobile Van, All Other Clinic Types, both Service Delivery Site, 16.00 hours each.
- Transform path: site_rows maps Mobile Van -> mobile_van; build_cube aggregates the two distinct site IDs (723-832).
- Gold: `(13183, awardee, mobile_van, other_clinic)` = 2 service sites, 2 all sites, 32.0 hours = 16.00 + 16.00. Neither distinct van is deduplicated away.
- Result: MATCH.

### Check 4: Minimum fractional operating hours

- Bronze: Chatham 13051, awardee, Permanent, All Other Clinic Types contains 17 service sites. Line 6858, BPS-H80-030016, has 0.75 hours; the other 16 sites' hours are 53, 40, 40, 3, 40, 40, 56, 40, 8, 1.50, 40, 40, 3, 41, 46, 40.
- Transform path: Float64 cast without rounding at 727-734; grouped service-hours sum at 791-800.
- Gold: `(13051, awardee, permanent, other_clinic)` = 17 service sites, 17 all sites, 532.25 hours; the exact decimal sum is 532.25. The source minimum 0.75 is preserved in that sum.
- Result: MATCH.

### Check 5: Zero-filled county and geography nulling

- Bronze: no Georgia record has county_fips=13029; Bryan is one of 22 valid dimension counties with no HRSA site.
- Transform path: all-county scaffold, left join and missing-cell zero fills (803-832).
- Gold: Bryan has all 48 categorical cells, including `(13029, all, all, all)` = 0 service sites, 0 all sites, 0.0 hours; tract_geoid=NULL. It is not omitted or labeled unknown.
- Result: MATCH.

### Check 6: Negative disposition trace

- Bronze: line 2, BPS-H80-008326, state RI, county_fips=44007; it is outside Georgia.
- Transform path: _georgia_rows (565-578), logged read_snapshot filter (591-598), recorded site_not_in_georgia (700-705).
- Gold: no 44007 row; all county outputs have valid 13-prefixed Georgia keys, and all state totals reconcile to Georgia records alone. This record is correctly excluded with the other 19,008 non-Georgia sites.
- Result: MATCH.

### Check 7: Required site-type distinction lost

- Bronze: Ware 13299, awardee, Permanent, All Other Clinic Types: line 13705 BPS-H80-033598 is Administrative/Service Delivery Site, 40.00 hours; line 14962 BPS-H80-000444 is Service Delivery Site, 40.00 hours. The dictionary defines these as both direct care/administration versus direct care only.
- Transform path: line 725 creates distinct site_type values, but select at 728-734 retains only delivers_services; both become true. The cube groups on the remaining three categorical axes.
- Gold: `(13299, awardee, permanent, other_clinic)` has 2 service sites, 2 all sites, 80.0 hours and no site_type column. No query can recover the source's one combined-use versus one service-only site. Statewide, the lost distinction is 30 versus 418 sites (and 1,295.37 versus 16,314.77 hours).
- Result: MISMATCH for categorical coverage; arithmetic MATCH.

## Required Fixes

### Fix 1: Preserve the source site_type breakdown

- **Severity**: MEDIUM
- **Issue**: Health Center Type Description is a required fact categorical, but the transform replaces its three meaningful values with a service-delivery boolean and drops the categorical before aggregation. The two current counts recover administrative-only sites by subtraction, but cannot recover Administrative/Service Delivery Site separately from Service Delivery Site. This is irreversible loss of source granularity and removes a valid filter/breakdown from contract-driven consumers. The documented decision to headline all service-delivering sites is compatible with preserving this breakdown; it does not require discarding it.
- **Evidence**: Bronze `data/bronze/health/hrsa/health_center_sites/bronze-data-structure.md:156` explicitly classifies Health Center Type Description as `fact_categorical | site_type`. The actual CSV has 418 Service Delivery Site, 30 Administrative/Service Delivery Site and 19 Administrative Georgia records. The dictionary defines these as distinct functions. Ware records BPS-H80-033598 (CSV line 13705, combined-use, 40.00 hours) and BPS-H80-000444 (line 14962, service-only, 40.00) become the single gold county row `(2026,13299,NULL,awardee,permanent,other_clinic,2,2,80.0)` in `data/gold/health/health_center_sites/year=2026/counties.parquet`. Neither Parquet nor contract has site_type. Transform line 725 maps the labels correctly; lines 728-734 discard their distinction, and grouping at 791-801 cannot restore it. Both sites' counts/hours are accurate, but the separate one-site categories are missing.
- **Location**: `src/etl/health/hrsa/health_center_sites/transform.py:725-734`; categorical declaration at 289-293, cube aggregation at 783-832 and contract categorical declaration at 1085-1142.
- **Suggested fix**: Carry mapped site_type into typed site rows and the gold categorical/grain declaration, with `all`, `service_delivery`, `administrative_service_delivery` and `administrative` values. Include it in cube vocabulary, subtotal expansion, grouping/scaffold keys, dedup keys and emitted column descriptions/enums; remove the redundant separate mapping if it joins CATEGORICALS. Keep num_service_delivery_sites as the existing service-subset headline and keep service-only hours semantics. Extend the partition/cube quality checks to this axis. Re-running should leave current totals unchanged when site_type='all' and expose, for example, Ware's separate one-site service-only and combined-use rows. No gold or contract hand-edit is needed.

## Notes

- No early-stop condition triggered; all current bronze observations, all gold cells and every metric were reconciled. The finding is confined to the transform's omission of one required source categorical.
- This is a local artifact audit, not a new HRSA pull; freshness means the profiled/processed snapshot bytes and current code/output agree, not that the October 23 list describes today's open sites.
- Only this review report was written. No transform, contract, bronze, gold, validator, dimension, supporting document or other review was changed; the transform main/export and report-writing validator entry point were not run.
