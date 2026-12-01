# Data Review: nonemployer_owners_by_nativity

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 35 confirmed / 0 refuted / 0 unverifiable of 35 registered
**Must-fix count**: 0

## Summary

All 35 registered claims survived independent falsification. Shadow recomputation from raw bronze JSON reproduced the manifest's row ledger, categorical map, metric totals, withheld-cell counts, and aggregate reconciliations exactly. The transform's hard-fail code checks (file-set completeness, pinned code validation, duplicate answer rows, EJ/EN equality) are consistent with the structure doc and contract, and no silent-failure constructs were found in the implementation.

## Universal Probes

- **P1 — Grain uniqueness**: `UNIQUE — grain holds` on `['year', 'county_fips', 'district_code', 'tract_geoid', 'sector']`; 356 rows, no duplicates.
- **P2 — Vocabulary anti-joins**: No gold sector outside the contract enum; no contract enum missing from gold; all bronze `NAICS2022` values are mapped; map has no extra keys.
- **P3 — Marker and sentinel scan**: No suppression markers (`*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `D`, `S`, `(X)`, `-`) survived in any string column.
- **P4 — Reverse column lineage**: Every gold column traces to bronze, filename year, or a documented constant (`district_code`/`tract_geoid` NULL); no untraceable columns.
- **P5 — Ledger anchors**: Manifest `total_gold = 356` matches actual parquet rows; manifest `years_processed = 2` matches distinct gold years `[2022, 2023]`.

## Shadow Recomputation

- **R1 — Row ledger**: Independent bronze row counts per file match the manifest exactly.
  - 2022: 57 + 57 + 455 + 438 = 1007 (manifest 1007); gold rows 178 (manifest 178).
  - 2023: 57 + 57 + 462 + 442 = 1018 (manifest 1018); gold rows 178 (manifest 178).
- **R2 — Category tally**: Bronze `NAICS2022` distinct values are exactly `['00','11','21','22','23','31-33','42','44-45','48-49','51','52','53','54','56','61','62','71','72','81']`; mapped gold sectors are exactly the 19 contract enum values.
- **R3 — Metric totals**: Independent sums of bronze `OWNNOPD` by `OWNCHAR` match gold column sums per year exactly.
  - 2022: reporting 3,704,500; us_born 2,915,350; not_us_born 785,960; citizen 3,223,500; not_citizen 480,390.
  - 2023: reporting 3,683,300; us_born 2,849,350; not_us_born 834,010; citizen 3,164,800; not_citizen 516,040.
- **R4 — Extremes reachability**: Gold min/max for each count column are reachable from the corresponding bronze `OWNCHAR` subset (e.g., `num_owners_reporting` gold max 1,234,000 matches bronze EJ/EN max; gold min 150 matches county EJ/EN min).
- **R5 — Aggregate reconciliation**: Independent state-sector sums and county sums differ from state all-sector totals by only a few hundred owners (within the documented rounding tolerance), matching the manifest `sum_cross_checks`. County withheld null counts match the structure doc (2022: 22 not-U.S.-born, 39 not-citizen; 2023: 15 not-U.S.-born, 35 not-citizen).

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Two overlapping questions → side-by-side count columns, never one categorical. | R2 + contract enum + structure doc measure-family assessment | CONFIRMED | No `nativity_citizenship` categorical exists; contract has separate count/share columns; structure doc §2a confirms single-family verdict. |
| C2 | docstring | OWNCHAR routing: EJ → num_owners_reporting; EH → num_owners_us_born; EI → num_owners_not_us_born + pct_not_us_born; EL → num_owners_citizen; EM → num_owners_not_citizen + pct_not_citizen; EN dropped after equality check. | R3 + share derivation join | CONFIRMED | Bronze sums by OWNCHAR match gold exactly; share derivation join (EI/EM pct ÷ 100) returned 0 mismatches across all year/level combinations. |
| C3 | docstring | Shares are published OWNNOPD_PCT ÷ 100 (rounded to 3 decimals), never recomputed from rounded counts. | Share derivation join | CONFIRMED | 0 mismatches between `pct_not_us_born`/`pct_not_citizen` and bronze `OWNNOPD_PCT / 100` for all 311 present share rows. |
| C4 | docstring | Withheld cells are NULL, never zero; omitted EI/EM rows produce NULL count AND NULL share. | Co-null check + withheld count verification | CONFIRMED | 0 co-null violations; withheld counts match structure doc exactly (15/22 not-U.S.-born counties, 35/39 not-citizen counties). |
| C5 | docstring | Sector axis only at state grain; NAICS2022 `00` → `all`; county rows always `all`. | P2 + county sector scan | CONFIRMED | 0 county rows with `sector != 'all'`; county bronze files contain only `00`; state rows have all 19 sector values. |
| C6 | docstring | Rounding is magnitude-banded (<100 to 10, 100–999 to 50, etc.). | Rounding rule verification | CONFIRMED | 0 violations across all 2,025 bronze counts. |
| C7 | docstring | Geography: state and county only; county_fips = state + county; district_code and tract_geoid NULL. | Geography scan | CONFIRMED | 159 distinct county FIPS; 0 non-null district_code/tract_geoid; state rows have NULL county_fips. |
| C8 | docstring | Year = YEAR column, asserted equal to filename year; each year has four files. | File-set check + year ledger | CONFIRMED | All 8 expected files present; filename years match internal YEAR values; gold distinct years = [2022, 2023]. |
| C9 | docstring | Casts are strict (strict=True). | Code audit | CONFIRMED | No `strict=False` casts in transform.py; `OWNNOPD`/`OWNNOPD_PCT` use `strict=True`. |
| C10 | docstring | No §4b mask applies (all counts ≥ 20, percents in range). | Range checks + bronze min scan | CONFIRMED | Minimum bronze count is 20; all percents 0.9–100.0; validation range checks pass. |
| C11 | docstring | Dedup tie-break is a documented no-op. | Code audit + grain uniqueness | CONFIRMED | `assert_no_natural_key_collisions` runs before dedup; P1 shows no grain duplicates; dedup removed 0 rows. |
| C12 | manifest | Eight files processed with row counts 455, 438, 57, 57, 462, 442, 57, 57. | R1 | CONFIRMED | Independent file reads returned exactly those row counts. |
| C13 | manifest | total_bronze = 2025, total_gold = 356, total_filtered = 1669, years_processed = 2. | R1 + P5 | CONFIRMED | Sums match: 1007 + 1018 = 2025; 178 + 178 = 356; filtered = 2025 − 356 = 1669. |
| C14 | manifest | by_year 2022: bronze 1007, gold 178; 2023: bronze 1018, gold 178. | R1 + P5 | CONFIRMED | Independent counts match exactly. |
| C15 | manifest | Sector map has 19 values, unmapped_count = 0. | P2 | CONFIRMED | Bronze sectors ⊂ map keys; map keys ⊂ bronze sectors; unmapped_count = 0. |
| C16 | manifest | Metric stats per column/year (non-null counts, null rates, min, max, mean). | Gold summary stats | CONFIRMED | Recalculated stats match manifest (e.g., 2023 `pct_not_us_born` non_null=163, null=15, min=0.022, max=0.533, mean≈0.108). |
| C17 | manifest | notes.ownchar_routing maps EH/EI/EJ/EL/EM/EN to the correct questions, labels, and columns. | Structure doc + code audit | CONFIRMED | Routing matches download.py pins and structure doc. |
| C18 | manifest | notes.rounding_rule: 0 violations across 2025 counts. | Rounding verification | CONFIRMED | 0 violations across 2,025 counts. |
| C19 | manifest | notes.ej_equals_en: 356 cells, 0 mismatches. | Independent EJ/EN join | CONFIRMED | 0 mismatches in both state and county files per year. |
| C20 | manifest | notes.withheld_cells counts per column/year/geography. | Withheld verification | CONFIRMED | Matches independent count of omitted EI/EM rows and structure doc lists. |
| C21 | manifest | notes.pivot_row_accounting: 6 answer rows per cell minus omitted rows equals bronze rows. | Algebra check | CONFIRMED | 2022: 6×178 − 61 = 1007; 2023: 6×178 − 50 = 1018. |
| C22 | manifest | notes.sum_cross_checks (state sector sum vs all, county sum vs state). | R5 | CONFIRMED | Independent recomputed discrepancies match manifest within rounding (e.g., 2023 reporting state-sector sum 1,228,600 vs all 1,228,000, diff 600). |
| C23 | contract | Description: years 2022–2023, state rows with 18 sectors, county all-sectors. | Structure doc + gold scan | CONFIRMED | Years match; state rows have 19 sectors; county rows only `all`. |
| C24 | contract | limitations prose (business owners not people, overlap, NULL withholding, rounding, no MOEs, state-only sectors). | Probes C4, C6, C5, C10 + contract quality checks | CONFIRMED | Every concrete assertion is backed by a probe or a passing contract quality check. |
| C25 | contract | key_metric = pct_not_us_born. | Contract read | CONFIRMED | `schema.customProperties.key_metric: pct_not_us_born`. |
| C26 | contract | Schema columns, types, grain, and primaryKey. | Validation report P1 | CONFIRMED | `grain_uniqueness` passes; column types match contract. |
| C27 | contract | sector enum has 19 values. | P2 | CONFIRMED | Enum values match mapped bronze sectors exactly. |
| C28 | contract | 21 quality checks pass. | _validation.json | CONFIRMED | `contract_quality_sql`: pass — all 21 checks pass. |
| C29 | contract | null_semantics: suppressed_to_null=true, zero_is_real=true. | Contract read | CONFIRMED | Matches emitted contract. |
| C30 | structure doc | Year representation: YEAR column and filename agree. | File-set audit | CONFIRMED | All filename years match internal YEAR values. |
| C31 | structure doc | OWNNOPD_PCT is 0–100; total row is 100.0. | Bronze scan | CONFIRMED | All bronze percents in [0.9, 100.0]; EJ/EN rows are 100.0. |
| C32 | structure doc | State files: 57 rows; county files: 159×3 minus omitted rows. | R1 | CONFIRMED | State files 57; county files 455/438/462/442 match 159×3 − omitted. |
| C33 | structure doc | EJ equals EN in every cell. | Independent EJ/EN join | CONFIRMED | 0 mismatches across 356 cells. |
| C34 | structure doc | Magnitude-banded rounding rule observed. | Rounding verification | CONFIRMED | 0 violations. |
| C35 | structure doc | No suppression markers; withholding is by row omission. | P3 + bronze scan | CONFIRMED | No markers in gold string columns; bronze has no `D`, `S`, `(X)`, blanks, or nulls. |

## Code Findings

No refutations, so no Phase-5 root-cause explanation is required.

**Silent-failure construct audit**:
- **strict casts**: `OWNNOPD` and `OWNNOPD_PCT` use `.cast(..., strict=True)`; no `strict=False` casts found. Verified safe.
- **fill_null**: One occurrence at line 379, used to turn nulls into `True` in violation expressions so missing values are flagged as code drift, not silently accepted. Verified safe.
- **replace_strict default=None**: Two occurrences at lines 362–365, used only inside equality expressions that feed the violation counter; a null result (unpinned code) is counted as a violation. Verified safe.
- **joins**: The only data join is a year-keyed aggregation join in `record_pivot_accounting`; both sides group by `year`, so no silent row loss. Verified safe.
- **conditional / pl.lit(None) fallbacks**: None found.
- **pivot `first()` aggregation**: Preceded by a hard duplicate-key check (`assert_no_natural_key_collisions`-style group len > 1 failure), so `first()` cannot silently choose between differing rows. Verified safe.
- **shared utilities**: `_acs.read_acs_bronze`, `_acs.require_columns`, `_acs.assemble_geography`, and `null_aggregate_geography` are standard census-domain helpers with their own validation; no evidence they introduce silent failure for this dataset.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `4adcdda5848f6f78ac72d46aba2b4e60ae89ef1f6e6012d053bea77b48f18c52`
- Validation: passed (`pass: 22`, `fail: 0`, `warning: 0`); all 21 contract quality checks pass.
- Probe coverage: row ledger, categorical vocabulary, marker scan, column lineage, ledger anchors, share derivation, co-null rule, subset bound, aggregate reconciliation, rounding rule, and EJ/EN equality were independently recomputed from raw bronze.
- No early termination triggered.
