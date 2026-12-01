# Data Review: h1b_lca_positions

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The contract, passing validator, manifest accounting, current gold, and three user-limited Georgia-only workbook spot-checks agree; no bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-09-24
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the current directory has exactly the 25 disclosure workbooks recorded by the manifest and bronze structure report; their recorded SHA-256 values agree, all workbook mtimes precede the 2026-09-24 transform, the validation timestamp is later than the manifest, and all 14 expected gold files are present.
- Direct bronze-read constraint: Per the review instruction, workbook data was read only from FY2020 Q1, FY2025 Q4, and FY2026 Q3, always with `read_xlsx(all_varchar=true, stop_at_empty=true)` and `WHERE WORKSITE_STATE = 'GA'`. The remaining files were reconciled through their manifest profiles, strict transform assertions, inventory, and recorded checksums rather than re-read.

## Files Reviewed

- Transform: `src/etl/immigration/dol_oflc/h1b_lca_positions/transform.py`
- Contract: `contracts/immigration/h1b_lca_positions.odcs.yaml`
- Bronze files: inventory of 25 `LCA_Disclosure_Data_FY####_Q#.xlsx` inputs; direct Georgia-filtered reads of `LCA_Disclosure_Data_FY2020_Q1.xlsx`, `LCA_Disclosure_Data_FY2025_Q4.xlsx`, and `LCA_Disclosure_Data_FY2026_Q3.xlsx`. The seven worksite workbooks and 21 PDFs are explicitly collected-but-not-read inputs and do not feed this fact table.
- Gold files: 14 Parquet files, `year=2020` through `year=2026`, each with `states.parquet` and `counties.parquet`
- Manifest: `data/gold/immigration/h1b_lca_positions/_transform_manifest.json`
- Validation report: `data/gold/immigration/h1b_lca_positions/_validation.json`
- Supporting docs: `data/bronze/immigration/dol_oflc/h1b_lca_positions/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all 14 files expose, in order, `year`, `county_fips`, `case_status`, `occupation_group`, `visa_class`, `num_positions_certified`, `num_positions_requested`, and `num_applications`; validator check `contract_parquet_schema` passed.
- Column roles and grain: PASS — natural grain is `year + county_fips + case_status + occupation_group + visa_class`; direct gold grouping found zero duplicate grain tuples.
- Metric units and derived quality checks: PASS — all three metrics are `unit: count`, `num_positions_certified` is the sole key metric, non-negativity checks exist, and actual ranges are nonnegative with no NULLs.
- Categorical enums: PASS — actual gold values exactly match the contract enums: 6 case-status values, 7 occupation-group values, and 5 visa-class values, including each `all` total.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `states`, `year` partitioning, and `immigration/h1b_lca_positions/year={year}/{detail}.parquet` match the 14-file layout.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips` is correctly declared; the validator resolved all 159 keys, and the counties dimension has 159 rows and 159 distinct non-NULL keys.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `6341ee75503f52d3c05c2818ecbb4ceb4000dcb82cf205853bc30bae173b4128`, year range 2020–2026, and available-year metadata are coherent with transform and gold.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-24T08:18:54.741615+00:00`; validation `2026-09-24T08:20:17.682258+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22/22 validator checks passed, including all 21 contract quality checks.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce published totals, status counts, state/county reconciliation, complete grids, all three marginal partitions, non-NULL metrics, certification/request relationships, and earlier-year withdrawal semantics.

## Manifest Verification

- Files processed coverage: PASS — exactly 25 disclosure workbooks appear in disk inventory, bronze report, and manifest; their report/manifest SHA-256 records agree. All seven fiscal years are represented. The worksite workbooks are correctly excluded because they repeat a case's workers at each site and are not additive.
- Categorical and recode coverage: PASS — `unmapped_count` is zero for `case_status`, `occupation_group`, and `visa_class`; manifest-produced values match gold and contract enums. Strict source guards cover raw statuses, visa/prefix agreement, valid SOC groups, six documented SOC repairs, and county-name failures.
- Row-count reconciliation: PASS — 4,269,415 quarter-file rows become 3,869,254 distinct fiscal-year cases after 400,161 documented within-year duplicate rows; the exact Georgia filter removes 3,726,324 non-Georgia cases, leaving 142,930 Georgia applications. These are aggregated into 2,583 gold rows: 210 state cells plus 159 county cells for each of seven years.
- Metric stats sanity: PASS — all 2,583 rows have non-NULL nonnegative metrics. Statewide all-category totals match the manifest pins for every year; FY2020–FY2025 certified-position totals also match DOL's published Georgia values.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every disclosure workbook is processed; all worksite workbooks and PDFs have an explicit non-additive/reference-only disposition. FY2026 is correctly labeled partial through Q3.
- Filter accounting: PASS — 3,726,324 distinct cases are excluded because the first worksite state is not exactly `GA`; direct reads found no padded/spelled Georgia variant in the sampled files, and the transform fails on such a variant rather than dropping it silently.
- Join accounting: PASS — county-name matching is left-preserving and fail-closed for every non-NULL name. The county dimension is one row per FIPS. The ZIP lookup is constructed as one deterministic population-dominant row per ZIP before its left join, so it cannot multiply applications. It recovers 3 FY2020 and 3,650 FY2025 rows; 23 FY2025 rows remain unplaced and are retained at state grain. The manifest's source-county/ZIP comparison reports 93.68% agreement over 138,303 named-county rows and the limitation is disclosed.
- Deduplication accounting: PASS — each workbook is asserted unique by `CASE_NUMBER`; within fiscal year, latest decision date then latest quarter retains one row. The 400,161 removals consist of 386,721 same-date restatements plus 13,440 earlier determinations; same-date duplicates are asserted equal on every read analytic field after documented SOC/ZIP formatting normalization. No cross-year dedup occurs.
- Aggregation/unpivot accounting: PASS — no unpivot is used. The 142,930 application rows aggregate into a full marginal state cube and complete county grid; contract partition-sum checks prove that each state `all` cell equals its disjoint categorical parts. County/state differences are zero except the documented FY2025 unplaced gap of 86 certified positions, 86 requested positions, and 23 applications.

## Reconciliation Checks

- Artifact freshness: PASS — inventory and recorded hashes match, source mtimes predate the generated artifacts, and validation is newer than the manifest.
- Contract freshness: PASS — contract mtime follows the manifest by milliseconds and precedes the passing validation; it is emitted by `emit_contract()` with no `_metadata.json` dependency.
- Year coverage: PASS — contiguous federal fiscal years 2020–2026; FY2026 is explicitly partial through June 30, 2026.
- Row preservation: PASS — every source-row reduction is accounted for by within-year case deduplication or the exact Georgia first-worksite filter; unplaceable county rows remain in state totals.
- Column coverage: PASS — every selected fact key, fact categorical, and fact metric has source lineage. Deferred wages, petition-basis splits, industry, dependency status, names, addresses, secondary worksites, and derived ratios are explicitly excluded and remain reconstructible or retained in bronze.
- Recode accuracy: PASS — raw status and original-certification date drive the five disjoint status values; four visa labels map strictly and agree with case prefixes; SOC groups and documented repairs are fail-closed; county normalization and ZIP recovery are measured and disclosed.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is year, county FIPS, the three categoricals, then the three metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — `topic` and `detail_level` are absent; no case identifier, employer/person name, street address, ZIP, SOC title, or other dimension attribute is published.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the three count metrics use canonical `num_` names; education-only vocabulary is not applicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or academic subject column.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — years are rows/partitions and each categorical is a single long-form column.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 observed `county_fips` values resolve in the global counties dimension.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — categorical roles/enums, sole key metric, natural grain, default detail, and county FK are complete and internally consistent.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — fiscal-year semantics, partial-year caveat, zero-is-real policy, non-additive worksite exclusion, count types, geography nulling, and absence of suppression are documented and enforced.

## Spot Checks

### Check 1

- Bronze: FY2020 Q1, Georgia-filtered direct read: 3,949 rows and 3,949 distinct cases; raw statuses 3,689 Certified, 196 Certified - Withdrawn, 49 Withdrawn, 15 Denied; no blank county. Case `I-200-16196-917201` is H-1B, Certified - Withdrawn, decision serial 43770, original-certification serial 42683 (before FY2020), SOC `19-1021`, one position, Fulton.
- Transform path: workbook/date parsing and guards at `transform.py:791-1025`; earlier-year status classification at `transform.py:1028-1040` and `transform.py:1163-1189`; SOC grouping and county placement at `transform.py:1428-1482` and `transform.py:1547-1612`; state aggregation at `transform.py:1746-1755`.
- Gold: FY2020 state cell `certified_withdrawn_earlier_year / other / h1b` has 16 applications and zero certified/requested positions; the traced case contributes one application and no positions under DOL's rule. The file-level counts exactly match the transform's pinned profile.
- Result: MATCH

### Check 2

- Bronze: FY2025 Q4, Georgia-filtered direct read: 4,341 unique cases; raw statuses 3,980 Certified, 292 Certified - Withdrawn, 56 Withdrawn, 13 Denied; all 3,673 blank-county cases reported by the transform are present. Example `I-200-25182-143921` is a one-position Certified H-1B case, SOC `15-1244.00`, blank county, ZIP `30009`.
- Transform path: exact Georgia selection at `transform.py:1234-1274`; occupation mapping at `transform.py:1428-1482`; blank-county ZIP recovery and its assertions at `transform.py:1557-1631`; state retention and county-only placement at `transform.py:1746-1789`.
- Gold: the manifest records 3,650 FY2025 ZIP recoveries and 23 unplaceable cases. Gold FY2025 statewide totals are 26,301 certified positions / 26,831 requested / 22,251 applications; county totals are 26,215 / 26,745 / 22,228, exactly the documented 86 / 86 / 23 gap.
- Result: MATCH

### Check 3

- Bronze: FY2026 Q3, Georgia-filtered direct recomputation over the sole cumulative file: 15,406 unique applications; status counts 14,246 Certified, 806 Certified - Withdrawn, 285 Withdrawn, 69 Denied; no blank county. Applying the transform's original-certification-date rule yields 17,316 certified and 17,713 requested positions.
- Transform path: status and metric formulas at `transform.py:1028-1040` and `transform.py:1163-1189`; exact pinned source checks at `transform.py:1277-1302`; aggregation at `transform.py:1746-1776`; hard reconciliation at `transform.py:1805-1835`.
- Gold: FY2026 statewide `all / all / all` is exactly 17,316 certified positions, 17,713 requested positions, and 15,406 applications; county sums are identical because no FY2026 Georgia application is unplaced.
- Result: MATCH

### Check 4

- Bronze: Across the manifest ledger, 142,930 Georgia applications remain after within-year deduplication and the first-worksite Georgia filter.
- Transform path: marginal cube and complete-grid creation at `transform.py:1746-1776`, collision/dedup guards at `transform.py:2683-2695`, and export/validation at `transform.py:2707-2721`.
- Gold: exactly 369 rows per year (210 state + 159 county), 2,583 total, zero duplicate natural keys, no metric NULLs, and the three categorical partitions pass exact sum-to-total SQL checks.
- Result: MATCH

## Notes

- No prior `data-review-claude.md` or `data-review-codex.md` was read.
- Direct workbook evidence is intentionally limited to the three quarter files named above, per the user instruction. Coverage of the other 22 disclosure files rests on the current manifest's per-file row/header/hash profiles and transform hard assertions rather than a second workbook scan.
- The transform records no read-loss event because DuckDB's rows read equal rows with a case number in every processed file; inflated worksheet dimensions are formatting-only and are retained in manifest notes, not treated as data rows.
