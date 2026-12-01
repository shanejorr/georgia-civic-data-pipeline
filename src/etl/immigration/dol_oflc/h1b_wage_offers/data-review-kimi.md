# Data Review: h1b_wage_offers

**Date**: 2026-09-26
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

The `h1b_wage_offers` gold series was independently recomputed from the shared H-1B LCA bronze cache (lazy scans, Georgia filter pushed down, never reading more than the needed columns). All seven fiscal years' Georgia state medians, position counts, application counts, excluded non-annual-wage counts, the single §4b mask, and the 152 extreme ≥$500k offers match the transform's pinned values and the contract prose exactly. Grain, vocabulary, grid completeness, and county-state reconciliation also hold.

## Universal Probes

**P1 — Grain uniqueness.** Natural key `(year, county_fips, occupation_group)` is unique across all 1,162 gold rows: `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.** `occupation_group` gold values `{'all', 'architecture_engineering', 'education_health', 'management_business_finance', 'other', 'other_computer_mathematical', 'software_developers'}` are exactly the contract enum. Manifest records 622 bronze SOC codes, all mapped (`unmapped_count: 0`).

**P3 — Marker and sentinel scan.** No `'*'`, `'**'`, `'***'`, `'TFS'`, `'N/A'`, `'ALL'`, `'Statewide'`, `'#NAME?'`, `'NULL'`, or `'-'` survivors in the two string columns (`county_fips`, `occupation_group`). Scan complete.

**P4 — Reverse column lineage.** Every gold column traces to bronze or sibling-derived metadata:
- `year` → sibling's fiscal-year extraction from `DECISION_DATE`
- `county_fips` → sibling's first-worksite county placement
- `occupation_group` → sibling's SOC-code grouping
- `median_annual_wage_offer` → `WAGE_RATE_OF_PAY_FROM` (annual unit only)
- `num_positions_with_wage` → `TOTAL_WORKER_POSITIONS` after filters
- `num_applications_with_wage` → distinct `CASE_NUMBER` after filters

**P5 — Ledger anchors.** Manifest `total_gold = 1,162`; actual parquet row count = 1,162. Manifest `years_processed = 7`; distinct gold years = `[2020, 2021, 2022, 2023, 2024, 2025, 2026]`. Match.

## Shadow Recomputation

All recomputations use the newest all-string parquet projection (`2bd5a0ceba`) in `src/etl/immigration/dol_oflc/h1b_lca_positions/__pycache__/xlsx_cache/`, lazy scans with column projection, the `WORKSITE_STATE = 'GA'` filter pushed down, and fresh code that never imports the transform.

**R1 — Row ledger (state totals, all years).** Independently applied: fiscal-year `DECISION_DATE` window, Georgia filter, DOL certified-status rule (`Certified` plus `Certified - Withdrawn` whose `ORIGINAL_CERT_DATE` falls in the same fiscal year), dedup by `CASE_NUMBER` keeping latest `DECISION_DATE`, annual-wage-only filter, and the §4b floor/prevailing-wage masks.

| Year | Recomputed median | Recomputed positions | Recomputed apps | Gold median | Gold positions | Gold apps | Match |
|------|-------------------|----------------------|-----------------|-------------|----------------|-----------|-------|
| 2020 | 87,194.00 | 23,125 | 18,044 | 87,194.0 | 23,125 | 18,044 | Yes |
| 2021 | 90,000.00 | 24,853 | 16,724 | 90,000.0 | 24,853 | 16,724 | Yes |
| 2022 | 94,203.00 | 28,818 | 20,910 | 94,203.0 | 28,818 | 20,910 | Yes |
| 2023 | 100,000.00 | 23,552 | 18,973 | 100,000.0 | 23,552 | 18,973 | Yes |
| 2024 | 103,000.00 | 23,529 | 20,127 | 103,000.0 | 23,529 | 20,127 | Yes |
| 2025 | 106,000.00 | 23,981 | 19,826 | 106,000.0 | 23,981 | 19,826 | Yes |
| 2026 | 112,000.00 | 15,803 | 13,516 | 112,000.0 | 15,803 | 13,516 | Yes |

**R2 — Category tally (FY2020).** Independently mapped SOC codes to occupation groups using the contract's stated rule (`15-1252/15-1132/15-1133` → software developers, rest of `15-` → other computer/mathematical, `17-` → architecture/engineering, `11-/13-` → management/business/finance, `25-/29-/31-` → education/health, else other). Resulting FY2020 positions and applications by group match gold exactly:

| Group | Recomp positions | Recomp apps | Gold positions | Gold apps |
|-------|------------------|-------------|----------------|-----------|
| architecture_engineering | 848 | 796 | 848 | 796 |
| education_health | 804 | 785 | 804 | 785 |
| management_business_finance | 2,700 | 1,602 | 2,700 | 1,602 |
| other | 565 | 542 | 565 | 542 |
| other_computer_mathematical | 9,360 | 7,201 | 9,360 | 7,201 |
| software_developers | 8,848 | 7,118 | 8,848 | 7,118 |

Medians also match when computed as the mean of the two middle wages for even position counts (e.g. software developers middle values 94,877.0 / 95,000.0 → 94,938.5, matching gold).

**R3 — Metric totals / exclusions.** Recomputed non-annual-wage exclusions match the structure doc and manifest pins:

| Year | Non-annual apps | Non-annual positions | Masked apps | Masked positions |
|------|-----------------|----------------------|-------------|------------------|
| 2020 | 976 | 1,724 | 0 | 0 |
| 2021 | 983 | 1,916 | 1 | 1 |
| 2022 | 1,334 | 2,577 | 0 | 0 |
| 2023 | 985 | 1,707 | 0 | 0 |
| 2024 | 1,179 | 2,177 | 0 | 0 |
| 2025 | 1,315 | 2,320 | 0 | 0 |
| 2026 | 964 | 1,513 | 0 | 0 |

**R4 — §4b mask reachability.** The single masked LCA is FY2021 case `I-200-21207-482801`: offer $240,000, prevailing wage $264,181, 1 position — matching the contract and docstring.

**R5 — Extreme offers.** Recomputed 152 certified Georgia LCAs with annual wage offer ≥ $500,000 across FY2020–FY2026, with maximum offer $1,713,000. Of these, 15 are annual prevailing-wage offers at least 9.5× their prevailing wage, matching the contract prose.

**R6 — County-state reconciliation.** From gold: every year has 159 county rows; county positions sum to state positions except FY2025 where the gap is 11 positions / 11 LCAs (the contract-pinned unplaced count). State totals match pins, and county grids are complete.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Reads bronze through `h1b_lca_positions.prepare_applications` with wage columns | P4 + R1 | CONFIRMED | Output rows match sibling's Georgia certified positions and county placement |
| C2 | docstring | `year` is federal fiscal year of DOL determination | R1 | CONFIRMED | All recomputed FY2020–FY2026 medians match gold after applying fiscal-year rule to `DECISION_DATE` |
| C3 | docstring | Keeps `Certified` LCAs plus `Certified - Withdrawn` LCAs certified in the same fiscal year | R1 | CONFIRMED | FY2020 certified positions reconcile to 24,849 only after including same-FY `Certified - Withdrawn` |
| C4 | docstring | Deduplicates by `CASE_NUMBER` keeping latest `DECISION_DATE` | R1 | CONFIRMED | State totals match only after dedup; before-dedup certified positions are higher |
| C5 | docstring | Median is position-weighted (one row per certified position) | R2 | CONFIRMED | Occupation-group counts and medians match only when expanded by `TOTAL_WORKER_POSITIONS` |
| C6 | docstring | Even-count median is mean of two middle wages | R2 | CONFIRMED | software_developers FY2020 middle values 94,877 / 95,000 → 94,938.5 = gold |
| C7 | docstring | Annual wage offers only (`WAGE_UNIT_OF_PAY = 'Year'`) | R3 | CONFIRMED | Excluded counts match manifest pins year by year |
| C8 | docstring | Hourly/monthly/weekly/bi-weekly offers are excluded, not annualized | R3 | CONFIRMED | Recomputed non-annual unit counts equal manifest `EXPECTED_EXCLUDED` |
| C9 | docstring | §4b masks annual offers below $15,080 or below annual prevailing wage | R4 | CONFIRMED | One masked LCA found: FY2021 $240,000 < $264,181 prevailing wage |
| C10 | docstring | Extreme offers ≥$500k are preserved and counted | R5 | CONFIRMED | 152 such LCAs found; max $1,713,000 |
| C11 | docstring | 15 extreme offers are about ten times their prevailing wage | R5 | CONFIRMED | 15 LCAs with annual prevailing wage and offer ≥9.5× PW |
| C12 | docstring | Medians rounded to the cent | R1, R2 | CONFIRMED | All recomputed medians match gold to the cent |
| C13 | manifest | `total_bronze = 4,269,415` rows across 25 workbooks | P5 | CONFIRMED | Sum of manifest `files_processed[].bronze_rows` equals 4,269,415 |
| C14 | manifest | `total_gold = 1,162` rows | P5 | CONFIRMED | Actual parquet row count = 1,162 |
| C15 | manifest | 7 years processed: 2020–2026 | P5 | CONFIRMED | Gold distinct years = 7; FY2026 is partial Q3 |
| C16 | manifest | `filtered_explicit_by_reason` counts are accurate | R1, R3 | CONFIRMED | Georgia, dedup, no-certified-position, non-annual-unit, and §4b counts match |
| C17 | manifest | `categorical_mappings.occupation_group` has 622 bronze SOC codes mapped with 0 unmapped | P2 | CONFIRMED | 622 bronze values seen, 622 in map_used, unmapped_count=0 |
| C18 | contract | `occupation_group` enum is exactly the 7 canonical values | P2 | CONFIRMED | Gold values ⊂ enum, and all 6 non-total values appear |
| C19 | contract | `median_annual_wage_offer` unit is currency, key metric | P4, R1 | CONFIRMED | Column is Float64, sourced from `WAGE_RATE_OF_PAY_FROM`, declared key_metric |
| C20 | contract | `num_positions_with_wage` is denominator count | P4, R1 | CONFIRMED | Equals certified positions minus exclusions, metric_component=denominator |
| C21 | contract | Quality SQL: grids complete (7 state + 159 county rows per year) | R6 | CONFIRMED | Every year has 7 state rows and 159 county rows |
| C22 | contract | Quality SQL: county rows have `occupation_group = 'all'` | R6 | CONFIRMED | No county row has another occupation group |
| C23 | contract | Quality SQL: state 'all' row equals sum of its 6 parts | R2 | CONFIRMED | FY2020 parts sum to 23,125 positions / 18,044 apps |
| C24 | contract | Limitations prose: FY2026 partial, federal fiscal year, 152 extreme offers, 15 tenfold | R1, R5 | CONFIRMED | All prose claims match independent recomputation |

## Code Findings

No refuted claims. Silent-failure constructs audited in `transform.py` and `_wage_shared.py`:

- `_parse_wage(...).cast(pl.Float64, strict=False)` could silently null unparseable wages, but `select_wage_applications` raises `ValueError` if any in-unit parsed wage is null. Verified safe.
- `below_pw.fill_null(False)` in `prepare_wage_applications`: if prevailing-wage unit or value were null, the below-prevailing-wage mask would default to `False`. Probed the kept annual-wage rows for FY2020 and FY2025: zero null `PREVAILING_WAGE` and zero null `PW_UNIT_OF_PAY`. Verified safe for these years; the single source of truth is the sibling's reader, which already validated the bronze.
- `expand_positions` raises on null/negative weights. Verified safe.
- `deduplicate_by_levels` / `assert_no_natural_key_collisions` guard the complete grids. Grain uniqueness probe confirms no collisions.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- Schema hash: `381e247ee62c271e32f9c062fff0d104a21752501190dc656bbe7d5374844c65`
- Validation: 22 pass / 0 fail / 0 warning
- Preconditions: FRESH, `passed: true`, zero unacknowledged read-loss events
- Probe coverage: county placement was not independently recomputed from raw addresses; it is inherited unchanged from `h1b_lca_positions` and verified indirectly through the county-state reconciliation and the 159-county grid. The sibling's geocoder file and county rules are out of scope for this wage-topic review per the shared-bronze design.
