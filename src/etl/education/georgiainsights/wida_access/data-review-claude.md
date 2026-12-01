# Data Review: wida_access

**Date**: 2026-10-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Refresh review (spring 2025 file added). An independent parse of every bronze workbook (headers resolved from the sheets' merged-cell ranges, not the transform's forward-fill) matches gold on all 5,616 rows and all four metrics in all 9 years (0 mismatches), including all 624 rows of 2025. The 2017-2024 gold is byte-identical to the pre-refresh snapshot, and gold minus `year=2025` hashes exactly to the 2026-07-18 approved baseline (`e5ff7ae4…`). Contract `version` 3.0.0 and `schema_hash` are unchanged. v1 parity: **DIFFERS**. The v1 hash predates the 2.0.0 rename and the 3.0.0 column drop, and 2025 is now added; with 2025 left out, gold equals the approved baseline. The 2025 data show no cut-score step: 2024→2025 is the smallest year-to-year shift in the series. The new `limitations` sentence is correct in substance. Zero Required Fixes; two LOW judgment calls: a wording refinement of that sentence, and a carried-over one-student source inconsistency in 2021.

## Manifest Verification

Preconditions (skill snippet, verbatim): `transform mtime : 2026-10-25T15:29:35.368973+00:00` / `manifest gen : 2026-10-25T15:34:37.523173+00:00` / `validation ts : 2026-10-25T15:36:44.126298+00:00` / `validation pass : True` / `FRESH` / `read_loss events: 0 (0 unacknowledged)`. `read_loss`, `masked_values` and `reclassified` sections are absent, which means zero events. Bronze gate: `PASS: all 9 bronze file checksums match; no unanalyzed files`. The 2025 file's SHA-256 `af2bfc52…94fd6` equals the bronze doc's table.

### Categorical map summary

| Column | Map entries | Bronze values seen | Gold values produced | Unmapped | Contract enum match | Status |
|--------|------------:|-------------------:|---------------------:|---------:|---------------------|--------|
| `grade_level` | 13 (effective slice of shared `GRADE_LEVEL_MAP`) | 13 | 13 | 0 | yes (13) | PASS |
| `domain` | 12 (8 base + 4 Era-2 footnote variants) | 12 | 8 | 0 | yes (8) | PASS |
| `proficiency_level` | 6 | 6 | 6 | 0 | yes (6) | PASS |

**2a Completeness.** The 2025 workbook adds no categorical value. The independent parse of `WIDA-ACCESS-2025-State-Results.xlsx` printed `domain labels: ['Comprehension Composite', … 'Writing Domain']` (the 8 base labels, no footnote letters) and `level labels: ['Level 1 Entering' … 'Level 6 Reaching']`; the grade column holds exactly `K`, `1`..`12` (0 non-grade rows). Every documented bronze value is in `bronze_values_seen`. Caveat: the manifest's `proficiency_level` `bronze_series` is the map's own keys, not values read from bronze. This is harmless because `_require_column` raises unless every `{domain} | {level} | …` column exists in every file, and the independent parse confirms the six labels in 2025. `domain`'s `bronze_series` is the per-file resolved labels, so it is real.

**2b Correctness. All 31 entries were reviewed.** The refresh changed no map.

| Column | Bronze → gold | Correct? |
|--------|---------------|----------|
| `grade_level` | `K`→`k`; `1`..`9`→`01`..`09`; `10`,`11`,`12`→`10`,`11`,`12` | yes: canonical codes, kindergarten is `k` |
| `domain` | `Listening Domain`→`listening`, `Speaking Domain`→`speaking`, `Reading Domain`→`reading`, `Writing Domain`→`writing` | yes |
| `domain` | `Oral Language Composite` / `…CompositeA`→`oral_language_composite`; `Literacy Composite` / `…CompositeB`→`literacy_composite`; `Comprehension Composite` / `…CompositeC`→`comprehension_composite`; `Overall Score Composite` / `…CompositeD`→`overall_score_composite` | yes: the letters are footnote refs (2021 rows 19-22: `AOral Language = 50% Listening + 50% Speaking` … `DOverall Score = 35% Reading + 35% Writing + 15% Listening + 15% Speaking`) |
| `proficiency_level` | `Level 1 Entering`→`level_1_entering` … `Level 6 Reaching`→`level_6_reaching` | yes: WIDA order preserved, level number and name aligned |

**2c** `gold_values_produced` equals the contract `enum` for all three columns. **2d** `unmapped_count` is 0 for all three.

**2e Asian/PI conflation: N/A.** No `demographic` column, and grade is the only axis (validator: `No demographic column (skipped)`). **2f Mutual exclusivity: N/A**, same reason.

### Row-count reconciliation (manifest `row_counts`)

| Year | Era | Bronze rows (data region) | Filtered (explicit) | Gold rows | Check |
|------|-----|--------------------------:|--------------------:|----------:|-------|
| 2017-2020, 2022-2024 | era_1_standard | 13 each | 0 | 624 each | 13 × 8 × 6 = 624 |
| 2021 | era_2_2021_participation | 21 | 8 (`non_grade_footnote_or_blank_rows`) | 624 | (21 − 8) × 48 = 624 |
| **2025** | era_1_standard (98 columns, same as 2024) | 13 | 0 | 624 | 13 × 48 = 624 |

Total gold 5,616 = manifest `total_gold`. **3b**: the parquet sum is `total parquet rows: 5616 by year: [624 × 9]`. The 2021 expansion factor of 29.7 comes from counting the 8 ledgered footnote rows in `bronze`; it is consistent with the prior review.

## Column Coverage

| Bronze column (group) | Gold column | Status |
|-----------------------|-------------|--------|
| `Grade` | `grade_level` | MAPPED |
| `Total Number of Students Tested` (Era 1, incl. 2025) / `… in At Least One Domain` (2021) | `num_tested` | MAPPED |
| `{Domain} \| Level N {Name} \| # of Students at Level` (48) | `num_at_proficiency_level` + `domain` + `proficiency_level` | MAPPED |
| `{Domain} \| Level N {Name} \| % of Total Tested` (48) | `pct_at_proficiency_level` (÷100) | MAPPED |
| `{Domain} \| Total Tested in Domain` (2021 only, 8) / implicit six-level sum (Era 1) | `num_tested_in_domain` | MAPPED (published 2021; reconstructed Era 1) |
| `Percentage of Enrolled Students Tested …` (2021 only, 9 columns) | — | CORRECTLY EXCLUDED (§2a different measure family; contract 3.0.0, bronze doc Corrections 2026-09-05) |
| Row-1 title; 2021 rows 18-25 | — | CORRECTLY EXCLUDED (title cross-checked against filename year; footnotes ledgered) |
| (implicit) | `year`, `district_code`, `school_code` | MAPPED (filename year; NULL state geography) |

2025 has exactly 98 flattened headers, and every one is consumed. No gold column lacks a bronze source.

**Contract prose fidelity.** No contradictions with the bronze doc. Checked: coverage "spring 2017 through spring 2025" (9 titles, `Spring 2025 WIDA ACCESS State Results` at C1); `summary`/`year_range` 2017-2025; "bronze publishes 0-100" (2025 shares sum to 100 within 1.4e-14); no suppression (2025 count cells all `int`, shares all float); the quality-check prose (max share-sum deviation 2e-08 after scaling, worst in 2017-2022, 2.2e-16 in 2023-2025; max identity deviation 5e-09; ordering chain 0 violations on 9 files); transform docstring "max single level share observed is 84.7, 2025" (bronze `AB5`=84.726398). The new `limitations` sentence is assessed against external sources in Cross-Era Consistency and Judgment Call 1.

## Value-Level Spot Checks

**Full-cell coverage.** `trace_any.py` resolves headers from merged-cell ranges and compares every grade × domain × level cell to gold. Every year printed `unmatched bronze: 0 unmatched gold: 0` and `ok_count / ok_pct / ok_dom / ok_total mismatches: 0 of 624`. Zero-count cells match per year (bronze = gold): 2017 21, 2018 15, 2019 23, 2020 21, 2021 17, 2022 18, 2023 20, 2024 15, 2025 12, a total of 162 = gold zero rows. `ok_pct` uses a 1e-12 tolerance on the 0-1 scale; `ok_dom` compares gold `num_tested_in_domain` to the bronze six-level count sum (equal to the published value in 2021).

### 4a Extreme-row traces (2025 extremes first, then global)

| Metric / extreme | Bronze (2025 file unless noted; cell refs) | Expected | Gold | Verdict |
|---|---|---|---|---|
| 2025 max count + max share (also GLOBAL max share) | `AA5`/`AB5`, `K`, Reading L1: `#`=11272, `%`=84.726398; six-level sum 13304; `B5` total 13308 | 11272 / 0.84726398 / 13304 / 13308 | k/reading/level_1_entering: 11272 / 0.8472639807576668 / 13304 / 13308 | MATCH |
| 2025 min count / min share | `AW6`/`AX6`, `1`, Writing L6: `#`=0, `%`=0.0; sum 15358; total 15510 | 0 / 0.0 / 15358 / 15510 | 01/writing/level_6_reaching: 0 / 0.0 / 15358 / 15510 | MATCH (real zero) |
| 2025 max `num_tested_in_domain` (also GLOBAL) | `2` Listening: L1 `C7`=3419 (19.494811%), six-level sum 17538; total `B7` 17539 | 17538 | 02/listening: 17538, num_tested 17539 | MATCH |
| 2025 min `num_tested_in_domain` | `12` Overall Score Composite: L1 `CI17`=944 (18.394388%), sum 5132; total 5223 | 5132 | 12/overall_score_composite: 5132 | MATCH |
| 2025 max / min `num_tested` (max is GLOBAL) | `B7` (grade 2) 17539; `B17` (grade 12) 5223 | 17539 / 5223 | 17539 / 5223 on every grade-2 / grade-12 row | MATCH |
| GLOBAL max count | 2023 file `AA5`, `K`, Reading L1: `#`=11790, `%`=76.933116, sum 15325, total 15342 | 11790 / 0.76933116 | 2023/k/reading/level_1_entering: 11790 / 0.769331 / 15325 / 15342 | MATCH |
| GLOBAL min `num_tested_in_domain` | 2017 file `CI17`, `12` Overall L1: `#`=101, `%`=9.165154, sum 1102, total 1121 | 1102 | 2017/12/overall_score_composite: 1102 / 1121 | MATCH |
| GLOBAL min `num_tested` | 2017 file grade `12` total 1121 (`BW17` comprehension L1 149, 13.32737%, sum 1118) | 1121 | 1121 | MATCH |
| GLOBAL min count/share | 2017 file grade `1` Writing L6: 0 / 0.0 (sum 17068, total 17153) | 0 / 0.0 | 2017/01/writing/level_6_reaching: 0 / 0.0 | MATCH |

### 4b Ordinary traces: 2025, spread across grades, domains, levels and both metrics

| Bronze cell (2025) | Grade / domain / level | Bronze `#` / `%` / six-level sum / total | Gold num / pct / dom / tested | Verdict |
|---|---|---|---|---|
| `C5`/`D5` | k / listening / L1 | 6641 / 49.909815 / 13306 / 13308 | 6641 / 0.499098 / 13306 / 13308 | MATCH |
| `U8`/`V8` | 03 / speaking / L4 | 2851 / 16.348414 / 17439 / 17485 | 2851 / 0.163484 / 17439 / 17485 | MATCH |
| `BU10`/`BV10` | 05 / literacy_composite / L6 | 136 / 1.127882 / 12058 / 12099 | 136 / 0.011279 / 12058 / 12099 | MATCH |
| `BG13`/`BH13` | 08 / oral_language_composite / L5 | 947 / 8.727306 / 10851 / 10926 | 947 / 0.087273 / 10851 / 10926 | MATCH |
| `AO14`/`AP14` | 09 / writing / L2 | 2439 / 18.92605 / 12887 / 13037 | 2439 / 0.18926 / 12887 / 13037 | MATCH |
| `AE16`/`AF16` | 11 / reading / L3 | 1408 / 19.937695 / 7062 / 7073 | 1408 / 0.199377 / 7062 / 7073 | MATCH |
| `CE17`/`CF17` | 12 / comprehension_composite / L5 | 640 / 12.277 / 5213 / 5223 | 640 / 0.12277 / 5213 / 5223 | MATCH |

Full block, 2025 grade 6 Overall Score Composite (`CI11`..`CT11`): counts `1792, 2424, 4316, 1342, 59, 4`, shares `18.033612, 24.39368, 43.433632, 13.505082, 0.593741, 0.040254`. The reconstructed denominator is 1792+2424+4316+1342+59+4 = 9937, and the total is 10012. Gold matches all six levels: `1792/0.180336`, `2424/0.243937`, `4316/0.434336`, `1342/0.135051`, `59/0.005937`, `4/0.000403`, `num_tested_in_domain`=9937, `num_tested`=10012. That also confirms the bronze doc's grade-6 example (total 10,012; Listening 10,003; Speaking 9,958; Overall 9,937).

**Reconstructed `num_tested_in_domain` (2025).** `ok_dom mismatches: 0 of 624`. Each share equals count / six-level sum × 100 within `7.1e-15` (`max |count/dom_sum*100 - pct|`), and the six shares sum to 100 within `1.4e-14`. This confirms the denominator reconstruction. `domain_sum > total violations: 0`. Composite denominators in 2025 never exceed their component domains' (min slack 0 for oral/literacy/comprehension, 6 for overall).

**Era coverage.** Era 1 2017 (624/624) and Era 2 2021 (624/624, with the published `Total Tested in Domain`) were fully re-traced, as were 2018-2020 and 2022-2024. On top of that, 2017-2024 gold is byte-identical to the approved snapshot (Validation Cross-Read).

### 4c Sentinel year-attribution (Risk 3): PASS

Year comes only from the filename (`(20\d{2})`) and is cross-checked against the row-1 title (`_check_title_year` raises on mismatch). 2025: filename `WIDA-ACCESS-2025-State-Results.xlsx`, title `C1`=`Spring 2025 WIDA ACCESS State Results`, gold partition `year=2025`. All 9 titles agree with their filenames.

### 4d Aggregate reconciliation (Risk 4): N/A for geography, PASS for the denominator

The topic is state-only, with no derived district or state rows. The only derived value is the Era-1 `num_tested_in_domain` (sum of the six counts, no averaging of percentages); it is verified above for 2025 and by contract checks for all years. Feasibility screen, composite ≤ component denominators, all 9 years: one violation, the known 2021 grade 5 literacy (10262) > writing (10261) by 1 (Judgment Call 2). 2025 is clean.

### 4e Dedup tie-break (Risk 5): N/A

One file per year and no overlap years (`files_processed` lists 9 distinct years).

### 4f Suppression semantics: N/A

No markers in any file. 2025 count cells are all `int` and shares all float; gold has 0 metric NULLs. Zeros are real (`zero_is_real: true`).

## Validation Cross-Read

- `_validation.json`: `passed: true`, 20 pass / 0 fail / 0 warning. `contract_parquet_schema` (`All 9 parquet file(s) match the contract`), `contract_quality_sql` (`All 15 contract quality checks pass`), `grain_uniqueness` and `foreign_keys` (no populated keys: state-only) all pass.
- Contract `schema_hash` `a1c27f6b01d82822fb9fe6d35ca27c9d8517804d89f4da8cc0774d58781237ba`, `version` 3.0.0. Both are unchanged from the pre-refresh contract (`schema_hash equal: True`; property names/types/required/enums identical; quality check names and SQL identical). Only prose and data-derived fields changed: `purpose`, `limitations`, `summary`, `year_range`, `available_years`, `example_queries`, `value_coverage`, and two "8 files" → "9 files" check descriptions.
- **Regression vs the pre-refresh snapshot** (`regress.py`): for every year 2017-2024, `schema_equal=True frame_equal=True bytes_equal=True`. Approved-baseline hash: `snapshot hash: e5ff7ae4764d2aae0ad092df95761444c6ee420d54b1cbf8297a7f0efbd5e552` and `current minus 2025 hash: e5ff7ae4764d2aae0ad092df95761444c6ee420d54b1cbf8297a7f0efbd5e552`. That equals `approved_gold_sha256` in `topic-status.yaml` (2026-07-18).
- **5b §4b masking audit: PASS.** There are no `_null_*` helpers and no `masked_values` section, consistent. Range guards exist for every metric (`count` ≥ 0, `proportion` in [0, 1]).
- **5c §15b coverage: PASS.** The contract enforces the per-row share = count / domain-denominator identity, both headcount-constancy checks, level counts summing to the denominator, shares summing to 1, the count ordering chain, and the state-only geography. The one unenforced invariant is composite ≤ component denominators. It cannot be authored as `mustBe: 0` because the source violates it once (2021 grade 5), so it stays a judgment item, not a fix.
- **5d v1 parity** (verbatim): `DIFFERS from v1` / `v1:  5c9322f1a332f5fe5d47bb28d60fd3dc785bb79db16511c2e5d2e5bd4a72dc59` / `now: dbe97f8fdb42c2fb8ac2f5fc5b59d334251f897323dd68fac7e41724b6283181`. Explained. The prior review traced the v1 difference to two committed breaking schema changes (2.0.0 canonical rename; 3.0.0 §2a drop of the 2021 participation-rate columns), and this refresh adds `year=2025`. Gold without 2025 equals the 2026-07-18 approved hash exactly, so nothing else changed.

## Cross-Era Consistency

- **Overlap years:** none. **Cross-year NULL sweep (3c):** `null sweep flags: 0`. All metric columns are 0% NULL in every year; `district_code`/`school_code` are NULL on all 5,616 rows by design.
- **Era boundary:** 2025 is Era 1 with the same 98 headers as 2024. The independent parse shows `dimensions: A1:CT17`, `merged ranges: 59`, `defined names: []`, `hidden rows: [] hidden cols: []`, `comments: []`, and one visible sheet `State`, matching the bronze doc's 2025 description.
- **3d level continuity:** state headcount 155,894 (2024) → 158,683 (2025), +1.8%, with no >10x or revert-pattern jumps. Per-grade 2025 totals match the bronze doc (K 13,308 … 12 5,223). Upper grades keep growing (grade 10: 8,843 → 10,078; grade 12: 4,008 → 5,223), continuing the 2022-2024 trend.
- **Cut-score step-change screen (2024 → 2025).** `continuity.py` over gold, which equals bronze cell for cell:
  - Pooled all-grade Overall Score Composite shares, L1..L6: 2024 `22.60 / 19.98 / 35.72 / 18.52 / 2.93 / 0.25`; 2025 `23.09 / 20.91 / 34.45 / 18.17 / 3.07 / 0.31`. These match the bronze doc's figures (L1 22.60→23.09, L3 35.72→34.45, L5+L6 3.18→3.38).
  - Per (grade, domain) total-variation distance between adjacent years, median over 104 cells: 2017→18 7.58 pp, 18→19 4.71, 19→20 4.69, 20→21 7.48, 21→22 4.64, 22→23 4.81, 23→24 6.54, **24→25 4.21, the smallest of any pair**. Pooled per-domain TVD for 2024→2025 is 1.36-3.70 pp, inside the earlier range of 1.2-10.5 pp.
  - Cells whose 2024→2025 change exceeds that cell's own largest earlier change: **2 of 104** (01 reading 11.18 vs 7.44; 10 reading 10.01 vs 8.77). For each other pair, cells exceeding their max over all other pairs: 37, 3, 8, 27, 3, 4, 20. 2024→2025 has the fewest. Both flagged cells are isolated, not systemic. Grade 1 reading rebounds from a 2024 dip (L1 23.4% in 2023, 18.2% in 2024, 29.4% in 2025). Grade 10 reading L1 rises 16.1% → 23.6% while its tested count grows 14% (8,828 → 10,062).
  - Mean proficiency level per cell, 2024→2025: 82 down / 22 up, mean −0.050 levels. That is smaller than 2022→23 (−0.099) and 2023→24 (−0.110), and continues the gradual drift the bronze doc describes. A cut-score reset would move nearly every cell the same way at once; nothing like that appears. (The largest one-way shift in the series is 2017→2018, +0.196 levels with 92 of 104 cells up. It lies in the already-approved years and has no documented cut-score change. Rising EL retention after the 2016 cut-score reset is one possible cause; this is speculation and is not acted on here.)
  - Kindergarten (the grade the 2025-26 redesign touches) continues its 2021-2024 trend, with no break: K Reading L1 76.9 → 80.8 → 84.7% (2023-2025); K Listening L1 35.7 → 45.8 → 49.9%. The 2023→2024 step was the larger one.
- **External check of the bronze doc's conclusion and the new `limitations` sentence** (WIDA and state sources fetched 2026-10-25):
  - WIDA's 2025-08-05 notice ([wida.wisc.edu/news/what-know-wida-assessments-2025-2026-school-year](https://wida.wisc.edu/news/what-know-wida-assessments-2025-2026-school-year)) says the revised ACCESS is first given in 2025-26, says to "treat 2025-2026 ACCESS scale scores as a new baseline", says the ACCESS standard setting "is scheduled for July 2026", and says 2025-26 proficiency levels "will reflect the old proficiency level cut scores". WIDA's later article ([wida.wisc.edu/news/educators-center-access-standard-setting](https://wida.wisc.edu/news/educators-center-access-standard-setting)) confirms the July 2026 event and ties the new cuts to the 2027 score reports.
  - The 2016 standard setting set the cut scores first applied in 2016-17, which is spring 2017. Per search results, GaDOE's "ACCESS for ELLs Cut Score Determination" says "new scale effective beginning with 2016-2017 school year" (I could not open the PDF: 302 then 404), and Massachusetts/Wisconsin/Virginia materials say the same. An Oklahoma table of the 2016 cut scores includes kindergarten.
  - No source found a regular-ACCESS cut-score change for 2024-25. The July 2024 standard setting was for WIDA Alternate ACCESS (new PL1-PL5 levels; Idaho materials).
  - Verdict: the bronze doc's "no cut-score or scale change; comparability with 2017-2024 holds" is supported by the workbook, the data and WIDA's timeline. The `limitations` sentence is factually correct in substance and stays within what the evidence shows; see Judgment Call 1 for an optional precision and length edit.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `_require_column` on every count, share, denominator and total column; `_resolve_domain_labels` raises on 0 or 2 matching labels; duplicate flattened headers raise. 2025 uses all 98 headers. |
| Era routing | PASS | Signature `Listening Domain \| Total Tested in Domain` occurs only in 2021; 2025 is `era_1_standard` (manifest). |
| Filter logic logged + justified | PASS | Grade-token filter drops 8 rows in 2021 (blank, A-D footnotes, note, URL) and 0 in every other year including 2025; ledgered as `non_grade_footnote_or_blank_rows`. |
| Normalization map completeness | PASS | 13 grades, 12 domain labels, 6 levels; unmapped 0. `proficiency_level` manifest `bronze_series` is synthetic, but guarded (see 2a). |
| `strict=False` casts | PASS | Counts go Float64→Int64 and shares to Float64. 2025 cells are all `int`/float, and gold has 0 NULL metrics, so no silent coercion occurred. |
| Dedup keys + tie-break | PASS / N/A | One file per year; collision guard runs first; no duplicates. |
| Year extraction | PASS | Filename regex plus title cross-check. |
| §4b masks (5b) | PASS | None needed; none present; range guards in contract. |

## NEEDS_JUDGMENT

### Judgment Call 1: Tighten the new `limitations` sentence (kindergarten test name; July 2026 parenthetical)
- **Severity if confirmed**: LOW
- **Suspicion**: The new sentence reads: "All years (2017-2025) come from the same ACCESS for ELLs 2.0 test and its proficiency-level cut scores, first reported in spring 2017. WIDA's revised ACCESS (first given in the 2025-26 school year, with a new scale-score baseline and new cut scores from a July 2026 standard setting) is not in this table." It is correct in substance, with two precision points. (a) The `k` rows (1/13 of gold) come from Kindergarten ACCESS for ELLs, the separate, individually given paper test, not the grades 1-12 ACCESS for ELLs 2.0. Its levels sit on the same six-level scale and the same 2016-set, spring-2017-first cut scores, so the comparability claim still holds. (b) Per WIDA, the July 2026 cuts first appear on 2027 score reports, and 2025-26 levels use the old cuts. The parenthetical is not false, but a reader could take it to mean the 2025-26 results carry new cuts, and it adds length that is not needed while those years are outside the table.
- **Evidence available**: GaDOE district pages (Forsyth, Rockdale) describe kindergarten ACCESS as individually administered and paper-based, separate from the grades 1-12 online test. The WIDA quotes are in Cross-Era Consistency. Bronze titles call the whole workbook, K included, "ACCESS for ELLs 2.0" in 2019, 2020, 2022 and 2023 (e.g. 2023 `C1`=`Spring 2023 ACCESS for ELLs 2.0 State Results`).
- **Why uncertain**: The contract follows the publisher's own labeling of the all-grades report, and WIDA often uses "ACCESS" for the whole suite. The sentence's comparability claim is true for every grade. This is wording precision, not a data error.
- **Location**: `limitations=` in `_emit_contract_and_readme()` (transform.py); prose only, outside `schema_hash`, no version bump.
- **If confirmed, suggested fix**: Replace those two sentences with: "All years (2017-2025) use the same WIDA ACCESS tests (Kindergarten ACCESS for kindergarten, ACCESS for ELLs 2.0 for grades 1-12) and the proficiency-level cut scores first applied in spring 2017. WIDA's revised ACCESS, first given in 2025-26 on a new score scale, is not in this table." Then re-run the transform, which re-emits the contract and self-validates.

### Judgment Call 2: 2021 grade 5 literacy composite denominator exceeds its writing component by one student (carried over, unchanged)
- **Severity if confirmed**: LOW
- **Suspicion**: A literacy composite needs both reading and writing, so its tested count should be ≤ min(reading, writing). Bronze 2021 grade `5` has `Literacy CompositeB | Total Tested in Domain`=10262 > `Writing Domain | Total Tested in Domain`=10261. Gold reproduces this faithfully.
- **Evidence available**: Feasibility screen over all 9 years: the only composite > component case is `2021 / 05 / lit_x = 1`. 2025 and every other year are clean. First raised in the 2026-09-03 review; no change since.
- **Why uncertain**: Source-level inconsistency, extreme but conceivable (not impossible on the metric's scale, so §4b does not require a mask). Whether it deserves a contract caveat is a product call.
- **Location**: source data; optionally `limitations=` in `_emit_contract_and_readme()`.
- **If confirmed, suggested fix**: Optionally add to `limitations`: "Composite tested counts are as published and are not guaranteed to be at or below their component-domain counts (one known instance: 2021 grade 5 literacy 10,262 vs writing 10,261)." Do not mask or alter the values.

## Notes

- Risk-hypothesis ledger: 1 Asian/PI: N/A (no demographic axis). 2 rename typo: PASS (null sweep clean; 0 mismatches on 5,616 rows). 3 sentinel year: PASS (9/9 titles). 4 derived aggregation: N/A for geography, PASS for the denominator reconstruction; one source-level off-by-one (JC2). 5 dedup inversion: N/A. 6 mutual exclusivity: N/A. 7 semantically wrong mapping: PASS (31/31).
- Contract `schema_hash` `a1c27f6b01d82822fb9fe6d35ca27c9d8517804d89f4da8cc0774d58781237ba`, version 3.0.0. Validation 20/0/0 with 15 quality checks. Current gold hash `dbe97f8f…` (needs re-approval to replace the `e5ff7ae4…` baseline once accepted).
- For the next refresh (spring 2026 file), on the bronze doc's forward note: WIDA says 2025-26 proficiency levels use the old cut scores on a new scale-score baseline, and its standard-setting article ties the new cuts to 2027 score reports. Whether spring 2026 results will also be re-issued on the new cuts is not confirmed by these sources. Treat 2026 as a possible new era either way, and check which cut scores GaDOE's file uses. The bronze doc's "two rounds of proficiency levels" for 2026 should be re-checked against WIDA then.
- Minor, pre-existing bronze-doc nits (not served, no gold impact): the heading "Percentage scale — keep as 0-100, do not rescale" contradicts its own body and gold (both divide by 100). The Alternate ACCESS standard setting (July 2024) first applied to spring 2024 score reports per Idaho's materials, which is consistent with the doc's point that it is a different test.
- Environment: `scripts/check_contracts.py` fails locally on every contract because the installed datacontract-cli predates apiVersion v3.2.0. It was not used here and is not a topic issue.
- Review scripts (scratchpad): `<scratchpad>/wida_review/trace2025.py`, `<scratchpad>/wida_review/trace_any.py`, `<scratchpad>/wida_review/regress.py`, `<scratchpad>/wida_review/continuity.py` (output in `<scratchpad>/wida_review/continuity.out`).
- No file other than this report was modified.
