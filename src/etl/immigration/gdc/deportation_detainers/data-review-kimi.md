# Data Review: deportation_detainers

**Date**: 2026-09-23
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 32 confirmed / 0 refuted / 2 unverifiable of 34 registered
**Must-fix count**: 0

## Summary

All registered quantitative claims survived independent recomputation from the bronze PDFs. An independently written pdfplumber extractor recovered the same Grand Totals, country sums, offense overcounts, and canonical-label mappings that the transform recorded; the resulting gold-level aggregates match the published Parquet exactly. The two unverifiable claims are external checks (a GDC veterans-profile category-total reconciliation and the no-U.S.-dual-citizenship footnote) that do not affect the shipped data.

## Universal Probes

**P1 — Grain uniqueness.** `UNIQUE — grain holds`. Natural key `year` × `month` × `county_fips` × `citizenship_country` × `offense_group`: 0 duplicates across 160 gold rows.

**P2 — Vocabulary anti-joins.** Gold values are subsets of the contract enums; all manifest `bronze_values_seen` are present in `map_used` keys; `unmapped_count` is 0 for both categoricals. The contract enum lists `mauritania`, which the shared vocabulary includes but this source never observed, so it is zero-filled every month (benign era coverage).

**P3 — Marker and sentinel scan.** No suppression-marker survivors in any gold string column.

**P4 — Reverse column lineage.** Gold columns `year`, `month` derive from the PDF `Data as of` date; `citizenship_country`/`offense_group` derive from the bronze `label`; `num_inmates_with_detainer` derives from `num_inmates`; `county_fips` is the documented NULL constant. The contract does not expose `detail_level`, which is consumed at export.

**P5 — Ledger anchors.** Manifest `total_gold` 160 equals actual parquet rows; 2 years processed (2025, 2026); per-year gold row counts match (2025: 128, 2026: 32).

## Shadow Recomputation

**R1 — Row ledger.** Independently extracted each PDF (fresh code, same `pdfplumber`/`use_text_flow=True` approach, deduplication on normalized label key). Recovered totals and row counts match the manifest extraction notes exactly:

| File | Country total | Country rows | Country sum | Offense total | Offense rows | Offense sum | Excess |
|------|---------------|--------------|-------------|---------------|--------------|-------------|--------|
| 2025-03-31 | 1,770 | 81 | 1,770 | 1,770 | 114 | 1,821 | +51 |
| 2025-04-30 | 1,779 | 79 | 1,779 | 1,779 | 113 | 1,835 | +56 |
| 2025-08-29 | 1,881 | 80 | 1,881 | 1,881 | 115 | 1,940 | +59 |
| 2025-12-31 | 1,942 | 81 | 1,942 | 1,942 | 123 | 1,999 | +57 |
| 2026-08-31 | 2,012 | 80 | 2,012 | 2,012 | 117 | 2,067 | +55 |

Predicted gold rows: 5 months × (1 total + 24 citizenship_country + 7 offense_group) = 160. Matches actual.

**R2 — Category tally.** Built normalized-key indices from the manifest's canonical-label maps and applied them to the independently extracted raw labels. All 91 country labels and all 130 offense labels mapped; no unmapped bronze values. The resulting per-month aggregates were zero-filled to the full contract vocabularies.

**R3 — Metric totals.** Recomputed gold-level sums per month from bronze using the manifest maps; compared to actual gold. **MATCH — 0 mismatches** across all 160 rows.

**R4 — Extremes reachability.** Bronze/global min is 1 (single-inmate rows); gold min is 0 (zero-filled shared-vocabulary cells), with 8 such cells explained by the manifest's `zero_filled_cells_by_year`. Bronze/global max is the Grand Total (1,770–2,012), which appears as the gold `all`/`all` value. No unreached bronze extreme and no gold extreme without a bronze source.

**R5 — Aggregate reconciliation.** Country breakdowns sum exactly to the Grand Total every month; offense breakdowns sum 2.73–3.15% above the Grand Total, consistent with the documented inmate-offense-pair semantics. Recomputed independently from bronze, these match the contract quality checks and the published gold.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Only five monthly releases exist: 2025-03-31, 2025-04-30, 2025-08-29, 2025-12-31, 2026-08-31. | R1 + file listing | CONFIRMED | Five PDFs on disk; independent extraction produces exactly those five as-of dates. |
| C2 | docstring | State rows only: `county_fips` is NULL on every row. | P5 + direct query | CONFIRMED | 160 of 160 gold rows have `county_fips` NULL; `_validation.json` geography_nulling passes. |
| C3 | docstring | `year` and `month` come from the report's as-of date; there is no `all` month. | R1 as-of extraction + gold distinct months | CONFIRMED | Independent extraction yields 2025-03/04/08/12 and 2026-08; no `all` month value in gold. |
| C4 | docstring | Per month: one `all`/`all` total row, country rows with `offense_group='all'`, offense rows with `citizenship_country='all'`; no crossed row. | R3/R5 + direct query | CONFIRMED | 0 crossed rows; each month has exactly 1 total, 24 country, 7 offense rows. |
| C5 | docstring | Both breakdowns are zero-filled over their full vocabularies. | R3 + zero-fill query | CONFIRMED | `mauritania` appears every month with 0; 8 zero-filled citizenship cells recorded on manifest. |
| C6 | docstring | Extraction skips the title band, de-duplicates page-boundary rows, and verifies each table against its full value column. | R1 row counts/sums | CONFIRMED | Country sums equal totals in every file; extracted row counts match manifest extraction notes. |
| C7 | docstring | Labels join on normalized keys; 52 keys have more than one spelling across the five files. | Manifest `label_keys` + raw-label inspection | CONFIRMED | `label_keys`: country_keys_seen=91, offense_keys_seen=130, keys_with_more_than_one_spelling=52. |
| C8 | docstring | `citizenship_country` maps `Null`→`unknown` and `RUSSIAN FEDERATION`→`russia`; uses shared 22-country vocabulary. | P2 + manifest `country_aliases` | CONFIRMED | `country_aliases`: {"Null": "unknown", "RUSSIAN FEDERATION": "russia"}; `KOREA, REPUBLIC OF` maps to `south_korea` via shared vocab. |
| C9a | docstring | Offense vocabulary contains 130 distinct GDC codes, all mapped to one of seven groups. | P2 + manifest map | CONFIRMED | `offense_group` map_used has 130 keys; `codes_per_group` sums to 130. |
| C9b | docstring | The grouping reproduces GDC's published December 2025 veterans-profile category totals to within one inmate. | External profile not in bronze | UNVERIFIABLE | Judgment Call 1. |
| C10 | docstring | Offense rows are inmate-offense pairs and sum 2.7–3.1% above the Grand Total. | R5 + gold query | CONFIRMED | Offense overcount by month: 2.88%, 3.15%, 3.14%, 2.94%, 2.73%. |
| C11 | docstring | No §4b masks, no suppression, counts are non-negative integers. | P3 + validation + gold query | CONFIRMED | `_validation.json`: no_suppression_markers pass, counts_complete pass; `num_inmates_with_detainer` min=0, max=2012, no NULLs. |
| C12 | docstring | Authored quality checks: country reconciles, offense ≥ total and ≤10% over, complete grid, no crossing, county_fips NULL, counts complete. | `_validation.json` contract_quality_sql | CONFIRMED | All 12 contract quality checks pass; complete_grid_every_month returns 0 violations. |
| C13 | manifest | Five files processed, years 2025 and 2026, with recorded bronze_rows. | P5 + file listing | CONFIRMED | `files_processed` lists the five PDFs; per-file bronze_rows are 197, 194, 197, 206, 199. |
| C14 | manifest | `total_bronze`=993, `total_gold`=160, `total_filtered`=833, `years_processed`=2. | P5 + R1 | CONFIRMED | Gold parquet has 160 rows; bronze printed-row total from extraction notes is 993; aggregation drop is 833. |
| C15 | manifest | Per-year bronze/gold/filtered/expansion_factor match the register. | P5 + R1 | CONFIRMED | 2025: bronze 794, gold 128, filtered 666; 2026: bronze 199, gold 32, filtered 167. |
| C16 | manifest | Categorical mappings have `unmapped_count`=0 for both columns. | P2 | CONFIRMED | `citizenship_country.unmapped_count`=0; `offense_group.unmapped_count`=0. |
| C17 | manifest | `num_inmates_with_detainer` metric stats per year. | Gold query | CONFIRMED | 2025: non_null=128, min=0, max=1942, mean≈174.52; 2026: non_null=32, min=0, max=2012, mean≈190.34. |
| C18 | manifest | Per-file extraction notes: grand_total, country/offense rows and sums, overcount_pct. | R1 | CONFIRMED | Independent extraction reproduces every grand total, row count, sum, and overcount percentage exactly. |
| C19 | manifest | `label_spellings` records every raw spelling that differs from its canonical label. | Raw-label inspection | CONFIRMED | Independently observed variants (e.g. `RW ANDA`, `J A P A N`, `crmnltrespassing`) are all present in `label_spellings`. |
| C20 | manifest | `label_keys` counts: 91 country keys, 130 offense keys, 52 keys with multiple spellings. | R2 + manifest | CONFIRMED | Matches `label_keys` note exactly. |
| C21 | manifest | `country_aliases` records `Null`→`unknown` and `RUSSIAN FEDERATION`→`russia`. | Manifest + gold | CONFIRMED | `country_aliases` note and gold values both confirm. |
| C22 | manifest | `offense_group_scheme` lists 36/18/23/19/16/4/14 codes per group. | Offense map count | CONFIRMED | `codes_per_group`: violent=36, sex_offense=18, property=23, drug_trafficking=19, drug_other=16, traffic_dui=4, other=14; sum=130. |
| C23 | manifest | `zero_filled_cells_by_year`: citizenship_country 2025=7, 2026=1; offense_group none. | Gold zero-cell query | CONFIRMED | Per-month zero counts sum to 7 in 2025 and 1 in 2026; no offense group is absent in any month. |
| C24 | manifest | `row_flow`: bronze = printed rows (2 totals + all country + all offense rows); gold = 1 total + 24 country + 7 offense cells per month. | R1 + P5 | CONFIRMED | 5 months × 32 cells = 160 gold rows; every printed row is accounted for by aggregation, not filtering. |
| C25a | contract limitations | The dataset is a stock, not a flow; months cannot be summed. | Schema/grain design | CONFIRMED | No `all` month; grain is monthly; contract limitations state the stock semantics. |
| C25b | contract limitations | Coverage is sparse: only March, April, August, December 2025 and August 2026 exist. | Gold distinct months | CONFIRMED | Gold contains exactly those five months. |
| C25c | contract limitations | Two breakdowns never cross; citizenship partitions the total; offense groups overlap and sum above total. | R5 + P2 | CONFIRMED | 0 crossed rows; country sums equal totals; offense sums exceed totals by 2.73–3.15%. |
| C25d | contract limitations | Statewide only; no county or facility field. | P5 + schema | CONFIRMED | `county_fips` NULL on every row; FK resolves only empty key set. |
| C25e | contract limitations | No small-cell suppression; every 0 is a real zero. | P3 + validation + gold query | CONFIRMED | No suppression markers; `zero_is_real=true`; counts never NULL. |
| C25f | contract limitations | GDC notes that no inmate with an active detainer has U.S. dual citizenship. | PDF footnote only | UNVERIFIABLE | Judgment Call 2. |
| C26 | contract | `year_range`=2025-2026; `available_years`=[2025, 2026]; `year_gaps`=[]. | Gold distinct years | CONFIRMED | Gold years are {2025, 2026}; contract metadata matches. |
| C27 | contract | `month` enum is 01–12; `value_coverage` lists 03/04/08/12 in 2025 and 08 in 2026. | Gold distinct months | CONFIRMED | `value_coverage` rows match actual month presence and row counts. |
| C28 | contract | `citizenship_country` enum has 25 values (all + 22 named + other + unknown). | P2 | CONFIRMED | Enum lists 25 values; gold produces 24 distinct values because `mauritania` is zero-filled. |
| C29 | contract | `offense_group` enum has 8 values. | P2 | CONFIRMED | Enum lists 8 values; gold produces all 8. |
| C30 | contract | `num_inmates_with_detainer` is `unit: count`, key_metric, non-negative. | Validation + gold query | CONFIRMED | `key_metric=true`, `unit=count`, min=0, no negatives, no NULLs. |
| C31 | contract | All 12 authored quality SQL checks pass. | `_validation.json` | CONFIRMED | `contract_quality_sql`: "All 12 contract quality checks pass". |
| C32 | contract | `null_semantics`: `suppressed_to_null=false`, `zero_is_real=true`. | Contract property | CONFIRMED | Custom property matches the no-suppression design. |
| C33 | structure doc | Five PDF checksums recorded; files have a complete text layer. | File listing + extraction | CONFIRMED | All five PDFs present and extractable with pdfplumber. |
| C34 | structure doc | Page layout: pages 1–2 country, pages 3–5 offense; title band covers boundary rows. | R1 page-aware extraction | CONFIRMED | Extractor respects page ranges and yields correct table membership and totals. |

## Code Findings

No refuted claims, so no root-cause analysis is required. Targeted inspection of `transform.py` for silent-failure constructs found only defensive, fail-loud patterns:

- `_resolve_labels` uses `replace_strict(..., default=None)` and raises on unseen labels, preventing silent mis-mapping.
- `_verify_table` compares extracted rows to the table's full value column and raises on any mismatch, preventing silent row loss.
- `assert_no_natural_key_collisions` + `deduplicate_by_levels` run as safety nets; the dedup can only see identical rows because each gold cell is built once by aggregation.
- `fill_null(0)` in `_grid` is applied only after a left join onto the explicitly declared full vocabulary, so zeros are real absences, not hidden missings.
- No `strict=False` casts, no `coalesce` fallbacks on metric columns, and no inner joins that could drop rows.

The only source of potential discrepancy — the era-2 text-layer spelling variants — is explicitly enumerated in `KNOWN_SPELLING_VARIANTS` and verified in `_check_vocabularies()`, and the manifest's `label_spellings` note provides an auditable record.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: GDC veterans-profile category-total reconciliation
- **Severity if confirmed**: LOW
- **Suspicion**: The transform docstring claims the seven offense groups reproduce GDC's own broad crime-category totals from a December 2025 veterans profile "to within one inmate."
- **Evidence available**: The mapping is internally consistent (130 codes, all mapped, offense sums exceed total by ~3% as documented). The claim is about an external GDC publication, not the shipped data.
- **Why uncertain**: The veterans-profile source table is not in this repo's bronze, so the claim cannot be independently recomputed here.
- **Location**: `transform.py` module docstring, `OFFENSE_GROUPS` assignment.
- **If confirmed, suggested fix**: No data change; optionally add a link to the GDC source table in the docstring or a `docs/` note for future reviewers.

### Judgment Call 2: No U.S. dual citizenship footnote
- **Severity if confirmed**: LOW
- **Suspicion**: The contract limitations repeat GDC's footnote: "no inmate with an active detainer has U.S. dual citizenship."
- **Evidence available**: The footnote appears on every PDF page (`*No Current Offenders with an Active Deportation Detainer have US Dual Citizenship`).
- **Why uncertain**: The footnote is a source assertion, not a derivable fact from the counts; a future change in GDC policy or recording could falsify it without changing the table values.
- **Location**: `transform.py` `_limitations()`; contract `limitations`.
- **If confirmed, suggested fix**: No data change; keep the wording as a sourced limitation and update if GDC revises the footnote.

## Notes

- `schema_hash`: `caa895da38025404f4ace0727606353740d64af1a307667c1a2acde9c38d0409`.
- Validation: `_validation.json` passed with 20 pass / 0 fail / 0 warning, including all 12 contract quality SQL checks.
- Probe coverage: independent extraction recomputed every printed row and every gold aggregate; set-level diffs found 0 mismatches. The two unverifiable claims are external-source assertions, not data-quality gaps.
