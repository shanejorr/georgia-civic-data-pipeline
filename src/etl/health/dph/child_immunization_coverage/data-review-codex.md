# Data Review: child_immunization_coverage

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 14,320 gold rows match an independent reconstruction from the eight bronze reports; no missing observations, incorrect values, recodes, joins, or deduplication losses were found. Two non-blocking follow-ups are recorded below.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all eight bronze SHA-256 hashes match the structure report; the transform and shared parser predate the manifest; validation postdates the manifest and passes.
- Coverage: every embedded data table and statewide chart in every report, every retained natural key, and all 157,520 gold cells (14,320 rows x 11 columns). Expected rows were reconstructed with Python's HTML parser, explicit source-label maps, decimal percentage conversion, and the counties dimension, independently of the transform's parser and row-building functions.
- A separate in-memory execution of the current transform's read/build functions also reproduces current gold exactly. No transform export, contract emission, or validation-report write was invoked.

## Files Reviewed

- Transform: `src/etl/health/dph/child_immunization_coverage/transform.py`
- Contract: `contracts/health/child_immunization_coverage.odcs.yaml`
- Bronze files: all eight `data/bronze/health/dph/child_immunization_coverage/Child Immunization Report {2018..2025}.html` files; their `bronze-data-structure.md` and `_provenance.md`.
- Gold files: all 16 files under `data/gold/health/child_immunization_coverage/year={2018..2025}/`: `states.parquet` and `counties.parquet` per year. No additional Parquet files or unexpected years exist.
- Manifest: `data/gold/health/child_immunization_coverage/_transform_manifest.json`
- Validation report: `data/gold/health/child_immunization_coverage/_validation.json`
- Source parser/configuration: `src/etl/health/dph/_immunization.py` and the immunization constants in `src/etl/health/dph/download.py`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `contracts/_dimensions/counties.odcs.yaml`, and the tract key definition in `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting context: `CLAUDE.md` (also `AGENTS.md`), `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `topic-status.yaml`, `docs/health-data-sources.md` B5 and its OASIS breakdown decision, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the data-cleaning standards/checklist, and the bronze-structure, transform, review, fix, and full-pipeline skill instructions.
- Relevant shared implementation: county matching, manifest accounting, harmonization, deduplication, geography nulling, export, contract property/grain/hash derivation, contract type parsing, vocabulary, and contract-quality SQL execution in `src/utils/`.
- Independence: no previous Claude or Codex review was read.

## Contract Verification

- Schema/parquet column match: PASS — all 16 files match all 11 contract properties, including order and physical types. The current authored column declaration matches both.
- Column roles and grain: PASS — natural key is `(year, county_fips, tract_geoid, race, ethnicity, age_bracket, insurance_type, vaccine)`. `population_mismatch_flag` is explicitly excluded from grain and correctly depends on county/year. Exactly one coverage measure family is present; `num_children` is its published denominator, not a fabricated vaccinated count.
- Metric units and derived quality checks: PASS — `pct_up_to_date` is `Float64`, unit `proportion`, headline metric, bounded to [0,1]; `num_children` is `Int64`, unit `count`, denominator component, with non-negativity and positive-populated-count checks. No numerator is published or synthesized.
- Categorical enums: PASS — every actual distinct value matches its contract enum for race, ethnicity, age, insurance and vaccine. All 33 per-value coverage entries match gold row counts and year spans. Source `Unknown` and `Other Race` are genuine published groups, not fallbacks.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition `year`, path template `health/child_immunization_coverage/year={year}/{detail}.parquet`, years 2018-2025, no gaps, and matching local/S3 server paths. All tract keys are NULL.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties natural key and `tract_geoid` targets the global tracts natural key. All 159 populated county keys resolve; there are no populated tract keys. No school or district join is involved.
- Schema hash/version consistency: PASS — version 1.0.0 is appropriate for this unapproved new topic. Independent use of the emitter's hash function on both the current authored properties and the emitted properties yields `1bd00e38c1bfd5d7d182def197c1c51a92a85e3e30799bed1cf6f52793c06ceb`.
- Source semantics: PASS for published figures, cohort birth windows, vaccine dose definitions, address-based counties, flag interpretation, suppression, insurance overlap, and race/ethnicity separation. The exact registry snapshot date remains unspecified by the source; see follow-up 1.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-28T05:29:16.430606+00:00`, after manifest `2026-10-28T05:23:09.024442+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 reported checks pass, with zero failures or warnings. All 25 contract quality SQL checks were also executed against current gold using the read-only, in-memory check function and pass.
- Validator warnings explained: N/A — none. Stable metric NULL patterns have direct source explanations: 70 insurance denominator NULLs per year, and no coverage NULLs.
- §15b quality-check coverage (cross-column invariants authored): PASS — all 17 authored checks are present unchanged in the emitted contract, alongside eight derived checks. They cover ten vaccines per group, constant cohort count, one breakdown per row, statewide-only breakdowns, exact insurance count NULLs, non-NULL coverage, positive counts, partition totals and weighted coverage, county/state count bounds, 159 counties, series/component ordering, overlapping public-insurance coverage, flag placement/constancy, the year floor, and NULL tract keys. Bronze-only district and UNKNOWN-county reconciliations run before those rows are excluded.

## Manifest Verification

- Files processed coverage: PASS — the eight HTML filenames, years and single schema era match the actual inventory exactly. Each file's recorded 208 source observations mean ten chart bars plus 198 wide table rows; the row tracker separately uses 1,990 long vaccine observations. The two Markdown files are documentation, not ignored source data.
- Categorical and recode coverage: PASS — all 200 explicit map entries were reviewed: 20 vaccine labels, seven races, three ethnicities, two ages, seven insurance types, 159 counties and two flags. Every observed source value is recorded and every `unmapped_count` is zero. The four `all` totals are explicit structural constants introduced on unrelated breakdown rows; this explains their absence from the raw-label recode outputs.
- Row-count reconciliation: PASS — 15,920 long bronze observations = 14,320 gold + 1,520 district observations + 80 UNKNOWN-county observations. Every year reconciles exactly; the manifest's gold/source ratio is 1,790 / 1,990 = 0.8994974874.
- Metric stats sanity: PASS — all 16 metric/year summaries were recomputed from actual gold and match the manifest, including rounded means and NULL shares. Overall coverage range is 0.339-1.0; populated cohort counts range from 20 to 417,692. Exactly 560 denominator cells are NULL, all on insurance rows. No impossible values, source suppression cells, read-loss events, or unacknowledged masks exist.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all seven embedded widgets per file are inspected: one chart and six tables. The ten map images are presentation copies and supply no additional structured observations. The single template has the same six table schemas throughout 2018-2025.
- Filter accounting: PASS — per year, exclude 19 district rows x ten vaccines because health districts have no supported geography key, and one UNKNOWN county x ten vaccines because no county key exists. These rows still participate in count and weighted-coverage checks. UNKNOWN children remain included in the published statewide total and breakdowns. No numeric observation is filtered for its value.
- Join accounting: PASS — the 159-name lookup has 159 distinct names, 159 distinct FIPS codes, zero unmatched names, zero unused Georgia county keys and zero normalized-name collisions. Attaching it preserves all 12,720 county-vaccine observations. Check-only joins are reconciled separately below.
- Deduplication accounting: PASS — all source breakdown labels, county labels and district labels are unique within each report. Combined data has zero duplicate natural-key groups before deduplication; the count is 14,320 before dedup, 14,320 after dedup and 14,320 after geography nulling. The higher-coverage tie-break is never exercised, and no subgroup or flag is discarded.
- Aggregation/unpivot accounting: PASS — each wide source row expands to exactly ten vaccine observations; the ten statewide bars remain ten rows. There is no collapsed-row or derived-state-total operation in the served output. Check 7 nevertheless recomputes a real weighted reconciliation against the published state total.

### Per-file/year ledger

Every year starts with 10 chart bars + 198 wide table rows = 208 recorded source observations. Reshaping yields 10 + 198 x 10 = 1,990 long observations. State output is `(1 total + 7 race + 3 ethnicity + 2 age + 7 insurance) x 10 = 200`; county output is `159 x 10 = 1,590`.

| Report file year | Long bronze | District excluded | UNKNOWN excluded | State gold | County gold | Total gold | State children | Known-county children | UNKNOWN children | Flagged counties |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2018 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 417,692 | 222,990 | 194,702 | 70 |
| 2019 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 393,260 | 217,143 | 176,117 | 58 |
| 2020 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 376,815 | 209,708 | 167,107 | 52 |
| 2021 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 361,297 | 198,755 | 162,542 | 54 |
| 2022 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 343,087 | 180,613 | 162,474 | 74 |
| 2023 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 329,662 | 174,096 | 155,566 | 71 |
| 2024 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 317,724 | 164,791 | 152,933 | 69 |
| 2025 | 1,990 | 190 | 10 | 200 | 1,590 | 1,790 | 286,826 | 152,543 | 134,283 | 88 |
| Total | 15,920 | 1,520 | 80 | 1,600 | 12,720 | 14,320 | — | — | — | — |

Children columns use one vaccine lane; summing repeated denominator cells across vaccines would count the same cohort ten times.

### Check-only join ledger

| Join in transform | Cardinality per report | Unmatched keys | Result |
|---|---|---:|---|
| District counts to county counts grouped by district (`_check_counts`) | 19 unique district keys to 19 unique district keys, full join | 0 on either side | 19 rows; every district count equals its counties, UNKNOWN included |
| Weighted race/ethnicity/age/district/county coverage to statewide chart (`_check_weighted`) | Each of five tables reduces to ten unique vaccine keys, joined to ten chart keys | 0 on either side | Ten rows per comparison; all 400 comparisons across eight years within tolerance |
| County-vaccine rows to County -> District lookup | 1,600 rows to 160 unique county keys | 0 on either side | 1,600 rows; no multiplication |
| Weighted counties by district/vaccine to published district/vaccine coverage | 190 unique keys to 190 unique keys, full join | 0 on either side | 190 rows; all 1,520 comparisons across eight years within tolerance |

The largest counted-breakdown/state difference is 0.0008464295 as a proportion (0.084643 percentage point); the largest county/district difference is 0.0008581375 (0.085814 point). Both are within the declared 0.0011 tolerance for independently rounded percentages.

## Reconciliation Checks

- Artifact freshness: PASS — transform mtime `2026-10-28T05:23:02.230578+00:00` and shared parser mtime `05:19:11.323971+00:00` precede the manifest. All 16 gold files were written immediately before it; validation follows. The current in-memory pipeline exactly reproduces gold.
- Contract freshness: PASS — emitted at `2026-10-28T05:23:09.131536+00:00`, matching current authored schema, quality checks, gold layout and hash. No `_metadata.json` dependency is used.
- Year coverage: PASS — all eight source years, 2018-2025, appear in both detail files, manifest, contract range and availability metadata; no extra years or empty partitions.
- Row preservation: PASS — independent full-key comparison finds zero missing keys, zero extra keys and zero duplicates. All exclusions are accounted for in the ledger.
- Column coverage: PASS — all source keys, categories, cohort counts, vaccine percentages and county flags have an explicit lineage below. District-only observations and their flags are intentionally outside the health fact geography model.
- Recode accuracy: PASS — every vaccine label/header and every race, ethnicity, age, insurance, county and flag mapping agrees with actual source values. There are no pass-through/fallback categories.
- Asian-family demographic recodes (§5b): PASS — every source year publishes separate Asian and Native Hawaiian/Other Pacific Islander rows, retained as `race='asian'` and `race='pacific_islander'`; no combined bucket is introduced.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — race and ethnicity are separate, one-way topic categoricals, never a falsely exclusive shared race/ethnicity axis. Each race partition and each ethnicity partition sums to its cohort total. Insurance's published overlapping public-insurance rollup is explicitly declared `non_additive`.
- Demographic collision aggregation before dedup (§5): N/A — no demographic FK or recode collisions. No raw labels within an axis collapse together. Topic-specific race/ethnicity preserve DPH's any-ethnicity race convention rather than relabeling it as the platform's non-Hispanic race dimension.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): FAIL, cosmetic only — identifying categoricals precede metrics, but the non-grain Boolean `population_mismatch_flag` follows the two metrics. This changes no key, value or join; see follow-up 2.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no such columns in any Parquet file. County/district names are used only during parsing, checks and key resolution.
- Canonical column vocabulary (§16): PASS — `pct_up_to_date`, `num_children`, `age_bracket`, the geography keys and other categories agree with the vocabulary and semantic naming conventions. Education-specific names are inapplicable.
- Shared categorical utilities applied (§10a): N/A — no grade or subject axis and no shared demographic FK. County matching and all pipeline-level operations use the shared utilities.
- Tidy long format (§9): PASS — one row per vaccine at the declared natural grain; no vaccine, race or year encoded as a metric-column family.
- FK keys present in dimension tables (§13): PASS — all 159 populated county FIPS codes resolve to distinct county dimension keys. Tracts are all NULL; district, school and demographic FKs are absent.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — one key metric, exact categorical enums, totals on the four optional breakdown axes, and a required vaccine choice with `seven_vaccine_series` first. Non-additivity prevents treating repeated vaccine denominators or overlapping insurance labels as distinct children. There is no supported county-level demographic breakdown implied by the rows.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS for accuracy, units, domain key shape, source suppression, geography, natural keys and family scope. All percentages are divided by 100 without loss of their published precision. Strict numeric parsing is justified by the absence of suppression markers in this inventory. The only ordering deviation is cosmetic and explicitly identified above.

### Field-level lineage

| Gold field | Bronze origin / documented constant | Transform path and verified disposition |
|---|---|---|
| `year` | Filename year, chart title, six table captions and methods cohort year | `_expected_files`, `read_tables`, `_check_methods`; all eight years agree |
| `county_fips` | County table's 159 named counties | `county_rows` -> `resolve_county_fips`; exact county-dimension matching; NULL for published statewide rows |
| `tract_geoid` | No tract observations in these reports | `build_gold` supplies typed NULL; shared geography rules preserve it |
| `race` | Seven labels in Data by Race | `state_rows`, strict `RACE_MAP`; `all` only on rows without a race breakdown |
| `ethnicity` | Three labels in Data by Ethnicity | `state_rows`, strict `ETHNICITY_MAP`; `all` elsewhere |
| `age_bracket` | Two labels in Data by Age | `state_rows`, strict `AGE_MAP`; `all` elsewhere; the structure doc's proposed `age_group` name is changed without losing any observation |
| `insurance_type` | Seven labels in Data by Insurance Coverage | `state_rows`, strict `INSURANCE_MAP`; `all` elsewhere |
| `vaccine` | Ten chart labels and ten table coverage headers | `state_rows` / `_vaccine_and_pct`; two label vocabularies normalize to the same ten source-defined vaccines |
| `pct_up_to_date` | Chart's printed percentage, or table's vaccine percentage | Decimal percent divided by 100; chart plotted and printed figures agree; exhaustive cell comparison has zero mismatches |
| `num_children` | Chart title's N, or Total by Race/Ethnicity/Age/County | Thousands separators removed; exact integers repeated on ten vaccine rows. Insurance has no source count and remains NULL, never filled with N or zero |
| `population_mismatch_flag` | County Flag, `*` or empty string | `county_rows`; `*` -> true, empty -> false, NULL on state rows. Asterisk is a reliability flag, not a suppressed metric |

The structure doc's proposed `demographic` field is deliberately represented by separate race and ethnicity categoricals. DPH supplies no crossed race x ethnicity cells from which non-Hispanic race counts could be recovered; no such cells are fabricated. District labels and totals are retained for reconciliation only, consistent with the domain's excluded district grain.

## Spot Checks

### Check 1: Earliest statewide total

- Bronze: `data/bronze/health/dph/child_immunization_coverage/Child Immunization Report 2018.html`, Georgia Totals chart: N = 417,692, seven-vaccine series = `68.6%` (also plotted as 68.6).
- Transform path: `read_tables` at `transform.py:1046`, then `state_rows` at `transform.py:1116`.
- Gold: `data/gold/health/child_immunization_coverage/year=2018/states.parquet`, four breakdowns `all`, vaccine `seven_vaccine_series`: `num_children=417692`, `pct_up_to_date=0.686`, NULL geography and flag.
- Result: MATCH — chart observation preserved and percentage scaled correctly.

### Check 2: Separate Asian and Pacific Islander source groups

- Bronze: 2018 report, Data by Race, rows 2 and 4: Asian, `18,128`, series `66.1%`; Native Hawaiian or Other Pacific Islander, `389`, series `62.7%`.
- Transform path: `RACE_MAP` and `state_rows` at `transform.py:1116`; ten vaccine observations per source group.
- Gold: 2018 `states.parquet`, `race='asian'`: count 18128, series 0.661; `race='pacific_islander'`: count 389, series 0.627. Ethnicity, age and insurance are `all`; no combined Asian/Pacific Islander row exists.
- Result: MATCH — split convention and two distinct cohort counts preserved.

### Check 3: Latest county lookup and reliability flag

- Bronze: `Child Immunization Report 2025.html`, Data by County row 2: CATOOSA, total `425`, flag `*`, series `62.4%`, DTaP `68.5%`.
- Transform path: `county_rows` at `transform.py:1191`, then `resolve_county_fips` at `transform.py:1445`.
- Gold: `data/gold/health/child_immunization_coverage/year=2025/counties.parquet`, county `13047`: series 0.624 and DTaP 0.685, count 425 on each row, flag true, four breakdown axes `all`.
- Result: MATCH — reshaped observations survive a many-to-one lookup without multiplication; asterisk becomes the flag.

### Check 4: Missing denominator is not fabricated

- Bronze: 2018 report, Data by Insurance Coverage, Unknown row: series `33.9%`; the table has no cohort-count column.
- Transform path: `BREAKDOWNS` insurance count is `None`; `state_rows` at `transform.py:1116` supplies a typed NULL denominator.
- Gold: 2018 `states.parquet`, `insurance_type='unknown'`, series: coverage 0.339, count NULL, flag NULL. The other three optional breakdown axes are `all`.
- Result: MATCH — global minimum coverage is preserved, and all ten insurance-vaccine denominators remain legitimately unavailable.

### Check 5: Smallest county and a published 100 percent

- Bronze: 2025 report, Data by County row 111: WEBSTER, total `20`, flag `*`, IPV `100.0%`, HepB `100.0%`, series `70.0%`.
- Transform path: `_unpivot` at `transform.py:1084`, percentage conversion, `county_rows`, county resolution.
- Gold: 2025 `counties.parquet`, county `13307`: `num_children=20`, flag true; IPV and HepB are 1.0, series is 0.7.
- Result: MATCH — possible extreme percentages and the small published cohort are retained under the health domain's publisher-suppression rule.

### Check 6: Explicit exclusion without subtracting children from the state

- Bronze: 2025 report, Data by County row 160: district Unknown, county UNKNOWN, count `134,283`, series `77.7%`. The district table separately contains 19 rows, including Unknown.
- Transform path: `read_year` at `transform.py:1406` excludes district observations after cross-checking; `county_rows` at `transform.py:1191` records the ten UNKNOWN-county observations as filtered.
- Gold: 2025 has exactly 159 populated county keys and no synthetic unknown county. The state series row remains N = 286826 and coverage 0.752; known-county counts sum to 152543, and `152543 + 134283 = 286826`.
- Result: MATCH — exclusions are valid for the geography model; their cohort members remain represented in the published statewide observations.

### Check 7: Formula-level reconciliation of a published total

- Bronze: 2025 Data by Race series pairs `(children, percent)` are `(1382,77.3)`, `(10391,82.1)`, `(76671,73.6)`, `(305,76.4)`, `(70379,72.6)`, `(17302,67.6)`, `(110396,78.5)`. Their counts sum to 286826.
- Transform path: `_check_counts` at `transform.py:1258` and `_check_weighted` at `transform.py:1285`; these verify the published total and do not replace it.
- Gold: 2025 state series coverage is 0.752. Independent recomputation `SUM(children * percent / 100) / 286826 = 0.7520738670831792`, differing by 0.0000738671 (0.007387 percentage point). Including UNKNOWN, the independent county-weighted series is 0.7520990321658427, also consistent with the same state row.
- Result: MATCH — published rounded coverage reconciles within tolerance. No source rows are collapsed into a new served aggregate; count checks and weighted checks introduce no output observations.

## Needs Follow-up

1. **Registry snapshot timing is unspecified.** The reports give the birth window and the rule that doses must have been correctly given by 36 months, but do not give an extract/as-of date. `YEAR_MEANING` at `src/etl/health/dph/child_immunization_coverage/transform.py:741` goes further by saying counted doses occurred before or during the report year. For example, the latest-born member of the 2025 source cohort was born 2024-05-31 and reaches 36 months in 2027. The available tables cannot establish whether later recorded doses enter a regenerated historical report. Recommend wording that states the report year, birth window and 36-month rule without asserting a calendar cutoff unless independently documented. This is an unresolved temporal-metadata risk, not evidence of an incorrectly transformed percentage or year key.
2. **Cosmetic column order.** `population_mismatch_flag` is a categorical property but is placed after metrics in `STANDARD_COLUMNS` and `COLUMNS`. A future layout cleanup can place it before metrics in both declarations. Current contract and Parquet agree, and the flag is correctly excluded from the key; no data accuracy fix is required.

## Notes

- This is an audit of the supplied local bronze snapshots and current local gold, not a claim about newer source releases or the accuracy of GRITS itself. No source was re-downloaded.
- The large UNKNOWN-county share (44.35-48.13%) and the flag counts are source facts, explicitly disclosed in the contract. County sums must not be interpreted as Georgia totals.
- No suppression trace exists because every actual numeric source cell is populated and numeric. Insurance count NULLs reflect an absent column; flag asterisks are not suppression.
- No collapsed-row formula, conflicting dedup group, or alias collision exists to trace; exhaustive checks establish their absence. Check 7 supplies a concrete aggregate reconciliation anyway.
- The only file created or changed by this review is `src/etl/health/dph/child_immunization_coverage/data-review-codex.md`. Transform, utilities, bronze, gold, contract, validation report and approval state were left unchanged.
