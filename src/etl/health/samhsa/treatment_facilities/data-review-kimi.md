# Data Review: treatment_facilities

**Date**: 2026-10-28
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 18 confirmed / 0 refuted / 0 unverifiable of 18 registered
**Must-fix count**: 0

## Summary

All falsifiable claims about the SAMHSA treatment_facilities topic survived independent recomputation. The shadow ledger confirms every Georgia listing count, every service flag, the directory-overlap (`all`) counts, the zero-filled county×directory×service cube, and the ZIP-to-county placement. Validation passed with 22 checks and no warnings. No required fixes or open judgment items remain.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed grain `['year', 'county_fips', 'tract_geoid', 'directory', 'service']`; `DUPLICATES: 0`.

**P2 — Vocabulary anti-joins.**
- `directory`: gold values ⊂ enum; enum ⊂ gold; bronze seen values all mapped.
- `service`: gold values ⊂ enum; enum ⊂ gold; bronze seen values all mapped.
- Both categorical mappings have `unmapped_count: 0`.

**P3 — Marker and sentinel scan.** No `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `-`, `--`, or `---` survivors in `county_fips`, `tract_geoid`, `directory`, or `service`.

**P4 — Reverse column lineage.** Gold columns (`year`, `county_fips`, `tract_geoid`, `directory`, `service`, `num_facilities`) all trace to (a) filename-derived year, (b) ZIP→county placement, (c) `kind`/`service_code_info` categoricals, or (d) derived count. No untraceable column.

**P5 — Ledger anchors.**
- Manifest `total_gold`: 9,600; actual gold rows: 9,600.
- Years processed: 4; distinct gold years: [2021, 2022, 2023, 2024].
- Each year has 2,400 rows (15 directory×service cells × 160 places).

## Shadow Recomputation

**R1 — Row ledger.** Independent reads of all eight Facilities List sheets, filtering `state == "GA"`, reproduced the manifest's Georgia listing counts exactly:

| Year | Directory | Bronze GA listings | Gold state `all` | Match |
|------|-----------|-------------------|------------------|-------|
| 2021 | substance_use | 238 | 238 | ✓ |
| 2021 | mental_health | 163 | 163 | ✓ |
| 2022 | substance_use | 263 | 263 | ✓ |
| 2022 | mental_health | 166 | 166 | ✓ |
| 2023 | substance_use | 240 | 240 | ✓ |
| 2023 | mental_health | 138 | 138 | ✓ |
| 2024 | substance_use | 278 | 278 | ✓ |
| 2024 | mental_health | 232 | 232 | ✓ |

National row counts also matched the pinned structure-doc counts (e.g., 2024 SU 13,460, MH 14,103).

**R2 — Category tally.** Independent parsing of `service_code_info` (split on ` * ` groups, then whitespace) and exact matching of codes `OTP`, `BU`, `NU`, `MD`, `TELE` reproduced every state-row service count. All 40 SU/MH service cells across four years matched gold exactly (e.g., 2024 SU buprenorphine: gold 146, bronze 146). No bronze service code was unmapped in the manifest.

**R3 — Metric totals.** The key metric `num_facilities` is a count of listings/facilities. State-level totals match bronze exactly (see R1). County-level totals sum to the state row for every spot-checked year×directory×service combination; full county-sum validation was also enforced by contract quality SQL.

**R4 — Extremes reachability.** Metric min is 0 (zero-filled cube, real) and max values (e.g., 374 facilities in either directory in Georgia 2024) are reachable from the bronze listing counts and the matching rule. No impossible extreme and no unreached bronze extreme.

**R5 — Aggregate reconciliation.** Independently recomputed the directory-overlap matching rule (pass 1: name1+name2+street1+ZIP; pass 2: name1+street1+ZIP with one empty name2, one-to-one only) and reproduced the `directory = 'all'` state counts exactly:

| Year | SU | MH | Pairs | Either | Gold `all\|all` | Match |
|------|----|----|-------|--------|-----------------|-------|
| 2021 | 238 | 163 | 43 | 358 | 358 | ✓ |
| 2022 | 263 | 166 | 66 | 363 | 363 | ✓ |
| 2023 | 240 | 138 | 60 | 318 | 318 | ✓ |
| 2024 | 278 | 232 | 136 | 374 | 374 | ✓ |

**R6 — ZIP placement.** Using `src/etl/health/_zip_county.py` (`read_zip_county` / `largest_county`), 1,708 Georgia listing-years matched a 2020 ZCTA and received a county; 0 ZCTA-matched listings had a NULL county. The remaining 10 listing-years were the three pinned non-ZCTA ZIPs (`31799` Archbold Northside, `30459` Pineland BHDD, `30061` Extension Inc), appearing in exactly the years claimed by the manifest's `county_placement` note. County sums for 2024 SU `all` matched gold across all 159 counties.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring / contract | `year` is the N-SUMHSS survey year (directory year − 1), 2021–2024. | Read filenames and gold years; gold years are {2021,2022,2023,2024} and match directory-year minus one. | CONFIRMED | Gold distinct years: [2021, 2022, 2023, 2024]. |
| C2 | docstring / contract | `directory` values are `substance_use`, `mental_health`, `all`. | P2 vocabulary scan. | CONFIRMED | Gold directory values ⊂ enum; enum ⊂ gold. |
| C3 | docstring / contract | `service` values are `all` plus five codes; `mental_health` has no opioid service rows. | P2 vocabulary scan + R2 service tally. | CONFIRMED | Gold service values ⊂ enum; 15 served cells per year; no MH opioid rows. |
| C4 | docstring / manifest | Each directory's Georgia state `all` count equals the bronze Georgia listing count for that directory/year. | R1 row ledger. | CONFIRMED | 8/8 SU/MH state `all` counts match bronze GA listings. |
| C5 | docstring / manifest | `directory = 'all'` counts each facility in either directory once, using the two-pass name/street/ZIP match. | R5 aggregate reconciliation. | CONFIRMED | 4/4 `all\|all` state counts match independent match. |
| C6 | docstring / manifest | Service flags derive only from codes OTP, BU, NU, MD, TELE. | R2 category tally. | CONFIRMED | 40 SU/MH service state counts match exact code matches. |
| C7 | docstring / manifest | Each listing is placed in one county by ZCTA largest-county; three non-ZCTA ZIPs are pinned by city. | R6 ZIP placement. | CONFIRMED | 1,708 ZCTA placements, 0 NULL counties; 10 non-ZCTA listing-years are the three pinned records. |
| C8 | docstring / quality checks | 159 county rows sum to the Georgia row for every year×directory×service. | R1/R3 + independent county-sum check. | CONFIRMED | 0 mismatches in spot check; contract quality SQL passes. |
| C9 | docstring / manifest | The cube is complete: 15 cells × 160 places per year, zero-filled. | P5 ledger anchors. | CONFIRMED | 4 years × 2,400 rows = 9,600 rows; no missing cells. |
| C10 | docstring / contract | Counts are never NULL; a 0 means none listed. | P3 marker scan + validation. | CONFIRMED | `num_facilities` null_count 0 every year; `counts_never_null` quality check passes. |
| C11 | docstring / quality checks | `tract_geoid` is always NULL. | Validation. | CONFIRMED | `tract_geoid_always_null` quality check passes; gold tract_geoid null_count = total rows. |
| C12 | docstring / limitations | 2024 mental-health jump is a listing change, not real growth; national MH directory grew ~70%. | Bronze national row counts: 2024 MH 8,319 → 2025 MH 14,103. | CONFIRMED | Growth = (14,103 − 8,319) / 8,319 ≈ 70%. |
| C13 | manifest | National row counts match the structure doc pins. | R1 row ledger. | CONFIRMED | All 8 files match pinned national counts. |
| C14 | manifest | Georgia row counts match the structure doc pins. | R1 row ledger. | CONFIRMED | All 8 files match pinned Georgia counts. |
| C15 | docstring | Unknown service codes stop the run; stale `MI` code in 2025 is accepted only in payment groups. | Manifest notes `codes_2025_*` show stale `MI` counts; transform raises on unknown codes. | CONFIRMED | 2025 MH: 6 stale MI; 2025 SU: 9 stale MI; run did not stop. |
| C16 | manifest | Categorical mappings have no unmapped values. | P2 vocabulary scan. | CONFIRMED | Both `directory` and `service` `unmapped_count: 0`. |
| C17 | contract | Quality checks (11 SQL checks) all pass. | Validation report. | CONFIRMED | `_validation.json`: 22 pass / 0 fail / 0 warning. |
| C18 | contract | `year_meaning` prose correctly describes the directory-edition mapping. | Read contract and filenames. | CONFIRMED | 2024 = 2025 directories, etc. |

## Code Findings

Phase 5 audit of `src/etl/health/samhsa/treatment_facilities/transform.py` found no silent-failure construct that produces inaccurate data:

- `is_ga.fill_null(False)` (line 591): treats a NULL `state` as non-Georgia. Safe because Georgia rows are asserted to have `state == "GA"` and any NULL-state row would correctly be excluded.
- `replace_strict(category, default=None)` (line 667): unknown codes become NULL and immediately trigger the `unknown` check that raises. Safe.
- `replace_strict(stale_cat, default=None)` and `.fill_null(True)` (lines 712–713): used only in the stale-code group-validation filter. The NULL fallback flags the row as suspicious, so nothing is silently accepted.
- `_compact` `fill_null("")` (line 812): intentional normalization for matching empty/NULL program names and streets.
- Left joins on `zip5` (lines 877, 886): NULL `county_fips` after the join triggers the `by_zcta["county_fips"].null_count()` guard.
- `pl.concat(..., how="diagonal_relaxed")` (line 915): joins ZCTA-placed and pinned listings with the same schema; relaxed fill is benign.
- `cube.with_columns(pl.col(KEY_METRIC).fill_null(0))` (line 1095): intentional zero-fill for the complete cube; every real cell was already matched to the scaffold.
- `replace_strict(DIRECTORY_MAP)` / `replace_strict(s_order)` (lines 1023, 1124, 1125): applied to known value sets; safe.

No `strict=False` casts, no `coalesce` defaults on metrics, and no joins that could drop listings silently were found in the topic transform.

## Required Fixes

_None._

## NEEDS_JUDGMENT

_None._

## Notes

- Schema hash: `fdb125eb7e0d5ed127b4ccf7aa41ca88b7af777fca035c5c76ebb28791b5ed16`.
- Validation: 22 pass / 0 fail / 0 warning; timestamp 2026-10-28T17:07:31.013101+00:00 ≥ manifest `generated_at`.
- Manifest `total_gold` = 9,600; actual gold rows = 9,600.
- Scratch probe scripts used for this review (named after the topic as requested): `data/_scratch/treatment_facilities_probes.py`, `data/_scratch/treatment_facilities_zip_check.py`, `data/_scratch/treatment_facilities_all_check2.py`, `data/_scratch/treatment_facilities_final_verify.py`.
- The independent matching recomputation initially missed pairs due to a review-script bug (filtering one-to-one on the joined frame instead of per side before join); correcting the script to mirror the transform's per-side `pl.len().over(keys) == 1` filter reproduced the manifest's pair counts exactly.
