# Data Review: nonemployer_owners_by_nativity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: all 2,025 bronze answer rows have a traceable disposition, all 356 gold cells match an independent bronze-to-gold recomputation, and the fresh contract, manifest, and validator artifacts are internally consistent.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — latest bronze mtime 2026-09-23T05:07:34Z; bronze profile mtime 2026-09-23T05:24:36Z; transform mtime 2026-09-23T23:58:44Z; manifest generated 2026-09-23T23:58:55Z; validation generated 2026-09-23T23:59:58Z and passed.
- Exhaustive result: independently reconstructed every `(year, county_fips, sector)` cell from the raw JSON and compared all seven gold metrics; 0 missing gold cells, 0 extra gold cells, and 0 value mismatches.

## Files Reviewed

- Transform: `src/etl/census/nesd/nonemployer_owners_by_nativity/transform.py`
- Contract: `contracts/census/nonemployer_owners_by_nativity.odcs.yaml`
- Bronze files: all 8 API JSON files — 2022 and 2023 × counties and states × O11 and O12 (2,025 data rows total)
- Gold files: `year=2022/{counties,states}.parquet` and `year=2023/{counties,states}.parquet` (356 rows total)
- Manifest: `data/gold/census/nonemployer_owners_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/nonemployer_owners_by_nativity/_validation.json`
- Supporting docs: bronze `bronze-data-structure.md`, bronze `_provenance.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, root and Census-domain agent instructions, and the required pipeline/standards skill references

## Contract Verification

- Schema/parquet column match: PASS — every parquet has exactly the contract's 12 properties in order: `year`, the three Census geography FKs, `sector`, then seven metrics.
- Column roles and grain: PASS — roles match the transform declaration; the natural grain is `year + county_fips + district_code + tract_geoid + sector`, with the latter two FKs always NULL and state `county_fips` NULL as designed.
- Metric units and derived quality checks: PASS — five counts use `count`; both published shares use `proportion`; `pct_not_us_born` is the sole key metric; its numerator and denominator are correctly marked. The contract contains 21 executable SQL checks: 9 auto-derived checks and 12 authored cross-column/structural checks.
- Categorical enums: PASS — the 19 `sector` enum values exactly match the transform map, manifest `gold_values_produced`, and actual gold distinct values; `all` is correctly marked as the total.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition `year`, and `census/nonemployer_owners_by_nativity/year={year}/{detail}.parquet` all match disk.
- Foreign-key descriptors: PASS — the contract describes county, district, and tract FKs; all 159 populated county keys resolve, while district and tract have no populated keys.
- Schema hash/version consistency: PASS — version is `1.0.0`; independently recomputed schema hash `4adcdda5848f6f78ac72d46aba2b4e60ae89ef1f6e6012d053bea77b48f18c52` exactly matches the contract.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation timestamp `2026-09-23T23:59:58.594158+00:00` is newer than manifest generation `2026-09-23T23:58:55.428936+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 checks passed, 0 failed, 0 warned; this includes schema/parquet conformance, unique grain, all 21 contract SQL checks, county FK coverage, canonical vocabulary, and per-file geography nulling.
- Validator warnings explained: N/A — the validator emitted no warnings; independent year-by-year metric checks found no unexplained null spike or scale discontinuity.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover county-only `sector='all'`, exact yearly geography/sector shape, non-null shared denominator, withheld count/share co-nullness, both rounded answer partitions, share/count reconciliation, the citizenship subset bound, sector and county rollups within rounding, and always-NULL district/tract FKs.

## Manifest Verification

- Files processed coverage: PASS — the manifest lists exactly the 8 current JSON files with exact schemas and row counts; all 8 checksums match `bronze-data-structure.md`; no bronze JSON is unprocessed and no gold parquet is unexplained.
- Categorical and recode coverage: PASS — all 19 observed `NAICS2022` codes are mapped one-to-one to `all`/`naics_*`; `unmapped_count` is 0; `OWNCHAR` routing is separately and exhaustively recorded in `notes.ownchar_routing` because it feeds metric columns rather than a gold categorical.
- Row-count reconciliation: PASS — 2022 has `1,007 = 6 × 178 - 61` answer rows and 2023 has `1,018 = 6 × 178 - 50`; the 111 missing answer rows are the documented withheld EI/EM cells. The manifest's nominal `total_filtered: 1669` is the long-to-wide row-count reduction, not a filter; `filtered_explicit` is 0 and `pivot_row_accounting` explains the complete disposition.
- Metric stats sanity: PASS — recalculation from the parquet exactly matches every manifest non-null count, null count/rate, minimum, maximum, and mean. Counts are non-negative; shares span 0.009–0.533 on the 0–1 scale; all 2,025 observed count values obey the documented magnitude-banded rounding rule.

## Row and Join Accounting

- Bronze file/year disposition: PASS — per-file rows are 455/438/57/57 for 2022 and 462/442/57/57 for 2023; all become one of 178 cells per year. Of the six possible answer codes per cell, EH/EI/EJ/EL/EM feed served count columns, EI/EM also feed the served shares, and EN is used to assert equality with EJ before the redundant total is dropped. Complement and total percentages are validly excluded as redundant.
- Filter accounting: N/A — the transform applies no row filter. Source-omitted EI/EM answer rows become NULL metrics in retained gold cells rather than being fabricated or dropped.
- Join accounting: N/A — the transform performs no merge or lookup join; county FIPS is assembled directly as `state + county`. The only downstream FK check has 0 unmatched county keys.
- Deduplication accounting: PASS — raw long data has 0 duplicate `(year, geography, sector, OWNCHAR)` keys; pivoted data has 0 duplicate natural keys; the safety dedup removes 0 rows.
- Aggregation/unpivot accounting: PASS — the only collapse is a deterministic six-answer conditional pivot. Independent reconstruction of all 356 cells found exact equality for all served counts and `round(OWNNOPD_PCT / 100, 3)` shares; EJ and EN are present and equal in all 356 cells.

## Reconciliation Checks

- Artifact freshness: PASS — current bronze inventory/checksums predate and match the current manifest; transform, contract, gold, and validator timestamps form one clean run.
- Contract freshness: PASS — the contract was emitted after the manifest from the current transform/gold and has no `_metadata.json` dependency.
- Year coverage: PASS — source, manifest, contract, and gold all cover exactly reference years 2022–2023 with 178 rows per year.
- Row preservation: PASS — all 2,025 raw answer rows are parsed; 0 malformed rows, 0 duplicate answers, 0 filter removals, and the 2,025-to-356 pivot is fully reconciled.
- Column coverage: PASS — every bronze field classified as a fact key, fact categorical, or fact metric is represented under the transform's canonical names; source labels/names/constants and redundant percentage fields have explicit, valid exclusions. Every gold value traces to bronze data or the documented NULL geography constants.
- Recode accuracy: PASS — `00 -> all`; each other observed NAICS code maps to a recoverable snake-case `naics_*` slug; all OWNCHAR code-to-metric routes match the pinned labels in the raw files.
- Asian-family demographic recodes (§5b): N/A — the files are pinned to `OWNER_RACE='000'` (all owners) and gold has no demographic axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column is emitted; O11 nativity and O12 citizenship are intentionally overlapping attributes represented as side-by-side metrics, not falsely combined into one categorical axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions exist.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual parquet order is year, the three Census FKs, `sector`, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — `NAME`, `GEO_ID`, labels, `topic`, and `detail_level` are absent from parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — owner counts use `num_owners_*`; proportions use `pct_*`; the validator's vocabulary check passed.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — the topic has neither `grade_level` nor `subject`.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — each row is one year × geography × sector observation. The two overlapping source questions are correctly represented as same-family metric columns per the Census NES-D domain rule, not as a non-exclusive categorical.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 county FIPS values resolve in the global counties dimension; district and tract are structurally all NULL; school/demographic do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — `sector` is the sole filterable fact categorical, `pct_not_us_born` is the key metric, `sector` is its grain contributor, and the only populated geography join is `county_fips`.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — identifiers preserve leading zeros, counts/shares have correct types and units, withheld cells remain NULL, no impossible values are preserved, output is year-partitioned, and one owner-measure family is served.

## Spot Checks

### Check 1 — 2022 Georgia all sectors (pivot and percentage formula)

- Bronze: `absnesdo_2022_states_O11.json` has EH/EI/EJ = 972,000 / 262,000 / 1,234,000 and EI percent 21.3; `absnesdo_2022_states_O12.json` has EL/EM/EN = 1,074,000 / 160,000 / 1,234,000 and EM percent 13.0.
- Transform path: `read_file()` lines 386–426 casts source values and maps sector; `pivot_wide()` lines 461–505 routes the six answers and computes `round(percent / 100, 3)`; `verify_totals()` lines 508–532 confirms EJ = EN.
- Gold: 2022 `states.parquet`, `sector='all'` has 1,234,000 / 972,000 / 262,000 / 0.213 / 1,074,000 / 160,000 / 0.130 in the seven metric columns.
- Result: MATCH

### Check 2 — 2023 Gwinnett County

- Bronze: county FIPS components `13` + `135`; O11 EH/EI/EJ = 72,000 / 82,000 / 154,000 with EI percent 53.3; O12 EL/EM/EN = 99,500 / 54,500 / 154,000 with EM percent 35.3.
- Transform path: `read_file()` lines 386–426 assembles `county_fips='13135'`; `pivot_wide()` lines 461–505 performs the answer routing and share scaling.
- Gold: 2023 `counties.parquet`, `county_fips='13135'`, `sector='all'` contains 154,000 / 72,000 / 82,000 / 0.533 / 99,500 / 54,500 / 0.353.
- Result: MATCH

### Check 3 — 2023 Baker County withheld rows

- Bronze: county `007` has EH=250, EJ=250, EL=250, EN=250, but no EI or EM row in either question file.
- Transform path: `pivot_wide()` lines 461–505 leaves absent answers NULL; `record_withheld()` lines 535–563 accounts for the omission; no subtraction from the rounded complement is attempted.
- Gold: `county_fips='13007'` retains the row and totals/complements, while both not-U.S.-born and not-citizen count/share pairs are NULL.
- Result: MATCH

### Check 4 — 2022 Georgia mining sector

- Bronze: state NAICS `21` has EH/EI/EJ = 200 / 50 / 250 with EI percent 18.7, and EL/EM/EN = 200 / 30 / 250 with EM percent 11.5.
- Transform path: sector map lines 181–193 maps `21 -> naics_21`; `pivot_wide()` lines 461–505 creates the single sector cell.
- Gold: 2022 `states.parquet`, `sector='naics_21'` contains 250 / 200 / 50 / 0.187 / 200 / 30 / 0.115.
- Result: MATCH

## Notes

- There is one source schema era. All eight files were inspected programmatically, including both the earliest and latest years and both geography/question paths.
- No prior Claude, Codex, or Kimi review report was read before reaching this verdict.
- No aggregation of distinct owner observations occurs: the transform pivots six mutually documented answer rows into one cell. The Georgia and Gwinnett checks above are the required concrete collapsed-row recomputations.
