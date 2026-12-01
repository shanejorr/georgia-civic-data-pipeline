# Data Review: h1b_lca_secondary_worksites

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Current artifacts support the four challenged design decisions, and the audited bronze projections, transform guards, contract, validator, and gold output reconcile without a must-fix accuracy defect.

## Summary

- Review date: 2026-09-26
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — manifest generated 2026-09-26T07:24:37.900558+00:00; passing validation followed at 2026-09-26T07:24:38.945632+00:00.
- Resource discipline: memory was checked before data work (8 GiB available); the 3 GiB workbook set was not bulk-read. Cached Parquet projections and lazy, projected scans were used, with raw-workbook inspection limited to the permitted maximum.

## Files Reviewed

- Transform: `src/etl/immigration/dol_oflc/h1b_lca_secondary_worksites/transform.py`
- Contract: `contracts/immigration/h1b_lca_secondary_worksites.odcs.yaml`
- Bronze files: 24 FY2020-FY2025 quarterly disclosure workbooks and six FY2020-FY2025 annual worksite workbooks in sibling `h1b_lca_positions`, plus both topics' worksite-geocode inputs; FY2026 Q3 disclosure/worksite files were inventoried but intentionally excluded.
- Gold files: 12 files — `states.parquet` and `counties.parquet` for each FY2020-FY2025 partition.
- Manifest: `data/gold/immigration/h1b_lca_secondary_worksites/_transform_manifest.json`
- Validation report: `data/gold/immigration/h1b_lca_secondary_worksites/_validation.json`
- Supporting docs: `data/bronze/immigration/dol_oflc/h1b_lca_secondary_worksites/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, data-cleaning standards/checklist, ETL and immigration domain instructions.

## Contract Verification

- Schema/parquet column match: PASS — validator checked all 12 Parquet files; actual columns are `year`, `county_fips`, `occupation_group`, `visa_class`, `num_applications`, `num_positions_certified` in contract order.
- Column roles and grain: PASS — natural grain is year + nullable county FIPS + occupation group + visa class; state and county detail levels use the intended level-specific key subsets.
- Metric units and derived quality checks: PASS — both metrics are counts; `num_applications` is the sole key metric and `num_positions_certified` is explicitly documented as an upper bound, not a component needed to derive the key metric. All 15 contract SQL checks pass.
- Categorical enums: PASS — occupation and visa enums agree with the transform and gold; the manifest records 244 observed SOC strings and all four observed visa labels with zero unmapped values.
- Detail levels and layout metadata: PASS — FY2020-FY2025, year partitions, `states`/`counties`, and default `states` match disk.
- Foreign-key descriptors: PASS — `county_fips` resolves to the counties dimension; all 159 populated keys resolve.
- Schema hash/version consistency: PASS — emitted contract is version 1.0.0 and current validation confirms contract/parquet agreement.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 22 pass / 0 fail / 0 warning, timestamp 1.045 seconds after manifest generation.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, grain uniqueness, 15 quality SQL checks, county FK, and canonical vocabulary all pass.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks pin annual state totals and county-minus-state excess, categorical partitions, complete grids, years, non-null/nonnegative counts, positions >= applications, and county cells <= state totals.

## Manifest Verification

- Files processed coverage: PASS — the manifest records all 30 row-bearing inputs: four disclosure workbooks plus one worksite workbook for each FY2020-FY2025. The two geocode CSVs and TIGER boundary archive are supporting lookup inputs rather than row-ledger sources; their exact bytes are pinned in the bronze checksum inventory and their runtime use is guarded by duplicate-address and placement-count assertions. FY2026 Q3 files are explicitly recorded as not read because the worksite extract is incomplete.
- Categorical and recode coverage: PASS — zero unmapped SOC or visa values; produced values match contract enums after the transform adds structural `all` rows.
- Row-count reconciliation: PASS — gold has exactly 1,164 rows: 194 per year (35 state cells + 159 county cells). Explicit filter counts are step/event counts across overlapping source streams and therefore correctly are not treated as a partition of the manifest's deduplicated bronze count.
- Metric stats sanity: PASS — no metric nulls, minima are 0 from complete grids, annual maxima equal the statewide totals, and positions are never below applications.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each included fiscal year has all four disclosure quarters and one same-year worksite file; the FY2026 partial pair and non-data PDFs are expressly excluded.
- Filter accounting: PASS — 181,349 non-certifying/re-determined LCAs, 4,763,210 non-Georgia worksite rows, 158,130 Georgia worksite rows whose first worksite is already Georgia, and 400,161 cumulative-quarter duplicate case rows are recorded by reason. These step counts overlap by design.
- Join accounting: PASS — annual deduplicated disclosure rows join to the same FY worksite file by `(year, CASE_NUMBER)`; coverage is pinned at 549,531/558,626 certified cases for FY2020, 508,095/508,103 for FY2023, and complete for FY2021, FY2022, FY2024, and FY2025. The categorical left join is one-to-one by `(year, CASE_NUMBER)` and county-geocode inputs reject duplicate address keys.
- Deduplication accounting: PASS — disclosure cumulative quarters are resolved deterministically by latest decision date/later quarter; state grain uses one row per LCA, county grain one row per `(LCA, county)`, and the final natural-key collision guard passes before level-aware deduplication.
- Aggregation/unpivot accounting: PASS — no wide-to-long unpivot. Each year expands to a zero-filled 35-cell statewide categorical cube plus the complete 159-county grid; one LCA contributes once statewide and once in every distinct Georgia county it lists.

## Reconciliation Checks

- Artifact freshness: PASS — contract, manifest, validation, and all gold files were emitted in the same successful run; current source inventory matches the guarded inventory.
- Contract freshness: PASS — the contract was emitted from the current transform/gold and has no `_metadata.json` dependency.
- Year coverage: PASS — exactly FY2020-FY2025; no FY2026 gold partition.
- Row preservation: PASS — annual exact LCA totals are 1,966; 3,040; 4,297; 3,294; 3,347; 3,196. FY2020's known 9,095-case national worksite-file gap and FY2023's 8-case gap are disclosed rather than fabricated.
- Column coverage: PASS — all gold fields trace to fiscal-year metadata, worksite county placement, disclosure SOC/visa/positions, or documented grid constants; employers, addresses, secondary-entity names, wages, and case identifiers are excluded from gold.
- Recode accuracy: PASS — visa mappings are exact; SOC grouping rules are inherited from the sibling, exhaustively manifested, and fail on unmapped input. County placement/reclassification counts are pinned per year.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, county FIPS, two categoricals, two metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `num_applications` and `num_positions_certified` accurately name this event family.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject field.
- Tidy long format (§9 — no demographics/years/components as column names): PASS.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — county FK validation resolves all 159 county codes.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — occupation and visa are independent enums/filters; county joins through the declared FK; limitations and usage warn that county rows are not additive.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — correct types, real zeros, no suppression markers, no impossible counts, year-partitioned layout, and no disclosure control for LCA/job-slot counts.

## Design Decisions Tested

- Key metric: PASS — `num_applications` counts demonstrated Georgia-listing LCAs exactly. `num_positions_certified` repeats the full LCA position count and is only an upper bound for positions that might work in Georgia; 18,415 of 18,450 single-Georgia-site LCAs have worksite workers equal to the LCA position count, supporting the contract warning and the same-event-variant treatment.
- County non-additivity: PASS — distinct `(year, CASE_NUMBER, county_fips)` pairs deliberately count an LCA once per listed Georgia county. County sums exceed state counts by the pinned annual LCA amounts +65, +50, +87, +63, +81, +81; FY2025 is net of three unplaceable LCAs. Contract usage/limitations and a passing SQL invariant expose the rule.
- FY2026 exclusion: PASS — transform inventory accepts but does not read the Q3 disclosure/worksite pair, and no 2026 gold exists. The source profile documents that the partial worksite file omits first-worksite rows for 36,805 cases, so publishing the year would introduce structurally biased undercoverage.
- Certified-only scope: PASS — `certified_cases()` retains the sibling's two certifying statuses after fiscal-year dedup/classification, logs all other removals, and state totals match the certified secondary-worksite pins. The scope avoids a non-comparable status breakdown because early worksite files omit non-certified cases.

## Spot Checks

### Check 1

- Bronze: FY2020 case `I-200-19274-066279` is `Certified`, has one position, SOC `15-1132.00`, visa `H-1B`, and disclosure first-worksite state `TN`; its annual worksite file has one Tennessee row and one `GEORGIA` row in Forsyth County/ZIP 30040. The raw XLSX row and cached worksite projection match on case, state, county, and ZIP.
- Transform path: `certified_cases()` at transform.py:552-591 retains the case; `secondary_sites()` at 594-641 retains the Georgia row because the first state is not GA; the sibling maps SOC 15-1132 to `software_developers` and H-1B to `h1b`; `county_pairs()` at 1014-1020 emits one `13117` pair.
- Gold: the case contributes one application and one position to FY2020 state `software_developers`/`h1b` and county `13117` all/all; the independently rebuilt site frame has exactly those values.
- Result: MATCH

### Check 2

- Bronze: FY2020 case `I-200-19296-105624` is `Certified`, has one position, SOC `15-1132.00`, visa `H-1B`, and disclosure first-worksite state `VA`; its worksite file has Virginia plus Georgia rows in Forsyth and Fulton counties.
- Transform path: `lca_frame()` at 1007-1011 emits the LCA once for state grain; `county_pairs()` emits distinct pairs for FIPS `13117` and `13121`.
- Gold: the case contributes 1 application/1 position statewide but 1/1 to each of two county cells. The independent county ledger reproduces all six annual county-minus-state gaps exactly: applications +65, +50, +87, +63, +81, +81 and positions +89, +62, +98, +73, +87, +92.
- Result: MATCH

### Check 3

- Bronze: FY2021 case `I-200-20275-852653` has a North Carolina first worksite, appears in the same-year worksite file with a Georgia site, but its final classified status is `withdrawn` with `_certified=0`.
- Transform path: `certified_cases()` filters it before the worksite join because `withdrawn` is not in `['certified', 'certified_withdrawn']`; the manifest records this removal under the 181,349 non-certifying/re-determined rows.
- Gold: it contributes neither an application nor positions to this certified-only topic.
- Result: MATCH

### Check 4

- Bronze: projected/filter-pushed raw DuckDB reads were limited to `LCA_FY2020_Worksites.xlsx` and `LCA_Worksites_FY2025_Q4.xlsx`. The first three `WORKSITE_STATE='GEORGIA'` rows in each raw workbook exactly match the cached projections. The FY2020 sample begins with Forsyth/30040 and Fulton/30308/30328; the FY2025 sample has the documented Q4 blank counties at ZIPs 30004, 30305, and 30346.
- Transform path: `_convert_worksites()` at 410-480 projects the eight used columns; `read_worksites()` at 488-542 asserts complete row counts, case counts, exact Georgia spelling, and zero blank case numbers before applying the Georgia filter.
- Gold: the raw/cache equivalence supports the cached-projection audit; FY2025 blank counties then follow the pinned address/ZIP placement chain, while unplaceable rows remain state-only.
- Result: MATCH

## Notes

- The manifest `row_counts.total_bronze` reflects the transform manifest's deduplicated accounting, whereas `filtered_explicit` records stepwise removals from overlapping disclosure/worksite streams. Their difference is not interpreted as unexplained loss.
- No Nominatim query was made. This audit reviewed the transform's Census-Geocoder/TIGER placement rules, exact input checksums, pinned reclassification counts, duplicate-address guard, county dimension FK check, and county-count invariants; it did not claim a separate parcel-record validation of all 908 moved county assignments.
