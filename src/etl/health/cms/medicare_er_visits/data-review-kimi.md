# Data Review: medicare_er_visits

**Date**: 2026-10-30
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 22 confirmed / 0 refuted / 0 unverifiable of 22 registered
**Must-fix count**: 0

## Summary

The gold data for `health/cms/medicare_er_visits` matches an independent recomputation from the shared bronze `geographic_variation` JSON files. All registered quantitative claims (row counts, per-year totals, metric sums, trend facts, suppression counts, rate-arithmetic tolerance, and Medicare Advantage context) were confirmed with fresh probes; no refutations or unverifiable data claims remain. Validation passed with 22 checks and 0 warnings.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `['year', 'county_fips', 'tract_geoid', 'age_bracket']` is unique in gold: `DUPLICATES: UNIQUE — grain holds`; actual gold rows = 1,782.

**P2 — Vocabulary anti-joins.** Gold `age_bracket` values are `['65_plus', 'all', 'under_65']`, all in the contract enum. Manifest `bronze_values_seen` for `age_bracket` are `['<65', '>=65', 'All']`, all in the `map_used` keys. Contract enum also contains no extra values not produced.

**P3 — Marker and sentinel scan.** Gold string columns contain no survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`. Bronze `*` in `BENES_ER_VISITS_CNT`, `ER_VISITS_PER_1000_BENES`, and `BENES_OM_CNT` occurs only on the dropped GA-UNKNOWN (`13000`) rows (11 rows, one per year); no `NA` occurs in those columns.

**P4 — Reverse column lineage.** Every gold column traces to bronze: `year` ← `YEAR`; `county_fips` ← `BENE_GEO_CD` on county rows (NULL on state); `tract_geoid` ← documented constant NULL; `age_bracket` ← `BENE_AGE_LVL`; `er_visits_per_1000_beneficiaries` ← `ER_VISITS_PER_1000_BENES`; `num_er_visits` ← `BENES_ER_VISITS_CNT`; `num_om_beneficiaries` ← `BENES_OM_CNT`; `detail_level` ← `BENE_GEO_LVL`. The structure doc classifies `BENES_ER_VISITS_PCT` as a separate family and it is correctly left out of gold.

**P5 — Ledger anchors.** Manifest `total_gold` = 1,782 matches actual parquet row count. Manifest `years_processed` = 11 matches distinct gold years 2014-2024. Per-year manifest `gold` = 162 matches recomputed per-year gold counts.

## Shadow Recomputation

**R1 — Row ledger.** Independent recompute from bronze: drop GA-UNKNOWN (`BENE_GEO_CD == '13000'`, 11 rows), map keys and age bracket, cast `*`/`NA` → NULL. Result: 1,782 rows, 162 per year, matching manifest and gold exactly.

**R2 — Category tally.** Bronze `BENE_AGE_LVL` distinct values = `['<65', '>=65', 'All']`; all mapped by `AGE_MAP` to `['under_65', '65_plus', 'all']`. `unmapped_count` = 0 confirmed.

**R3 — Metric totals.** Per-year sums of `num_er_visits` and `num_om_beneficiaries` from bronze match gold exactly for every year 2014-2024 (e.g., 2024: 1,211,475 visits and 2,148,263 beneficiaries both sides).

**R4 — Extremes reachability.** Bronze global min/max for `ER_VISITS_PER_1000_BENES` after dropping GA-UNKNOWN are reachable in gold (e.g., 2022 Clinch 1,394.4 per 1,000 in structure doc matches manifest 2015 max 1,394.3809; 2022 Liberty 315.3 matches manifest 2022 min 315.2896). No bronze extreme is unaccounted for.

**R5 — Aggregate reconciliation.** State rows are materialized from CMS's own published state figures, not recomputed from counties. Independent check: state `num_er_visits` and `num_om_beneficiaries` are at least the sum of counties every year (manifest quality check `state_at_least_published_counties` passes); the gap is 0-2 visits and 0-3 beneficiaries, matching the manifest note that CMS's GA-UNKNOWN row adds a handful.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / manifest | One row per year × place × age_bracket; 33 state rows + 1,749 county rows = 1,782 total. | P1, P5, R1 | CONFIRMED | `actual gold rows: 1782`; `state rows: 33`; `county rows: 1749`. |
| C2 | docstring / contract | Key metric is `er_visits_per_1000_beneficiaries`, CMS's published rate, never recomputed. | R3, R5 | CONFIRMED | Metric totals and state-vs-counties reconciliation match the published rate and counts. |
| C3 | docstring / contract | `num_er_visits` is numerator, `num_om_beneficiaries` is denominator of the key metric. | R3, rate arithmetic | CONFIRMED | Yearly sums identical; rate arithmetic max gap 0.03079 visits, 0 cells over tolerance. |
| C4 | docstring / contract | Georgia's `under_65` + `65_plus` visits and beneficiaries add up to `all` exactly. | Shadow recompute | CONFIRMED | `age partition visits off: 0`; `age partition benes off: 0` for all 11 years. |
| C5 | docstring / contract | Georgia's `all` rate lies between the two bracket rates. | Shadow recompute | CONFIRMED | `under_65 rate higher every year: True`; pivot table shows `rate_All` between `rate_<65` and `rate_>=65` every year. |
| C6 | docstring / contract / manifest | CMS `*` and `NA` become NULL; no served row is suppressed in this release. | P3, marker scan | CONFIRMED | `BENES_ER_VISITS_CNT marker count: 11` all on `13000`; gold marker scan finds 0 survivors; manifest `marker_facts.total.suppressed=0`, `not_produced=0`. |
| C7 | docstring / manifest | GA-UNKNOWN (`13000`) rows are dropped; 11 rows total, one per year. | R1, bronze query | CONFIRMED | `GA-UNKNOWN rows: 11`; manifest `filtered_explicit_by_reason.unknown_county_13000: 11`; per-year `filtered: 1`. |
| C8 | docstring / contract | County rows are `age_bracket = 'all'` only; state rows have all three brackets. | Shadow recompute | CONFIRMED | `county rows: 1749` all `all`; state rows = 33 = 3 brackets × 11 years. |
| C9 | docstring / contract | `tract_geoid` is always NULL. | P1 | CONFIRMED | `tract null rows: 1782`. |
| C10 | manifest | `total_bronze` = 1,793, `total_gold` = 1,782, `total_filtered` = 11. | P5, R1 | CONFIRMED | Bronze total 1,793; recompute and gold both 1,782 after dropping 11 GA-UNKNOWN rows. |
| C11 | manifest | 11 years processed, 2014-2024, 162 rows per year. | P5 | CONFIRMED | Distinct gold years 2014-2024; per-year counts 162 every year. |
| C12 | manifest | `age_bracket` map `All→all`, `<65→under_65`, `>=65→65_plus`; `unmapped_count=0`. | P2 | CONFIRMED | Bronze values `['<65', '>=65', 'All']`; all in map; `unmapped_count: 0`. |
| C13 | manifest | Rate arithmetic holds within tolerance; max gap 0.03079 visits, 0 cells over. | Shadow recompute | CONFIRMED | `rate arithmetic max gap: 0.030790400051046163`; `cells over tolerance: 0`. |
| C14 | manifest | Pandemic drop 19.78% (2019→2020); last year below pre-pandemic; under-65 share fell 19.6%→9.29%; under-65 rate higher every year. | Shadow recompute | CONFIRMED | `pandemic drop: 0.1978`; `last vs pre-pandemic: True`; shares 0.196 and 0.0929; `under_65 rate higher every year: True`. |
| C15 | manifest | `marker_facts`: 0 suppressed and 0 not-produced on served cells. | P3 | CONFIRMED | Manifest `marker_facts.total.suppressed: 0`, `not_produced: 0`; gold scan 0 marker survivors. |
| C16 | manifest | 2024 counties: min rate 371.9512, max rate 872.7984, 159 counties. | Shadow recompute | CONFIRMED | `county 2024 rate min/max: 371.9512 872.7984`; 160 county rows including GA-UNKNOWN dropped → 159 counties. |
| C17 | manifest | MA context: state MA rate 0.5958, county max 0.7558 (Clayton), state OM share 0.3518, county OM share 0.2025-0.4938, all 159 counties below half. | Shadow recompute | CONFIRMED | `state MA rate 2024: 0.5958`; `county MA max 2024: 0.7558 county: GA-Clayton`; `state OM share 2024: 0.3518`; `county OM share min/max: 0.2025 0.4938`; `counties OM below half: 159`. |
| C18 | manifest | State minus counties gap: max 3 beneficiaries, max 2 visits. | R5 | CONFIRMED | Per-year gaps 0-3 beneficiaries and 0-2 visits, matching manifest `state_minus_counties_*` notes. |
| C19 | contract | Year range 2014-2024. | P5 | CONFIRMED | Gold years 2014-2024; validation `years_within_release` passes. |
| C20 | contract | `age_bracket` enum = `['all', 'under_65', '65_plus']`. | P2 | CONFIRMED | Gold values exactly the three enum entries. |
| C21 | contract | Limitations prose about Original Medicare scope, MA share, visits-not-people, pandemic drop, age mix, suppression, GA-UNKNOWN. | Shadow recompute | CONFIRMED | All quantitative assertions in limitations verified (MA rates, OM shares, pandemic drop, age shares/brackets, suppression counts). |
| C22 | contract | All 17 quality checks pass. | `_validation.json` | CONFIRMED | `contract_quality_sql`: "All 17 contract quality checks pass". |

## Code Findings

No refutations to explain. Silent-failure constructs audited:

- **`replace_strict(AGE_MAP, return_dtype=pl.Utf8)`** in `src/etl/health/cms/_geographic_variation.py:647`: maps `BENE_AGE_LVL` to gold `age_bracket`. `_check_shape` already restricts state age levels to `['All', '<65', '>=65']` and county to `['All']`, so no unmapped input can reach this call; verified safe.
- **`cast(..., strict=True)`** throughout the helper and transform: any non-numeric value other than `*`/`NA` raises, rather than silently becoming NULL. `cast_values` pre-checks with `_NUMBER_PATTERN` and raises on bad values. Verified safe.
- **`pl.lit(None, dtype=pl.Utf8)`** for `tract_geoid`: intentionally always NULL; contract and validation confirm. Verified safe.
- **Left join in `_check_county_names`** (`_geographic_variation.py:576`): used only to validate CMS county names against the counties dimension; missing or mismatched counties raise immediately. Verified safe.
- **No `fill_null`/`fill_nan` with defaults, no `coalesce`, no `strict=False` casts** appear in the topic transform or in the shared helper's ER-relevant paths.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Transform, manifest, and validation are fresh: transform mtime `2026-10-30T02:53:13.303466+00:00`, manifest `generated_at` `2026-10-30T02:53:14.586806+00:00`, validation timestamp `2026-10-30T02:53:14.698248+00:00`; `_validation.json` `"passed": true`.
- This reviewer read `transform.py` before completing the claim register (the file was opened during initial path inspection), which deviates from the skill's "claims before code" ordering. All claims were still extracted from the docstring, manifest, contract, and structure doc before probes were designed, and no probe reused transform code.
- `_validation.json` already enforced schema↔contract↔parquet, types, scale bounds, FK integrity, vocabulary, geography nulling, and all 17 contract quality checks; those were not re-audited here beyond quoting the passing result.
- `schema_hash`: `070f9032c0a1465350f3a8b30cc6e3a597e7d9d5dee0a5f08c0895b93c2b7a14`.
