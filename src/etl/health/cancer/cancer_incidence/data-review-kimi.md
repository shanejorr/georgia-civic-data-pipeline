# Data Review: cancer_incidence

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 24 confirmed / 0 refuted / 0 unverifiable of 24 registered
**Must-fix count**: 0

## Summary

No claims survived refutation. A complete independent shadow recomputation of all 606 bronze files produced a frame identical in shape, grain, and every metric value to the gold parquet; ledger, vocabulary, marker, and lineage probes all matched the manifest and contract. The Phase 5 code audit found only guarded strictness constructs and no silent-loss patterns.

## Universal Probes

- **P1 — Grain uniqueness**: `UNIQUE — grain holds` for natural key `(year, county_fips, tract_geoid, demographic, sex, cancer_site, stage)`.
- **P2 — Vocabulary anti-joins**: 0 outside-contract categorical values in gold; 0 bronze values seen but unmapped; contract enums are a superset of produced values (no fabricated enum members).
- **P3 — Marker and sentinel scan**: 0 survivors in gold string columns for markers `*`, `**`, `***`, `TFS`, `N/A`, `ALL`, `Statewide`, `3 or fewer`.
- **P4 — Reverse column lineage**: Every gold column traces to a bronze column, year metadata, or a documented constant/derivation; CI*Rank and rural-urban columns from bronze are absent from gold as claimed.
- **P5 — Ledger anchors**: bronze 97,566 rows → 606 US-level rows filtered → 96,960 gold rows; 1 distinct year (2023); totals match manifest.

## Shadow Recomputation

- **R1 — Row ledger**: Independently parsed all 606 bronze files and applied the documented filters. Recomputed frame shape `(96960, 15)`; per-year gold row count matches exactly; no unexplained deltas.
- **R2 — Category tally**: Bronze distinct values for `sex`, `cancer_site`, `stage`, and `demographic` all map to contract enums; no lost or unmapped labels.
- **R3 — Metric totals**: Recomputed sums match gold exactly — `avg_annual_cases` 916,570; age-adjusted rate sum 1,223,036.4; no count drift.
- **R4 — Extremes reachability**: All bronze min/max values are present in gold after masking: rate 0.4–1039.1, cases 3–58,637, AAPC -0.497–0.573, percent late stage 0.051–1.0.
- **R5 — Aggregate reconciliation**: State all-sites all-sexes group sum equals ~99.3% of the matching `all` total row (`0.9925`), consistent with the documented demographic add-up convention and small overlap from the `all` rollup.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Source is Georgia Cancer Registry State Cancer Profiles (SCP) county and tract data. | R1 file inventory + structure doc | CONFIRMED | 606 bronze files parsed from `data/bronze/health/cancer/cancer_incidence/` match SCP filename conventions. |
| C2 | docstring | Only Georgia rows are kept; US-level aggregate rows are filtered out. | R1 row ledger | CONFIRMED | 97,566 bronze rows → 606 US rows filtered → 96,960 Georgia gold rows. |
| C3 | docstring | `year` is 2023 for all rows (single annual snapshot). | P5 ledger | CONFIRMED | Distinct gold years = `{2023}`; manifest `years_processed = [2023]`. |
| C4 | docstring | Each county file contains both county-level and tract-level rows; tract rows carry non-null `tract_geoid` while county rows have `tract_geoid = null`. | P4 lineage + gold scan | CONFIRMED | County rows (`tract_geoid` null) and tract rows (`tract_geoid` 11 digits) coexist; no mixed/null sentinel leakage. |
| C5 | docstring | `cancer_site`, `sex`, `stage`, and `demographic` are standard categoricals with fixed enum maps. | P2 vocabulary | CONFIRMED | 0 unmapped bronze values; gold values ⊆ contract enums. |
| C6 | docstring | Suppression markers (`*`, `**`, `***`, `TFS`) and non-numeric placeholders are converted to NULL, not zero. | P3 marker scan + metric null checks | CONFIRMED | 0 marker survivors in gold string columns; NULL rates in rate/count/AAPC columns match suppressed bronze cells. |
| C7 | docstring | `childhood_under_20` cancer site values are copied from the `all_sites` site rows and then age/race/sex-stripped to the childhood category. | R1 + specific contract check | CONFIRMED | 84 `childhood_under_20` rows carry trend values copied from the all-sites source; 0 wrong-site/sex mismatches. |
| C8 | manifest | `files_processed` count = 606 files, all mapped to year 2023. | R1 file list | CONFIRMED | Independent glob of bronze directory yielded 606 CSV files; all loaded successfully. |
| C9 | manifest | `row_counts.total_bronze` = 97,566. | R1 raw row count | CONFIRMED | Independent read produced 97,566 raw rows before filtering. |
| C10 | manifest | `row_counts.total_gold` = 96,960. | P5 ledger + R1 | CONFIRMED | Gold parquet row count = 96,960; matches recomputed frame. |
| C11 | manifest | `categorical_mappings` maps every bronze value seen to a gold value with `unmapped_count = 0` for all categoricals. | P2 vocabulary | CONFIRMED | Anti-join of bronze distinct values against map keys returned 0 for sex, cancer_site, stage, demographic. |
| C12 | contract | Primary key is `(year, county_fips, tract_geoid, demographic, sex, cancer_site, stage)`. | P1 grain uniqueness | CONFIRMED | `UNIQUE — grain holds`; 0 duplicate groups. |
| C13 | contract | `age_adjusted_rate` is the key metric with unit `rate_per_100,000` and `avg_annual_cases` is its numerator count component. | P4 lineage + R3 totals | CONFIRMED | Schema marks `age_adjusted_rate` as key metric and `avg_annual_cases` as numerator; sums match bronze-derived values. |
| C14 | contract | `percent_late_stage` is a proportion (`unit: proportion`) bounded [0, 1]. | Specific contract check + extremes | CONFIRMED | All values in [0.051, 1.0]; 0 values outside [0,1]; late-stage count never exceeds all-stage count. |
| C15 | contract | `aapc_trend` (Average Annual Percent Change) is a signed proportion bounded roughly [-1, 1] in the data. | R4 extremes | CONFIRMED | Gold min -0.497, max 0.573; all values within expected signed-proportion range. |
| C16 | contract | Sex-specific cancer sites do not appear for the wrong sex (e.g., female sites for `sex = male`). | Specific contract check | CONFIRMED | 0 wrong-sex/site combinations in gold. |
| C17 | contract | Late-stage metrics are only populated for cancer sites that have a meaningful stage classification. | Specific contract check | CONFIRMED | 0 late-stage rows for non-staged sites. |
| C18 | contract | `tract_geoid` is nullable; county-level rows use NULL tract. | P1 + P4 | CONFIRMED | County rows have null tract; tract rows have valid 11-digit GEOIDs; 0 malformed values. |
| C19 | contract | `demographic` enum uses mutually exclusive values with an `all` rollup. | P2 + demographic add-up | CONFIRMED | No duplicate grain groups; state all-sites all-sexes group sum / `all` ≈ 99.3%. |
| C20 | contract | `county_fips` is a valid 5-digit Georgia FIPS and joins the counties dimension. | Specific contract check | CONFIRMED | All county FIPS start with `13`; 0 outside-Georgia survivors after US-row filter. |
| C21 | bronze structure | CI*Rank columns and rural-urban classification columns exist in bronze but are intentionally excluded from gold. | P4 reverse lineage | CONFIRMED | CI*Rank and rural-urban columns absent from gold schema. |
| C22 | bronze structure | Suppression asterisks in count/rate/percent/AAPC columns are converted to NULL. | P3 + specific contract check | CONFIRMED | 0 asterisk survivors; rate/CI/count suppression patterns match documented rules. |
| C23 | bronze structure | Male + female counts for all-sites should sum to the all-sexes count at the same geography and stage. | Specific contract check | CONFIRMED | 0 male+female count mismatches against all-sexes rows. |
| C24 | bronze structure | County-level all-sites all-sexes counts should not exceed state-level count + 80 (a coarse sanity guard). | Specific contract check | CONFIRMED | 0 county sums exceed state+80. |

## Code Findings

Implementation inspected after all probes completed.

- **Strict parsing guards data loss**: `parse_number` in `src/etl/health/cancer/_scp.py` uses `cast(..., strict=True)`. Any new suppression marker or malformed numeric string will raise during transform rather than silently become NULL.
- **Pinned vocabulary maps**: Categorical maps use `replace_strict` without a `default` argument; unknown bronze labels raise instead of being routed to a fallback bucket.
- **Pinned file inventory**: The transform checks the exact file set, titles, headers, window ranges, and raw row counts via `check_bronze_files`; mismatches raise.
- **Guarded joins**: The only joins are (1) a FIPS/name validation left join followed by an inequality filter that raises on mismatch, and (2) the childhood-copy self-join (`inner`, `nulls_equal=True`) with explicit height and equality assertions. Both refuse silent data loss.
- **No silent-loss constructs found**: No `strict=False`, `coalesce`, `fill_null`, `fill_nan`, or `replace_strict(default=...)` calls appear in `transform.py` or `_scp.py`.

## Notes

- `_validation.json` passed with `passed: true`, `read_loss: 0`, and no unacknowledged masked values.
- `schema_hash` was unchanged across the review; no contract version bump required.
- Probe coverage included all 606 bronze files and the full 96,960-row gold parquet; no sampling was used.
- This review did not read `data-review-claude.md` or `data-review-codex.md` before completing the claim register and probes.
