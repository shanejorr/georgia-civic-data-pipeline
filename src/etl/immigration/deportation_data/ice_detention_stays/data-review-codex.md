# Data Review: ice_detention_stays

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The current gold output faithfully reproduces the projected Georgia-by-longest-facility bronze records, including county assignment and averages over ended stays; no transform correctness defect was found.

## Summary

- Review date: 2026-09-06
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the one current data file matches the documented and manifested filename, Parquet-footer shape (1,264,756 rows x 71 columns), and release inventory; the contract and manifest were emitted after the current transform, and the passing validation is newer than the manifest. Per the review's explicit large-file constraint, the documented checksum was not recomputed by streaming the entire 135 MB file; the checksum recorded independently in `_provenance.md` and `bronze-data-structure.md` agrees.
- Bronze access discipline: all value-level queries used `pl.scan_parquet`, projected only required columns, and applied `state_longest == "GA"` at scan level. The optimized plan reported `PROJECT 10/71 COLUMNS` and `SELECTION: [(col("state_longest")) == ("GA")]`; the national file was never materialized.

## Files Reviewed

- Transform: `src/etl/immigration/deportation_data/ice_detention_stays/transform.py`
- Contract: `contracts/immigration/ice_detention_stays.odcs.yaml`
- Bronze files: data input `data/bronze/immigration/deportation_data/ice_detention_stays/ice_detention_stays_2026-08-06.parquet`; provenance/codebook inventory checked without loading the codebook as data
- Gold files: 10 Parquet files — `states.parquet` and `counties.parquet` for each year 2022-2026
- Manifest: `data/gold/immigration/ice_detention_stays/_transform_manifest.json`
- Validation report: `data/gold/immigration/ice_detention_stays/_validation.json`
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/SKILL.md`, `.claude/skills/data-cleaning-standards/code-review-checklist.md`, `data/bronze/immigration/deportation_data/ice_detention_stays/bronze-data-structure.md`, `data/bronze/immigration/deportation_data/ice_detention_stays/_provenance.md`, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — all 10 Parquet files have the contract's exact 11-column order: `year`, `month`, `county_fips`, four categoricals, and four metrics; `detail_level` is correctly encoded in filenames rather than stored.
- Column roles and grain: PASS — the natural grain is `year`, `month`, nullable `county_fips`, `demographic`, `arresting_agency_group`, `release_reason`, and `citizenship_country`; an actual-gold group-by found 0 duplicate grain tuples.
- Metric units and derived quality checks: PASS — `num_stays` and `num_stays_ended` are counts; day/facility averages correctly omit an inapplicable unit and have authored range/co-null checks. All 32 contract quality SQL checks pass.
- Categorical enums: PASS — actual gold values exactly match the contract enums for month (13), demographic (3), arresting agency (4), release reason (8), and citizenship country (25).
- Detail levels and layout metadata: PASS — `counties` and `states`, default `states`, year partitions, and `immigration/ice_detention_stays/year={year}/{detail}.parquet` agree with disk.
- Foreign-key descriptors: PASS — `county_fips` targets global counties and `demographic` targets global demographics; validation resolves all 159 county and all 3 demographic keys.
- Schema hash/version consistency: PASS — current emitted contract is version `1.0.0` with schema hash `ff3841f38c3de0cb8c88884deb9546fec6d1810eb65c082ef4c6b338e4eb892b`; its schema, layout, and 2022-2026 coverage match the current gold and transform declaration.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `generated_at` is `2026-09-06T13:33:07.684492+00:00`; validation timestamp is `2026-09-06T13:35:25.298760+00:00`, with `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 validator checks passed, including schema on 10 files, unique grain, 32 contract SQL checks, both FKs, geography nulling, disclosure control, and canonical vocabulary.
- Validator warnings explained: N/A — 0 failures and 0 warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover full state/county grids, every state partition sum, gender subtotal bounds, ended stays within total stays, average domains and co-null rules, still-detained semantics, county suppression dependents, and county rollup bounds.

## Manifest Verification

- Files processed coverage: PASS — exactly one current data Parquet exists and exactly that file is recorded; its footer reports the manifested 1,264,756 rows and 71 columns. Documentation artifacts are correctly excluded.
- Categorical and recode coverage: PASS — all five recorded mappings have `unmapped_count: 0`. Direct projected scans found only `Male`/`Female`/`Unknown`, `ICE`/`CBP`/NULL, and the 25 manifested non-null release labels plus NULL; citizenship normalization produces exactly the 24 non-`all` gold keys.
- Row-count reconciliation: PASS — 70,116 Georgia-longest rows comprise 68,369 in-window rows plus 1,747 explicitly filtered pre-window rows. Gold has exactly 125,595 grid rows: state/county counts are 9,600/159 (2022), 31,200/159 (2023-2025), and 21,600/159 (2026), matching the manifest totals and coverage-shaped grid.
- Metric stats sanity: PASS — counts are non-negative; averages are non-negative and within their possible domains. Direct bronze inspection found 0 impossible in-window durations, 0 `n_stints < 1`, 0 ended stays with missing length, and 0 open stays with a populated length.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the single era supplies all rows. In-window Georgia rows are 2,687 (2022), 11,309 (2023), 11,393 (2024), 21,926 (2025), and 21,054 (2026); the earlier 1,747-row residue is explicitly out of the advertised 2022-10-01 coverage window.
- Filter accounting: PASS — `state_longest == "GA"` defines scope; `filter_to_coverage` removes exactly 1,747 Georgia rows before 2022-10-01, matching the manifest (1 in 2004, 8 in 2020, 58 in 2021, and 1,680 in pre-October 2022). No in-scope row is otherwise filtered.
- Join accounting: PASS — projected in-window county resolution retained all 68,369 rows; the county dimension has 0 duplicate normalized-name keys, 0 named bronze counties were unmatched, and 16 source-NULL `county_longest` rows correctly remain state-only. `Stewart` resolves uniquely to `13259`.
- Deduplication accounting: PASS — the constructed grids are unique before the formal deduplication guard; current gold has 0 duplicate natural-key groups. No source observations are collapsed by arbitrary row retention.
- Aggregation/unpivot accounting: PASS — person-stay rows intentionally collapse into state cube cells and county-year cells, then expand onto complete grids. State counts/metric sums are aggregated over every categorical subset; county categoricals are pinned to `all`. Direct formula recomputations below match gold.

## Reconciliation Checks

- Artifact freshness: PASS — inventory, footer schema/row count, transform output timestamps, manifest, and later passing validation form one coherent run.
- Contract freshness: PASS — contract schema matches every current Parquet and was emitted by the current transform; there is no `_metadata.json` dependency.
- Year coverage: PASS — only 2022-2026 are published, with the correct partial 2022 and 2026 month grids.
- Row preservation: PASS — all 68,369 in-window Georgia-longest stays contribute to state aggregates; 68,353 county-resolved stays also contribute to county aggregates, while 16 source-NULL-county stays correctly remain state-only.
- Column coverage: PASS — year/month, longest-facility geography, gender, agency group, release reason, citizenship, stay count, ended count, length, and stint count have explicit lineage. Person identifiers and names are excluded; bonds are a separate measure family; alternative first/last geography and deferred long-tail categoricals are explicitly out of this topic's published scope.
- Recode accuracy: PASS — direct raw vocabularies follow the strict gender, agency, and release maps; NULL agency becomes `unknown`, NULL release becomes `still_detained`, and the citizenship expression deterministically routes every observed value to the exact contract vocabulary.
- Asian-family demographic recodes (§5b): N/A — the only demographic dimension is ICE-assigned gender.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — only mutually exclusive `female` and `male` parts are published beside `all`; source `Unknown` contributes only to `all`, as documented.
- Demographic collision aggregation before dedup (§5): N/A — no distinct gender aliases collapse to the same published subgroup.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order follows the immigration domain's documented `year`, `month`, geography, demographic, categorical, metric convention.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — all person/stay identifiers, facility names/codes, person attributes, and layout-only columns are absent.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — immigration counts use `num_stays`/`num_stays_ended`; average names state their measure and unit.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — there is no grade or academic subject.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — years, months, demographic, and outcome categories are row keys, not metric columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 county FIPS and all 3 demographic values resolve; there are no education FKs.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract roles, enums, key-metric pointer, and global FK descriptors match the served gold shape.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — types, suppression-to-NULL semantics, complete county grid, geography nulling, calendar-year disclosure, and single-family fact shape conform to the immigration domain and universal standards.

## Spot Checks

### Check 1: State annual total

- Bronze: projected `state_longest = "GA"`, in-window rows with book-in year 2024: 11,393 stays; 11,338 with non-null book-out; mean non-null `stay_length_days` 75.154640429921; mean `n_stints` 3.190204511542175.
- Transform path: `read_georgia_stays` and `prepare_stays` (`transform.py:845-971`), then `cube_aggregate`/`build_state_rows` and `_with_averages` (`transform.py:1172-1199`).
- Gold: 2024 state row at `month = demographic = arresting_agency_group = release_reason = citizenship_country = "all"` is 11,393 / 11,338 / 75.154640429921 / 3.190204511542175.
- Result: MATCH

### Check 2: County row keyed on `county_longest`, including ended-stay average

- Bronze: projected `state_longest = "GA"`, `county_longest = "Stewart"`, book-in year 2024: 6,648 stays; 6,621 ended; mean `stay_length_days` over ended stays 78.59673450636863; mean `n_stints` 3.0562575210589653. There are 0 ended rows with missing length and 0 open rows with a populated length.
- Transform path: `resolve_facility_counties` maps the longest facility's `county_longest` through the county dimension (`transform.py:1109-1164`); `build_county_rows` aggregates annual totals (`transform.py:1202-1225`); `_with_averages` divides sum by non-null ended-length N (`transform.py:1172-1185`).
- Gold: 2024 county row `county_fips = "13259"` (dimension value for Stewart), with all other categoricals pinned to `all`, is 6,648 / 6,621 / 78.59673450636862 / 3.0562575210589653. The final-bit float difference is normal IEEE-754 aggregation order.
- Result: MATCH

### Check 3: Categorical and monthly recode cell

- Bronze: projected January 2025 Georgia-longest rows with `gender = "Female"`, `apprehension_final_program_group = "ICE"`, and `stay_release_reason = "Removed"` (all citizenships): 33 stays, all 33 ended; mean length 75.8531776094276 days; mean 3.393939393939394 stints.
- Transform path: strict categorical recodes at `transform.py:974-1036`, followed by the state cube and average calculation at `transform.py:1172-1199`.
- Gold: state cell `(2025, "01", female, ice, removed, citizenship_country = "all")` contains exactly 33 / 33 / 75.8531776094276 / 3.393939393939394.
- Result: MATCH

### Check 4: Explicitly filtered residue

- Bronze: a projected GA-longest date count found exactly 1,747 stays booked before 2022-10-01.
- Transform path: `prepare_stays` records years before `filter_to_coverage`, then applies the documented release window (`transform.py:944-971`).
- Gold: no pre-2022 partitions or pre-October 2022 month cells exist; the manifest records all 1,747 rows under `_event_date before coverage start 2022-10-01`.
- Result: MATCH

## Notes

- Review was deliberately limited to the contract/manifest/validator checks and focused projected reconciliations above. No broad profiling or whole-file materialization was performed.
