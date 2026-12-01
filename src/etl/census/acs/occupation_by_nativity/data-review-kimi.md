# Data Review: occupation_by_nativity

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 26 confirmed / 0 refuted / 0 unverifiable of 26 registered
**Must-fix count**: 0

## Summary

The transform's claims survive independent recomputation from bronze. Row counts, category maps, metric totals, and hierarchy identities all match; no sentinel or marker survivors appear; the share-to-proportion scaling and the all-row share=1.0 construction are verified value-by-value. The code audit finds no silent-failure construct whose dangerous input occurs in the 2020-2024 bronze.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key from the contract (`year`, `county_fips`, `district_code`, `tract_geoid`, `citizenship_status`, `occupation`) and grouped gold parquet:

```
grain: ['year', 'county_fips', 'district_code', 'tract_geoid', 'citizenship_status', 'occupation']
DUPLICATES: 0
```

**P2 — Vocabulary anti-joins.** For both `citizenship_status` and `occupation`, gold distinct values are a subset of the contract enum, the contract enum is a subset of gold values (full coverage), and every manifest `bronze_values_seen` value is present in the map's keys:

```
citizenship_status: gold extra vs enum = []
citizenship_status: enum missing from gold = []
occupation: gold extra vs enum = []
occupation: enum missing from gold = []
citizenship_status: bronze values not in map = []
occupation: bronze values not in map = []
```

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns in gold for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', '−', '-']` and separately scanned all raw bronze `S0501_*` metric cells for ACS annotation sentinels (≤ −222,222,222):

```
marker scan complete
ACS annotation sentinel values (<= -222,222,222) across all bronze files: 0
```

**P4 — Reverse column lineage.** Every gold column traces to a documented source:

```
Bronze columns: 62 source columns (NAME + S0501_* + state/county)
Gold columns: ['citizenship_status', 'county_fips', 'district_code', 'num_civilian_employed', 'num_civilian_employed_moe', 'occupation', 'pct_of_civilian_employed', 'pct_of_civilian_employed_moe', 'tract_geoid', 'year']
Untraced gold columns: []
```

`NAME` and bare `state` are intentionally not in gold (structure doc classifies them as dimension/name and not-in-gold); every fact-classified bronze column lands in gold.

**P5 — Ledger anchors.** Manifest totals match actual parquet:

```
actual gold rows: 3540
manifest total_gold: 3540
actual gold years: [2020, 2021, 2022, 2023, 2024]
manifest years_processed: 5
actual by_year / manifest by_year gold: 2020=690, 2021=630, 2022=720, 2023=750, 2024=750
```

## Shadow Recomputation

Recomputation reads the 20 bronze JSON files directly, joins the two request batches on geography, unpivots to long form, drops geographies whose universe count is NULL, maps column ids to `citizenship_status` and row ids to `occupation`, and reproduces the all-row share=100 (bronze scale) / NULL margin. It uses fresh code that never imports `transform.py`.

**R1 — Row ledger.** Recomputed vs. actual gold per year:

```
Recomputed total rows: 3540
Gold total rows: 3540
[{'year': 2020, 'recomputed': 690, 'gold': 690},
 {'year': 2021, 'recomputed': 630, 'gold': 630},
 {'year': 2022, 'recomputed': 720, 'gold': 720},
 {'year': 2023, 'recomputed': 750, 'gold': 750},
 {'year': 2024, 'recomputed': 750, 'gold': 750}]
```

The 3540-row total decomposes as expected: `(counties × 30 rows) + (state × 30 rows)` per vintage, e.g. 2024 = 24 counties × 30 + 30 = 750.

**R2 — Category tally.** Bronze-derived and gold categoricals are identical:

```
Recomputed citizenship_status: ['all', 'foreign_born', 'native', 'naturalized', 'noncitizen']
Gold citizenship_status: ['all', 'foreign_born', 'native', 'naturalized', 'noncitizen']
Recomputed occupation: ['all', 'management_business_science_arts', 'natural_resources_construction_maintenance', 'production_transportation_material_moving', 'sales_office', 'service']
Gold occupation: ['all', 'management_business_science_arts', 'natural_resources_construction_maintenance', 'production_transportation_material_moving', 'sales_office', 'service']
```

**R3 — Metric totals.** Count totals match when accounting for the transform's documented behavior of repeating the universe count on all six occupation rows. Percent totals match when bronze 0–100 values are divided by 100:

```
count totals (recomputed all-row sum × 6 == gold sum):
2020: 17,699,966 × 6 = 106,199,796 == 106,199,796
2021: 17,727,239 × 6 = 106,363,434 == 106,363,434
2022: 18,327,984 × 6 = 109,967,904 == 109,967,904
2023: 18,812,456 × 6 = 112,874,736 == 112,874,736
2024: 19,134,952 × 6 = 114,809,712 == 114,809,712

pct totals (recomputed bronze sum / 100 == gold sum):
2020: 22,999.2 / 100 = 229.992 == 229.992
2021: 20,999.8 / 100 = 209.998 == 209.998
2022: 23,999.6 / 100 = 239.996 == 239.996
2023: 25,001.5 / 100 = 250.015 == 250.015
2024: 24,999.2 / 100 = 249.992 == 249.992
```

**R4 — Extremes reachability.** Bronze global min/max are reachable in gold after the documented scale change:

```
Year 2020: bronze count 1,661 / 4,910,269 → gold 1,661 / 4,910,269
Year 2024: bronze count 1,375 / 5,213,857 → gold 1,375 / 5,213,857
Year 2020: bronze pct 0.6 / 100.0 → gold 0.006 / 1.0
Year 2024: bronze pct 1.8 / 100.0 → gold 0.018 / 1.0
```

**R5 — Aggregate reconciliation.** Hierarchy identities hold exactly on bronze-derived and on gold data:

```
Bronze-derived hierarchy mismatches:
  all != native + foreign_born: 0
  foreign_born != naturalized + noncitizen: 0
Gold hierarchy mismatches:
  all != native + foreign_born: 0
  foreign_born != naturalized + noncitizen: 0
```

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One row per year × geography × citizenship_status × occupation. | P1 grain uniqueness | CONFIRMED | `DUPLICATES: 0` on the six-column natural key. |
| C2 | docstring | State and county grain only; vintages 2020-2024. | P5 ledger + county_fips null pattern | CONFIRMED | Gold years are `[2020, 2021, 2022, 2023, 2024]`; every row has either `county_fips IS NULL` (state) or populated (county). |
| C3 | docstring | Single era; pinned cell ids identical across vintages; no column-based era detection. | manifest `files_processed` + column lists | CONFIRMED | All 20 files have `era: "acs5subject"`; per-batch column lists are identical across vintages. |
| C4 | docstring | SINGLE TOPIC — one event (occupation) with share metric, denominator count, and same-event margins. | measure-family litmus (R3/R5) | CONFIRMED | All metrics derive from the same S0501 cell set; no second headline measure is present. |
| C5 | docstring / standards §16 | Column names are `pct_of_civilian_employed` / `num_civilian_employed` (+ `_moe`), not `*_share`. | P4 reverse lineage + contract read | CONFIRMED | Gold columns match the claimed names; no `_share` suffix present. |
| C6 | docstring / contract | `occupation = 'all'` row has `pct_of_civilian_employed = 1.0` and NULL margin. | direct gold query | CONFIRMED | `all rows: 590; pct != 1.0: 0; pct IS NULL: 0; pct_moe NOT NULL: 0` |
| C7 | docstring / contract | `citizenship_status` is a five-value hierarchy: `all = native + foreign_born` and `foreign_born = naturalized + noncitizen`. | R5 aggregate reconciliation | CONFIRMED | 0 mismatches in both identities on 118 geography groups. |
| C8 | docstring / contract / limitations | Unpublished geographies are dropped, never served as NULL; county coverage is 20-24 per vintage. | R1 row ledger + county coverage query | CONFIRMED | 2020:22, 2021:20, 2022:23, 2023:24, 2024:24 populated counties; no NULL `num_civilian_employed`. |
| C9 | docstring / contract | Occupation percents become 0-1 proportions (÷100, rounded to 4 decimals); never multiplied back into counts. | R3 pct totals + value-level join | CONFIRMED | Bronze sum/100 equals gold sum exactly; value-level join shows 0 pct mismatches after `round( bronze/100 , 4 )`. |
| C10 | docstring / contract / quality | Five occupation shares sum to 1 within 0.003 per year × geography × citizenship_status. | direct gold query | CONFIRMED | 590 groups; `sum outside [0.997, 1.003]: 0`; observed range 0.998–1.001. |
| C11 | docstring | Metric casts use `strict=True`; non-numeric cell is schema drift and hard-fails. | code audit + bronze scan | CONFIRMED | `transform.py:666-667` casts with `strict=True`; scan found 0 non-numeric non-null values in `S0501_*` cells. |
| C12 | docstring | No ACS annotation sentinel appears in source; `_acs.null_sentinels` still runs for future vintages. | P3 sentinel scan | CONFIRMED | 0 sentinel values across all bronze files; gold marker scan found no survivors. |
| C13 | docstring / standards §4b | Impossible values (negative count, share outside [0,1]) are NULLed; none occur in 2020-2024. | contract quality checks + direct range queries | CONFIRMED | `_validation.json` reports all 19 contract quality checks pass; direct query found 0 rows with `num_civilian_employed < 0` or `pct_of_civilian_employed` outside `[0,1]`. |
| C14 | docstring | Dedup tie-break is a documented no-op because one pinned pull yields one row per natural key. | P1 grain uniqueness | CONFIRMED | 0 duplicate grain tuples; collision guard (`assert_no_natural_key_collisions`) therefore had no divergent rows to resolve. |
| C15 | manifest | 20 files processed; per-file `bronze_rows`, `bronze_columns`, and `year` recorded correctly. | manifest read + R1 reconciliation | CONFIRMED | 20 files span 2020-2024 × states/counties × b1/b2; county files report 159 bronze rows, state files 1. |
| C16 | manifest | `total_bronze=1600`, `total_gold=3540`, `total_filtered_explicit=682`, per-year counts as listed. | P5 ledger anchors | CONFIRMED | Actual parquet rows and per-year counts match manifest exactly; 682 unpublished county rows dropped. |
| C17 | manifest | Categorical maps have `unmapped_count=0` for both `citizenship_status` and `occupation`. | P2 vocabulary anti-joins | CONFIRMED | `bronze_values_seen` ⊆ `map_used` keys for both columns. |
| C18 | manifest | `metric_stats` min/max/mean/null counts are accurate. | R3/R4 recomputation | CONFIRMED | Recomputed extremes and totals match manifest values (e.g. 2024 count max 5,213,857, pct max 1.0, pct_moe null count 125 = 1/6 of rows). |
| C19 | contract | Description, limitations, and source/coverage prose are accurate. | cross-check vs structure doc + probes | CONFIRMED | Source URL, year range, county coverage counts, hierarchy wording, and no-differencing warning align with bronze and gold. |
| C20 | contract | `null_semantics`: `zero_is_real=true`, `suppressed_to_null=false`. | marker scan + range checks | CONFIRMED | No suppression markers; published zeros would be preserved; no values were masked to NULL. |
| C21 | contract | Grain is `year, county_fips, district_code, tract_geoid, citizenship_status, occupation`; `key_metric` is `pct_of_civilian_employed`. | P1 + contract read | CONFIRMED | Primary key positions match grain; schema object `key_metric: pct_of_civilian_employed`. |
| C22 | contract | `num_civilian_employed` unit is `count`; `pct_of_civilian_employed` unit is `proportion`. | R4 ranges + contract quality | CONFIRMED | Count min ≥ 0; proportion min ≥ 0, max = 1.0; contract quality checks enforce these bounds. |
| C23 | contract | `year_range` is 2020-2024 with no gaps. | P5 | CONFIRMED | Gold contains exactly those five years; `year_gaps: []` in contract. |
| C24 | contract | Foreign keys resolve: `county_fips` → counties, `district_code`/`tract_geoid` unpopulated. | `_validation.json` FK check | CONFIRMED | `county_fips -> counties: all 25 keys resolve`; `district_code` and `tract_geoid` have no populated keys. |
| C25 | structure doc | `year` comes from filename; filename vintage equals gold `year`. | P5 + filename inspection | CONFIRMED | Files are `acs5subject_{vintage}_...`; gold `year` values are `{2020,…,2024}` matching the filenames. |
| C26 | structure doc | Missingness is JSON `null` only; no sentinel values. | bronze sentinel scan | CONFIRMED | 0 sentinel values; all unpublished cells are `null`. |

## Code Findings

The implementation was read **after** the claim register and probes were finalized.

**Silent-failure constructs audited:**

1. **Batch join (`transform.py:554`):** `wide.join(df, on=geo_cols, how="inner", validate="1:1")`. An inner join could silently drop geographies if batches differed, but the code immediately checks `joined.height != wide.height or joined.height != df.height` and raises `ValueError`. Verified safe.

2. **Strict casts (`transform.py:666-667`):** Count variables use `cast(pl.Int64, strict=True)` and share variables use `cast(pl.Float64, strict=True)`. The bronze scan confirms every `S0501_*` metric cell is numeric or `null`, so `strict=True` will not trip on 2020-2024 data and will correctly hard-fail on a future non-numeric sentinel. Verified safe.

3. **§4b impossible-value mask (`transform.py:717`):** `pl.when(bad).then(None).otherwise(pl.col(col)).alias(col)` for negative counts/margins or shares/share-margins outside `[0,1]`. The mask is recorded on the manifest via `record_masked`. No rows triggered it in 2020-2024. Verified safe.

4. **Universe-row share literals (`transform.py:517-519`):** `pl.lit(1.0)` for the share and `pl.lit(None)` for the margin. These are applied after `drop_unpublished`, so they affect only published geographies. Verified safe.

5. **Drop-unpublished logic (`transform.py:576-599`):** Computes `all_null` and `any_null` across all 60 value variables; raises on a partially-NULL geography and drops fully-NULL geographies. The structure doc's claim of all-or-nothing NULLness is confirmed by this check passing for every (vintage, level) in 2020-2024. Verified safe.

**Cause of any refutation:** None.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `8e84efb0a9c5001855369997371c192add5605ded643f4900e625fd1905faa27` (contract custom property).
- Validation summary: `_validation.json` reports `passed: true`, 22 pass / 0 fail / 0 warning, including all 19 contract quality SQL checks and foreign-key resolution.
- The structure doc proposed a four-value `nativity` partition (`all` / `native` / `naturalized_citizen` / `not_a_citizen`). The transform deliberately overrides this to the five-value `citizenship_status` hierarchy used by sibling nativity topics; the override is documented in the module docstring, recorded on the manifest, and consistent with the contract enum.
- Probe coverage caveat: R3's count-total comparison requires knowing the transform repeats the universe count on all six occupation rows; the recomputation confirms the documented 6× repetition. No other caveats.
