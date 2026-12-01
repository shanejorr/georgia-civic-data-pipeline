# Data Review: ice_287g_agreements

**Date**: 2026-09-25
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 23 confirmed / 0 refuted / 2 unverifiable of 25 registered
**Must-fix count**: 0

## Summary

Independent recomputation from bronze agrees with gold on every cell: 20,000 rows across 25 years, both `num_agreements_signed` and `num_agreements_active`, including the complete 159-county grid. The recomputation used pyarrow column projection and pushed the Georgia filter down before any aggregation. The Hall County relabel change is correctly implemented — the 2013 JEM successor of the 2008 JTF MOA adds no signing but still contributes to active stock while listed. Validation passes; one expected null-rate spike for 2007 is documented.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `[year, county_fips, agreement_type]` is unique: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** Gold `agreement_type` values (`all`, `jail_and_task_force`, `jail_enforcement_model`, `task_force_model`, `warrant_service_officer`) are exactly the contract enum. No unmapped bronze `support_type` values; no fabricated gold values.

**P3 — Marker and sentinel scan.** No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `#N/A`) survive in any gold string column.

**P4 — Reverse column lineage.** Gold columns `year`, `county_fips`, `agreement_type`, `num_agreements_signed`, `num_agreements_active` all trace to bronze: `signed`/`first_appeared`/`removed_by`/`support_type`/`county_fips`/`status` from `ice_287g_agreements_sf_*.parquet`, plus the filename-provided release date. No untraceable columns; no bronze fact-key/fact-metric/fact-categorical columns were dropped without cause.

**P5 — Ledger anchors.** Actual gold row count = 20,000. Manifest `total_gold` = 20,000. Distinct gold years = 2002–2026 (25 years), matching manifest `years_processed`. Per-year grid is complete: 5 state rows + 795 county rows = 800 rows/year. Manifest `files_processed` row counts match the parquet/xlsx footers (2,961 / 2,318 / 2,559).

## Shadow Recomputation

All recomputation used fresh polars code against `data/bronze/immigration/deportation_data/ice_287g_agreements/ice_287g_agreements_sf_2026-09-19.parquet`. The pyarrow read projected only the needed columns (`agreement_id`, `agency_id`, `state`, `support_type`, `signed`, `first_appeared`, `removed_by`, `county_fips`, `jurisdiction_level`) and dropped the GDAL geometry column; the Georgia filter (`state == 'Georgia'`) was pushed down before any aggregation or join. Results were compared against the full 159-county gold grid.

**R1 — Row ledger.** Bronze contains 147 Georgia agreement rows. After excluding the relabel successor `GA-hall-county-sheriff-office#JEM#2008-02-29`, 146 signing events remain. Gold/mirror: 2008 state `all` signed = 2 (down from 3 raw rows), Hall County 2008 `all` signed = 1. MATCH.

**R2 — Category tally.** Seven raw `support_type` spellings map to four canonical `agreement_type` values. Independent recode produced zero unmapped values; anti-join against gold distinct values and contract enum is empty. MATCH.

**R3 — Metric totals (full grid).** Recomputed every `(year, county_fips, agreement_type)` cell for both metrics and compared to gold. Signed mismatches: 0. Active mismatches: 0. Key spot checks:

- 2026 state `all` active: gold 125, recomputed 125
- 2026 state `all` signed: gold 85, recomputed 85
- 2008 state `all` signed: gold 2, recomputed 2
- 2008 state `jail_and_task_force` signed: gold 1, recomputed 1
- Hall County (13139) 2008 `all` signed: gold 1, recomputed 1
- Hall County (13139) 2008 `jail_and_task_force` signed: gold 1, recomputed 1
- 2007 `num_agreements_active`: all 800 cells NULL in both gold and recomputation

**R4 — Extremes reachability.** Bronze Georgia `signed` range 2007-02-13 → 2026-09-17; gold signed maxima by year match the raw distribution after relabel exclusion. Bronze `first_appeared` range 2008-04-29 → 2026-09-18; the 2007 active-stock NULL is documented as not derivable. No unreachable extremes.

**R5 — Aggregate reconciliation.** The relabel pair is `GA-hall-county-sheriff-office#JTF#2008-02-29` (old, superseded) and `GA-hall-county-sheriff-office#JEM#2008-02-29` (new). The newer member's listing window is 2013-04-02 → 2013-09-03, which contains no 31 December, so it affects neither year-end active stock. It is excluded from signed counts, matching the stated behavior. County/state partition checks also pass: county rows sum to ≤ state rows in every cell.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Gold built from agreements table alone; agencies table used only for county fallback; ICE sheet used only for QA. | R3 full-grid match using only agreements rows | CONFIRMED | 0 mismatches across 20,000 rows |
| C2 | docstring | `year` is calendar year of `signed`; no fiscal year. | R3: raw `signed` year == gold `year` for every signing event | CONFIRMED | all 146 signing events align |
| C3 | docstring | `agreement_type` recodes 7 `support_type` spellings to 4 models; JTF kept distinct. | R2 + manifest map | CONFIRMED | zero unmapped; Hall JTF preserved |
| C4 | docstring | Hall County 2008 JTF MOA relabeled in 2013 as JEM; one instrument, counted once in signed (2008, JTF). | R5 relabel audit | CONFIRMED | successor excluded; 2008 JTF signed = 1 |
| C5 | docstring | Newer relabel member still counts toward active while listed. | R5: newer window 2013-04-02 → 2013-09-03 contains no year-end | CONFIRMED | no active-count effect in this release |
| C6 | docstring | State agencies and multi-county agencies have NULL `county_fips` and count at state grain only. | P5 + R3 county≤state check | CONFIRMED | 5 state-grain-only agreements noted in manifest |
| C7 | docstring | County rows sum to at most state rows for both metrics. | R3 full-grid + contract quality SQL | CONFIRMED | 0 violating cells; quality check passes |
| C8 | docstring | Complete grids: 5 state + 159×5 county rows per year, no gaps, 2002–2026. | P5 | CONFIRMED | 800 rows/year; 25 contiguous years |
| C9 | docstring | `num_agreements_signed` is complete (never NULL). | P5 + validation | CONFIRMED | validation `signed_never_null` pass |
| C10 | docstring | `num_agreements_active` NULL only for 2007 (pre-first-listing, post-first-signing). | R3 + validation | CONFIRMED | 2007 all 800 cells NULL; others non-null |
| C11 | manifest | `total_bronze` = 147 Georgia agreement rows. | R1 | CONFIRMED | `ga.height = 147` |
| C12 | manifest | `total_gold` = 20,000. | P5 | CONFIRMED | actual = 20,000 |
| C13 | manifest | `years_processed` = 10 distinct signing years (2007, 2008, 2009, 2013, 2016, 2018, 2019, 2020, 2025, 2026). | R1 | CONFIRMED | signed years match |
| C14 | manifest | `agreement_type` unmapped_count = 0. | R2 | CONFIRMED | zero unmapped |
| C15 | manifest | `masked_values`: 800 cells NULLed for 2007 active stock. | R3 | CONFIRMED | 2007 has 800 NULL active cells |
| C16 | manifest | `reclassified`: 1 row in 2008 excluded from signed count (ICE relabel). | R5 | CONFIRMED | 147 raw → 146 signed events |
| C17 | manifest | `release_facts`: 125 active Georgia agreements as of 2026-09-18. | R3 | CONFIRMED | 2026 state `all` active = 125 |
| C18 | contract | `key_metric` = `num_agreements_signed`. | contract read | CONFIRMED | `key_metric: num_agreements_signed` |
| C19 | contract | `agreement_type` enum = 5 values with `all` total. | P2 | CONFIRMED | enum matches gold |
| C20 | contract | `num_agreements_active` null meaning: not derivable for 2007. | R3 + contract prose | CONFIRMED | only 2007 NULL |
| C21 | contract | Limitations prose: calendar years, partial 2026, listing lags, Hall relabel, state-only agencies. | R3 + bronze cross-check | CONFIRMED | all claims consistent with bronze |
| C22 | validation | 21 pass / 0 fail / 1 warning (expected 2007 null spike). | validation report | CONFIRMED | passed: true |
| C23 | contract | Quality check `active_within_cumulative_signed` holds in every cell. | R3 + validation | CONFIRMED | check passes |
| C24 | docstring/transform | No other ICE relabel pairs exist in Georgia beyond Hall County. | UNVERIFIABLE | Could only be confirmed by inspecting DDP identity logic; the transform's join conditions filter to one pair, but a relabel not marked `superseded` or with `first_appeared_new < last_appeared` would evade detection. | See Code Findings |
| C25 | docstring/transform | The relabel detection join correctly distinguishes same-day multi-model signings from relabels. | UNVERIFIABLE | The filter conditions appear correct, but proving no false negatives/positives requires DDP ground truth not in bronze. | See Code Findings |

## Code Findings

**Relabel handling (`relabel_successors`).** The function self-joins `agreements` on `[agency_id, signed]`, then keeps only pairs where the original is `superseded`, the model differs, and the new label's `first_appeared` is on or after the old label's `last_appeared`. This correctly narrows the 15 raw same-agency/same-date multi-model cases down to the single Hall County relabel. The successor list is passed to `agreement_years`, where `~pl.col("agreement_id").is_in(relabels)` zeroes out `_signed` for the newer member while leaving `_active` intact. This matches the documented change and my independent recomputation.

**Silent-failure constructs audited:**

- `replace_strict(SUPPORT_TYPE_MAP)` and `replace_strict(MODEL_TOKEN_MAP)` in `recode_agreement_type` have no `default=`, so an unexpected value raises rather than silently miscode. Verified safe.
- `place_counties` uses a left join and raises if row count changes; it also raises if any single-county agreement remains unplaced after the agencies fallback. In this release no fill was needed. Verified safe.
- `_null_unobservable_active` explicitly NULLs 2007 active stock via `pl.when(blind).then(None)`, not a hidden default. Verified safe.
- `qa_against_ice_sheet` uses `strict=False` when parsing the ICE sheet's `SIGNED` column, but the sheet is QA-only and no sheet row reaches gold. Low risk; noted for completeness.
- `agreement_years` builds a cross join of agreements × coverage years. With 147 agreements × 25 years = 3,675 rows before filtering, this is safe and bounded.

**Potential concern (no evidence of occurrence):** The relabel detection relies on DDP's `status == 'superseded'` and the `first_appeared_new >= last_appeared` ordering. If ICE were to relabel an agreement without DDP marking the old row `superseded`, the pair would not be detected and signed counts would be inflated. No such case is visible in bronze, but this is a structural dependency on DDP's identity resolution rather than a verified fact. It is appropriately documented as the method used.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: Completeness of relabel detection
- **Severity if confirmed**: MEDIUM
- **Suspicion**: A future ICE relabel not flagged by DDP as `superseded` (or with overlapping listing windows) would evade `relabel_successors` and inflate `num_agreements_signed`.
- **Evidence available**: The transform finds exactly one pair, consistent with the structure doc and the manifest note. My independent recomputation confirms the counts with this one exclusion.
- **Why uncertain**: Proving absence of additional relabels requires DDP's internal identity logic, not present in bronze.
- **Location**: `relabel_successors()` in `transform.py`
- **If confirmed, suggested fix**: Add a manual relabel registry or cross-check against DDP's `model_history` / `models` agency strings when ambiguous same-day multi-model cases appear.

## Notes

- `schema_hash`: `2dc5d992aadfda3ef2baf62117b67631aebb07fe23939737f10c2dc01f38f2b6` (unchanged by the relabel prose/quality-check edits).
- Validation: passed with one expected warning (`null_rate_spikes` for 2007 active stock).
- The relabel change affects only signed counts for 2008 state and Hall County cells; active counts, schema, and all other years are unchanged, consistent with the user's description.
