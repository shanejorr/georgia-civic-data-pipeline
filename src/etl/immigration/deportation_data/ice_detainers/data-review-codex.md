# Data Review: ice_detainers

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: Bronze-to-gold row counts, event outcomes, categorical recodes, grid expansion, and disclosure masking reconcile, but the contract incorrectly tells API consumers that a published zero may be suppressed.

## Summary

- Review date: 2026-09-06
- Review mode: Contract-and-manifest-first, focused workbook sampling under the requested 12-minute cap
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the freshness gate reports all five profiled bronze artifacts unchanged and no unanalyzed files; the manifest was generated at `2026-09-06T12:01:00.456243+00:00`, the contract was emitted in the same run, and passing validation followed at `2026-09-06T12:03:35.257068+00:00`.

## Files Reviewed

- Transform: `src/etl/immigration/deportation_data/ice_detainers/transform.py`
- Shared workbook/cube/suppression logic: `src/etl/immigration/deportation_data/_shared.py`
- Contract: `contracts/immigration/ice_detainers.odcs.yaml`
- Bronze files: four `2026-08-06_Hausman_DPR_FY20{23,24,25,26}_LESA-STU_FINAL Highlighted.xlsx` workbooks, read once each from the `Details` sheet with `pl.read_excel(..., read_options={"header_row": None}, infer_schema_length=0)`; supporting `_provenance.md`, codebook, and `bronze-data-structure.md`
- Gold files: ten Parquet files (`states.parquet` and `counties.parquet` in each `year=2022` through `year=2026` partition)
- Manifest: `data/gold/immigration/ice_detainers/_transform_manifest.json`
- Validation report: `data/gold/immigration/ice_detainers/_validation.json`
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, the ETL/data-cleaning workflow skills, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all ten Parquet files contain the contract's 11 columns in order: `year`, `month`, `county_fips`, four categoricals, three counts, and `detainer_decline_rate`.
- Column roles and grain: PASS — the natural grain is `year, month, county_fips, demographic, criminality, ice_program, citizenship_country`; actual duplicate count at that grain is zero.
- Metric units and derived quality checks: PASS — three counts use `count`; `detainer_decline_rate` uses `proportion`; component and range/formula checks are present.
- Categorical enums: PASS — contract enums agree with the declared grids and actual gold values. `border_patrol` is a deliberate zero-filled vocabulary member even though no reviewed Georgia source row uses it.
- Detail levels and layout metadata: PASS — `states` is the default; `states.parquet` and `counties.parquet` appear in every year partition with the declared path template.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties dimension and `demographic` targets demographics; validator confirms all 159 county and all three demographic keys resolve.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `9c264da9a6a7d5af2d332ba03eb728e34bf8a34dda38b12a5380900b6e016004`, and current parquet schema agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-06T12:03:35.257068+00:00` is newer than the manifest; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 checks passed, 0 failed, 0 warned; all 23 contract quality queries passed.
- Validator warnings explained: N/A — no validator warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — authored checks cover outcome subsets, rate/component reconciliation and co-nulling, county structural pins, state completeness, gender inequality, and exact state partition sums for month, criminality, program, and citizenship.

## Manifest Verification

- Files processed coverage: PASS — the four workbook rows are 122,355, 147,009, 226,680, and 244,557 (740,601 total), exactly matching direct reads and the bronze profile. The codebook and provenance are supporting artifacts, not event inputs.
- Categorical and recode coverage: PASS — all six recorded mappings have `unmapped_count: 0`: citizenship 145 raw values -> 22 values, criminality 3 -> 3, demographic 3 -> 3, ICE program 11 -> 7, facility/county 219 raw facilities -> 157 outcomes, and city/county 31 -> 21.
- Row-count reconciliation: PASS — direct reads found 34,887 Georgia rows. The manifest accounts for 662 exact duplicate rows and 505 ICE-flagged `Duplicate` rows, leaving 33,720 counted events. The complete grids explain all 129,963 gold rows.
- Metric stats sanity: PASS — counts are non-negative, the decline rate remains in `[0,1]`, annual state totals reconcile to source-derived event counts, and county null counts exactly match the three manifest mask events.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the four workbook reads yielded 3,727, 5,180, 10,650, and 15,330 Georgia rows. Calendar-year input counts are 936 (2022), 3,875 (2023), 5,711 (2024), 12,528 (2025), and 11,837 (2026); the event date spans exactly `2022-10-01` through `2026-08-06` with zero unparseable Georgia dates.
- Filter accounting: PASS — national rows are intentionally filtered to receiving-facility `State == "GEORGIA"`; coverage removes no reviewed Georgia event. Exact duplicate drops by year are 1, 8, 7, 35, and 611; ICE-flagged duplicate drops are 13, 53, 63, 133, and 243.
- Join accounting: PASS — the facility lookup is unique on `(Detention Facility, City)`, uses a left join with `nulls_equal=True`, and asserts unchanged row count. A focused direct check of 209 facility/city pairs among records with explicit outcomes found zero duplicate lookup keys, zero unmatched local pairs, and no row multiplication; the full-run manifest records every observed facility and city mapping with zero unmapped values.
- Deduplication accounting: PASS — the transform deduplicates on all 44 source columns before discarding unused/PII fields, then excludes the explicit `Detainer Lift Reason == "Duplicate"` rows. All 1,167 removals have a manifest reason and calendar-year allocation.
- Aggregation/unpivot accounting: PASS — no source rows collapse through a weighted formula. State output is the intentional `2**5` marginal cube followed by a full zero-filled cross product; county output is one annual aggregate per placed county/year followed by a 159-county grid. State row counts equal the exact grid formula: 9,936 for four 2022 time tokens, 32,292 for each full 13-token year, and 22,356 for nine 2026 time tokens; adding 159 county rows per year produces the manifest totals 10,095 / 32,451 / 32,451 / 32,451 / 22,515.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksums pass and the manifest, contract, gold, and validator timestamps form one current run.
- Contract freshness: PASS — contract and gold were emitted together; there is no `_metadata.json` dependency.
- Year coverage: PASS — only calendar years 2022–2026 occur; 2022 and 2026 are correctly partial.
- Row preservation: PASS — `34,887 - 662 - 505 = 33,720` counted events, exactly the sum of the five annual all-state gold totals.
- Column coverage: PASS — every published fact key, metric, and categorical traces to the nine retained source fields or a documented grid constant. Person identifiers and administrative/case-history fields are excluded; additional candidate categoricals are deliberately deferred under the domain's three-categorical budget rather than silently discarded from bronze.
- Recode accuracy: PASS — direct distinct values agree with the manifest. `Male`/`Female` map to demographic keys, `Unknown` contributes only to `all`; all three criminality labels map exactly; `287G Program` and `287g Task Force` remain distinct; citizenship values use the documented top-20/other/unknown vocabulary.
- Asian-family demographic recodes (§5b): N/A — the only demographic axis is ICE-assigned gender.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — `male` and `female` are exclusive source labels; `all` is the permitted overlapping total, and `Unknown` contributes only there.
- Demographic collision aggregation before dedup (§5): N/A — no two raw gender labels normalize to the same published subgroup.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — the domain-defined `month` time key correctly sits between `year` and `county_fips`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears inside a parquet file; person-level identifiers and facility/city names remain out of gold.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — event counts use `num_detainers*` and the rate is `detainer_decline_rate`.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validator resolved 159 county FIPS values and all three demographic values.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — grain, enums, and joins are correct, but `null_semantics.zero_is_real` contradicts the actual published values (Fix 1).
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL — only the zero-semantics defect below remains; suppression, scale, typing, geography nulling, partitioning, and vocabulary otherwise comply.

## Spot Checks

### Check 1

- Bronze: Across the four workbooks, calendar 2022 has 936 Georgia rows; one all-column exact duplicate and 13 rows explicitly labeled `Duplicate` are removed, leaving 922 detainers. The surviving outcome labels contain 8 declines and 428 honored detainers.
- Transform path: `read_georgia_detainers()` -> `dedup_events()` -> `filter_to_coverage()` -> the all-value branch of `cube_aggregate()` -> `_with_decline_rate()`.
- Gold: `year=2022/states.parquet`, annual all/all/all/all/all row has `922`, `8`, `428`, and `8 / 922 = 0.008676789587852495`.
- Result: MATCH

### Check 2

- Bronze: Calendar 2024 has 5,711 Georgia rows; seven exact duplicates and 63 explicit `Duplicate` outcomes are removed, leaving 5,641 detainers, including 17 declines and 2,776 honored detainers.
- Transform path: Same event-dedup and annual state-cube path; fiscal workbook labels are not used as calendar years.
- Gold: `year=2024/states.parquet`, annual all-value row has `5,641`, `17`, `2,776`, and `17 / 5,641 = 0.0030136500620457367`.
- Result: MATCH

### Check 3

- Bronze: Calendar 2026 has 11,837 Georgia rows through 6 August; 611 exact duplicates and 243 explicit `Duplicate` outcomes are removed, leaving 10,983 detainers, including 21 declines and 6,730 honored detainers.
- Transform path: Event date parsing and inclusive coverage filter -> two-stage dedup -> annual state cube.
- Gold: `year=2026/states.parquet`, annual all-value row has `10,983`, `21`, `6,730`, and `21 / 10,983 = 0.0019120458891013384`.
- Result: MATCH

### Check 4

- Bronze: FY2023 workbook source row 200 has `Detainer Prepared Date = 2023-04-08`, `Detention Facility = ATHENS-CLARKE CO. JAIL`, and `Detainer Lift Reason = Duplicate`.
- Transform path: `dedup_events()` retains only unique all-column rows, then excludes every surviving explicit `Duplicate` outcome and records the removal by year.
- Gold: The row has no event contribution; the 2023 ledger records 53 such exclusions and the annual total reconciles as `3,875 - 8 - 53 = 3,814`.
- Result: MATCH

## Required Fixes

### Fix 1: Mark published zeros as real

- **Severity**: MEDIUM
- **Issue**: The emitted contract sets `null_semantics.zero_is_real: false`, which tells REST/MCP/Data Talk consumers that a published zero may represent suppression. That is false for this dataset: state zeros are deliberately generated as exact zero-event cells, while county values from zero through four are withheld as NULL and no county zero is published.
- **Evidence**: The bronze consists of individual events with no source suppression. `build_state_rows()` fills absent state cube cells with zero, and actual gold contains zero-valued state counts; `suppress_county_cells()` converts county counts below five, including zero, to NULL. The current county gold contains 365 NULL `num_detainers` cells and zero published `num_detainers == 0` cells. The contract prose itself says "state 0 is a real zero" and "county NULL ... fewer than five, possibly none," but `contracts/immigration/ice_detainers.odcs.yaml` says `zero_is_real: false` because the transform passes that value explicitly.
- **Location**: `src/etl/immigration/deportation_data/ice_detainers/transform.py:1222`
- **Suggested fix**: Pass `zero_is_real=True` to `write_data_dictionary()` (or remove the explicit argument if `True` is the default), re-run the transform to re-emit the contract, and confirm the contract reports `suppressed_to_null: true` with `zero_is_real: true`; retain the existing per-metric county `null_meaning` text.

## Notes

- The requested time cap limited direct value work to a single sequential read of each workbook plus focused aggregate traces; no workbook was reread.
- No aggregation of multiple bronze observations into a non-count measure occurs. The only formula is `declined / detainers`, directly recomputed in the spot checks and enforced by contract SQL.
- Gold county example: Gwinnett (`13135`) in 2025 publishes 1,373 detainers, 6 declined, 749 honored, and `6 / 1,373 = 0.004369992716678805`; this is consistent with the unsuppressed threshold rule.
