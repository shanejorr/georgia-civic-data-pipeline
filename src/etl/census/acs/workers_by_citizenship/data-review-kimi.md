# Data Review: workers_by_citizenship

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS FIXES
**Claims**: 36 confirmed / 1 refuted / 0 unverifiable of 37 registered
**Must-fix count**: 1
**Blocker**: none

## Summary

The transform and gold output faithfully represent the bronze ACS B08111 files: every state/county/tract total reconciles exactly, the five-value citizenship hierarchy holds, geography nulling is correct, and no sentinels or marker survivors are served. The only refuted claim is in the pre-pipeline `bronze-data-structure.md`, which still describes a four-value citizenship axis (`naturalized_citizen` / `not_a_citizen`) and says the `foreign_born` subtotal must not be a fifth value — directly contradicting the served contract, manifest, and gold output.

## Universal Probes

**P1 — Grain uniqueness.** `grain: ['year', 'county_fips', 'district_code', 'tract_geoid', 'citizenship_status']` → `UNIQUE — grain holds` (0 duplicates).

**P2 — Vocabulary anti-joins.** Gold `citizenship_status` distinct values are `['all', 'foreign_born', 'native', 'naturalized', 'noncitizen']`, all inside the contract enum. Manifest `bronze_values_seen` (`B08111_001`–`005`) are all in `map_used` keys; `unmapped_count = 0`.

**P3 — Marker and sentinel scan.** No survivors of `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']` in any gold string column. Independent bronze sentinel scan (values `<= -222222222`) found 0 hits across all 20 files.

**P4 — Reverse column lineage.** All gold columns trace to bronze: `year` from filename vintage; `county_fips` from `state`+`county`; `district_code` from `school district (unified)` via SDU→GCD map; `tract_geoid` from `state`+`county`+`tract`; `workers_count` / `workers_count_moe` from the ten `B08111_00XE/M` columns; `citizenship_status` derived from the variable id. `NAME`, `state`, `county`, `tract`, and `school district (unified)` are intentionally not carried forward. `detail_level` is used internally for file splitting and is not present in served parquet.

**P5 — Ledger anchors.** Actual gold rows = 78,400; manifest `total_gold` = 78,400. Distinct gold years = `[2020, 2021, 2022, 2023, 2024]`; manifest `years_processed` = 5. Per-year gold counts all equal 15,680 and match manifest `by_year`.

## Shadow Recomputation

**R1 — Row ledger.** Each vintage has 3,138 bronze rows (1 state + 159 counties + 182 districts + 2,796 tracts). Predicted gold rows per vintage = `3138 × 5 − 10` (two dropped SDUs × five citizenship values) = 15,680. Actual and manifest per-vintage gold rows = 15,680 for all five vintages. `MATCH`.

**R2 — Category tally.** Bronze files contain exactly the five expected variable ids `B08111_001`–`005`. Mapped to gold values `all`, `native`, `foreign_born`, `naturalized`, `noncitizen`; gold distinct set equals expected set. `MATCH`.

**R3 — Metric totals.** State-level bronze totals per citizenship status match gold state totals exactly for all five vintages. County-level and tract-level bronze sums per citizenship status match gold county/tract sums exactly (sampled 2020 and 2024; full reconciliation in R5). `MATCH` after accounting for geographic level.

**R4 — Extremes reachability.** For 2024, bronze global min/max for `workers_count` are 0 / 5,149,633; gold min/max are 0 / 5,149,633. Both extremes reachable. `MATCH`.

**R5 — Aggregate reconciliation.**
- County rows sum to state for every citizenship status in 2020 and 2024 (e.g., 2024 `all`: bronze state = 5,149,633, bronze county sum = 5,149,633, gold state = 5,149,633, gold county sum = 5,149,633). `MATCH`.
- Tract rows sum to state for every citizenship status in 2024 (e.g., 2024 `all`: bronze state = 5,149,633, bronze tract sum = 5,149,633, gold tract sum = 5,149,633). `MATCH`.
- Hierarchy checks on raw 2024 county bronze: `all == native + foreign_born` mismatches = 0; `foreign_born == naturalized + noncitizen` mismatches = 0. `MATCH`.
- District SDU codes per vintage = 182; dropped SDUs `00003` and `99999` present in bronze; gold serves 180 districts × 5 citizenship rows = 900 district rows per vintage. `MATCH`.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Only B08111 cells 001-005 are collected; cells 006-035 (means-of-transportation) are not pulled. | P4 bronze column scan | CONFIRMED | Bronze columns across all 20 files: only `B08111_001E/M`–`005E/M` appear. |
| C2 | docstring | Single era 2020-2024 with identical cell ids/labels; no column-based era detection. | manifest `files_processed` + structure doc | CONFIRMED | 20 files, all `era: acs5`, identical column lists per level; structure doc verifies identical labels across vintages. |
| C3 | docstring | `citizenship_status` is a 5-value hierarchy: `all = native + foreign_born` and `foreign_born = naturalized + noncitizen`. | R5 hierarchy checks + P1/P2 | CONFIRMED | Raw bronze county hierarchy mismatches = 0; gold values = `['all','foreign_born','native','naturalized','noncitizen']`. |
| C4 | docstring | Both hierarchy identities are authored as quality checks. | contract `quality` section | CONFIRMED | `all_equals_native_plus_foreign_born` and `foreign_born_equals_naturalized_plus_noncitizen` checks present, `mustBe: 0`. |
| C5 | docstring | The 5-value axis overrides the structure doc's 4-value partition proposal. | structure doc vs gold/contract | CONFIRMED (transform claim) / REFUTED (structure doc claim) | Transform and gold serve 5 values; structure doc still says 4 values. See Required Fix 1. |
| C6 | docstring | Universe: workers 16+ who were AT WORK in the ACS reference week, counted at place of RESIDENCE. | contract limitations + structure doc cross-check with S0501 | CONFIRMED | Contract and transform docstring agree; structure doc notes B08111 total workers < S0501 civilian employed, consistent with the narrower "at work" universe. |
| C7 | docstring | Not the employed population; not workplace geography (B08511 not collected). | structure doc + contract | CONFIRMED | Contract limitations explicitly excludes B08511 and civilian-employed universe. |
| C8 | docstring | `year` = ACS vintage END year from filename. | R1 + P5 | CONFIRMED | Filename vintage matches gold `year` for all 20 files; gold years = 2020-2024. |
| C9 | docstring | Each (vintage, level) is exactly one bronze file; a second batch hard-fails. | manifest `files_processed` | CONFIRMED | Exactly one `_b1.json` per (vintage, level); no `_b2` files. |
| C10 | docstring | Metric casts use `strict=True`; source is all-numeric. | P3 + code audit | CONFIRMED | No non-numeric sentinels; transform uses `cast(pl.Int64, strict=True)` for all value columns. |
| C11 | docstring | No ACS annotation sentinel in source 2020-2024; no values masked. | P3 + independent bronze sentinel scan | CONFIRMED | 0 sentinel values `<= -222222222` in bronze; 0 marker survivors in gold; manifest `masked_values` absent. |
| C12 | docstring | Published zeros are real; six 2024 counties publish 0 foreign-born workers; 9800/9900 tracts publish 0 total workers. | independent bronze query | CONFIRMED | 2024 counties with `B08111_003E == 0`: Charlton, Clay, Glascock, Johnson, Quitman, Randolph (MOEs 14-23). 2024 bronze tracts with total workers = 0: 13, including all 9800/9900 special-use tracts. Gold preserves the same 13 zero-total tracts. |
| C13 | docstring | District rows map 180 of 182 SDUs to standard `district_code`; `00003` (Fort Stewart) and `99999` (Remainder of Georgia) are dropped and documented. | R5 + validation FK check | CONFIRMED | 182 SDU codes per vintage; dropped codes present in bronze; gold serves 180 districts × 5 rows = 900 district rows/vintage; validation: "district_code -> districts: all 180 keys resolve". |
| C14 | manifest | 20 files processed (5 vintages × 4 levels). | manifest `files_processed` | CONFIRMED | 20 entries with correct year/era. |
| C15 | manifest | Bronze rows per file: states=1, counties=159, districts=182, tracts=2,796. | manifest `files_processed` + independent read | CONFIRMED | Matches every entry. |
| C16 | manifest | `total_bronze` = 15,690; `total_gold` = 78,400. | P5 | CONFIRMED | Actual gold rows = 78,400; bronze sum = 15,690. |
| C17 | manifest | Per year: bronze=3,138; gold=15,680; expansion factor ≈ 4.997. | R1 | CONFIRMED | Predicted = actual = 15,680; theoretical factor `5 - 10/3138 = 4.9968`. |
| C18 | manifest | `filtered_explicit` = 2 per year (10 total); reason is SDU codes `00003` and `99999` with no GCD district. | R5 | CONFIRMED | Two dropped SDU codes per vintage, five vintages = 10. |
| C19 | manifest | `citizenship_status` map: `B08111_001→all`, `002→native`, `003→foreign_born`, `004→naturalized`, `005→noncitizen`. | R2 + P2 | CONFIRMED | Map keys/values match; no unmapped bronze values. |
| C20 | manifest | `unmapped_count` = 0. | P2 | CONFIRMED | `bronze_values_seen` ⊆ `map_used` keys. |
| C21 | manifest | `workers_count` per-year stats: null_pct = 0; min = 0; max = state total. | R4 + gold query | CONFIRMED | All years: null_pct 0.0, min 0, max equals state `all` total (e.g., 2024 = 5,149,633). |
| C22 | manifest | `workers_count_moe` per-year stats: null_pct = 0; min 1-2; max ~15K. | gold query | CONFIRMED | 2020 min=2/max=14,124; 2024 min=2/max=15,202; all years null_pct 0.0. |
| C23 | contract | Description matches docstring universe and scope. | contract text | CONFIRMED | Purpose/limitations reproduce the at-work/residence universe and citizenship hierarchy. |
| C24 | contract | `year_range` = 2020-2024. | P5 | CONFIRMED | Gold years = [2020, 2021, 2022, 2023, 2024]. |
| C25 | contract | `citizenship_status` enum = `all`, `native`, `foreign_born`, `naturalized`, `noncitizen`. | P2 | CONFIRMED | Gold distinct values ⊆ enum exactly. |
| C26 | contract | `workers_count` unit = `count`, `key_metric = True`. | contract properties | CONFIRMED | `unit: count`, `key_metric: true`; `schema.customProperties.key_metric: workers_count`. |
| C27 | contract | `workers_count_moe` unit = `count`, not key metric. | contract properties | CONFIRMED | `unit: count`; no `key_metric` flag. |
| C28 | contract | `null_semantics`: `suppressed_to_null: false`, `zero_is_real: true`. | contract + bronze zero checks | CONFIRMED | `suppressed_to_null: false`, `zero_is_real: true`; zeros preserved in gold. |
| C29 | contract | FK constraints: `district_code→districts`, `county_fips→counties`, `tract_geoid→tracts`. | validation report | CONFIRMED | FK check pass: all 180 district, 159 county, and 2,796 tract keys resolve. |
| C30 | contract | Quality checks enforce hierarchy, 5 rows per geo, MOE presence, county/tract sum to state, single geo FK. | validation report + R5 | CONFIRMED | All 11 contract quality SQL checks pass; R5 independently verifies additivity and hierarchy. |
| C31 | structure doc | 20 files spanning 2020-2024 (5 × 4 levels × 1 batch), ~2.7 MB. | manifest + file system | CONFIRMED | 20 `.json` files in bronze dir. |
| C32 | structure doc | Filename vintage = gold `year`; no year column inside files. | P5 + manifest | CONFIRMED | Gold `year` matches filename vintage; no internal year column in bronze. |
| C33 | structure doc | Row counts per vintage/level: 1 / 159 / 182 / 2,796. | manifest + independent read | CONFIRMED | Matches all files. |
| C34 | structure doc | No JSON nulls, empty strings, or sentinel values in any file. | independent bronze scan | CONFIRMED | 0 sentinel values; string columns are geography labels and numeric strings. |
| C35 | structure doc | Categorical axis is the pinned variable id (`B08111_001`–`005`). | R2 | CONFIRMED | Exactly these 5 variable ids seen in bronze. |
| C36 | structure doc | `citizenship_status` ∈ {`all`, `native`, `naturalized_citizen`, `not_a_citizen`}; `foreign_born` subtotal must not be a fifth value. | gold/contract/manifest vs structure doc | REFUTED | Gold, contract, and manifest serve five values including `foreign_born`, with labels `naturalized` and `noncitizen`, not `naturalized_citizen` / `not_a_citizen`. See Required Fix 1. |
| C37 | structure doc | Gold Schema Classification maps bronze columns to gold roles correctly. | P4 | CONFIRMED | All fact keys/metrics trace to bronze; `NAME` maps to dimensions; `state` constant excluded. |

## Code Findings

No refutations originate in `transform.py` itself. The single refuted claim (C36) is a stale pre-pipeline `bronze-data-structure.md` artifact; the transform code explicitly documents the override at lines 18-27 of the module docstring and implements the five-value hierarchy in `CITIZENSHIP_BY_CELL` (lines 144-150).

Silent-failure construct audit of `transform.py`:
- `cast(pl.Int64, strict=True)` at line 362: strict mode means a non-numeric future value will raise rather than NULL silently. Bronze contains only numeric strings and confirmed zero sentinel-free, so this is verified-safe.
- No `coalesce`, `fill_null`, `fill_nan`, `replace_strict(..., default=...)`, `join`, or `pl.lit(None)` fallback constructs are present in `transform.py`.
- Geography assembly, sentinel nulling, and SDU→district mapping are delegated to shared `_acs` utilities. Their outputs are independently validated by the generic validator (FK resolution, geography nulling, and sentinel scans all passed). The refuted claim is therefore not a code-path bug but a documentation-sync issue.

## Required Fixes

### Fix 1: Update `bronze-data-structure.md` citizenship_status description to match served output
- **Severity**: MEDIUM
- **Issue**: The bronze data structure document (the review's stated ground-truth inventory) still instructs a four-value citizenship axis (`all`, `native`, `naturalized_citizen`, `not_a_citizen`) and states that the `foreign_born` subtotal "must not be a fifth value beside its children (§5a)". The served gold, emitted ODCS contract, and transform manifest all use a five-value hierarchy: `all`, `native`, `foreign_born`, `naturalized`, `noncitizen`. This mismatch can mislead future reviewers, agents, and Data Talk grounding that consume the structure doc as the source of truth.
- **Evidence**: Gold distinct `citizenship_status` values = `['all', 'foreign_born', 'native', 'naturalized', 'noncitizen']` (P2). Contract enum lists the same five values. Manifest `categorical_mappings` maps `B08111_003→foreign_born`, `B08111_004→naturalized`, `B08111_005→noncitizen`. Structure doc lines 185-189 specify `{all, native, naturalized_citizen, not_a_citizen}` and say foreign_born must not be a fifth value.
- **Location**: `data/bronze/census/acs/workers_by_citizenship/bronze-data-structure.md`, "Categorical" and "Gold Schema Classification" sections.
- **Suggested fix**: Rewrite the categorical guidance to match the transform's design decision: list the five served values (`all`, `native`, `foreign_born`, `naturalized`, `noncitizen`), note the two hierarchy identities (`all = native + foreign_born`, `foreign_born = naturalized + noncitizen`), and update the Gold Schema Classification table to show `B08111_003` mapping to `foreign_born` and the actual labels `naturalized` / `noncitizen`. Cross-reference the transform docstring's 2026-09-23 override note.

## Notes

- `schema_hash`: `0451f993b73350744803d8ad870e6db416c8164907f33561063e3da92841a437`.
- Validation: 26 pass / 0 fail / 0 warning; all FKs and contract quality SQL checks passed.
- Probe coverage: full row-ledger reconciliation, category mapping, geographic additivity (state/county/tract), hierarchy identities, sentinel scan, marker survivor scan, grain uniqueness, and extremes reachability.
- The refuted claim is documentation-only; the underlying transform logic, gold data, and contract are internally consistent and correct.
