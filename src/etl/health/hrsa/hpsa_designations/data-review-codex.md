# Data Review: hpsa_designations

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 12,879 county × discipline × year rows matches every served metric and coverage status. No required transformation fixes were found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all consumed source checksums match the bronze profiles; current transform and shared helper precede the manifest, generated 2026-10-28T13:45:38.296661+00:00; passing validation follows at 13:45:39.982944+00:00.
- Independence: no prior Claude or Codex report was read. Reconstruction used separate Python date/set logic and Polars calculations against actual bronze, without calling the transform's coverage functions.
- Budget: national CSV scans projected only needed columns and filtered Georgia before materialization. The unused TIGER blocks ZIP was never opened or hashed. A quoting error delayed the first report save slightly beyond the requested eight minutes.
- Finding scope: PASS establishes fidelity to the current snapshot and documented reconstruction method, not completeness of HRSA's historical archive.

## Files Reviewed

- Transform: src/etl/health/hrsa/hpsa_designations/transform.py
- Shared transformation logic: src/etl/health/hrsa/_shortage.py
- Contract: contracts/health/hpsa_designations.odcs.yaml
- Bronze: data/bronze/health/hrsa/hpsa_designations/BCD_HPSA_FCT_DET_PC.csv, BCD_HPSA_FCT_DET_DH.csv, BCD_HPSA_FCT_DET_MH.csv, and HPSA_DATAMART_METADATA.XLSX in the same directory. The workbook was inspected as source metadata, not counted as observations.
- Shared bronze: data/bronze/census/reference/relationship_2010_2020/tab20_tract20_tract10_st13.txt; TAB2010_TAB2020_ST13.zip, member tab2010_tab2020_st13_ga.txt; all 159 data/bronze/census/reference/blocks/dec_pl_2020_blocks_{county}.json files.
- Gold: all 27 data/gold/health/hpsa_designations/year=2000 through year=2026 partitions, each containing counties.parquet.
- Manifest: data/gold/health/hpsa_designations/_transform_manifest.json
- Validation report: data/gold/health/hpsa_designations/_validation.json
- Dimensions: data/gold/_dimensions/counties.parquet and data/gold/_dimensions/tracts.parquet.
- Supporting references: each consumed bronze directory's bronze-data-structure.md; topic-status.yaml; CLAUDE.md and its AGENTS.md symlink; src/etl/CLAUDE.md; src/etl/health/CLAUDE.md; docs/health-data-sources.md C1; docs/contract-creation.md; docs/codex-review-contract.md; the data-cleaning standards/checklist and bronze, transform, review, fix, and pipeline skill instructions. Relevant contract-emitter and manifest utility logic was inspected.

## Contract Verification

- Schema/parquet column match: PASS — all 12 properties occur in declared order; validation independently confirms all 27 files.
- Column roles and grain: PASS — natural grain is year, county_fips, tract_geoid, discipline; tract_geoid is always NULL. coverage_status is a row attribute outside the grain. There are 12,879 distinct natural keys for 12,879 rows.
- Metric units and derived quality checks: PASS — five count columns use Int64/count; share is Float64/proportion; score is Float64/score, bounded 0–26. Exactly one key metric is declared. The share's counts are intentionally untagged as statistical event components because whole areas are designated; pooled_rates declares the exact pooling formula.
- Categorical enums: PASS — three disciplines and five coverage statuses agree with actual gold. All source recode maps agree exhaustively with actual Georgia distinct values; every unmapped_count is zero.
- Detail levels and layout metadata: PASS — only counties, default counties, partition year, template health/hpsa_designations/year={year}/{detail}.parquet. Exactly 477 rows per annual file; no unexpected parquet files.
- Foreign-key descriptors: PASS — county and tract relationships point to global dimensions; all 159 county keys resolve, with zero unmatched keys. There are no populated tract keys.
- Schema hash/version consistency: PASS — version 1.0.0; recomputing the emitter's schema hash yields f57f989fc8472c3d0e6613ba714d8a8a7932601543b7f8596ca53800d21f3fa2, exactly the contract value. Year range and available years are 2000–2026, without gaps.

## Validator Verification

- _validation.json fresh + passing: PASS — timestamp 2026-10-28T13:45:39.982944+00:00 follows manifest generation at 13:45:38.296661+00:00; passed=true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 20 passing checks, zero failures; all 21 contract quality SQL assertions pass.
- Validator warnings explained: N/A — zero warnings. Historical scores are intentionally NULL; one unweighted subdivision cell has NULL coverage/share.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover share identity/co-nullness, the exact unweighted cell, whole-county share 1, status/count consistency, positive coverage requiring geographic designations, covered population bounds, constant county population, complete grid, current-only scores, always-NULL tracts, and non-NULL counts.

## Manifest Verification

- Files processed coverage: PASS — six source groups cover the three HRSA files, tract relationship table, 159-file block population family, and block relationship ZIP member. The HRSA workbook is metadata only; geometry and assignment ZIPs are explicitly unused.
- Categorical and recode coverage: PASS — actual source labels equal bronze_values_seen for discipline, designation kind and component type. Explicit maps cover all observed labels, with no fallback category. Coverage status derives from explicit flags and population coverage.
- Row-count reconciliation: PASS — national rows 169,944; explicit exclusions 167,970; retained Georgia components 1,974; reconstructed grid 12,879. Every annual gold count matches. Generic total_filtered=157,065 is the net national-to-grid reduction; total_filtered_explicit is the physical source-exclusion ledger: 167,949 non-Georgia components plus 21 undated withdrawals.
- Metric stats sanity: PASS — all 189 metric/year summaries match recomputed counts, extrema, null fractions and means, allowing four-decimal manifest rounding. Shares range 0–1; population 1,559–1,066,710; designation counts geographic 0–3 / population 0–3 / facility 0–9; non-NULL gold scores 6–22.
- Read loss: PASS — no read-loss events; actual CSV, relationship and population row counts match manifest/profile counts.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one HRSA schema era, build date 2026-10-23 in all three files; scores are current only. Years 2000–2025 use December 31, and 2026 uses the build date. Current active/withdrawn statuses agree with dates.
- Filter accounting: PASS — component county FIPS prefix 13 selects Georgia, regardless of primary state. Non-Georgia exclusions are 79,740 PC, 47,040 dental and 41,169 mental health. Undated withdrawals remove 8/6/7 facility rows. Of 885 dated designations, 48 are inactive at every annual as-of date; 837 contribute to at least one year.
- Join accounting: PASS — designation attributes are constant across components and the designation lookup has one row per ID. The 885 × 27 date cross-product has 23,895 candidates, of which 10,650 active designation/year pairs survive; component expansion yields 13,756 unique designation/year/county/component-type memberships, grouped into 9,731 county/year/discipline flag rows. The 12,879-cell grid has 3,148 cells with no matching designation flags, correctly represented by zero counts. These expansions and unmatched grid cells are intentional. Tract vintage has one row per each of 38 relevant tract designations. All 862 relevant tract components resolve to population atoms; none is unmatched. Block-population lookup is many-to-one with unique right keys, zero unmatched blocks and equal block sets. Flags and coverage unions are grouped to unique year/discipline/county keys before grid left joins; absent matches correctly mean no corresponding designation/coverage, independently confirmed across every cell. Dimension checks neither drop nor multiply records.
- Deduplication accounting: PASS — zero repeated HPSA ID/geography ID components in each Georgia file; repeated IDs on distinct components are valid. Counts use distinct designation IDs per county/kind. Covered atoms are unioned on 2020 block/2010 tract before summing. Final natural-key uniqueness proves export deduplication is a no-op.
- Aggregation/unpivot accounting: PASS — no unpivot is needed. 346,508 block-overlap rows collapse to 233,787 block/2010-tract population pieces over 232,717 unique blocks. Pieces conserve exactly 10,711,908 residents; block sums match all 2,796 tract population values. Designation components aggregate into county counts, coverage unions and tier-specific maximum scores; every resulting cell was recalculated.
- Reference geography dispositions: PASS — 36 relevant tract designations use 2010 geography: 35 contain a 2010-only code, one ended before 2020 with shared codes. Two use 2020 geography. County-boundary slivers outside a component's county are explicitly excluded. Three relevant subdivision designations affect status; only Woodbine leaves a geographic share unresolved.

### Source row ledger

All three files are in data/bronze/health/hrsa/hpsa_designations/. Component-county selection explains differences from the profile's primary-state-only counts.

| Source file | National rows | Georgia components | Undated exclusions | Retained components | Raw / retained IDs | No annual as-of date |
|---|---:|---:|---:|---:|---:|---:|
| BCD_HPSA_FCT_DET_PC.csv | 80,681 | 941 | 8 | 933 | 437 / 429 | 28 |
| BCD_HPSA_FCT_DET_DH.csv | 47,634 | 594 | 6 | 588 | 303 / 297 | 19 |
| BCD_HPSA_FCT_DET_MH.csv | 41,629 | 460 | 7 | 453 | 166 / 159 | 1 |
| Total | 169,944 | 1,995 | 21 | 1,974 | 906 / 885 | 48 |

### Annual reconstruction ledger

These are distinct dated designation IDs active on each as-of date, before county expansion. Every year produces 159 county rows per discipline, including explicit zero-designation rows.

| Year | Primary care IDs | Dental IDs | Mental health IDs | Gold county rows |
|---|---:|---:|---:|---:|
| 2000 | 123 | 35 | 16 | 477 |
| 2001 | 128 | 49 | 17 | 477 |
| 2002 | 126 | 53 | 17 | 477 |
| 2003 | 150 | 74 | 38 | 477 |
| 2004 | 154 | 76 | 39 | 477 |
| 2005 | 157 | 79 | 41 | 477 |
| 2006 | 163 | 93 | 44 | 477 |
| 2007 | 169 | 102 | 48 | 477 |
| 2008 | 170 | 106 | 53 | 477 |
| 2009 | 180 | 108 | 59 | 477 |
| 2010 | 191 | 123 | 73 | 477 |
| 2011 | 177 | 122 | 81 | 477 |
| 2012 | 186 | 124 | 82 | 477 |
| 2013 | 193 | 125 | 88 | 477 |
| 2014 | 193 | 151 | 89 | 477 |
| 2015 | 198 | 154 | 92 | 477 |
| 2016 | 221 | 159 | 100 | 477 |
| 2017 | 239 | 160 | 106 | 477 |
| 2018 | 235 | 164 | 96 | 477 |
| 2019 | 245 | 161 | 95 | 477 |
| 2020 | 235 | 154 | 86 | 477 |
| 2021 | 245 | 159 | 92 | 477 |
| 2022 | 247 | 190 | 94 | 477 |
| 2023 | 243 | 188 | 91 | 477 |
| 2024 | 228 | 182 | 88 | 477 |
| 2025 | 232 | 186 | 92 | 477 |
| 2026 | 249 | 185 | 94 | 477 |

### Major-category reconciliation

Counts sum distinct IDs within counties; multi-county IDs legitimately appear in several county counts. All years/categories/cells were compared with zero mismatches; endpoint totals illustrate the expansion.

| Year / discipline | Geographic memberships | Population memberships | Facility memberships | Whole / low-income / part / facilities / none counties |
|---|---:|---:|---:|---|
| 2000 primary care | 56 | 62 | 6 | 49 / 49 / 10 / 1 / 50 |
| 2000 dental | 24 | 6 | 7 | 21 / 5 / 2 / 4 / 127 |
| 2000 mental health | 88 | 0 | 1 | 87 / 0 / 1 / 0 / 71 |
| 2026 primary care | 54 | 112 | 86 | 46 / 91 / 7 / 3 / 12 |
| 2026 dental | 34 | 91 | 62 | 34 / 85 / 5 / 8 / 27 |
| 2026 mental health | 129 | 48 | 64 | 110 / 43 / 1 / 2 / 3 |

## Reconciliation Checks

- Artifact freshness: PASS — all four HRSA files, both consumed relationship inputs and all 159 population JSONs match recorded SHA-256 checksums: 165 files. Inventory matches the declared shared-bronze paths. Unused geometry/assignment ZIP checksums were intentionally not audited.
- Contract freshness: PASS — ordered schema/types match authored output; hash recomputation and current successful validation agree. No legacy metadata dependency.
- Year coverage: PASS — all 27 years 2000–2026 exist, 477 rows each, with correct as-of semantics.
- Row preservation: PASS — explicit filtering, inactive-date disposition, legitimate component aggregation, atom union and zero-filled grid explain row changes.
- Column coverage: PASS — all 12 fields have lineage below. Designation-level FTE, shortage, population, poverty and rural attributes are explicitly outside the chosen county aggregate product; these are not additive county metrics.
- Recode accuracy: PASS — observed labels and manifest maps agree; no fallback supplies any gold category.
- Asian-family demographic recodes (§5b): N/A — no race demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic breakdown.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — health key prefix, then discipline/status, then seven metrics.
- Forbidden columns absent (topic, detail_level, name columns, census IDs, §11/§12): PASS — no labels, source IDs, addresses, names, coordinates, topic or detail_level; tract_geoid is the required nullable geography FK.
- Canonical column vocabulary (§16): PASS — counts use num_, share uses pct_; the vocabulary check passes. Education-specific vocabulary does not apply.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject fields.
- Tidy long format (§9): PASS — years and disciplines are rows, not measure-column suffixes.
- FK keys present in dimension tables (§13): PASS — 159 county keys resolve, tract keys are all NULL; school/district/demographic keys do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, enums, current-only scores/null meaning, non-additive county designation counts, overlapping discipline populations, year meaning and pooled-rate components reflect output.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — year Int32, IDs/categoricals strings, counts Int64, share/score Float64; geography nulling follows health rules, no suppression markers persist, and validation/manifest/export order is correct. Strict source casts are safe on the observed nonsuppressed fields.

### Field-level lineage

| Gold field | Bronze / constant and operation |
|---|---|
| year | Calendar 2000–2026 grid; designation date ≤ as-of date and withdrawal absent or later than as-of date. |
| county_fips | HRSA component State and County Federal Information Processing Standard Code; grid enumerates the same 159 Census counties. |
| tract_geoid | Typed NULL for county grain; source tract identifiers are intermediate coverage inputs. |
| discipline | Explicit mapping from HPSA Discipline Class, checked against source file. |
| coverage_status | Widest active county/partial/facility tier, with complete geographic tract population coverage promoted to whole county. |
| num_population_in_geographic_hpsa | County population or union of geographic designation population pieces, rounded once; NULL for the unresolved subdivision cell. |
| num_population | Sum of P1_001N from county's 2020 block JSON; fixed across year/discipline. |
| pct_population_in_geographic_hpsa | Covered residents / county population; population-group/facility designations contribute no residents. |
| num_geographic_designations | Distinct active IDs of Geographic/High Needs Geographic types with a component in the county. |
| num_population_designations | Distinct active population HPSA IDs with a component in the county; all types active since 2000 are low-income variants. |
| num_facility_designations | Distinct active facility HPSA IDs in the county. |
| max_hpsa_score | Current HPSA Score, maximum among designations behind the selected tier; NULL before 2026 and for facilities-only/none. |

## Spot Checks

### Check 1: Chatham geographic share and formula-level component collapse

- Bronze: data/bronze/health/hrsa/hpsa_designations/BCD_HPSA_FCT_DET_PC.csv, ID 1136827502, Northwest Savannah, score 12, proposed for withdrawal, designated 2022-04-21, no withdrawal date; 32 Chatham tract components, including 13051003602, 13051002700, 13051004400 and 13051010501.
- Transform path: read_discipline at transform.py:927, tract_vintages at :1183, covered_atoms at :1269 and build_grid at :1367; shared atom construction/union in _shortage.py.
- Gold: data/gold/health/hpsa_designations/year=2026/counties.parquet, county 13051, primary_care: covered 79,761; population 295,291; share 0.2701098238686584; part_of_county; geographic/population/facility counts 1/0/3; score 12.
- Recomputation: 2,555 unique pieces sum to 79,761.04620832825 residents; rounding gives 79,761; 79,761 / 295,291 = 0.2701098238686584. Facility scores of 21 do not replace the geographic status score.
- Result: MATCH — components aggregate to a population union; proposed-for-withdrawal remains active.

### Check 2: Fulton count grain and score tier

- Bronze: PC file, West Atlanta ID 1138980861, 38 geographic tract components, proposed for withdrawal, score 13; population IDs 1132395327, 1134803752 and 1136253273 have scores 20, 16 and 19; six facility designations.
- Transform path: county_flags at transform.py:1328 counts distinct IDs; build_grid at :1429 chooses the maximum among partial area designations.
- Gold: year=2026 county 13121 primary_care: part_of_county, counts 1/3/6, covered 101,255 / population 1,066,710, share 0.09492270626505799, score 20.
- Result: MATCH — geographic numerator excludes low-income/facility populations; repeated tract rows do not inflate designation counts; score follows the documented partial-area tier.

### Check 3: Unweighted historical subdivision

- Bronze: PC file, Woodbine ID 1139991320, county subdivision 1303993408, county 13039, designated 1982-06-11, withdrawn 2001-07-25.
- Transform path: shared active_by_year, covered_atoms at transform.py:1310, build_grid at :1396.
- Gold: year=2000 county 13039 primary_care: part_of_county, one geographic designation, population 54,768, covered population/share NULL. The ID is inactive at the 2001 year-end.
- Result: MATCH — unknown spatial weight stays NULL; the row and designation count survive.

### Check 4: Whole county assembled from tracts

- Bronze: dental file, ID 6139991312, five county 13147 tract components including 13147960300, 13147960100, 13147960400 and 13147960200; designated 1994-08-03, withdrawn 2007-01-22.
- Transform path: geographic union and fully_covered_by_parts promotion at transform.py:1412.
- Gold: year=2000 county 13147 dental: 25,828 covered / 25,828 population = 1, whole_county, one geographic designation, historical score NULL. Same promotion applies through 2006, seven rows.
- Result: MATCH — tract components collapse to one designation and complete county population coverage under the published method.

### Check 5: Cross-state designation retained

- Bronze: PC file, ID 101999012B, Henry/Clay (AL/GA), primary state AL, component county/geography 13061, Single County, designated 2006-06-01, withdrawn 2011-08-16.
- Transform path: component-county filter at transform.py:961, then active dates and county flags.
- Gold: year=2006 county 13061 primary_care: one geographic designation, whole_county, 2,848 covered / 2,848 population = 1; historical score NULL.
- Result: MATCH — primary-state filtering would lose this Georgia component; current logic preserves it.

### Check 6: Population-only partial designation

- Bronze: dental file, Chatham IDs 6136786420 and 6132421713 are population HPSAs, with 11 and 42 tract components and scores 16 and 20; no active geographic designation.
- Transform path: geographic-kind coverage filter at transform.py:1320; county_flags and build_grid.
- Gold: year=2026 county 13051 dental: part_of_county, counts 0/2/3, covered/share 0/0.0, score 20, population 295,291.
- Result: MATCH — population-group status does not fabricate geographic coverage of all residents.

### Check 7: Negative/disposition trace

- Bronze: PC file, Union Mission ID 113999136X, facility, county 13051, designated 2004-09-30, status Withdrawn, blank withdrawal date.
- Transform path: drop_undated_withdrawals at transform.py:1086 records exclusion; one of eight PC and 21 total undated facilities.
- Gold: no contribution to annual counts. Reconstructed counts after these exclusions match all gold cells, including Chatham.
- Result: MATCH — unknown withdrawal time is not fabricated; historical facility counts are conditional on dated retained records, as documented.

### Check 8: Mental health and county clipping

- Bronze: MH file, ID 7134878251, West Fulton Trail, 48 geographic tract components, proposed for withdrawal, score 12. Separate crosswalk trace: PC population ID 1137264384 includes 2010 tract 13089021814 with pieces crossing a county boundary.
- Transform path: designation-wide vintage and shared tract_component_atoms county clipping, used by covered_atoms at transform.py:1276.
- Gold: year=2026 Fulton mental_health: 190,220 covered / 1,066,710 = 0.17832400558727302, one geographic and six facility designations, score 12. Independent retained population for PC ID 1137264384 is 76,791.85551148372, rounding to manifest's 76,792; the 1.0086128773199143-person Gwinnett sliver is excluded.
- Result: MATCH — mental-health coverage recomputes independently. County clipping follows the explicit rule; the PC population designation affects status/counts, not the geographic numerator.

## Notes

- Only this report was written. Transform, shared helper, contracts, bronze, gold and validation artifacts were not changed or regenerated.
- The three national CSVs share one snapshot era; historical years are derived views, not separate annual source files.
- History applies today's stored components and 2020 population to designation/withdrawal dates. It cannot establish historical boundaries/populations or whether HRSA retained every withdrawal; the contract states these limitations.
- Land-area weighting estimates where residents fall within split blocks. It conserves population but cannot locate individual residents. Current partial geographic shares rely on 2010-vintage designations proposed for withdrawal, as the contract explains.
- No state row is manufactured. Current pooled shares recompute as primary care 850,961 / 10,711,908 = 0.07944065613707661; dental 447,789 / 10,711,908 = 0.041802916903319186; mental health 4,428,260 / 10,711,908 = 0.41339600750865296.
- Catalog illustrations of Fulton 7.4% and Chatham 21.5% predate the designation-wide vintage correction. Actual source components, crosswalk and current gold support 9.49% and 27.01%; the older illustrations are not the audit baseline.

