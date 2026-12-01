# Data Review: educator_qualifications_inexperienced_teachers_leaders

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The new 2025 file reconciles to gold, but a 2024 charter-name truncation assigns a Trilith aggregate to another campus and collapses two distinct district rows.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first, prioritizing the 2025 refresh.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, with 2018-2024 continuity checks.
- Artifact freshness: FRESH — all eight current CSV hashes match the bronze profile. Transform and shared resolver predate manifest generation at 2026-10-25 00:43:31 UTC; the contract was emitted immediately after and passing validation followed at 00:43:55 UTC. All 24 gold Parquet files predate the manifest.

## Files Reviewed

- Transform: `src/etl/education/gosa/educator_qualifications_inexperienced_teachers_leaders/transform.py`; shared name resolver: `src/etl/education/gosa/_educator_lookups.py`.
- Contract: `contracts/education/educator_qualifications_inexperienced_teachers_leaders.odcs.yaml` and education district/school dimension keys.
- Bronze files: all eight `educator_qualifications_inexperienced_teachers_leaders_{2018..2025}.csv` files; row inspection emphasized 2018, 2022, 2024, and 2025.
- Gold files: `schools.parquet`, `districts.parquet`, and `states.parquet` in every `year=2018` through `year=2025` partition (24 files).
- Manifest: `data/gold/education/educator_qualifications_inexperienced_teachers_leaders/_transform_manifest.json`.
- Validation report: `data/gold/education/educator_qualifications_inexperienced_teachers_leaders/_validation.json`.
- Supporting docs: the bronze structure report, `docs/codex-review-contract.md`, `docs/contract-creation.md`, ETL/domain instructions, and the data-cleaning standards and review checklist. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all files have `year, district_code, school_code, role, poverty_subgroup, total_fte, inexperienced_fte, inexperienced_fte_rate` in that order; 2025 types are Int32, Utf8, Utf8, Utf8, Utf8, Float64, Float64, Float64.
- Column roles and grain: PASS — year, two education FKs, two categoricals, and three metrics; the declared five-column natural key matches the fact shape. Aggregate geography keys are null.
- Metric units and derived quality checks: PASS — fractional FTEs use `count`, rate uses `proportion`, and component markers identify numerator/denominator. Nonnegative/range SQL and authored FTE, rate, poverty, and detail-level checks are present.
- Categorical enums: PASS — `role={leaders, teachers}` and `poverty_subgroup={high_poverty, low_poverty, not_applicable, total, unknown}` match source, manifest, and gold.
- Detail levels and layout metadata: PASS — school/district/state files exist for each year; partition, path, default detail, local server, and 2018-2025 range agree.
- Foreign-key descriptors: PASS — `district_code` targets districts; `school_code` targets schools through `(district_code, school_code)`. FK existence cannot catch a valid but wrong district code.
- Schema hash/version consistency: PASS — contract version `1.1.0` and schema hash `97f942f22b6bb4ed8c400d5006fa87998929f352b6c65529faec9cd00e51b4dc` are coherent with the emitted schema and current layout.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-10-25 00:43:55 UTC follows manifest generation at 00:43:31 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 pass, zero fail or warning; school FK validation found all 2,533 distinct keys in the dimension.
- Validator warnings explained: N/A — the saved report has zero warnings. Source `TFS` begins in 2021 and becomes null as documented.
- §15b quality-check coverage (cross-column invariants authored): PASS — component tolerance, school stratum comparison, role/stratum restriction, six state rows, and district-versus-state checks are authored. Gold-only checks cannot establish which source campus owns a valid district code.

## Manifest Verification

- Files processed coverage: PASS — eight CSVs and both schema eras appear, including 6,862 rows from `2025.csv`; no extra source file or gold year exists. The eight SHA-256 values all match the current CSVs. No `read_loss` events appear; direct CSV reads reproduce manifest counts.
- Categorical and recode coverage: PASS — actual source distinct values are exactly Teachers/Leaders and Total/High Poverty/Low Poverty/Not Applicable/Unknown; both manifest mappings have `unmapped_count: 0`. `#CATEGORY_DESC` is constant `Inexperienced` in 2023-2025.
- Row-count reconciliation: FAIL — manifest arithmetic is exact, but its one-row 2024 `duplicate_rows_deduped` event merges observations from two different charter campuses into one district key. The 2025 ledger itself passes.
- Metric stats sanity: PASS — 2025 gold rate ranges 0.10-1.00; the one source 120% cell belongs to a documented unresolved Gateway Academy row. All 429 faulty 2025 district Leaders rows remain with null metrics; manifest masks count 423 `total_fte`, 405 `inexperienced_fte`, and 429 rates.

## Row and Join Accounting

| Year | Bronze | Explicitly filtered | Deduped | Gold | School / district / state gold |
| --- | ---: | ---: | ---: | ---: | --- |
| 2018 | 6,395 | 0 | 0 | 6,395 | 5,678 / 711 / 6 |
| 2019 | 6,427 | 0 | 0 | 6,427 | 5,677 / 744 / 6 |
| 2020 | 6,435 | 0 | 0 | 6,435 | 5,683 / 746 / 6 |
| 2021 | 6,448 | 0 | 0 | 6,448 | 5,695 / 747 / 6 |
| 2022 | 6,460 | 0 | 0 | 6,460 | 5,703 / 751 / 6 |
| 2023 | 6,485 | 15 | 0 | 6,470 | 5,697 / 767 / 6 |
| 2024 | 6,462 | 3 | 1 | 6,458 | 5,652 / 800 / 6 |
| 2025 | 6,862 | 8 | 0 | 6,854 | 6,035 / 813 / 6 |

- Bronze file/year disposition: PASS for 2025 — 75 repaired 52-character charter aggregates (24 suffix restoration, 51 hybrid rescue) match the manifest and remain at district level except the excluded Genesis rows. The 2024 Utopian source grouping is mishandled as described in Fix 1.
- Filter accounting: PASS — 2025 removes six Genesis aggregates whose truncated name erases Boys/Girls and two unresolved school rows: Forsyth Gateway Academy and Georgia Preparatory Academy Online. The 2023 removals are 4 district source gaps, 4 Genesis rows, and 7 school source gaps; 2024 removes 3 Genesis rows. All 27 match the manifest.
- Join accounting: FAIL overall — the 2025 lookup joins 2,624 distinct `(district name, school name, level)` combinations back to 6,862 source rows without multiplication; only the two documented school rows are unmatched. The 2024 Utopian lookup maps three source aggregate rows from two campuses to one valid code, `7820121`.
- Deduplication accounting: FAIL — after 2025 exclusions there are no duplicate natural keys. In 2024, two source Leaders/Total Utopian rows have a truncated shared name but belong to different campuses; they become one key and one gold row because their metric tuples are both `(TFS, TFS, 100)`.
- Aggregation/unpivot accounting: N/A — the source is already long and numeric metrics are not aggregated. The only row collapse is the 2024 Utopian dedup, recomputed in Check 6.

## Reconciliation Checks

- Artifact freshness: PASS — checksums, inventory, manifest, contract, and validator timing agree.
- Contract freshness: PASS — emitted from current transform and gold; no `_metadata.json` dependency.
- Year coverage: PASS — source, manifest, contract, and gold cover 2018-2025 with no gap.
- Row preservation: FAIL — 2025 is 6,862 minus 8 documented exclusions = 6,854; the 2024 two-campus Utopian collapse loses one district observation.
- Column coverage: PASS — both eras' year/name keys, role, poverty stratum, and three metrics trace to the eight gold columns; names remain in dimensions and the 2023-2025 category constant is properly excluded.
- Recode accuracy: PASS — five poverty and two role mappings are exact; `2024-25` maps to 2025. `TFS` becomes null, genuine 2018-2020 zeros remain, and percentages divide by 100.
- Asian-family demographic recodes (§5b): N/A — no race or demographic field.
- Demographic mutual exclusivity (§5a): N/A — poverty subgroup is a school stratum, not a demographic.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (§1): PASS — year, district/school codes, role/poverty subgroup, metrics.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, name columns, or census IDs.
- Canonical column vocabulary (§16): PASS — FTE-specific names and `_rate` convey the measures; no applicable assessment/grade fields.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or academic `subject`.
- Tidy long format (§9): PASS — role and poverty subgroup are row values.
- FK keys present in dimension tables (§13): PASS — all district and composite school keys resolve; 2025 spot checks include Clayton `(631, 0115)` and Utopian Trilith `(7820619, 0619)`.
- Contract-driven API semantics: FAIL for 2024 Utopian — a valid-but-wrong district key would label a Trilith aggregate as the main campus in a joined result.
- Standards compliance (§1-§16 catch-all): FAIL only for the proven 2024 entity attribution/loss. The 2025 source's false district Leaders figures are appropriately null-masked and documented.

## Spot Checks

### Check 1 — earliest era and scaling

- Bronze: `2018.csv`, State of Georgia / All Georgia Schools / Teachers / Total: `FTE=118009.1`, `INEXPERIENCED_FTE=33781.4`, percent `29`.
- Transform path: era-2 mapping/cast (`transform.py:544-626`) and state geography nulling.
- Gold: `year=2018/states.parquet`, null geography, Teachers/Total: `118009.1`, `33781.4`, rate `0.29`.
- Result: MATCH.

### Check 2 — 2025 state row

- Bronze: `2025.csv`, State of Georgia / All Georgia Schools / Teachers / Total: `FTE=112105`, `CATEGORY_FTE=28556`, percent `25`.
- Transform path: era-1 metric mapping and year conversion (`transform.py:544-626`, `825-854`).
- Gold: `year=2025/states.parquet`, Teachers/Total: `112105.0`, `28556.0`, `0.25`.
- Result: MATCH.

### Check 3 — 2025 school code

- Bronze: `2025.csv`, Clayton County / Charles R. Drew High School / Teachers / Total: `82`, `51`, `62`.
- Transform path: school-name resolver and lookup join (`transform.py:636-659`, `855-862`).
- Gold: `year=2025/schools.parquet`, `(district_code, school_code)=(631, 0115)`: `82.0`, `51.0`, `0.62`.
- Result: MATCH; the code exists in the schools dimension.

### Check 4 — 2025 suppression and stratum

- Bronze: `2025.csv`, Richmond County / Garrett Elementary School / Leaders / Not Applicable: `FTE=TFS`, `CATEGORY_FTE=TFS`, percent `20`.
- Transform path: suppression-to-null, era-1 cast, poverty recode, and school resolution (`transform.py:544-626`, `825-862`).
- Gold: `year=2025/schools.parquet`, `(721, 1054)`, Leaders/Not Applicable: `(NULL, NULL, 0.20)`.
- Result: MATCH; the published percent remains independent of suppressed components.

### Check 5 — 2025 mask and exclusions

- Bronze: `2025.csv`, Appling County / Appling County- All Schools / Leaders / Total: `(269.1, 72, 27)`, versus Teachers/Total `233.9` FTE. Source district Leaders/Total FTE sums to `124,213.8` against state Leaders/Total `6,964.1`. Forsyth County / Gateway Academy / Leaders / Unknown has `(TFS, TFS, 120)` with no unique school code.
- Transform path: `_null_misreported_district_leaders` (`transform.py:875-949`) and `source_gap_school` filter (`transform.py:748-773`).
- Gold: Appling `(601, NULL)` Leaders/Total remains with three null metrics; no uniquely attributable Gateway Academy row or 1.20 rate is served.
- Result: MATCH — 429 district Leaders rows retained with null metrics; the two documented unresolvable school rows are filtered.

### Check 6 — 2024 two-campus collapse

- Bronze: `2024.csv` physical rows 5770-5774 form two campus blocks. Row 5770 Leaders/Total `(TFS, TFS, 100)` immediately precedes Utopian Academy for the Arts Charter School (main campus, `7820121`). Rows 5772-5773 Leaders/Low Poverty and Leaders/Total, also `(TFS, TFS, 100)`, immediately precede Utopian Academy for the Arts Trilith (`7820619`), whose school row is Low Poverty. The two Total rows are separate source-campus observations despite identical values.
- Transform path: 52-character repair erases the distinguishing suffix (`transform.py:457-541`); resolution assigns all three aggregates the same pinned district code (`transform.py:636-659`, `855-862`); dedup merges the two Total rows (`transform.py:979-1011`).
- Gold: `year=2024/districts.parquet` has `(7820121, leaders, low_poverty)` and one `(7820121, leaders, total)`, each rate `1.0`; it has no `(7820619, leaders, low_poverty)` or `(7820619, leaders, total)` district row. The school file correctly has main `(7820121, 0121, leaders, not_applicable)` and Trilith `(7820619, 0619, leaders, low_poverty)`.
- Result: MISMATCH — Low Poverty is assigned to the wrong campus and two Total observations become one because both null/null/1.0 tuples receive code `7820121`.

## Needs Follow-up

- School-level Leaders rows have no `poverty_subgroup=total` source or gold row in the inspected years, while the contract declares `has_total: true` based on district/state rows. A consumer automatically pinning `total` at school level could return an empty Leaders query. The source rows themselves are preserved; verify the API/Data Talk recommendation behavior before changing schema or deriving rows.

## Required Fixes

### Fix 1: Restore the two 2024 Utopian charter aggregates to their own district keys

- **Severity**: MEDIUM
- **Issue**: The 2024 Leaders/Low Poverty aggregate from Utopian's Trilith campus is assigned to main-campus district `7820121`, and two distinct Leaders/Total campus aggregates collapse to one `7820121` row. The Trilith district aggregate is missing despite the source publishing it.
- **Evidence**: In `educator_qualifications_inexperienced_teachers_leaders_2024.csv`, physical rows 5770-5774 place the first truncated Leaders/Total aggregate next to the main Utopian Charter School, then the truncated Low Poverty and second Total aggregates next to Utopian Trilith. School rows identify the campuses and strata. Gold `year=2024/districts.parquet` has Low Poverty and one Total only at `7820121`, with no `7820619` Leaders district rows; `year=2024/schools.parquet` correctly identifies Trilith as `(7820619, 0619, leaders, low_poverty)`. The transform repairs both aggregate names to the same string, resolves them to one pinned code, then deduplicates the now-identical Total keys. Manifest records one 2024 `duplicate_rows_deduped` loss.
- **Location**: `src/etl/education/gosa/educator_qualifications_inexperienced_teachers_leaders/transform.py:457-541`, `:636-659`, `:979-1011`.
- **Suggested fix**: Add a topic-local, 2024-only disambiguation before code resolution/dedup that preserves the two source campus blocks: bind the first Utopian Leaders/Total aggregate to `7820121`; bind the subsequent Low Poverty and Total aggregates to `7820619`, using the adjacent named school rows and source order under a strict expected-shape guard. Fail on source drift, and verify two distinct district Total rows, Low Poverty at Trilith, and zero Utopian dedup loss. Re-run transform and generic validation; do not edit gold directly.

## Notes

- An in-memory replay of 2025 and saved gold both have 6,854 rows and zero metric differences by natural key after documented exclusions and masking. Replays of 2018, 2022, 2023, and 2024 also had zero differences against saved gold. That checks implementation-to-output consistency; Check 6 independently tests whether implementation-to-source entity attribution is correct.
- The 2024 Utopian problem predates this refresh and is described as a parity caveat in the transform and contract. Approval and disclosure do not make the wrong district attribution or lost campus row faithful to bronze. Only this review report was modified.
