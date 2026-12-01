# Data Review: deaths_all_causes_tract

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 13,980 tract-window rows and both metrics reconcile exactly to the current bronze exports after the documented primary and complementary suppression; no transformation accuracy defect was found.

## Summary

- Review date: 2026-10-30 (America/New_York).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — all 15 source SHA-256 checksums match the shared bronze structure report; the manifest covers the complete inventory; transform and shared helper precede the manifest; validation follows it and passes.
- Method: Independently read every source workbook with openpyxl, reconstruct the expected values and secondary-mask selection without calling transform functions, and compare every gold row. Separately execute `build_gold()` and summary calculations in memory, instrument all eight joins, and revalidate with `write_report=False`. No transform export or contract-writing entry point was invoked.
- Coverage: 15 workbooks, 41,940 source measure rows, five gold files, 13,980 unique tract-window observations, and 27,960 gold metric cells, including NULLs. Zero unexplained losses, duplicate keys, metric mismatches, or invented observations.

## Files Reviewed

- Transform: `src/etl/health/oasis/deaths_all_causes_tract/transform.py`.
- Shared implementation: `src/etl/health/oasis/_tract_maps.py`, including its reader, window pins, suppression selection, and quality checks.
- Contract: `contracts/health/deaths_all_causes_tract.odcs.yaml`.
- Bronze files: every `deaths_{window}.xlsx`, `avg_age_{window}.xlsx`, and `ypll75_{window}.xlsx` in `data/bronze/health/oasis/maps_mortality/`, where `{window}` is `2001-2005`, `2006-2010`, `2011-2015`, `2016-2020`, or `2021-2025`. The topic's `bronze:` entry in `topic-status.yaml` correctly resolves this shared directory.
- Gold files: `data/gold/health/deaths_all_causes_tract/year={year}/tracts.parquet` for `{year}` = 2005, 2010, 2015, 2020, 2025; no additional parquet files exist.
- Manifest: `data/gold/health/deaths_all_causes_tract/_transform_manifest.json`.
- Validation report: `data/gold/health/deaths_all_causes_tract/_validation.json`.
- Dimension evidence: `data/gold/_dimensions/tracts.parquet`, its contract `contracts/_dimensions/tracts.odcs.yaml` through the generic FK validator, and the counties FK descriptor/validation.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md` (especially OASIS tract topics), the tract entry in `docs/health-data-sources.md`, the shared bronze structure report, and the cleaning standards/checklist and pipeline/review skills specified by data-review-codex.
- Shared utilities inspected where relevant: `src/utils/transformers.py`, `readers.py`, `metadata.py`, `contract_emitter.py`, `contract_reader.py`, `validators.py`, `vocabulary.py`, and `scripts/check_bronze_freshness.py`.

## Contract Verification

- Schema/parquet column match: PASS — all five files have exactly `year`, `county_fips`, `tract_geoid`, `num_deaths`, `avg_age_at_death`, in that order. Actual Polars types are Int32, String, String, Int64, Float64; they equal contract-derived types. Rebuilding the properties from the transform's current `column_declarations()` reproduces the contract properties after removing emitted primary-key markers.
- Column roles and grain: PASS — year, county FK, tract FK, and two metrics are correctly classified. The contract grain is `(year, county_fips, tract_geoid)`; county is always NULL, so the effective natural key `(year, tract_geoid)` has 13,980 distinct tuples and no duplicates.
- Metric units and derived quality checks: PASS — deaths is `count`; average age is `score` bounded 0–120 years, with the count its denominator component and average age the sole key metric. Neither metric is a percentage or population rate. The count and age describe the same deaths; the separate YPLL family is excluded from this fact table.
- Categorical enums: N/A — no demographic or topic categorical is present. The sources contain only Geography and a measure; no all-only demographic column is needed.
- Detail levels and layout metadata: PASS — `detail_levels: [tracts]`, default `tracts`, year partitioning, local/S3 paths, and `health/deaths_all_causes_tract/year={year}/{detail}.parquet` match disk. `available_years` is exactly the five window end years; `year_range` is 2005–2025. `year_meaning` explicitly names all five full windows.
- Foreign-key descriptors: PASS — `tract_geoid -> tracts.tract_geoid` and `county_fips -> counties.county_fips` agree with the domain. Every populated tract key resolves; the county FK has no populated keys.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `eb1659b231fea5fdafb1c1930d8db19f288f7f7625dbb3c9b2cd031778f8e709` equals the emitted contract hash. Current declarations, parquet types/order, and contract properties agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated at `2026-10-30T03:32:28.874929+00:00`; validation timestamp `2026-10-30T03:32:29.015783+00:00`; `passed: true`, 20 passes, zero failures, zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass. A fresh read-only invocation of `run_topic_validation(..., write_report=False)` also returns 20 passes, zero failures, zero warnings.
- Validator warnings explained: N/A — none in stored or fresh validation.
- §15b quality-check coverage (cross-column invariants authored): PASS — nine SQL checks cover nonempty output, count nonnegativity, age bounds, tract-only geography, every tract in every window, co-null count/age, published deaths >=5, one-decimal age precision, and no lone NULL tract within a multi-tract county-window. Independently executed all nine SQL queries against actual gold: nonempty returned 13,980; every violation query returned zero. No component-sum or category partition invariant applies.

## Manifest Verification

- Files processed coverage: PASS — all 15 workbook names, window end years, 2,796-row counts, and measure headers agree with actual sources. YPLL is legitimately recorded because it supplies the complementary-mask tie-break; it is not exported as a metric here.
- Categorical and recode coverage: PASS — empty `categorical_mappings` is appropriate: there are no categorical source values to recode. Every numeric/text metric value was checked; the only text measure values are deaths/YPLL `0-4` and average-age `*`.
- Row-count reconciliation: PASS — `total_bronze = total_gold = 13,980`, zero filtered observations, and expansion factor 1.0 in every year. The ledger counts deaths as the observation driver; the 27,960 age/YPLL source rows provide aligned measures and mask decisions, not additional fact observations. No read-loss events exist; the reader explicitly accounts for every data-block row.
- Metric stats sanity: PASS — independently recomputed every year's non-NULL count, NULL count, minimum, maximum, and mean for both metrics; all match the manifest at its recorded precision. Both metrics have 130 NULLs: 82 primary cells plus 48 secondary cells. Ten per-column/per-window mask events exactly match the in-memory reconstruction. All manifest notes, including the weighted summary calculations, also reproduce.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each workbook has one `Sheet1`, 2,808 physical rows, and 2,796 unique, sorted tract rows. All 15 files have exactly the dimension's 2,796 keys, with no unmatched or omitted tracts. The other 12 rows are the title, header, and ten trailer rows, including blanks, suppression note, creation stamp, and citation; none is a fact observation.
- Filter accounting: PASS — zero tract observations are removed. Diagnostic selection for complementary suppression is isolated from the gold observation stream. Across 795 county-windows, 48 have one primary-suppressed tract, 13 have two or more, and 734 have none. Selection retains 2,879 tract-window rows in the 48 relevant county-windows, removes their 48 primary cells from the candidate pool, and chooses 48 secondary cells from the remaining 2,831 candidates. All 13,980 fact rows remain.
- Join accounting: PASS — the complete join ledger below records actual execution. No unexpected row multiplication or unresolved required lookup occurs.
- Deduplication accounting: PASS — zero duplicate source tract keys in every workbook, zero repeated `(year, tract_geoid)` keys after measure alignment, and 13,980 rows both before and after deduplication. `sort_col=num_deaths` is an explicit, unused tie-break; no legitimate observation is collapsed.
- Aggregation/unpivot accounting: PASS — five windows concatenate per measure; there is no unpivot and no aggregation into county/state fact rows. Grouping candidates selects a suppression target rather than computing an observation. Grouped window means are manifest summaries only; a concrete weighted recomputation appears below.

All rows below are tract detail. Each of the three workbooks for the named window has 2,796 source observations and yields one aligned 2,796-row fact partition:

| Source window | Gold year | Deaths / age / YPLL rows | Gold rows | Primary NULLs | Additional NULLs | Published bronze deaths | Secondary deaths withheld | Published gold deaths |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2001–2005 | 2005 | 2,796 / 2,796 / 2,796 | 2,796 | 23 | 9 | 326,758 | 367 | 326,391 |
| 2006–2010 | 2010 | 2,796 / 2,796 / 2,796 | 2,796 | 14 | 8 | 343,179 | 154 | 343,025 |
| 2011–2015 | 2015 | 2,796 / 2,796 / 2,796 | 2,796 | 15 | 9 | 375,152 | 274 | 374,878 |
| 2016–2020 | 2020 | 2,796 / 2,796 / 2,796 | 2,796 | 15 | 11 | 438,388 | 284 | 438,104 |
| 2021–2025 | 2025 | 2,796 / 2,796 / 2,796 | 2,796 | 15 | 11 | 506,154 | 406 | 505,748 |

Every gold count sum equals the published bronze sum minus the independently selected secondary counts. These are audit sums of published cells, not reconstructed county/state totals, and primary suppressed values are never inferred.

| Join and key | Left / right rows | Right distinct keys | Unmatched left rows / right keys | Result rows | Disposition |
|---|---:|---:|---:|---:|---|
| Primary-mask comparison, full, year + tract | 13,980 / 13,980 | 13,980 | 0 / 0 | 13,980 | Deaths `0-4` and age `*` coincide exactly |
| Deaths to YPLL, inner, year + tract | 13,980 / 13,980 | 13,980 | 0 / 0 | 13,980 | One-to-one tie-break input |
| County-window summary to tract counts, left, county | 795 / 159 | 159 | 0 / 0 | 795 | Complete many-to-one dimension lookup |
| Restrict suppression candidates, inner, year + county | 13,980 / 48 | 48 | 11,101 / 0 | 2,879 | Deliberate auxiliary selection; excluded rows remain in gold |
| Candidate tie diagnostic, inner, year + county | 2,831 / 48 | 48 | 0 / 0 | 2,831 | Many-to-one minimum lookup |
| Deaths to average age, inner, year + tract | 13,980 / 13,980 | 13,980 | 0 / 0 | 13,980 | Validated one-to-one metric alignment |
| Secondary flag for masking, left, year + tract | 13,980 / 48 | 48 | 13,932 / 0 | 13,980 | Unmatched rows correctly receive no secondary mask |
| Secondary flag for summaries, left, year + tract | 13,980 / 48 | 48 | 13,932 / 0 | 13,980 | Same complete observation stream |

All join keys have matching types/formats. The 159-row county lookup comes from a 2,796-row tract dimension with unique GEOIDs; every dimension county agrees with its tract GEOID's first five characters. The 48 secondary keys are unique. There is no lone primary cell in a one-tract county. Both count ties are resolved by the lower YPLL as specified: Clayton 2010 chooses `13063040637` (23 deaths, YPLL 465.5) over `13063040532` (23, 471.5); Clarke 2025 chooses `13059000401` (10, 77) over `13059000100` (10, 222.5). Only the chosen rows are additionally NULL in gold.

## Reconciliation Checks

- Artifact freshness: PASS — checksums and complete inventories match; transform mtime `2026-10-30T03:13:29.263156+00:00` and helper mtime `2026-10-30T03:12:38.153563+00:00` precede the manifest. SHA-256 snapshots before/after the read-only reconstruction and revalidation confirm the inspected transform, helper, contract, all source workbooks, manifest, validation report, and gold parquet were unchanged.
- Contract freshness: PASS — current column declarations reproduce emitted properties; contract mtime `2026-10-30T03:32:28.986389+00:00` falls between manifest and validation. No legacy metadata artifact is used.
- Year coverage: PASS — all five source windows are retained under their end year; title and filename windows agree in all 15 workbooks. There is one stable source layout per measure, with no temporal schema change.
- Row preservation: PASS — all 13,980 keys survive. Source and additional suppression change metric cells to NULL without deleting their rows.
- Column coverage: PASS — complete forward/reverse lineage is listed below. No in-scope fact key or metric is omitted.
- Recode accuracy: PASS — GEOIDs are preserved exactly; filenames/title windows map to their end year; `0-4` and `*` map only to NULL; secondary NULLs match the explicit rule. No zero filling, unknown/other fallback, or unconstrained pass-through occurs.
- Asian-family demographic recodes (§5b): N/A — no race or ethnicity breakdown.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — exact order verified in every parquet and current authored declarations.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the required year/geography FKs and two metrics remain. `tract_geoid` is the domain's required natural FK, not an extraneous crosswalk attribute.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `num_deaths` and `avg_age_at_death` follow the universal count/average rules; education-specific names do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither column exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one row per tract-window and separate same-event statistics, with no categorical levels encoded as columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS for applicable geography — all 2,796 tract GEOIDs resolve in every window; county FK is entirely NULL. Education/demographic keys do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — window end-year meaning, tract-only layout, dimensional joins, headline age metric, denominator count, and primary/additional NULL meanings are explicit. The contract says average age is not life expectancy and explains weighted pooling over published rows.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for current artifacts — correct types, preserved string IDs, health geography nulling via the shared utility, one measure family, suppression inherited plus the documented additional mask, and final-dataframe manifest statistics. There are no impossible numeric source values requiring a source-defect repair. Numeric age range after masking is 16.8–87.8 years; death counts are 5–684. The specialized checked Excel reader preserves original marker identity and accounts for the entire data block.

Field-level lineage:

| Gold field / excluded source | Source and transformation | Audit result |
|---|---|---|
| `year` | Filename/title five-year window -> `Window.end`; reader validates title against the pinned window | All five years and every source title match |
| `county_fips` | Explicit typed NULL, required by the health tract-only geography rule | 13,980 NULLs; county remains available through the tract dimension |
| `tract_geoid` | Column A `Geography`, unchanged string | All 13,980 keys match bronze and dimension; no missing or malformed IDs |
| `num_deaths` | Column B of `deaths_*.xlsx`; numeric values cast to Int64; `0-4` -> NULL; additional chosen cells -> NULL | Every cell matches independent reconstruction |
| `avg_age_at_death` | Column B of `avg_age_*.xlsx`, Float64 in years, without rescaling; `*` -> NULL; same additional chosen cells -> NULL | Every cell matches independent reconstruction |
| YPLL metric | Column B of `ypll75_*.xlsx`, used only as secondary selection tie-break | Valid exclusion from this family's fact table; two actual ties audited |
| Title/header/trailer | Reader validates structure and suppression notes; window becomes year, source/citation and NULL meanings go into documentation | No observation discarded; 12 non-observation rows per workbook |
| `detail_level` | Documented internal constant `tract`, removed by export and encoded by `tracts.parquet` | Correctly absent from stored columns |

## Spot Checks

### Check 1: Earliest window and low published average

- Bronze: `data/bronze/health/oasis/maps_mortality/deaths_2001-2005.xlsx`, `Sheet1!A355:B355`, tract `13053020201`, 6 deaths; same cells in `avg_age_2001-2005.xlsx`, age 16.8.
- Transform path: `read_bronze()` at `transform.py:247–260` aligns the two measures; `build_gold()` at lines 294–313 preserves this unmasked tract.
- Gold: `data/gold/health/deaths_all_causes_tract/year=2005/tracts.parquet`, `(2005, NULL, 13053020201, 6, 16.8)`.
- Result: MATCH — preserved, including the extreme but valid average.

### Check 2: Highest published average

- Bronze: `deaths_2006-2010.xlsx` and `avg_age_2006-2010.xlsx` in the shared bronze directory, `Sheet1!A1400:B1400`, tract `13121009607`, 308 deaths and age 87.8.
- Transform path: same one-to-one metric alignment; `check_documented_extremes()` at `transform.py:276–291` pins this maximum after masking.
- Gold: `year=2010/tracts.parquet`, tract `13121009607`, `num_deaths=308`, `avg_age_at_death=87.8`, county NULL.
- Result: MATCH — preserved; no scale conversion.

### Check 3: Middle window and complementary suppression

- Bronze: `deaths_2011-2015.xlsx` and `avg_age_2011-2015.xlsx`, `Sheet1!A212:B212`, tract `13039010500`, 5 deaths and age 15.2; YPLL tie-break input is 296.5 in the corresponding YPLL workbook.
- Transform path: `transform.py:239` selects the auxiliary mask through `_tract_maps.secondary_suppression()`; `transform.py:311` applies it to both metrics without dropping the row.
- Gold: `year=2015/tracts.parquet`, tract `13039010500`, both metrics NULL.
- Result: MATCH — deliberate secondary masking, not accidental loss of a low average.

### Check 4: Later window and ordinary alignment

- Bronze: `deaths_2016-2020.xlsx` and `avg_age_2016-2020.xlsx`, `Sheet1!A3:B3`, tract `13001950100`, 194 deaths and age 70.4.
- Transform path: checked window end-year assignment and `read_bronze()` one-to-one join at `transform.py:247–260`.
- Gold: `year=2020/tracts.parquet`, tract `13001950100`, 194 and 70.4; county NULL.
- Result: MATCH — preserved.

### Check 5: Latest window and both kinds of suppression

- Bronze: `deaths_2021-2025.xlsx` / `avg_age_2021-2025.xlsx`, `Sheet1!A3:B3`, tract `13001950100`, 196 and 71.7; `A165:B165`, tract `13029980000`, `0-4` and `*`; `A356:B356`, tract `13053020203`, 7 and 12.0.
- Transform path: `_tract_maps.read_export()` recognizes source markers; `read_bronze()` aligns keys; `transform.py:311` applies the secondary selection.
- Gold: `year=2025/tracts.parquet` contains all three keys: 196/71.7 preserved for `13001950100`; NULL/NULL for the primary-suppressed `13029980000`; NULL/NULL for the additional selected `13053020203`.
- Result: MATCH — ordinary, primary-suppressed, and secondary-suppressed dispositions all agree.

### Check 6: Actual tie-breaking in the auxiliary aggregation

- Bronze: `deaths_2006-2010.xlsx` has 23 for both `13063040532` and `13063040637`; `ypll75_2006-2010.xlsx` has 471.5 and 465.5 respectively. In 2021–2025, `13059000100` and `13059000401` both have 10 deaths, with YPLL 222.5 and 77.
- Transform path: `transform.py:239` delegates to `_tract_maps.py:516–521`, sorting deaths, YPLL, GEOID before grouping by county-window and taking the first candidate.
- Gold: the lower-YPLL candidate in each pair has both metrics NULL; the other retains its count and age (23/57.0 in 2010; 10/53.5 in 2025).
- Result: MATCH — both real count ties follow the documented rule, with no collapse of fact rows.

### Check 7: Formula-level summary recomputation

- Bronze: all numeric death and age cells in `deaths_2021-2025.xlsx` and `avg_age_2021-2025.xlsx`, excluding the primary markers and the independently selected 11 complementary cells.
- Transform path: `window_stats()` at `transform.py:327–351` calculates `SUM(age * deaths) / SUM(deaths)` over the published paired values; this is a manifest summary, not a synthesized fact row.
- Gold: independently summing the paired published gold cells gives numerator 35,723,503.0 age-years and denominator 505,748 deaths; quotient 70.6349861986602, rounding to manifest `window_summary[2025].deaths_weighted_mean_age_our_calculation = 70.63`. The same reconciliation passes in all five windows.
- Result: MATCH — weighted correctly. No collapsed county/state observation exists to reconcile; the summary omits suppressed cells and is based on source averages rounded to 0.1 year.

### Check 8: Non-observation exclusion

- Bronze: `deaths_2021-2025.xlsx`, row 1 names the measure/window; row 2 is the header; row 2799 begins the suppression-note trailer. All 15 workbooks use the same 12-row non-observation structure outside the tract block.
- Transform path: `_tract_maps.read_export()` explicitly validates the title, header, data block, suppression note, and creation stamp and records only the 2,796 tract observations.
- Gold: exactly the 2,796 valid tract keys occur in each partition; no title, `Geography`, note, or citation row appears as a fact.
- Result: MATCH — valid exclusion of workbook presentation material; no actual tract row is filtered.

## Notes

- Only this review report was written. Existing Claude, Kimi, and Codex review contents were not read to derive findings. The transform, shared code, contracts, bronze, gold, and stored validation report were not modified.
- `scripts/check_bronze_freshness.py health oasis deaths_all_causes_tract` returned: `PASS: all 15 bronze file checksums match; no unanalyzed files`.
- The independent reconstruction compared every key and metric, including NULL identity; the separate in-memory current-code build also equals gold exactly. Audit calculations used local artifacts and did not re-fetch OASIS or independently establish upstream registration/geocoding completeness.
- This verdict concerns current bronze-to-gold accuracy and does not approve or enable the unapproved topic for serving. Window semantics and average-age caveats remain material: each row covers five years, and average age at death is not life expectancy.
