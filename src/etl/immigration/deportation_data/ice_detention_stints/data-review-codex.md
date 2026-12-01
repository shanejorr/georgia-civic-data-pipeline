# Data Review: ice_detention_stints

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Projected Georgia-only bronze reconciliation, contract/manifest/validator checks, and focused state and county cell recomputations found no bronze-to-gold accuracy defect.

## Summary

- Review date: 2026-09-06
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the one profiled bronze filename, size, 3,202,317-row metadata count, 53-column schema, and 134,281-row Georgia projection match the manifest and bronze structure report; the manifest was generated at 2026-09-06T13:31:25.874906+00:00 and the passing validation at 2026-09-06T13:33:21.780741+00:00. Per the requested bounded review, the 313 MB file was not fully materialized or re-hashed: every data query used a lazy Parquet scan with a 14/53-column projection and `state == "GA"` predicate pushed into the scan.

## Files Reviewed

- Transform: `src/etl/immigration/deportation_data/ice_detention_stints/transform.py`
- Contract: `contracts/immigration/ice_detention_stints.odcs.yaml`
- Bronze files: `data/bronze/immigration/deportation_data/ice_detention_stints/ice_detention_stints_2026-08-06.parquet` (projected Georgia-only scan); `bronze-data-structure.md`
- Gold files: 10 Parquet files — `states.parquet` and `counties.parquet` for each year 2022–2026
- Manifest: `data/gold/immigration/ice_detention_stints/_transform_manifest.json`
- Validation report: `data/gold/immigration/ice_detention_stints/_validation.json`
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, `src/etl/immigration/CLAUDE.md`, `.claude/skills/data-cleaning-standards/code-review-checklist.md`, and `src/etl/immigration/deportation_data/_shared.py`

## Contract Verification

- Schema/parquet column match: PASS — all 10 files have the contract's ordered 10-column schema: `year`, `month`, `county_fips`, four categoricals, and three metrics.
- Column roles and grain: PASS — the natural grain is `year, month, county_fips, demographic, arresting_agency_group, release_reason, citizenship_country`; actual duplicate-key count is 0.
- Metric units and derived quality checks: PASS — both counts use `unit: count`; the unitless duration has authored non-negative and 1,406-day ceiling checks. `num_stints` is the sole key metric.
- Categorical enums: PASS — actual gold values exactly match the declared month, demographic, agency, release-reason, and citizenship enums.
- Detail levels and layout metadata: PASS — `states` is the default detail, the 2022–2026 year partitions and `{year}/{detail}.parquet` layout are coherent, and every county file has exactly 159 rows/FIPS values.
- Foreign-key descriptors: PASS — `county_fips` and `demographic` descriptors are present and validation resolves all 159 county keys and all 3 demographic keys.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `2d017dbfddc76a63057bc992f414812ce2789113193b0f4e093ced17a49cf237`, year range 2022–2026, and emitted schema agree with current gold.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-09-06T13:33:21.780741+00:00 is newer than manifest generation at 2026-09-06T13:31:25.874906+00:00; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 validator groups passed, including all 32 authored SQL checks, with 0 failures.
- Validator warnings explained: N/A — 0 warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract enforces the state grid, all categorical partitions, monthly-to-annual reconciliation, ended-within-stints, average null/range semantics, still-detained semantics, complete county grid, suppression, and county-within-state bounds.

## Manifest Verification

- Files processed coverage: PASS — the sole current dated Parquet is recorded with 3,202,317 rows and all 53 columns; its Georgia projection is 134,281 rows.
- Categorical and recode coverage: PASS — all six recorded mappings have `unmapped_count: 0`; direct projected bronze distincts agree for gender, agency group, and all 24 non-null Georgia release-reason labels, while actual gold values agree with `gold_values_produced`.
- Row-count reconciliation: PASS — 134,281 Georgia rows minus 1,597 pre-window rows minus 749 DDP-flagged duplicates equals 131,935 counted stints. Gold has 124,800 state grid rows (52 time slots × 2,400 categorical combinations) plus 795 county rows (5 years × 159 counties), totaling the manifest's 125,595 rows. The manifest's `filtered_explicit` ledger, rather than its generic bronze-minus-gold field, is the meaningful filter accounting for this aggregated/full-grid transform.
- Metric stats sanity: PASS — counts are non-negative; state annual maxima reconcile to event counts; duration averages are non-negative, below the coverage ceiling, and null where no ended stint exists or county disclosure control withholds the denominator.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one source file and one schema era; all Georgia book-ins from 2022-10-01 through 2026-08-06 are represented after the documented DDP duplicate rule. Raw Georgia counts are 31 (2021), 6,021 (2022), 20,976 (2023), 21,151 (2024), 42,134 (2025), and 43,968 (2026).
- Filter accounting: PASS — 1,597 records before 2022-10-01 and no post-window records were removed; 749 in-window `duplicate_drop_row = true` records were removed (3/47/41/132/526 for 2022–2026). These disjoint removals reconcile exactly to 131,935 retained events.
- Join accounting: PASS — `add_county_fips` preserves all 131,935 rows, resolves 130,939 to a facility county, leaves exactly the 996 source-null Savannah hold-room rows state-only, and has no named county unmatched. The transform explicitly rejects row multiplication and unresolved named counties.
- Deduplication accounting: PASS — DDP's explicit flag removes 749 event rows; after grid construction the natural-key collision guard and actual gold duplicate check both find no duplicate key.
- Aggregation/unpivot accounting: PASS — state data are a documented 52-slot × 2,400-value complete cube; county data are a 5-year × 159-county annual grid. Direct annual and focused-cell recomputations confirm counts and averages are derived from retained events, not averages of averages.

## Reconciliation Checks

- Artifact freshness: PASS — source inventory/schema/count and generated artifacts agree; validation postdates the manifest.
- Contract freshness: PASS — the current contract matches all current Parquet schemas and was emitted with the current gold; no `_metadata.json` dependency exists.
- Year coverage: PASS — gold covers only 2022–2026; 2022 begins in October and 2026 ends August 6 as documented. All 31 calendar-2021 rows and the additional pre-window 2022 residue are explicitly filtered.
- Row preservation: PASS — all retained events contribute to state totals; 130,939 county-resolved events also contribute to county annual totals and 996 source-null county events correctly remain state-only.
- Column coverage: PASS — every published key/categorical/metric has direct bronze or documented grid-constant lineage; person/event identifiers, facility names, bond fields, stay fields, and other non-family attributes remain excluded as documented.
- Recode accuracy: PASS — strict gender, agency, and release maps cover observed labels; null book-out reasons become `still_detained`, null agency groups become `unknown`, and citizenship uses an audited named/other/unknown vocabulary.
- Asian-family demographic recodes (§5b): N/A — this topic publishes ICE-assigned gender, not race.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — `female` and `male` are exclusive source values; `all` is the only rollup, and source `Unknown` values contribute only to `all`.
- Demographic collision aggregation before dedup (§5): N/A — distinct source gender values do not normalize into a shared non-total key.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — the immigration-domain time key exception is honored: `year`, `month`, `county_fips`, then categoricals and metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — actual Parquet has only the 10 contract columns; `detail_level`, facility/person identifiers, and names are absent.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — immigration counts use canonical `num_stints` / `num_stints_ended`; education-only vocabulary is not applicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — there is no grade or academic subject.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — time, gender, agency, outcome, and citizenship are row keys, not wide columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validator resolves every non-null county and demographic key; school/district keys do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, independent categorical enums, key metric, default detail, and two FK joins are coherent with the actual files.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — known-bad duration handling preserves rows, county disclosure control is applied before export, state zeroes remain real, suppressed county counts/averages are null, and the fact table contains one facility-book-in measure family.

## Spot Checks

### Check 1

- Bronze: Projected Georgia records retained for calendar 2025 total 42,002 after 132 DDP-flagged duplicate rows are removed; 41,746 have a book-out and their `stint_length_days` mean is 29.434705138083814.
- Transform path: `prepare_stints()` and `build_state_rows()` (`src/etl/immigration/deportation_data/ice_detention_stints/transform.py:912-962`, `:1200-1212`).
- Gold: 2025 state row with every categorical and month set to `all` has `num_stints=42002`, `num_stints_ended=41746`, `avg_stint_length_days=29.434705138083753`.
- Result: MATCH

### Check 2

- Bronze: 2025-03 Georgia rows with `gender=Female`, agency `ICE`, reason `Transferred`, and citizenship `MEXICO` contain 18 stints; all 18 ended; direct mean length is 21.576273148148147 days.
- Transform path: strict recodes in `recode_categoricals()`, cube aggregation, and exact sum/count division (`src/etl/immigration/deportation_data/ice_detention_stints/transform.py:1001-1021`, `:1189-1212`).
- Gold: matching state key (`female`, `ice`, `transferred`, `mexico`) has 18 stints, 18 ended, and 21.576273148148147 days.
- Result: MATCH

### Check 3

- Bronze: Stewart facility-county records retained in 2025 contain 14,198 stints and 14,130 ended stints; ended lengths sum to 678,970.4597222223 days, so `678970.4597222223 / 14130 = 48.05169566328537` days.
- Transform path: row-preserving facility-county resolution, county annual aggregation, then `_sum_days / _num_days` (`src/etl/immigration/deportation_data/ice_detention_stints/transform.py:1156-1182`, `:1189-1197`, `:1215-1238`).
- Gold: 2025 county FIPS `13259`, with all categoricals pinned to `all`, has 14,198 stints, 14,130 ended, and 48.051695663285365 days.
- Result: MATCH

### Check 4

- Bronze: 2026 retained Georgia rows with no book-out total 4,776; all have null release reason and null stint length, so there are zero ended stints and no duration average.
- Transform path: co-null assertion, null release reason -> `still_detained`, and exact cube aggregation (`src/etl/immigration/deportation_data/ice_detention_stints/transform.py:946-962`, `:1001-1021`, `:1200-1212`).
- Gold: 2026 state annual `release_reason=still_detained` row has `num_stints=4776`, `num_stints_ended=0`, and `avg_stint_length_days=NULL`.
- Result: MATCH

### Check 5

- Bronze: Of 134,281 projected Georgia rows, 1,597 book-ins precede 2022-10-01 and 749 in-window records have DDP's `duplicate_drop_row=true`; no record is after 2026-08-06.
- Transform path: bounded coverage filter followed by the explicit DDP duplicate flag (`src/etl/immigration/deportation_data/ice_detention_stints/transform.py:923-945`).
- Gold: the 131,935 retained events reconcile exactly to the five state annual totals: 4,452 + 20,929 + 21,110 + 42,002 + 43,442.
- Result: MATCH

## Notes

- The review intentionally stopped after the requested focused sample and did not broaden into unrelated source fields or sibling topics.
- The large bronze file was never read as a full 53-column DataFrame. The optimized Polars plan reported `PROJECT 14/53 COLUMNS` and `SELECTION: state == "GA"` at the Parquet scan.
