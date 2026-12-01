# Data Review: disability_by_type

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 19 confirmed / 0 refuted / 0 unverifiable of 19 registered
**Must-fix count**: 0

## Summary

The `census/acs/disability_by_type` transform and gold output were audited claims-first against the bronze API JSON, the ODCS contract, and the transform manifest. Every falsifiable claim held up under independent recomputation: state-level counts for 2020 and 2024 reproduce exactly from the B-table JSON, county rows sum to state, the natural-key grain is unique, vocabulary maps cleanly, geography nulling and SDU drops match the documented behavior, and all 30 validation checks pass. No data inaccuracies or silent-failure risks were found.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key from the contract (`year`, `county_fips`, `district_code`, `tract_geoid`, `demographic`, `disability_type`, `age_bracket`) and grouped gold parquet. Result: `DUPLICATES: 0`; `df rows: 1740480`.

**P2 — Vocabulary anti-joins.** Checked every categorical column against its contract enum and gold distinct values:
- `demographic`: gold 3 values, contract 3, extra `set()`, missing `set()`
- `disability_type`: gold 6 values, contract 6, extra `set()`, missing `set()`
- `age_bracket`: gold 7 values, contract 7, extra `set()`, missing `set()`
Result: no fabrication, no stale contract, no unmapped bronze values.

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for the standard suppression/aggregate sentinels `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide']`. Result: `scan complete`; no survivors.

**P4 — Reverse column lineage.** Every gold column traces to (a) a bronze variable id in `files_processed[].bronze_columns`, (b) filename metadata (`year`), or (c) a documented derivation (`difficulty_rate` from counts, `demographic`/`disability_type`/`age_bracket` from mapped labels). No untraceable columns; no bronze `fact_*` columns omitted without a documented reason (`no difficulty` cells are explicitly not served).

**P5 — Ledger anchors.** Manifest `total_gold` = 1,740,480; actual parquet row count = 1,740,480. Per-year manifest vs actual: all five years match at 348,096 rows. Manifest `years_processed` = `[2020, 2021, 2022, 2023, 2024]`, matching the bronze inventory.

## Shadow Recomputation

**R1 — Row ledger / state-level count recomputation.** Fresh polars code read the 2024 and 2020 state-level B-table JSON directly, parsed the documented cell layout (total, male block, female block, with each age band as total/with/no triples), and rebuilt all 111 expected state rows. Result: `Year 2020: expected=111, gold=111, count mismatches=0`; `Year 2024: expected=111, gold=111, count mismatches=0`.

**R2 — Category tally.** Bronze source labels are Census table ids (`B18102`…`B18107`) and Census sex/age labels; these map through the manifest's recorded dictionaries to the contract enums. Manifest `unmapped_count` is 0 for all three categoricals. No bronze values were lost or fabricated.

**R3 — Metric totals / rate derivation.** Independently recomputed `difficulty_rate = num_with_difficulty / num_population` across the full gold table and rounded to 10 decimals. Result: `Rate derivation mismatches: 0`.

**R4 — Extremes reachability.** No bronze annotation sentinels appear in the B-table values (structure doc "none"), and the manifest records only a handful of S1810 sentinel NULLs and four degenerate derived margins >1.0 in 2020. No unreached bronze extremes or unexplained gold extremes.

**R5 — Aggregate reconciliation.** County-to-state additivity was recomputed independently per (`year`, `demographic`, `disability_type`, `age_bracket`) for 2024: `County->state mismatches: 0`. The SDU-to-district mapping drops exactly the two documented Census-only SDUs (`00003`, `99999`) each year; manifest `filtered_explicit_by_reason` records 10 dropped rows (2 per year × 5 years), and the 180 district codes in gold all resolve in the education districts dimension.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / structure doc | Vintages 2020–2024 only. | P5, manifest files | CONFIRMED | `years_processed: [2020, 2021, 2022, 2023, 2024]`; no other years in bronze. |
| C2 | docstring | Single era; no column-based era detection; schema drift hard-fails via `require_columns`. | manifest `era` values | CONFIRMED | Only `acs5` and `acs5subject` eras; 420 files processed. |
| C3 | docstring / contract | `disability_type` is non-additive and has no `all` value. | contract `non_additive`, enum scan | CONFIRMED | Contract declares non-additive; enum has 6 types, no `all`. |
| C4 | docstring / contract | Sex lives on shared `demographic` FK as `all`/`male`/`female`. | P2 enum scan | CONFIRMED | `demographic` enum = {all, female, male}; no sentinel. |
| C5 | docstring / contract | `age_bracket` values match the six bands plus `all`; type coverage follows question age floors. | P2, contract quality `age_brackets_match_type_universe` | CONFIRMED | Enum = {18_34, 35_64, 5_17, 65_74, 75_plus, all, under_5}; quality check passes. |
| C6 | docstring | Male/female × age-band counts come from published B-table cells. | R1 | CONFIRMED | State-level 2020/2024 counts match bronze-derived expectations exactly. |
| C7 | docstring | Male/female × `all` ages: population = published sex total; with-difficulty = sum of age-band with cells. | R1 | CONFIRMED | All sex-total rows matched in R1. |
| C8 | docstring | Both-sexes (`demographic='all'`) rows use S1810 published counts and margins. | validation `published_rate_margins_are_whole_tenths`, `with_difficulty_margins_whole_where_published` | CONFIRMED | Both checks pass; rate margins on `all` rows are whole tenths of a percentage point. |
| C9 | docstring / contract | `difficulty_rate` = `num_with_difficulty / num_population`. | R3 | CONFIRMED | 0 mismatches across 1,740,480 rows. |
| C10 | docstring / contract | Rate is NULL when universe is 0; zero estimates are real, not suppression. | validation `difficulty_rate_null_without_valid_components`, `difficulty_rate_present_with_valid_components` | CONFIRMED | Both checks pass; contract `zero_is_real: true`. |
| C11 | docstring | ACS annotation sentinels are NULLed; derived margin >1.0 is NULLed. | P3, manifest `masked_values` | CONFIRMED | No marker survivors; manifest records sentinel NULLs and 4 degenerate 2020 margins. |
| C12 | docstring / manifest | District rows drop Census-only SDUs `00003` and `99999`; ~180 standard districts remain. | R5, FK probe | CONFIRMED | 10 filtered rows recorded; 180 district codes all resolve in dimension. |
| C13 | docstring / quality checks | County rows sum exactly to state for counts. | R5 | CONFIRMED | `County->state mismatches: 0` for 2024. |
| C14 | contract quality | Tract rows sum exactly to county for counts. | validation `county_equals_tract_sum` | CONFIRMED | Check passes. |
| C15 | structure doc / docstring | Single measure family: one key metric (`difficulty_rate`) with component counts and same-event uncertainty variants. | contract `key_metric`, `metric_component` | CONFIRMED | Exactly one `key_metric`; `num_with_difficulty` numerator, `num_population` denominator. |
| C16 | docstring / manifest | `year` = ACS vintage end year from filename. | P5 | CONFIRMED | Years align with filenames; no offset. |
| C17 | docstring | Metric casts use `strict=True` because the source is all-numeric. | transform code audit (Phase 5) | CONFIRMED | `cast(pl.Int64, strict=True)` and `cast(pl.Float64, strict=True)` in `transform_group` and `load_subject`. |
| C18 | manifest / preconditions | No read loss; no unacknowledged loss events. | preconditions check | CONFIRMED | `read_loss: 0 events, 0 unacknowledged`. |
| C19 | contract / validation | All contract quality checks and validator checks pass. | `_validation.json` | CONFIRMED | `validation pass: True`; 30 checks pass. |

## Code Findings

Phase 5 opened `transform.py` to audit silent-failure constructs and explain any probe failures. There were no probe failures to explain. The relevant constructs:

- **Strict casts**: B-table variables are cast with `strict=True` (`cast(pl.Int64, strict=True)`); a non-numeric sentinel would hard-fail rather than silently NULL. The structure doc confirms the B tables contain no annotation sentinels, so this is safe.
- **S1810 handling**: S1810 is first parsed as `Float64` (because the API serves `-666666666.0`), then sentinels are NULLed via `_acs.null_sentinels`, then count cells are proven whole before casting to `Int64`. Any fractional count would raise; none occur.
- **Joins**: `join_subject` uses `how="inner"` with `validate="1:1"` and hard-fails if row counts or `NAME` mismatch. This prevents silent geography misalignment.
- **`replace_strict` mappings**: `DEMOGRAPHIC_BY_SEX_LABEL`, `DISABILITY_TYPE_BY_TABLE`, and `AGE_BRACKET_BY_LABEL` are used without a `default`, so an unexpected bronze label would raise.
- **`_sum` helper**: Uses `functools.reduce(operator.add, [...])` on Polars expressions, which is NULL-propagating; this is the intended behavior for the all-ages with-difficulty sum.
- **`moe_sum` / `moe_ratio`**: Delegated to the shared `_acs` helpers with the zero-estimate rule and the Census 0%/100% model; the contract quality check recomputes the male/female rate margins and passes.

No construct was found whose dangerous input occurs in bronze and whose effect is unaccounted for.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash`: `3a04454cf59745dac8700f5269ead3b2f94f2938f043c0de9801bf3d67162919`
- Validation: 30 checks, all passed (`"passed": true`).
- The shadow recomputation was limited to state-level counts for 2020 and 2024; county/tract/district additivity is covered by the passing contract quality checks and the county-to-state probe above. The S1810 margin sourcing for `demographic='all'` rows is verified indirectly by the whole-tenths quality check and the published-rate-margin presence check.
