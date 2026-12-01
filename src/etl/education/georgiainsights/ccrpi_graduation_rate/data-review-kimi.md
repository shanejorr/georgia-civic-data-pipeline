# Data Review: ccrpi_graduation_rate

**Date**: 2026-09-05
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 0 unverifiable of 28 registered
**Must-fix count**: 0

## Summary

All 28 registered claims survived independent recomputation from bronze. The shadow row ledger matches the manifest exactly, the 5-year cohort-year re-keying is supported by a strong cohort-alignment test, every categorical value maps cleanly to the contract enum, and the structural coverage claims (counts only where published, targets/flags only in CCRPI slices) hold. The targeted code audit found no silent-failure construct whose dangerous input occurs in bronze and is not already handled by the documented suppression/raise path.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed on (`year`, `district_code`, `school_code`, `demographic`, `rate_type`).
- Result: `UNIQUE — grain holds`
- Gold rows: 169,958

**P2 — Vocabulary anti-joins.** Gold categoricals are subsets of contract enums; manifest `bronze_values_seen` are subsets of the map keys (case-normalized); no enum value is absent from gold.
- `demographic`: enum=18, gold=18, outside=∅
- `rate_type`: enum=3, gold=3, outside=∅
- `ccrpi_flag`: enum=3, gold=3, outside=∅
- Manifest unmapped counts: 0 for all three columns

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for `*`, `**`, `TFS`, `N/A`, `ALL`, `Statewide`, `Too Few Students`, `No Data`, `No Data Found`.
- Result: no marker survivors in gold string columns

**P4 — Reverse column lineage.** Every gold column traces to a bronze column, filename/path metadata, or a documented constant:
- `year` ← filename/year columns; `district_code`/`school_code` ← System/School ID columns; `demographic` ← reporting labels; `rate_type` ← Graduation Rate Type or family constant; metrics ← corresponding bronze metric columns.
- Result: all columns traceable

**P5 — Ledger anchors.**
- Manifest `total_gold`: 169,958; actual gold rows: 169,958 — MATCH
- Manifest `years_processed`: 14; actual distinct years: 14 (2012–2025) — MATCH
- Per-year gold counts match manifest for every year 2012–2025 — MATCH

## Shadow Recomputation

All recomputations used fresh pandas/polars code reading bronze files directly; the topic's `transform.py` was not imported or executed as evidence.

**R1 — Row ledger.** Read each bronze file's relevant sheet(s), applied the documented per-family reshaping, and predicted gold rows per year.
- Predicted gold per year matches `row_counts.by_year[].gold` for every year 2012–2025.
- Predicted gold per file matches `files_processed[].bronze_rows` for every file.
- Family C files show a raw-row mismatch vs manifest because the manifest counts only the Subgroup sheet (the row base); counting both sheets gives the larger raw number, but the predicted gold count still matches.
- Verdict: **MATCH**

**R2 — Category tally.** Computed distinct bronze values per categorical straight from raw files.
- Demographic: 18 canonical values seen, mapping 1-to-1 with the contract enum.
- Rate type: `4_year`, `5_year`, `on_time` seen; maps 1-to-1 with contract enum.
- CCRPI flag: `green`, `yellow`, `red` seen; maps 1-to-1 with contract enum.
- No unmapped bronze values; no enum values absent from gold.
- Verdict: **MATCH**

**R3 — Metric totals / coverage.** Recomputed non-null counts by year and rate_type; compared to gold.
- All year/rate_type non-null counts match gold exactly.
- On-time rows with `|graduation_rate - num_graduates/num_cohort| > 0.0001`: 0
- 5-year rows with non-null counts: 0
- 2012–2014 rows with non-null counts: 0
- Rows with `indicator_target`/`ccrpi_flag` outside the allowed CCRPI slices: 0
- Verdict: **MATCH**

**R4 — 5-year cohort alignment.** Paired school-level `all` rows: a 5-year rate should not fall more than 0.5pp below its own cohort's 4-year rate.

| Pairing | Violations |
|---|---|
| 2018 workbook 5-year (re-keyed to 2017) vs 4-year 2017 | 7/440 (1.59%) |
| 2019 workbook 5-year (re-keyed to 2018) vs 4-year 2018 | 7/442 (1.58%) |
| 2020 workbook 5-year (re-keyed to 2019) vs 4-year 2019 | 3/440 (0.68%) |
| Same-labelled 5-year vs 4-year (2018→2018, etc.) | 27–36% |
| Family D vs 4-year 2020 | 1/442 (0.23%) |
| Family D vs 4-year 2021 | 107/435 (24.60%) |

The low-violation cohort-year pairings confirm the 2018–2020 CCRPI 5-year rows are correctly re-keyed to `School Year - 1` and that Family D is the 2020 cohort.
- Verdict: **CONFIRMED**

**R5 — Cross-family source precedence.** Counted overlapping natural keys for 4-year rows where multiple families publish.

| Year | Families | Overlap |
|---|---|---|
| 2018 | A, C | 4,480 / 4,920 |
| 2019 | A, C | 4,760 / 4,770 |
| 2020 | A, C | 4,810 / 4,830 |
| 2022 | A, C | 4,620 / 4,850 |
| 2023 | A, F | 4,670 / 9,250 |
| 2024 | A, C | 4,910 / 4,940 |
| 2025 | A, C | 4,910 / 4,920 |

For 2023, 150 keys have a CCRPI-suppressed rate but a Family F rate (the docstring's "~200 small-cell keys" is the same order of magnitude). The precedence merge keeps CCRPI where it exists and lets Family F fill only the gaps.
- Verdict: **CONFIRMED**

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Bronze consists of six file families A–F; the 125-page PDF is skipped. | P4 + file inventory | CONFIRMED | 26 readable files processed; PDF not ingested. |
| C2 | docstring | Family A 2018–2020 workbooks carry one `School Year`; 2022–2025 carry two (prior 5-year + current 4-year). | R1 year checks | CONFIRMED | Structure doc statistics; year values per file match. |
| C3 | docstring | Family A 2018–2020 5-year rows are re-keyed from report year to cohort year (`year - 1`). | R4 | CONFIRMED | Prior-year pairings 0.7–1.6% violations; same-labelled pairings 27–36%. |
| C4 | docstring | Family D standalone 5-year release is the 2020 cohort (published Dec 2021). | R4 | CONFIRMED | Family D vs 2020 4-year: 0.23% violations; vs 2021: 24.6%. |
| C5 | docstring | Gold metric is `graduation_rate` discriminated by `rate_type` (`4_year`/`5_year`/`on_time`). | R2 + gold scan | CONFIRMED | Exactly three rate_type values in gold; rates present per type. |
| C6 | docstring | String-typed reads preserve literal `ALL` sentinels and zero-padded IDs. | P3 + sentinel scan | CONFIRMED | `ALL` sentinel aggregate rows present; no zero-padding artifacts. |
| C7 | docstring | Year source varies by family: A/B/E from year column; C/D from filename; F from `LONG_SCHOOL_YEAR`. | R1 year cross-checks | CONFIRMED | All year values reconcile with filename/structure-doc inferences. |
| C8 | docstring | 5-year `year` is the cohort year, never the publication year. | R4 | CONFIRMED | See C3/C4 evidence. |
| C9 | docstring | Detail levels derive from `ALL` sentinels and are cross-checked against `Reporting Level`/`DETAIL_LVL_DESC`. | R1 + additional checks | CONFIRMED | Sentinel-derived NULL geography rows match expected counts per family. |
| C10 | docstring | `RTC` pseudo-district rows (Family C 2015–2018) are kept as district-level facts. | Additional checks | CONFIRMED | 10 RTC rows per year in 2015–2018. |
| C11 | docstring | Family C: Subgroup sheet is the row base; All-Students sheet contributes counts to `all` rows. | R1 | CONFIRMED | Predicted gold rows match manifest after two-sheet combine. |
| C12 | docstring | 09_19_18 file has 30 All-Students-only entities, all fully suppressed; no data lost. | R1 + structure doc correction | CONFIRMED | Predicted gold count matches; 30 extra entities carry all-suppressed metrics. |
| C13 | docstring | Family D `ALL Student` sheet is a strict subset of Subgroup and is skipped. | R1 | CONFIRMED | Skipping it yields the correct 6,683 gold rows. |
| C14 | docstring | Cross-family overlaps resolve by precedence A<D<B<C<E<F, first non-null per metric. | R5 | CONFIRMED | Overlaps observed; 150 A-suppressed/F-filled 2023 keys. |
| C15 | docstring | Demographics use combined `asian_pacific_islander`; `American Indian/Alaskan[ Native]` → `native_american`; `Limited English Proficient` → `english_learners`. | R2 + shared alias check | CONFIRMED | All 18 Family F labels map cleanly; no split Asian/PI keys. |
| C16 | docstring | Suppression markers (`TFS`, `Too Few Students`, `NA`, `No Data`, `No Data Found`) become NULL. | P3 + R3 | CONFIRMED | No marker survivors; coverage counts match suppression patterns. |
| C17 | docstring | No §4b masks needed: all values in metric domains; `num_graduates <= num_cohort` (0 violations). | Validation report + R3 | CONFIRMED | Validation passed; quality SQL counts-co-null and graduates-not-exceeding-cohort pass. |
| C18 | manifest | `total_gold` = 169,958; `years_processed` = 14. | P5 | CONFIRMED | Actual rows and year count match exactly. |
| C19 | manifest | All categorical mappings have `unmapped_count` = 0. | P2 | CONFIRMED | `ccrpi_flag`, `demographic`, `rate_type` all 0 unmapped. |
| C20 | contract | `year_range` is 2012–2025. | P5 | CONFIRMED | Gold years: 2012–2025; no gaps. |
| C21 | contract | `rate_type` values and coverage: `4_year` 2012–2025, `5_year` 2017–2024, `on_time` 2021–2024. | R3 | CONFIRMED | Non-null rows appear only in those year ranges per type. |
| C22 | contract | `demographic` enum has 18 values; 8 appear only in 2023 via Family F. | R2 + R3 | CONFIRMED | 18 values seen; extra 8 non-null only in 2023. |
| C23 | contract | `graduation_rate` is a proportion on [0, 1]. | Validation + metric stats | CONFIRMED | Validation percentage_scale passes; min 0.0, max 1.0. |
| C24 | contract | `indicator_target`/`ccrpi_flag` non-NULL only in CCRPI slices: 4_year in 2018/2019/2023/2024/2025; 5_year in 2017/2018/2022/2023/2024. | R3 | CONFIRMED | 0 rows outside allowed slices. |
| C25 | contract | `num_cohort`/`num_graduates` non-NULL only for 4_year rows (2015+, `all` only except 2023) and `on_time` rows. | R3 | CONFIRMED | 0 rows with counts outside documented slices. |
| C26 | contract | `null_semantics.zero_is_real` is true. | Zero-value scan | CONFIRMED | 671 rows have `graduation_rate = 0`; 74 rows have `num_graduates = 0`; zeros preserved. |
| C27 | bronze doc corrections | Family A `System ID` "nulls" are actually the literal string `ALL`. | Sentinel scan | CONFIRMED | State-level aggregate rows identified by `ALL` sentinels; no zero-padding of `ALL`. |
| C28 | bronze doc corrections | Family D is the 2020 cohort, not 2021. | R4 | CONFIRMED | See C4 evidence. |

## Code Findings

Targeted audit of `transform.py` for silent-failure constructs:

- **`_rate_0_1` / `_int_count` use `strict=False` casts.** Dangerous input is non-numeric text in numeric columns. Bronze contains `No Data` / `No Data Found` / `Too Few Students` in rate/count columns. Effect: they become NULL, which is the documented suppression semantics. Verified safe by P3 and the recomputed marker scan.
- **`_apply_categorical_map` uses `replace_strict(..., default=None)` plus manifest unmapped counting.** Dangerous input is an unmapped demographic / rate_type / flag value. Bronze contains only values covered by the maps (R2). Effect: any future unmapped value would become NULL and raise at manifest write. Verified safe.
- **Family C counts join is `how="left", nulls_equal=True`.** Dangerous input is unmatched keys in the All-Students sheet. The 09_19_18 file has 30 such entities, but they are fully suppressed, so no gold rows or data are lost. Verified safe.
- **`_merge_cross_family` uses `drop_nulls().first()` per metric after rank sort.** Dangerous input is a lower-precedence source overriding a higher one. This is intentional and documented: Family F's 2023 rate fills ~150 keys that CCRPI suppressed. Verified safe.
- **`_derive_detail_level` raises on the impossible quadrant (district `ALL` but concrete school).** No such rows exist in bronze; the guard would fail loudly if they appeared. Verified safe.
- **`_check_reporting_level` uses `replace_strict` and raises on mismatch or unmapped level.** Cross-checks the sentinel-derived level against the source's own column. Verified safe.

No construct was found whose dangerous input occurs in this bronze and whose effect is not already covered by a documented suppression path or raise.

## Notes

- `schema_hash`: `cf373e5d8659c44afb7259a01d4ee2a163cca28d3b0665bc3675780b73b39e37`
- Validation: 21 pass / 0 fail / 0 warning (`_validation.json` `passed: true`).
- All 17 contract quality SQL checks passed.
- Foreign keys: 230 district codes, 589 school-code pairs, and 18 demographic values all resolve.
- The cross-family precedence claim's "~200 small-cell 2023 keys" is an order-of-magnitude estimate; the independent recomputation found 150 A-suppressed/F-filled keys, consistent with the claim.
