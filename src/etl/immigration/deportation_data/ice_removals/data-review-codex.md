# Data Review: ice_removals

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Current gold faithfully represents the 13,923 in-scope Georgia removal records; focused source-cell traces, annual/monthly totals, categorical breakouts, manifest evidence, contract checks, and the passing validator found no accuracy defect.

## Summary

- Review date: 2026-09-06
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all four workbook SHA-256 values and the codebook SHA-256 match `bronze-data-structure.md`; all workbooks appear in the manifest; the manifest was generated at 2026-09-06T12:41:42.823955+00:00 and the passing validation report at 2026-09-06T12:42:46.030857+00:00.
- Time-boxed method: each workbook was read exactly once with `pl.read_excel(..., read_options={"header_row": None}, infer_schema_length=0)`, then immediately reduced to `Apprehension State == "GEORGIA"` and the six source fields needed for the focused reconciliation before the next workbook was opened.

## Files Reviewed

- Transform: `src/etl/immigration/deportation_data/ice_removals/transform.py`
- Shared transform logic: `src/etl/immigration/deportation_data/_shared.py`
- Contract: `contracts/immigration/ice_removals.odcs.yaml`
- Bronze files: four FY2023-FY2026 Excel workbooks (1,250,386 national rows; 13,923 Georgia rows) plus the archived ICE codebook
- Gold files: `year=2022/states.parquet` through `year=2026/states.parquet` (5 files; 46,800 rows)
- Manifest: `data/gold/immigration/ice_removals/_transform_manifest.json`
- Validation report: `data/gold/immigration/ice_removals/_validation.json`
- Supporting docs: `data/bronze/immigration/deportation_data/ice_removals/bronze-data-structure.md`, `_provenance.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the data-cleaning standards and review checklist, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — contract and all five Parquet files have the same ordered columns: `year`, `month`, `county_fips`, `demographic`, `arresting_agency`, `criminality`, `citizenship_country`, `num_removals`.
- Column roles and grain: PASS — roles match the transform declaration and the natural grain is year × month × nullable state-only `county_fips` × demographic × arresting agency × criminality × citizenship country; actual duplicate-grain groups: 0.
- Metric units and derived quality checks: PASS — `num_removals` is the sole/key metric with `unit: count`; the contract contains 15 SQL quality checks, including non-negativity, grid completeness, geography structure, month vocabulary, and every applicable marginal reconciliation.
- Categorical enums: PASS — every enum matches actual gold values and the manifest. `mauritania` has no current Georgia source event but is an intentional zero-filled member of the shared 22-country vocabulary, not a fabricated event.
- Detail levels and layout metadata: PASS — state-only output, `default_detail: states`, partitioned by `year`, with path `immigration/ice_removals/year={year}/{detail}.parquet`.
- Foreign-key descriptors: PASS — `county_fips` targets counties (unpopulated at state grain) and `demographic` targets the global demographics dimension.
- Schema hash/version consistency: PASS — version is `1.0.0`, schema hash is `6a92180d5b804edd170de3a0945625ece23aedb7e6ff982d402e2a11a9d99bdb`, and the contract was emitted in the same run as the current manifest/gold; the subsequent validator confirmed schema parity.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-06T12:42:46.030857+00:00 is newer than manifest generation at 2026-09-06T12:41:42.823955+00:00; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 20 pass, 0 fail, 0 warning; all 15 contract quality checks passed.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — exact partitions are enforced for agency, criminality, citizenship, and month; gender parts are bounded by the total because source `Unknown` belongs only to `all`; grid completeness and state-only geography are also enforced.

## Manifest Verification

- Files processed coverage: PASS — all four current workbooks appear once with exact observed row counts: 156,423; 346,296; 373,118; and 374,549, totaling 1,250,386.
- Categorical and recode coverage: PASS — all four published categoricals have `unmapped_count: 0`; observed agency, criminality, and gender source vocabularies match the direct workbook read, and 104 non-null Georgia citizenship labels have an explicit named/`other`/`unknown` disposition.
- Row-count reconciliation: PASS — manifest `total_bronze: 13,923` equals the independently filtered Georgia count and the sum of the gold annual `all` cells; manifest `total_gold: 46,800` equals actual Parquet rows.
- Metric stats sanity: PASS — `num_removals` is Int64, non-null, and ranges from 0 to 5,736; zeros are expected cells in the complete state grid.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the single schema era is fully represented. Georgia rows by workbook are FY2023 1,040; FY2024 1,063; FY2025 3,984; FY2026 7,836. Calendar-year event counts are 2022 262; 2023 1,019; 2024 1,173; 2025 5,736; 2026 5,733.
- Filter accounting: PASS — exact `Apprehension State == "GEORGIA"` selection at `transform.py:362-367` retains 13,923 and excludes 1,236,463 out-of-scope national rows. All retained departure dates parse, span 2022-10-03 through 2026-08-05, and fall inside the documented coverage window, so the coverage filter removes 0.
- Join accounting: PASS — no enrichment/dimension join occurs in the transform. The complete-grid left join is guarded by an anti-join for aggregate cells outside the declared vocabulary/time frame; the validator confirms the final FK surface.
- Deduplication accounting: PASS — `transform.py:385-418` deduplicates exact full-source rows before selecting output fields. The manifest reports 0 filtered Georgia rows, and the independently read 13,923 Georgia events equal the gold annual total, proving no in-scope event was lost. Final natural-key duplicates are 0.
- Aggregation/unpivot accounting: PASS — there is no unpivot. The 46,800-row output is exactly 52 coverage time slots × 3 demographics × 3 agencies × 4 criminality values × 25 citizenship values. Empty combinations are deliberately zero-filled; all 47 observed calendar months and their annual totals independently reconcile to bronze.

## Reconciliation Checks

- Artifact freshness: PASS — current file inventory and checksums match the bronze profile and manifest.
- Contract freshness: PASS — contract, manifest, and gold share the current transform run; no `_metadata.json` dependency exists.
- Year coverage: PASS — expected calendar years 2022-2026 are present, with partial 2022/2026 coverage clearly documented; no unexpected year exists.
- Row preservation: PASS — annual bronze/gold counts match exactly for every year: 262, 1,019, 1,173, 5,736, and 5,733. All 47 nonzero monthly totals also match.
- Column coverage: PASS — every gold column has direct source or documented-constant lineage. The selected three topic categoricals comply with the immigration domain's categorical budget; person-level identifiers and non-selected administrative attributes remain in bronze and are intentionally excluded from the fact table.
- Recode accuracy: PASS — source-to-gold totals match: CBP 10 / ICE 13,913; convicted 6,130 / pending charges 5,403 / other immigration violator 2,390; all 23 citizenship buckets with current Georgia events match, while the shared `mauritania` member correctly remains zero.
- Asian-family demographic recodes (§5b): N/A — the only demographic source field is agency-assigned gender.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — gold contains only `all`, `female`, and `male`; no overlapping synthesized subgroup exists.
- Demographic collision aggregation before dedup (§5): N/A — `Male` and `Female` map one-to-one; 21 source `Unknown` values are intentionally excluded from gender parts and retained only in `all`.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — the immigration-approved `year`, `month`, geography, demographic, categoricals, metric order is exact.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet; no person identifier or name is served.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the event count uses canonical `num_removals`.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject field.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — all breakdowns are row values.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all three demographic keys resolve; `county_fips` is correctly NULL on every state row.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, enum filters, totals, key metric, and both FK descriptors are coherent with the served Parquet.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — types, calendar semantics, geography nulling, zero semantics, one-measure-family scope, suppression treatment, manifest production, and final validation conform.

## Spot Checks

### Check 1

- Bronze: FY2023 workbook Excel row 1,118 — `Departed Date=2023-04-03`, `ICE`, `Male`, `1 Convicted Criminal`, `MEXICO`.
- Transform path: exact Georgia filter (`transform.py:362-367`), categorical recodes (`transform.py:421-438`), then marginal cube/grid (`transform.py:446-466`).
- Gold: 2023 / 04 / male / ice / convicted_criminal / mexico has `num_removals=34`; independent bronze recomputation for that exact cell is 34.
- Result: MATCH

### Check 2

- Bronze: FY2024 workbook Excel row 625 — `Departed Date=2024-06-24`, `ICE`, `Male`, `1 Convicted Criminal`, `GUATEMALA`.
- Transform path: `transform.py:362-367`, `transform.py:421-438`, and `transform.py:446-466`.
- Gold: 2024 / 06 / male / ice / convicted_criminal / guatemala has `num_removals=16`; independent bronze recomputation is 16.
- Result: MATCH

### Check 3

- Bronze: FY2025 workbook Excel row 2,919 — `Departed Date=2025-09-11`, `ICE`, `Male`, `3 Other Immigration Violator`, `SOUTH KOREA`.
- Transform path: `SOUTH KOREA -> south_korea` through the shared citizenship map, then the cube at `transform.py:446-466`.
- Gold: 2025 / 09 / male / ice / other_immigration_violator / south_korea has `num_removals=298`; independent bronze recomputation is 298.
- Result: MATCH

### Check 4

- Bronze: FY2026 workbook Excel row 8,496 — `Departed Date=2025-11-08`, `ICE`, `Male`, `2 Pending Criminal Charges`, `HONDURAS`.
- Transform path: calendar keys derive from `Departed Date`, not the workbook FY (`transform.py:913-920`), followed by recode and cube.
- Gold: 2025 / 11 / male / ice / pending_criminal_charges / honduras has `num_removals=32`; independent bronze recomputation is 32.
- Result: MATCH

### Check 5

- Bronze: all four files contain 21 Georgia removals with `Gender=Unknown`; total Georgia removals are 13,923, female 659, and male 13,243.
- Transform path: `Unknown -> NULL` for the demographic part (`transform.py:178-184`, `transform.py:429-432`); shared cube logic includes NULL gender only when that axis is rolled up to `all`.
- Gold: annual `all` totals sum to 13,923; female + male sums to 13,902, leaving the exact 21-record source gap while preserving all events in the total.
- Result: MATCH

## Notes

- This review followed the requested 12-minute ceiling and focused on high-signal aggregate reconciliations plus four source-derived gold cells (one from each workbook). It did not reopen any workbook or explore unused long-tail source fields.
- No transform change is required.
