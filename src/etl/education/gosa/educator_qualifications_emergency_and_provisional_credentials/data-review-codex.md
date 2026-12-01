# Data Review: educator_qualifications_emergency_and_provisional_credentials

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves the source values and keys after 19 documented charter-placeholder exclusions and 18 identical republication deduplications. No transformation defect was confirmed.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, prioritizing 2025
- Artifact freshness: FRESH — all eight bronze SHA-256 hashes match the structure report. The manifest was generated 2026-10-25T01:43:44Z, after the current transform, shared resolver, and 2025 CSV; passing validation followed at 2026-10-25T01:46:45Z.

## Files Reviewed

- Transform: src/etl/education/gosa/educator_qualifications_emergency_and_provisional_credentials/transform.py
- Shared code resolver: src/etl/education/gosa/_educator_lookups.py
- Contract: contracts/education/educator_qualifications_emergency_and_provisional_credentials.odcs.yaml
- Bronze files: all eight CSVs in data/bronze/education/gosa/educator_qualifications_emergency_and_provisional_credentials/, 2018–2025, with the complete 2025 CSV inspected.
- Gold files: all 24 year=2018..2025/{schools,districts,states}.parquet files in data/gold/education/educator_qualifications_emergency_and_provisional_credentials/.
- Manifest: data/gold/education/educator_qualifications_emergency_and_provisional_credentials/_transform_manifest.json
- Validation report: data/gold/education/educator_qualifications_emergency_and_provisional_credentials/_validation.json
- Supporting data and docs: education districts and schools dimensions, 2025 certified_personnel bronze lookup, bronze-data-structure.md, docs/codex-review-contract.md, docs/contract-creation.md, education ETL conventions, data-cleaning standards/checklist. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all 24 files have seven columns in contract order: year, district_code, school_code, poverty_subgroup, total_fte, emergency_fte, emergency_fte_rate.
- Column roles and grain: PASS — year, two geography FKs, one categorical, and three metrics match STANDARD_COLUMNS. Natural key is (year, district_code, school_code, poverty_subgroup), with aggregate geography NULLed. Validator found no duplicate grain tuples.
- Metric units and derived quality checks: PASS — fractional FTEs are Float64 with unit count; rate is a bounded proportion with emergency_fte numerator and total_fte denominator. All 14 contract SQL checks pass.
- Categorical enums: PASS — bronze Total, High Poverty, Low Poverty map exactly to total, high_poverty, low_poverty in contract and gold. The manifest reports zero unmapped values. The Emergency category and Teachers role are verified constants and correctly omitted.
- Detail levels and layout metadata: PASS — schools, districts, states, year partitions, and path template match disk. Each year has three nonempty files; no extra gold file exists.
- Foreign-key descriptors: PASS — district key and composite (district_code, school_code) school key match dimensions; independent 2025 anti-joins found zero unmatched keys and dimension keys are unique.
- Schema hash/version consistency: PASS — version 1.0.0, year_range 2018-2025, schema hash 2c38701537a70afc578be7768152b086b8ed0f90687c4d3ac63762856fac0ab8. The hash equals the pre-refresh contract in HEAD, as expected for a new year without a schema change.

## Validator Verification

- _validation.json fresh + passing: PASS — passed=true at 2026-10-25T01:46:45Z, after the manifest at 2026-10-25T01:43:44Z.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema passes on all 24 files; grain uniqueness, 14 quality SQL checks, foreign keys, and canonical vocabulary all pass.
- Validator warnings explained: N/A — no validation warnings. The pre/post-2021 NULL difference is the source's TFS suppression change, directly confirmed in bronze.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover numerator <= denominator, rate/component agreement, school poverty-stratum duplication and exclusivity, aggregate strata, three state rows, and district FTE bounded by the matching state row.

## Manifest Verification

- Files processed coverage: PASS — eight current CSVs, one per year 2018–2025, each with the correct era, headers, and row count. Independent CSV reads match every files_processed entry. The reader reported 4,008 raw and 4,008 parsed rows in 2025; no read-loss event appears.
- Categorical and recode coverage: PASS — all years contain only the three declared poverty labels; 2025 contains only Emergency and Teachers in the constant columns. Manifest gold values equal actual gold values and contract enum.
- Row-count reconciliation: PASS — 30,390 bronze -> 30,280 gold, with 110 recorded removals: 56 placeholder rows, 4 school source gaps, and 50 identical republications in 2023/2025. For 2025: 4,008 - 19 - 18 = 3,971.
- Metric stats sanity: PASS — 2025 manifest and Parquet non-NULL/NULL counts agree: total_fte 3,849/122, emergency_fte 567/3,404, rate 1,223/2,748. Source TFS becomes NULL; percent becomes a 0–1 proportion, observed 2025 range 0.10–0.67. Earlier genuine zeros remain zero.

## Row and Join Accounting

| Year | Bronze | Filtered | Deduped | Gold schools | Gold districts | Gold states | Gold total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2018 | 3,757 | 0 | 0 | 3,399 | 355 | 3 | 3,757 |
| 2019 | 3,759 | 0 | 0 | 3,396 | 360 | 3 | 3,759 |
| 2020 | 3,779 | 0 | 0 | 3,404 | 372 | 3 | 3,779 |
| 2021 | 3,790 | 0 | 0 | 3,413 | 374 | 3 | 3,790 |
| 2022 | 3,789 | 0 | 0 | 3,414 | 372 | 3 | 3,789 |
| 2023 | 3,800 | 41 | 32 | 3,410 | 314 | 3 | 3,727 |
| 2024 | 3,708 | 0 | 0 | 3,353 | 352 | 3 | 3,708 |
| **2025** | **4,008** | **19** | **18** | **3,619** | **349** | **3** | **3,971** |

- Bronze file/year disposition: PASS — the 2025 LONG_SCHOOL_YEAR is uniformly 2024-25. Every fact metric has lineage: FTE -> total_fte; era-specific OUTOFFIELD_FTE / Emergency_FTE / CATEGORY_FTE -> emergency_fte; corresponding percent / 100 -> emergency_fte_rate. The early OUTOFFIELD header is a documented source mislabeling for this Emergency report, corroborated by the separate out-of-field topic's different 2021 state value.
- Filter accounting: PASS — after resolution, 19 2025 rows under generic truncated State Charter Schools container names lack codes. _drop_documented_gaps() removes precisely those 19 and records state_charter_placeholder_district. Every removed row has a same-stratum bare-school publication with identical raw metric triple in the CSV. Examples: lines 3490/3491 versus 3488/3489 (Atlanta Unbound); 3521 versus 3520 (Genesis Boys, 27.9 FTE); 3523 versus 3522 (Genesis Girls, 26.4 FTE); 3576 versus 3575 (Dubois, 57.0 and 24.0 FTE). In 2023, 41 rows are filtered (37 placeholders, 4 cataloged school gaps).
- Join accounting: PASS — the 2025 name/code lookup has 2,499 unique (district_name_raw, instn_name_raw, detail_level) keys; the left join remains 4,008 -> 4,008, with no right-key duplication. Before the filter, 19 non-state rows lack district codes and the same 19 school rows lack school codes; none remain afterward. Against independent 2025 certified_personnel source keys, all 2,143 unambiguous school-name pairs and 177 district names that overlap resolve to identical codes. Gold has zero unmatched district or composite school FK keys.
- Deduplication accounting: PASS — after filtering, 3,989 rows contain 18 duplicate natural-key groups, one excess row each; all three metric values, including NULL placement, agree within every group. Collision guard precedes dedup. For example, 2025 lines 3492/3493 publish Baconton as bare and truncated names with FTE=67.9, CATEGORY_FTE=TFS, CATEGORY_FTE_PCT=TFS; gold has one (7830630,0630,total) row with total_fte=67.9, not a 135.8 sum. In-memory dedup leaves 3,971 unique rows.
- Aggregation/unpivot accounting: N/A — source is already one poverty stratum per row and the transform does no arithmetic aggregation or unpivot. Only identical republications collapse.

### 2025 category ledger

| Detail / stratum | Bronze | Removed | Gold |
| --- | ---: | ---: | ---: |
| School / high poverty | 752 | 5 | 747 |
| School / low poverty | 585 | 9 | 576 |
| School / total | 2,319 | 23 | 2,296 |
| District / high poverty | 112 | 0 | 112 |
| District / low poverty | 57 | 0 | 57 |
| District / total | 180 | 0 | 180 |
| State / all three strata | 3 | 0 | 3 |

## Reconciliation Checks

- Artifact freshness: PASS — source checksums match the bronze structure report; current source and code predate manifest/contract/validation; inventory and years agree.
- Contract freshness: PASS — 2025 range and seven-column schema match gold; no legacy metadata dependency.
- Year coverage: PASS — only 2018–2025 source/gold years, each with all three detail files.
- Row preservation: PASS — after documented filtering and dedup, in-memory 2025 reconstruction has exactly the same 3,971 full rows as Parquet: zero rows in either full-row anti-join. Representative 2018, 2022, 2023, and 2024 in-memory reconstructions also show zero full-row differences.
- Column coverage: PASS — year from LONG_SCHOOL_YEAR; both geography keys from name resolution; poverty subgroup from the three source labels; all three metrics from their era-specific source columns. Names belong to dimensions and are omitted.
- Recode accuracy: PASS — exact poverty mappings, no fallback, suppression -> NULL, genuine old-era zeros preserved, numeric percent / 100.
- Asian-family demographic recodes (§5b): N/A — no race field.
- Demographic mutual exclusivity (§5a): N/A — poverty strata describe school classifications; no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual seven-column order matches STANDARD_COLUMNS after detail_level is removed.
- Forbidden columns absent (topic, detail_level, names, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — no forbidden count, rate, or key variants.
- Shared categorical utilities applied (§10a): N/A — no grade_level or academic subject.
- Tidy long format (§9): PASS — poverty subgroup is a row value.
- FK keys present in dimension tables (§13): PASS — independent 2025 anti-joins find zero unmatched districts/schools; both dimension keys are unique.
- Contract-driven API semantics (grain, filterable categoricals, FK joins): PASS — natural key, enum, total marker, default detail, and composite school FK agree with gold.
- Standards compliance (other §1–§16 items): PASS — key widths, Int32 year, Float64 FTE/rate, geography nulling, suppression handling, and bounded rate verified.

## Spot Checks

### Check 1: 2025 school and rate

- Bronze: 2025 CSV line 732, Clayton County / Charles R. Drew High School / Total: FTE=82, CATEGORY_FTE=22, CATEGORY_FTE_PCT=27.
- Transform path: _transform_era() lines 324–399 maps the subgroup and divides percent by 100; _attach_codes() lines 404–426 resolves (631,0115).
- Gold: year=2025/schools.parquet (631,0115,total) = 82.0, 22.0, 0.27. Independently 22/82 = 0.2683, consistent with rounded 27 percent.
- Result: MATCH.

### Check 2: 2025 suppression and name alias

- Bronze: 2025 CSV line 2701, Jenkins County / Virtual Preparatory Academy of GA @ Jenkins / Total: all three metrics TFS.
- Transform path: reader and _transform_era() lines 384–398 convert suppression to NULL; shared alias resolves (682,0202).
- Gold: year=2025/schools.parquet (682,0202,total) has three NULL metrics.
- Result: MATCH.

### Check 3: 2025 new specialty-school label

- Bronze: 2025 CSV line 3599, State Specialty School / Rocky Creek Charter Academy / Total: FTE=TFS, CATEGORY_FTE=TFS, CATEGORY_FTE_PCT=33.
- Transform path: school-first resolver assigns (7830649,0649); percent is divided by 100.
- Gold: year=2025/schools.parquet (7830649,0649,total) = NULL, NULL, 0.33.
- Result: MATCH.

### Check 4: 2025 state row

- Bronze: 2025 state / Total: FTE=112105, CATEGORY_FTE=9266.3, CATEGORY_FTE_PCT=TFS.
- Transform path: state sentinels identify detail level; aggregate geography becomes NULL; suppressed rate stays NULL.
- Gold: year=2025/states.parquet (NULL,NULL,total) = 112105.0, 9266.3, NULL.
- Result: MATCH; no rate was invented from the available components.

### Check 5: 2025 excluded and collapsed rows

- Bronze: truncated Atlanta Unbound lines 3490/3491 duplicate bare lines 3488/3489 with (12,TFS,17); Baconton lines 3492/3493 duplicate one another with (67.9,TFS,TFS).
- Transform path: _drop_documented_gaps() lines 440–475 excludes the unresolved Atlanta truncations; collision guard and dedup lines 636–661 collapse the identical Baconton pair.
- Gold: Atlanta Unbound (7830632,0632,total) = 12.0,NULL,0.17; Baconton (7830630,0630,total) occurs once at 67.9,NULL,NULL.
- Result: MATCH.

### Check 6: earlier metric-column eras

- Bronze: 2018 Appling / Altamaha Elementary / Total has FTE=29.2, OUTOFFIELD_FTE=1.5, OUTOFFIELD_FTE_PCT=5; 2022 Appling High / Total has FTE=55.6, Emergency_FTE=10.4, Emergency_FTE_PCT=19.
- Transform path: ERA_METRIC_COLUMNS lines 256–260 routes both pairs to common output; _transform_era() divides percentages by 100.
- Gold: 2018 (601,1050,total) = 29.2,1.5,0.05; 2022 (601,0103,total) = 55.6,10.4,0.19.
- Result: MATCH.

## Notes

- The 2025 high-poverty school count is 747, above the 2024 stratum. These rows are in the source, and the contract describes the changed coverage. This limits comparisons across years but is not a transformation error.
- Direct same-year certified-personnel code checks cover every 2025 name with an unambiguous match there. Other names use curated pins/aliases and guarded dimension matching; their FKs and targeted new-name traces pass, but the source report itself has no code for every row.
- This review changed only this data-review-codex.md file.
