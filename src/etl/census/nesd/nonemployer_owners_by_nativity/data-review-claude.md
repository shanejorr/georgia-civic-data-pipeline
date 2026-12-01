# Data Review: nonemployer_owners_by_nativity

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold matches bronze exactly. An independent re-pivot of all 2,025 bronze answer rows reproduces all 356 gold rows × 7 metrics with **0 mismatches**. The transform follows Shane's topic guidance: two side-by-side questions, shares = `OWNNOPD_PCT` ÷ 100, omitted rows → NULL count and NULL share, EJ = EN asserted, `sector` slugs. There are no Required Fixes. v1 parity: **N/A — no v1 baseline** (census domain).

One load-bearing judgment call. The 37 omitted "not U.S.-born" rows and 74 omitted "not a citizen" rows are **not actually withheld as shares**. The Census publishes the complement percent (EH / EL `OWNNOPD_PCT`) on every one of those cells, and complements sum to exactly 100.0 in all 601 complete cells. So the NULL key metric discards a published value. Those NULLs are also the **low tail** of the distribution: in each year, 5 of the omitted counties fall below the lowest published `pct_not_us_born`. A "lowest-share county" answer from gold is therefore wrong.

## Manifest Verification

Preconditions: FRESH (transform mtime 23:58:44 < manifest 23:58:55 < validation 23:59:58); `_validation.json` `passed: true`; `read_loss` absent = 0 events.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `sector` | 19 | 19 (all 19 codes documented in `bronze-data-structure.md`) | 0 | PASS |

`gold_values_produced` (19) equals the contract `enum` for `sector` (19 values) exactly. `unmapped_count` = 0.

**Full map review — `sector` (NAICS2022 → gold).** Every bronze label is the pinned label. `check_codes` hard-fails on any label drift, and `download.check_pins` checks the same pins before saving.

| Bronze `NAICS2022` (label) | Gold | Correct? |
|---|---|---|
| `00` (Total for all sectors) | `all` | Yes — the total (`has_total`, `total_value: all`) |
| `11` (Agriculture, forestry, fishing and hunting) | `naics_11` | Yes (see Judgment Call 2 on scope) |
| `21` (Mining, quarrying, and oil and gas extraction) | `naics_21` | Yes |
| `22` (Utilities) | `naics_22` | Yes |
| `23` (Construction) | `naics_23` | Yes |
| `31-33` (Manufacturing) | `naics_31_33` | Yes — range dash → underscore |
| `42` (Wholesale trade) | `naics_42` | Yes |
| `44-45` (Retail trade) | `naics_44_45` | Yes |
| `48-49` (Transportation and warehousing) | `naics_48_49` | Yes |
| `51` (Information) | `naics_51` | Yes |
| `52` (Finance and insurance) | `naics_52` | Yes |
| `53` (Real estate and rental and leasing) | `naics_53` | Yes |
| `54` (Professional, scientific, and technical services) | `naics_54` | Yes |
| `56` (Administrative and support and waste management …) | `naics_56` | Yes |
| `61` (Educational services) | `naics_61` | Yes |
| `62` (Health care and social assistance) | `naics_62` | Yes |
| `71` (Arts, entertainment, and recreation) | `naics_71` | Yes |
| `72` (Accommodation and food services) | `naics_72` | Yes |
| `81` (Other services (except public administration)) | `naics_81` | Yes |

**Answer-code routing (`ownchar_routing` note).** `OWNCHAR` is consumed by the pivot, so it is not a gold categorical. Every route was verified semantically against the bronze `OWNCHAR_LABEL`:

| Code | Bronze label | Gold column | Correct? |
|---|---|---|---|
| EH | Owner was born in the U.S. | `num_owners_us_born` | Yes |
| EI | Owner was not born in the U.S. | `num_owners_not_us_born` + `pct_not_us_born` | Yes |
| EJ | Total reporting (O11) | `num_owners_reporting` | Yes |
| EL | Owner is a citizen of the U.S. | `num_owners_citizen` | Yes |
| EM | Owner is not a citizen of the U.S. | `num_owners_not_citizen` + `pct_not_citizen` | Yes |
| EN | Total reporting (O12) | asserted = EJ, dropped | Yes (`ej_equals_en`: 356 cells, 0 missing, 0 unequal; independently re-verified: 0) |

**2e Asian/PI conflation:** N/A. There is no `demographic` column and no race buckets (the validator's `demographics` check was skipped).
**2f Mutual exclusivity:** PASS — single convention. The two overlapping questions are served as side-by-side columns, never as one axis. EI + EM is never formed.

**Row-count reconciliation** (the long-to-wide pivot; manifest `pivot_row_accounting`):

| Year | Bronze rows | Gold rows | 6 × gold | Omitted answer rows | = EI omitted + EM omitted |
|---|---|---|---|---|---|
| 2022 | 1,007 (455 + 438 + 57 + 57) | 178 (19 state + 159 county) | 1,068 | 61 | 22 + 39 ✓ |
| 2023 | 1,018 (462 + 442 + 57 + 57) | 178 | 1,068 | 50 | 15 + 35 ✓ |

The per-file counts match the structure doc exactly. The actual parquet total is 356 rows (159 + 19 per year across the 4 files), which equals manifest `total_gold` 356. The "filtered" 829 / 840 is entirely the pivot reduction (`filtered_explicit` = 0). Both expected years are present.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| YEAR (= filename year) | `year` | MAPPED (asserted equal to filename year in `check_codes`) |
| state + county | `county_fips` | MAPPED (NULL on state rows; all 159 keys resolve in the counties dim) |
| — | `district_code`, `tract_geoid` | MAPPED as always-NULL (authored checks enforce it) |
| NAICS2022 | `sector` | MAPPED (the structure doc's proposed `naics_sector`, renamed per the guidance) |
| OWNNOPD @ EJ | `num_owners_reporting` | MAPPED (denominator) |
| OWNNOPD @ EH | `num_owners_us_born` | MAPPED |
| OWNNOPD @ EI | `num_owners_not_us_born` | MAPPED (numerator) |
| OWNNOPD_PCT @ EI | `pct_not_us_born` | MAPPED (key metric) |
| OWNNOPD @ EL | `num_owners_citizen` | MAPPED |
| OWNNOPD @ EM | `num_owners_not_citizen` | MAPPED |
| OWNNOPD_PCT @ EM | `pct_not_citizen` | MAPPED |
| OWNNOPD @ EN | — | CORRECTLY EXCLUDED (equals EJ in all 356 cells) |
| OWNNOPD_PCT @ EJ / EN | — | CORRECTLY EXCLUDED (always 100.0) |
| OWNNOPD_PCT @ EH / EL | — | EXCLUDED — the stated reason ("complements of the two shares") holds on the 319 / 282 complete cells but **not** on the 37 / 74 omitted-answer cells, where the complement is the only published carrier of the share. See Judgment Call 1. |
| QDESC, QDESC_LABEL, OWNCHAR, OWNCHAR_LABEL | — | CORRECTLY EXCLUDED (consumed by the pivot; pin-checked) |
| NAME, NAICS2022_LABEL | — | CORRECTLY EXCLUDED (counties dim / enum description) |
| GEO_ID, OWNER_SEX/ETH/RACE/VET, INDLEVEL | — | CORRECTLY EXCLUDED (redundant or constant; pin-checked `000` / `2`) |

No gold column is fabricated. The rename maps (`COUNT_BY_OWNCHAR`, `PCT_BY_OWNCHAR`) have no typos: the independent re-pivot matched every cell.

**Contract prose fidelity** (contradictions against `bronze-data-structure.md`): **none found.** Checked:
- the year range (2022–2023)
- the withheld counts (22 / 15 not U.S.-born; 39 / 35 not citizen)
- the maximum total among withheld cells (800 / 700 EI; 1,800 / 1,600 EM, recomputed from bronze)
- the rounding bands, the percentage scale, and the EJ = EN claim
- the state-only sectors and "no MOEs"
- the Gwinnett example (82,000 / 154,000 = 0.532 vs 0.533 published)

The Numident claim in `limitations` was verified externally. The NES-D 2023 methodology says "The Census Numident is the primary source for the age, sex, place of birth, and the U.S. citizenship status of the business owners making Decennial and ACS data as the secondary sources." Sector-scope and universe gaps (not contradictions) are in Judgment Call 2.

## Value-Level Spot Checks

**Full-population check (strongest evidence).** All 8 bronze JSON files were re-read with plain `json` and pivoted independently (county_fips = `state`+`county`; share = `OWNNOPD_PCT`/100 at 3 dp). They were full-joined to gold on (year, county_fips, sector): 356 ↔ 356 rows, 0 unmatched on either side, and **0 mismatches** in each of the 7 metric columns (NULL-aware equality). Every `OWNNOPD_PCT` has exactly one decimal, so `/100 .round(3)` is lossless.

Extreme rows first (bronze quoted as file | GEO_ID | NAICS | OWNCHAR | OWNNOPD | OWNNOPD_PCT):

| # | Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| 1 | Global max `num_owners_reporting` / `_us_born` / `_citizen` (GA 2022, `all`) | `absnesdo_2022_states_O11.json` 0400000US13 00: EH 972000 / 78.7; EI 262000 / 21.3; EJ 1234000 / 100.0. `_O12`: EL 1074000 / 87.0; EM 160000 / 13.0; EN 1234000 | 1234000, 972000, 262000, 0.213, 1074000, 160000, 0.13 | 1234000, 972000, 262000, 0.213, 1074000, 160000, 0.13 | MATCH |
| 2 | Global max `num_owners_not_us_born` / `_not_citizen` (GA 2023, `all`) | `absnesdo_2023_states_O11.json` 00: EH 949000 / 77.3; EI 278000 / 22.7; EJ 1228000. `_O12`: EL 1056000 / 86.0; EM 172000 / 14.0; EN 1228000 | 278000, 0.227; 172000, 0.14 | 278000, 0.227; 172000, 0.14 (others 1228000 / 949000 / 1056000) | MATCH |
| 3 | Global max `pct_not_us_born` / `pct_not_citizen` (Gwinnett 13135, 2023) | `absnesdo_2023_counties_O11.json` 0500000US13135: EH 72000 / 46.7; EI 82000 / 53.3; EJ 154000. `_O12`: EL 99500 / 64.7; EM 54500 / 35.3; EN 154000 | 0.533, 0.353 | 154000, 72000, 82000, 0.533, 99500, 54500, 0.353 | MATCH |
| 4 | Global min `num_owners_reporting` / `_us_born` / `_citizen` = 150 (Taliaferro 13265, 2022 + 2023) | 2022 `_O11`: EH 150 / 97.3; EJ 150 (no EI row). `_O12`: EL 150 / 98.0; EN 150 (no EM row). 2023: EH 150 / 97.1; EL 150 / 97.8 | EI and EM omitted → NULL count + share | 150 / 150 / NULL / NULL / 150 / NULL / NULL (both years) | MATCH |
| 5 | Min `num_owners_us_born` tie (GA 2023, `naics_21`) | `absnesdo_2023_states_O11.json` 21: EH 150 / 81.0; EI 40 / 19.0; EJ 200. `_O12`: EL 200 / 87.3; EM 30 / 12.7 | 200, 150, 40, 0.19, 200, 30, 0.127 | 200, 150, 40, 0.19, 200, 30, 0.127 | MATCH |
| 6 | Min `pct_not_us_born` = 0.02 (Jefferson 13163 and Worth 13321, 2022) | 13163: EI 30 / 2.0; EJ 1700; EL 1700 / 99.1; no EM row. 13321: EI 40 / 2.0; EJ 1800; EM 20 / 1.2 | 13163: 0.02, EM NULL. 13321: 0.02, 20, 0.012 | 13163: 30, 0.02, NULL, NULL. 13321: 40, 0.02, 20, 0.012 | MATCH |
| 7 | Min `pct_not_citizen` = 0.009 (Burke 13033, 2022) | `absnesdo_2022_counties_O12.json` 13033: EM 30 / 0.9; EL 2800 / 99.1; EN 2800 | 30, 0.009 | 30, 0.009 (EI 60, 0.021) | MATCH |
| 8 | Min `num_owners_not_us_born` = 20 (Irwin 13155, 2022) | `_O11`: EH 750 / 97.3; EI 20 / 2.7; EJ 800. `_O12`: EL 750 / 98.6; no EM row | 20, 0.027; EM NULL | 800, 750, 20, 0.027, 750, NULL, NULL | MATCH |

Ordinary traces (one or more per year and per level):

| Trace | Bronze | Gold | Verdict |
|---|---|---|---|
| Clarke 13059, 2022, `all` | EH 10000 / 87.0; EI 1500 / 13.0; EJ 11500; EL 10500 / 91.5; EM 950 / 8.5; EN 11500 | 11500, 10000, 1500, 0.13, 10500, 950, 0.085 | MATCH |
| GA 2022 `naics_23` (Construction) | EH 87500 / 68.7; EI 39500 / 31.3; EJ 127000; EL 95500 / 75.2; EM 31500 / 24.8; EN 127000 | 127000, 87500, 39500, 0.313, 95500, 31500, 0.248 | MATCH |
| GA 2023 `naics_31_33` (ranged code) | `31-33`: EH 12500 / 80.8; EI 3000 / 19.2; EJ 15500; EL 13500 / 87.6; EM 1900 / 12.4 | 15500, 12500, 3000, 0.192, 13500, 1900, 0.124 | MATCH |

**4c Sentinel year-attribution:** N/A. Year-bearing literals in `transform.py` are docstrings and the `NAICS2022` column name. `year` comes from the filename and is hard-asserted equal to the in-file `YEAR` (`check_codes`: "YEAR != filename year"). Each parquet file's internal `year` equals its partition (2022 / 2023 verified per file).

**4d Aggregate feasibility (aggregates come from bronze):**
- In both years and for every count column, the state `all` row is ≥ the maximum sector row and ≥ the maximum county row.
- The sector sums and county sums vs the state row are within rounding (manifest `sum_cross_checks`; e.g. 2023 `num_owners_reporting` 1,228,000 vs sector sum 1,228,600 vs county sum 1,226,700).
- There is no impossibly-low parent.
- No answer count exceeds its total: EH, EI, EL, EM > EJ in 0 rows. EM > EI in 0 rows; EL < EH in 0 rows.
- Every EI-omitted cell also omits EM (37 of 37; the reverse does not hold, 37 cells have EM omitted with EI published). This is consistent with the subset logic.

PASS.

**4e Dedup tie-break:** N/A. This is a single era with exactly one file per (year, level, question). Duplicate answer rows hard-fail before the pivot, and dedup is a documented no-op (178 rows per year out).

**4f Suppression semantics:** withholding is by row omission (no markers). Baker 13007 2023: `_O11` has EH 250 / 94.8 and EJ 250 with no EI row; `_O12` has EL 250 / 95.9 and EN 250 with no EM row. Gold: `num_owners_not_us_born` NULL, `pct_not_us_born` NULL, `num_owners_not_citizen` NULL, `pct_not_citizen` NULL, with EH 250 / EL 250 kept. MATCH with the guidance (NULL, not zero, not EJ − EH). But see Judgment Call 1: the 94.8 / 95.9 complements pin the shares at 0.052 / 0.041.

## Validation Cross-Read

- `_validation.json`: **22 pass / 0 fail / 0 warning**. `contract_parquet_schema` (4 files), `contract_quality_sql` (21 checks), `grain_uniqueness`, and `foreign_keys` (159 county keys resolve; district/tract unpopulated) all pass. `null_rate_spikes` passes.
- Contract `schema_hash`: `4adcdda5848f6f78ac72d46aba2b4e60ae89ef1f6e6012d053bea77b48f18c52` (version 1.0.0).
- **§4b masking audit:** there are no `_null_*` helpers and no `masked_values` section. Correct: every bronze count is ≥ 20 and a multiple of its band (independently re-verified: 2,025 counts, 0 rounding-rule violations, 0 zeros), and every percent lies within 0.9–100.0. Derived range checks keep this enforceable.
- **§15b coverage:** PASS. The authored checks cover:
  - both partitions (within rounding)
  - share↔count reconciliation
  - the cross-question subset bound (`pct_not_citizen ≤ pct_not_us_born`)
  - the sector→all and county→state sums (within rounding)
  - count/share co-null
  - the shape (19 state rows + 159 county rows per year)
  - denominator never NULL, and district/tract always NULL

  Optional, not required: "answer ≤ total" on rows where the complement is withheld (for example EH ≤ EJ when EI is NULL) is currently checked only by non-negativity. It holds in the data (0 violations).
- **v1 parity** (verbatim): `entry present: False` / `DIFFERS from v1` / `v1:  None` / `now: 22dc03fe83c45f2a7e95e2d4fb1c5c20e26775302f5f54bdc98b72ddd2a90706`. This means **N/A — no v1 baseline**; the census domain postdates the v1 baseline.

## Cross-Era Consistency

- Single era (`absnesdo`, 2022–2023, one pinned schema). There are no overlap years.
- Cross-year NULL sweep: no FLAG and no INVESTIGATE output. `district_code` and `tract_geoid` are 100% NULL by design; they are in the domain id rules, so the sweep excludes them, and authored checks enforce them.
- Metric NULL counts track the withheld cells exactly: EI 22 / 15; EM 39 / 35; 0 for EJ, EH, and EL.
- Year-over-year continuity: state `all` 2023/2022 ratios range 0.976–1.077 across the 7 metrics. State sector ratios range 0.75–1.47; the extremes are tiny cells such as `naics_21` (200 owners) and `naics_22` (600). County ratios range 0.667–1.667, with the extremes only in 20–60-owner cells where the 10- or 50-owner rounding band dominates. There are no >10x jumps and no reverting ~2x level shifts.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | FLAG (Judgment Call 1) | The EH / EL `OWNNOPD_PCT` is dropped as a "complement". On omitted-answer cells it is the only published share. |
| Era routing | PASS / N/A | Single era; file set completeness per year hard-checked (`list_bronze_files`). |
| Filter logic | PASS | No row filters. The row reduction is the pivot, whose identity (bronze = 6 × cells − omitted) is asserted and noted. |
| Normalization map completeness | PASS | `SECTOR_MAP` covers all 19 pinned codes; `replace_strict` raises on anything else. The OWNCHAR routing is asserted equal to the pins. |
| `strict=False` casts | PASS | None. Both casts are `strict=True` (the source is verified all-numeric). |
| Dedup keys + tie-break | PASS | Duplicate answer rows hard-fail pre-pivot; `assert_no_natural_key_collisions`; dedup removed 0. |
| Year extraction | PASS | Filename year, asserted equal to the in-file `YEAR`. |
| §4b masking (5b) | PASS | No masks are needed or applied. |

## NEEDS_JUDGMENT

### Judgment Call 1: Omitted "not U.S.-born" / "not a citizen" shares are recoverable from the published complement percent
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The guidance NULLs both the count and the share of an omitted EI / EM row, on the premise that the cell is withheld. The count is genuinely unpublished. The **share is not**: the Census publishes the complement answer's percent on every one of these cells, and complements are exact. Dropping EH / EL `OWNNOPD_PCT` as "not_in_gold — complements" therefore discards the only published carrier of the key metric on 37 cells, and of `pct_not_citizen` on 74 cells. Those NULLs are also systematically the **lowest-share counties**, so county rankings, minimums, and maps from gold are biased upward. A Data Talk "which county has the lowest share of foreign-born nonemployer owners in 2023?" would answer Jefferson (0.022). The Census's own figures put Glascock and Miller at 0.010.
- **Evidence available** (executed over all bronze):
  - `EH_PCT + EI_PCT == 100.0` exactly in all 319 complete O11 cells, and `EL_PCT + EM_PCT == 100.0` exactly in all 282 complete O12 cells (max absolute deviation 0.0).
  - Every omitted cell carries its complement row with a percent. For example, Taliaferro 13265 2022: `EH 150 / 97.3`, `EJ 150`, no EI row → share 0.027. Baker 13007 2023: `EH 250 / 94.8` → 0.052; `EL 250 / 95.9` → 0.041. Glascock 13125 2023: `EL 200 / 100.0` → **0.000**, which likely means zero non-citizen owners. That cell is served NULL under `null_meaning` "NOT zero".
  - Omission is a small-cell publication threshold, not complementary suppression. The implied count (complement share × EJ) is ≤ 18.9 (EI) and ≤ 19.5 (EM) in every omitted cell, and ≥ 19.6 / 20.0 in every published cell. No count of 10 is ever published even though 10 is a valid rounded value.
  - Low-tail effect: omitted-cell derived `pct_not_us_born` spans 1.1–3.2% (2022) and 1.0–5.2% (2023), against published county minimums of 2.0% and 2.2%. Five omitted counties per year fall below the published minimum. For `pct_not_citizen`, derived values span 0.3–6.0% and 0.0–4.9% against published minimums of 0.9% and 1.4%; 11 and 17 omitted counties fall below.
- **Why uncertain**: Shane's topic guidance explicitly fixed "omitted EI / EM rows → NULL count **and NULL proportion**". Reversing it is his call. It also changes the co-null quality check and the `null_meaning` prose, and it serves a share with a NULL numerator. That affects the analysis toolkit's count-weighted tests, which would drop those rows, and could raise a Data Explorer edge case.
- **Location**: `pivot_wide()` (`PCT_BY_OWNCHAR`, the dropped EH / EL percent); `QUALITY_CHECKS` `withheld_count_and_share_co_null`; `_withheld_null_meaning()` / `build_limitations()`.
- **If confirmed, suggested fix**: Recommended option A. When EI (EM) is omitted, set `pct_not_us_born` = `(100 − EH_PCT)/100` (`pct_not_citizen` = `(100 − EL_PCT)/100`), keep the count NULL, and record the derived-cell counts on the manifest. Replace the co-null check with "share NULL ⇒ count NULL" plus a check that the derived share × total < ~20 (the publication threshold). Reword `null_meaning` for the counts as "fewer than about 20 owners — below the Census publication threshold; the share is still published", and drop "NOT zero" for the share (Glascock 2023 derives 0.0). Option B: keep the NULLs, but add to `limitations` that the NULL cells are counties with fewer than ~20 such owners, the **lowest** shares (about 0–6%), so county minimums and rankings exclude them.

### Judgment Call 2: Universe caveats missing from served prose (farm exclusion, C-corporation owners, imputation)
- **Severity if confirmed**: LOW
- **Suspicion**: The served prose does not state what the NES / NES-D universe leaves out, so industry and "total reporting" questions can get grounded but misleading answers. Three points:
  - `naics_11` is labelled "Agriculture, forestry, fishing and hunting", and `all` is described as "all sectors". Nonemployer Statistics excludes crop production and animal production (NAICS 111, 112), so `naics_11` is forestry, fishing, and ag-support only and farms are absent from `all`. Georgia `naics_11` 2023 is only 7,300 owners.
  - `limitations` says "Total reporting" = "the owners whose place of birth and citizenship could be determined from administrative records - not every nonemployer owner". Per the NES-D methodology, the real exclusion is owners of **C-corporation** nonemployers, whose owners cannot be identified (about 2% of the universe). Missing characteristics for identified owners are imputed ("available for at least 95 percent of the identified owners … the remaining records are imputed"; 2017 / 2019: "Whenever missing, demographic characteristics are imputed").
- **Evidence available**:
  - census.gov Nonemployer Statistics FAQ: "excludes data for the following industries: Crop Production (NAICS 111); Animal Production and Aquaculture (NAICS 112); … Management of Companies and Enterprises (NAICS 550); … Public Administration (NAICS 92)."
  - NES-D 2023 methodology: "the Census Bureau is unable to assign demographic characteristics to C-corporations … C-corporations constitute only about 2 percent of the nonemployer universe."
  - The bronze doc is silent on all three points, so this is not a contradiction of it.
- **Why uncertain**: This comes from external documentation, not bronze. I could not confirm that NES-D applies the NES industry exclusions verbatim (very likely: it is built on the NES universe, and sector 55 is absent from bronze as the FAQ predicts). I also could not confirm whether "Total reporting" in `absnesdo` is post-imputation.
- **Location**: `build_columns()` (the `sector` description) and `build_limitations()`.
- **If confirmed, suggested fix**: Add one clause to the `sector` description: "`naics_11` and `all` exclude crop and animal production (NAICS 111–112), which Nonemployer Statistics does not cover". In `limitations`, describe "Total reporting" as "owners of nonemployer businesses other than C-corporations (about 2% of nonemployers, whose owners the Census cannot identify)". Soften "could be determined from administrative records" unless the imputation question is settled.

## Notes

- Contract `schema_hash` `4adcdda5848f6f78ac72d46aba2b4e60ae89ef1f6e6012d053bea77b48f18c52`. The current gold SHA-256 (from `compute_gold_sha256`) is `22dc03fe83c45f2a7e95e2d4fb1c5c20e26775302f5f54bdc98b72ddd2a90706`. Validation: 22 / 0 / 0.
- The topic guidance was honored exactly:
  - the two questions are side-by-side count columns, never a categorical, and EI + EM is never formed
  - shares are the published percent ÷ 100
  - omitted rows are NULL (never zero, never EJ − EH)
  - `suppressed_to_null=True`, `zero_is_real=True`, `default_detail="counties"`
  - `sector` uses `all` = `00` with `naics_<code>` slugs, and non-`all` values are state-only (authored check)
  - column names, key metric, numerator, and denominator are as specified
  - there are no exact-partition checks

  The data contradicts only the "NULL proportion" premise (Judgment Call 1).
- Outside this review's write scope, a documentation drift worth fixing: `src/etl/census/CLAUDE.md` "Non-ACS sub_topics" still says NES-D is "not yet built" and that it rounds "to the nearest 500 or 1,000". Bronze shows the magnitude-banded rule (10 / 50 / 100 / 500 / 1,000), and the contract states it correctly.
- This is the first `census/nesd` topic and a new public dataset. At approval, flag Shane for the org-wiki positioning note (coverage change).
