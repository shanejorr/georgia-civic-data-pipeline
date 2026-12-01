# Data Review: premature_death_ypll_tract

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 13,980 tract-window rows match an independent reconstruction from the actual bronze workbooks, including both suppression rules; no transformation accuracy fixes are required.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 15 shared-bronze SHA-256 checksums match the profiling document, all 10 required inputs appear in the manifest, and current transform/helper/dimension inputs predate the successful run.
- Coverage: every source data row in all five YPLL workbooks and all five deaths lookup workbooks; all five current gold Parquet files. The five average-age workbooks were also inspected and correctly belong to the sibling measure family.
- Method: independently parse workbooks with openpyxl, reconstruct the two masks using Python grouping/sorting, compare every key/value/NULL to Parquet, reconcile sums and manifest statistics, and execute all seven contract SQL checks in an in-memory DuckDB connection. Separately execute the current transform's read/build functions in memory and confirm exact equality to disk, without invoking export, contract emission or validation writes.

## Files Reviewed

- Transform: `src/etl/health/oasis/premature_death_ypll_tract/transform.py`
- Shared reader, joins and suppression helper: `src/etl/health/oasis/_tract_maps.py`
- Contract: `contracts/health/premature_death_ypll_tract.odcs.yaml`
- Bronze directory (resolved from `topic-status.yaml`): `data/bronze/health/oasis/maps_mortality/`.
- Metric inputs: `ypll75_2001-2005.xlsx`, `ypll75_2006-2010.xlsx`, `ypll75_2011-2015.xlsx`, `ypll75_2016-2020.xlsx`, `ypll75_2021-2025.xlsx`.
- Lookup inputs: `deaths_2001-2005.xlsx`, `deaths_2006-2010.xlsx`, `deaths_2011-2015.xlsx`, `deaths_2016-2020.xlsx`, `deaths_2021-2025.xlsx`.
- Intentionally excluded sibling inputs: `avg_age_2001-2005.xlsx`, `avg_age_2006-2010.xlsx`, `avg_age_2011-2015.xlsx`, `avg_age_2016-2020.xlsx`, `avg_age_2021-2025.xlsx`.
- Gold files: `data/gold/health/premature_death_ypll_tract/year={2005,2010,2015,2020,2025}/tracts.parquet` — exactly these five files, 2,796 rows each.
- Manifest: `data/gold/health/premature_death_ypll_tract/_transform_manifest.json`
- Validation report: `data/gold/health/premature_death_ypll_tract/_validation.json`
- Dimension: `data/gold/_dimensions/tracts.parquet` and `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting docs: shared bronze `bronze-data-structure.md` and `_provenance.md`; `docs/contract-creation.md`; `docs/codex-review-contract.md`; `docs/health-data-sources.md` (A1/tract exports); root `AGENTS.md`/`CLAUDE.md`; `src/etl/CLAUDE.md`; `src/etl/health/CLAUDE.md`; the cleaning standards and code-review checklist; the bronze-structure, transform, Claude-review, fix-from-reviews and full-pipeline skill workflow instructions. Relevant shared transformer, contract-emitter/reader and validator code was inspected. No prior review report informed these findings.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year: Int32`, `county_fips: String`, `tract_geoid: String`, `num_ypll_75: Float64`, in that order. These match the current authored declarations and contract properties.
- Column roles and grain: PASS — roles are `year`, `fk_county`, `fk_tract`, `metric`. The contract grain is `(year, county_fips, tract_geoid)`; county is always NULL, and `(year, tract_geoid)` is unique across all 13,980 rows. Every tract key and year is populated. Contract-required year is non-NULL; the tract-specific quality SQL enforces populated tract keys despite the generic FK property's optional declaration.
- Metric units and derived quality checks: PASS — `num_ypll_75` is the sole key metric, `unit: count`, with a non-negative SQL check. Float64 preserves the source's half-year resolution, an explicit health-domain YPLL decision overriding the general integer-count convention. No percentage rescaling, rate, `metric_component`, or `pooled_rates` declaration is appropriate here.
- Categorical enums: N/A — no demographic or topic categorical is present in bronze or gold. GEOIDs are dimension keys, not recodes. Internal `detail_level = tract` only routes output to `tracts.parquet`.
- Detail levels and layout metadata: PASS — `detail_levels/default_detail = tracts`, partition column `year`, local/S3 paths and `health/premature_death_ypll_tract/year={year}/{detail}.parquet` agree with all five files. Available years and end-year descriptions correctly label non-overlapping five-year windows. `year_meaning` explicitly prevents treating a window as one calendar year's deaths.
- Foreign-key descriptors: PASS — county and tract descriptors target the corresponding global natural keys. The tracts dimension has 2,796 unique keys; every source/gold tract resolves, and all 159 county prefixes equal the dimension's county. The fact's county FK has no populated keys, as required by the health layout.
- Schema hash/version consistency: PASS — version `1.0.0`; independently recomputed schema hash equals `103478682b042b9a659f2cc3d699beed4f6c0e0a312ce2d249dcdbfe114c2909`. Current column declarations, limitations, `null_meaning` and `year_meaning` reproduce the contract. No legacy metadata artifact is used.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T03:32:30.953972+00:00`; validation timestamp `2026-10-30T03:32:31.540809+00:00`; `passed: true`, 20 passes, 0 failures, 0 warnings. Transform mtime is `2026-10-30T03:14:13.022808+00:00`, before the run; Parquet files precede the manifest, and the contract precedes the validation timestamp.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — each named check passes in the recorded validator output. Independently rerunning the seven contract SQL queries in memory returned 13,980 rows for `non_empty` and zero violations for the other six checks.
- Validator warnings explained: N/A — none. The disclosure-control check says there is no generic tract rule; the explicit primary and complementary masks were therefore independently audited rather than inferred from that check.
- §15b quality-check coverage (cross-column invariants authored): PASS — tract-only keys, exactly 2,796 unique tracts in each expected window, half-year resolution, positive published YPLL, and no lone NULL tract in a multi-tract county are enforced. One metric and no categorical/component columns means there is no partition sum or component reconciliation shape. The source-only deaths/YPLL cap and suppression alignment are checked during reading.

## Manifest Verification

- Files processed coverage: PASS — exactly five YPLL and five deaths files, each with the correct end year, two source column names and 2,796 observations. All five average-age files are explicitly excluded from this family's ingestion; `check_file_set` still validates their presence. Documentation files are excluded deliberately.
- Categorical and recode coverage: PASS — empty `categorical_mappings` is justified by this topic's absence of categorical recodes. Source markers are exactly `0-4` for both ingested measures, with no blank metric cells or unexpected strings. All GEOIDs are preserved verbatim.
- Row-count reconciliation: PASS — `total_bronze = total_gold = 13,980`, filtered rows 0 and expansion factor 1.0 in every window. Bronze counts intentionally count YPLL observations only; the 13,980 deaths rows enrich those same keys and do not create another 13,980 facts.
- Metric stats sanity: PASS — all per-year counts, NULL counts, minima, maxima and rounded means match Parquet. All values are positive half-years and within the checked source constraint of 74.5 years per death. No read-loss events exist; ten recorded mask events exactly match an in-memory replay of the current functions.

## Row and Join Accounting

Each workbook has 2,808 physical rows: one title, one header, 2,796 data rows and ten trailer rows. Each of the ten ingested files retains every data row; the 120 non-data rows are formatting, notes and citation material. No observation is filtered out. Each measure has one stable schema over all five windows.

| Window / gold year | YPLL rows | Deaths lookup rows | Joined/gold rows | YPLL source markers | Additional primary masks | Complementary masks | Final NULLs |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2001–2005 / 2005 | 2,796 | 2,796 | 2,796 | 12 | 11 | 9 | 32 |
| 2006–2010 / 2010 | 2,796 | 2,796 | 2,796 | 10 | 4 | 8 | 22 |
| 2011–2015 / 2015 | 2,796 | 2,796 | 2,796 | 10 | 5 | 9 | 24 |
| 2016–2020 / 2020 | 2,796 | 2,796 | 2,796 | 10 | 5 | 11 | 26 |
| 2021–2025 / 2025 | 2,796 | 2,796 | 2,796 | 10 | 5 | 11 | 26 |
| Total | 13,980 | 13,980 | 13,980 | 52 | 30 | 48 | 130 |

- Bronze file/year disposition: PASS — every metric file and lookup file is accounted for above. The five sibling average-age files each contain 2,796 observations but measure a separate family; none is erroneously added to this fact table.
- Filter accounting: PASS — title/header/trailer removal only; zero non-tract observations occur inside the source data blocks. Primary masks preserve all 82 affected rows, and complementary masks preserve all 48 additional rows. No state or county aggregate is fabricated.
- Join accounting: PASS — all joins below were reconciled against actual key sets and the independent mask reconstruction.

| Join or auxiliary selection | Accounting |
|---|---|
| Helper deaths ↔ YPLL, `(year, tract_geoid)` | 13,980 unique keys on each side; zero unmatched keys in either direction; 13,980 joined cells, no multiplication. |
| County/window groups ↔ dimension county tract counts | 795 groups (159 × 5) join to 159 unique county keys; all match; 795 rows remain. Dimension has no duplicate tract keys or inconsistent county prefixes. |
| Cells ↔ county/windows with one primary cell | 48 unique county/window groups select 2,879 tract rows; removing the one primary row per group leaves 2,831 published candidates. Per-window candidates: 375, 374, 452, 889, 741. Excluded groups are deliberately outside this auxiliary mask selection, never removed from facts. |
| Candidate grouping and tie diagnostic join | 2,831 candidates select exactly 48 secondary keys by minimum `(deaths, YPLL, GEOID)` within each county/window. Joining candidates back to those 48 minima retains all 2,831 candidates; two minimum-deaths ties are resolved by YPLL. |
| Main YPLL ↔ deaths, `(year, tract_geoid)` | `read_windows` uses `validate="1:1"`; both complete key sets are equal, zero unmatched keys; 13,980 → 13,980 rows. |
| Facts left-joined to secondary flags | Right side has 48 distinct keys, all present in facts; 48 matches and 13,932 expected unflagged left rows; 13,980 → 13,980 rows. NULL flag means “not a secondary cell,” not an invented metric value. |

- Deduplication accounting: PASS — zero duplicate source `(year, tract_geoid)` keys before the collision guard, zero duplicate final natural keys, and 13,980 rows both before and after `deduplicate_by_levels`. The documented metric-based tie-break is a no-op on these files.
- Aggregation/unpivot accounting: PASS — concatenating five windows yields 13,980 facts. No unpivot or fact aggregation occurs: the source already publishes window totals. The only row collapse is auxiliary candidate selection, independently recomputed for all 48 county/windows, including both tie cases. It never collapses fact observations.

## Reconciliation Checks

- Artifact freshness: PASS — all 15 checksummed files match; no unanalyzed files, unacknowledged read loss or unexpected gold Parquet files.
- Contract freshness: PASS — current declarations/prose match the emitted contract and current in-memory transformed values equal the stored Parquet; no legacy metadata dependency.
- Year coverage: PASS — exactly 2005, 2010, 2015, 2020 and 2025 in every source/key ledger, gold and manifest. The intervening `year_gaps` are years inside/between window labels, not skipped source workbooks.
- Row preservation: PASS — every one of 13,980 YPLL observations survives. All 13,850 published gold numbers equal their source values exactly; all 130 NULLs are explained by the source marker and authorized masks.
- Column coverage: PASS — complete forward/reverse lineage is recorded below. Deaths are a mask lookup here, not a silently discarded member of the YPLL family; average age is a sibling metric.
- Recode accuracy: PASS — no semantic recodes or fallback categories; title/filename end years agree, GEOIDs remain exact text, `0-4` is NULL rather than 0 or a midpoint.
- Asian-family demographic recodes (§5b): N/A — no demographic source field or output column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic breakdown or synthesized totals.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is `year`, `county_fips`, `tract_geoid`, `num_ypll_75`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the two geography FKs, year and metric are stored. `tract_geoid` is the intended natural FK, not an extraneous crosswalk identifier.
- Canonical column vocabulary (§16): PASS — `num_ypll_75` follows the count prefix; no education-specific fields apply.
- Shared categorical utilities applied (§10a): N/A — no grade or subject fields or other categoricals.
- Tidy long format (§9): PASS — years are rows/partitions, not measure-column suffixes; one measure family, one metric.
- FK keys present in dimension tables (§13): PASS — all 2,796 tracts resolve in every window; county FK is intentionally all NULL. No school/district/demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — one window/tract observation, no categorical filter surface, correct natural tract join. Metadata identifies totals rather than rates and states the primary/complementary NULL meanings. This is not a serving approval.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — source numbers remain on their original scale, half-years remain Float64 under the explicit YPLL decision, the shared health geography nuller is used, masks are recorded before final statistics/export, and null-spike/output checks precede export. There are no impossible source values to NULL for §4b and no extreme but valid values are lost. The custom reader preserves Excel types and records read loss; its reason for bypassing the generic reader is documented and verified against the actual workbook layout.

Field-level lineage:

| Gold field / excluded source field | Source and code path | Verified disposition |
|---|---|---|
| `year` | Filename window and matching title; `_tract_maps.read_export` / `Window.year`, called by `transform.py:214-215` | End-year Int32 constant for each actual workbook/window, never the export creation year. |
| `county_fips` | Documented health layout constant; `transform.py:311-316,327-330` | NULL on all 13,980 tract rows; county remains available through the dimension. |
| `tract_geoid` | Excel `Geography`; reader validates text/format/uniqueness and dimension equality | Exact 11-digit source string, no remapping or lookup-generated identifier. |
| `num_ypll_75` | Excel column B, `Number of YPLL 75`; `transform.py:228-231,277-301` plus `tm.apply_secondary` | Exact source number as Float64 unless source `0-4`, deaths `0-4`, or selected complementary cell; those are NULL with the row retained. |
| `Number of Deaths` | Parallel workbook keyed by window/tract; `transform.py:233-240` and helper secondary selection | Used solely for primary mask, cap checks and secondary ranking; served as a metric by `deaths_all_causes_tract`. |
| `Average Age at Death` | Five shared-bronze sibling workbooks | Not read by this transform, deliberately outside the YPLL family. |
| Title/header/trailer | Workbook formatting, suppression note and citation | Excluded from facts; window/measure validated and provenance/NULL meaning documented. |

Exact sum reconciliation (source published YPLL minus the two sets of additionally masked numeric cells):

| Gold year | Source published sum | Primary numeric mask | Complementary numeric mask | Actual gold sum |
|---|---:|---:|---:|---:|
| 2005 | 3,380,215.0 | 692.0 | 5,015.5 | 3,374,507.5 |
| 2010 | 3,482,170.5 | 435.0 | 2,588.5 | 3,479,147.0 |
| 2015 | 3,514,062.5 | 464.0 | 3,712.0 | 3,509,886.5 |
| 2020 | 3,946,201.0 | 278.0 | 3,943.5 | 3,941,979.5 |
| 2025 | 4,426,981.5 | 290.0 | 5,430.5 | 4,421,261.0 |

All five equalities are exact. Source-marker cells are omitted from both numeric sums; they are never imputed. Source sums also equal the transform's documented `STATE_YPLL_75` pins. No county/state residual is generated.

## Spot Checks

### Check 1: Earliest window, ordinary preserved value

- Bronze: `data/bronze/health/oasis/maps_mortality/ypll75_2001-2005.xlsx`, Sheet1 row 2477: tract `13245010207`, YPLL 767; matching deaths row is 80.
- Transform path: `read_windows` (`transform.py:214-241`), primary mask (`277-301`), `build_gold` (`309-331`); neither mask applies.
- Gold: `year=2005/tracts.parquet`, tract `13245010207`, `num_ypll_75 = 767.0`.
- Result: MATCH — row preserved, year correctly labels 2001–2005.

### Check 2: Intermediate windows and half-year preservation

- Bronze: the same tract/Excel row 2477 in `ypll75_2006-2010.xlsx`, `ypll75_2011-2015.xlsx`, `ypll75_2016-2020.xlsx`: 862.5, 3215, 5740.5; matching deaths are 88, 220, 399.
- Transform path: same stable-schema reader and `read_windows`/`build_gold` path; no mask applies.
- Gold: corresponding years 2010, 2015 and 2020 contain exactly 862.5, 3215.0 and 5740.5.
- Result: MATCH — three independent workbook/window traces, no rounding or era-rename loss.

### Check 3: Latest window, extreme but valid value

- Bronze: `ypll75_2021-2025.xlsx`, Sheet1 row 2477, tract `13245010207`: YPLL 6023.5 and deaths 459.
- Transform path: `check_ypll_against_deaths` (`transform.py:245-274`) confirms 6023.5 ≤ 459 × 74.5; no mask applies, `build_gold` retains the value.
- Gold: `year=2025/tracts.parquet`, same tract, 6023.5 — the dataset maximum.
- Result: MATCH — preserved exactly as published, without rescaling or clipping.

### Check 4: Published YPLL on fewer than five deaths

- Bronze: `ypll75_2021-2025.xlsx`, Sheet1 row 528, tract `13063980000`: YPLL 0.5; `deaths_2021-2025.xlsx` has `0-4` on the same key.
- Transform path: 1:1 death lookup in `read_windows`; `mask_small_death_tracts` (`transform.py:296-301`) sets the metric to NULL.
- Gold: `year=2025/tracts.parquet` retains that tract with NULL YPLL.
- Result: MATCH — authorized primary mask, not accidental cast loss or a fabricated zero. Earlier windows on this same key likewise retain their source/policy dispositions.

### Check 5: Source suppression marker

- Bronze: `ypll75_2001-2005.xlsx`, Sheet1 row 165, tract `13029980000`: YPLL `0-4`; matching deaths also `0-4`.
- Transform path: `_tract_maps._check_value`/`read_export` converts the exact source marker to NULL; `transform.py:252-257` verifies that all such markers lie inside the primary mask.
- Gold: `year=2005/tracts.parquet`, same tract, NULL YPLL; row is present.
- Result: MATCH — no reconstruction of the hidden value.

### Check 6: Complementary selection and actual tie-break recomputation

- Bronze: in 2021–2025 county `13059`, two published tracts tie for fewest deaths: `13059000401` has deaths 10/YPLL 77, and `13059000100` has deaths 10/YPLL 222.5. The county has exactly one primary `0-4` tract.
- Transform path: `read_windows` (`transform.py:225`) calls `_tract_maps.secondary_suppression:465-550`; sorting by `(deaths, YPLL, GEOID)` correctly selects `(10,77,13059000401)`. `tm.apply_secondary` is called by `main` before assembly/export.
- Gold: `year=2025/tracts.parquet` retains both observations: YPLL NULL on `13059000401`, and 222.5 on `13059000100`.
- Result: MATCH — deterministic auxiliary collapse recomputed from bronze. The other actual tie (2010 county `13063`: 23 deaths/465.5 versus 23 deaths/471.5) also selects the smaller YPLL, tract `13063040637`. All 48 selections match the independently reconstructed mask.

### Check 7: Negative/disposition trace for non-data rows and sibling fields

- Bronze: `ypll75_2021-2025.xlsx` row 1 is `Number of YPLL 75 by Census Tract of Residence, All Counties, 2021-2025`; row 2 is the header and rows 2799–2808 are the suppression/source/citation trailer. The separate `avg_age_2021-2025.xlsx` measures average age at death.
- Transform path: `_tract_maps.read_export:327-355` validates the title/header/trailer and takes only the complete tract data block. `transform.py:214-215` reads YPLL and deaths only; the average-age exclusion is explicitly documented at `transform.py:626-631`.
- Gold: exactly 2,796 tract observations for 2025; no title/footer, average-age column, county total or state total.
- Result: MATCH — valid non-gold exclusions, zero observation loss.

## Notes

- No fact rows are aggregated, so there is no derived fact-rate/weighted-average formula to recompute. The source's pre-aggregated YPLL is preserved; the auxiliary minimum selection and complete before/after numeric sums were recomputed explicitly above.
- All 12 zero-2020-population tracts remain present in all windows. Published post-mask YPLL occurs for one such tract in 2005 and two in 2010, matching the current generated contract prose; no population-based row filter is applied.
- Existing health-domain instructions require Data Talk's multi-year-window handling to be repaired before pooled health topics are served. This topic remains `approved: false`, `explorer: false`. That known serving prerequisite is outside this transform-accuracy verdict; the window metadata is correctly authored here. Likewise, this audit verifies the downloaded source's 2020 tract keys, not OASIS's undocumented historical geocoding method.
- The state pins are documented external-source reconciliation constants, not values used to create any fact. Their agreement with the actual workbook sums was checked; the separate DTT mortality bronze was not re-audited for this topic.
- Only this report was written. No transform, helper, bronze, gold, contract, validation or other review file was changed, and no prior review was used to determine the verdict.
