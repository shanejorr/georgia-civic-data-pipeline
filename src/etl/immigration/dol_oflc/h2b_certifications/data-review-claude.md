# Data Review: h2b_certifications

**Date**: 2026-09-26
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

This review covers the contract 1.1.0 change. It adds the `nature_of_need` categorical (a fourth grain axis, 1,050 state cells a year), hard-pins the SOC top-five ranking, and corrects the '(Returned)' gloss.

**The data is right.** Three checks confirm it:

- **Unchanged at 'all'.** Every `nature_of_need = 'all'` row is value-for-value identical to the approved 1.0.0 release. The 2,583 keys and all three metrics match (`frame_equal: True`). The pre-change snapshot hashes to the approved baseline `218349c1…`.
- **Independent rebuild.** I re-read all seven workbooks with my own reader and my own maps and rebuilt all 7,350 state cells. They match gold exactly (`mismatches: 0`).
- **SOC ranking.** The pinned ranking is reproduced exactly from bronze (969 vs 963 for 5th/6th). The named five are stable when returned certifications are excluded and when the partial FY2026 is dropped.

The '(Returned)' correction is sourced. DOL's FAQ says "Employers may return a temporary labor certification that is no longer needed". Georgia's data corroborates it:

- 66 of 75 returned certifications have a later application from the same employer for the same SOC.
- Returned rows carry the certification date, not a return date.

Three served-prose fixes remain (1 MEDIUM, 2 LOW):

- The `nature_of_need` description says intermittent is "rarely certified in Georgia". In fact it was never certified: 22 applications, 0 certified.
- It cites form item B.9. DOL's record layouts say Section B, Item 7.
- The `purpose` omits the new breakdown.

The main judgment call is policy. The root CLAUDE.md calls a changed grain a major version bump. A 1.0.0-style query (`case_status`/`soc_occupation`/`cap_status` = 'all') now returns 5 rows per year and sums to 2x.

v1 parity: N/A (no v1 baseline).

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Gold values = contract enum (minus `all`) | Status |
|---|---|---|---|---|---|
| `case_status` | 7 | 7 | 0 | 5 = 5 | PASS |
| `soc_occupation` | 137 | 137 | 0 | 6 = 6 | PASS |
| `cap_status` | 8 | 8 | 0 | 4 = 4 | PASS |
| `nature_of_need` (new) | 4 | 4 | 0 | 4 = 4 | PASS |

**`nature_of_need`**. Every entry is semantically correct. The four values are the four standards of 8 CFR 214.2(h)(6)(ii)(B), and each maps to the same-named snake_case value:

| Bronze | Gold | Correct? |
|---|---|---|
| `One-Time Occurrence` | `one_time_occurrence` | yes |
| `Seasonal` | `seasonal` | yes |
| `Peakload` | `peakload` | yes |
| `Intermittent` | `intermittent` | yes |

Completeness (2a):

- The structure doc documents exactly these four values (line 389: `Peakload` / `Seasonal` / `One-Time Occurrence` / `Intermittent`), and every record layout FY2020–FY2026 Q3 lists the same four ("Valid values include "Seasonal", "Peakload", "One-Time Occurrence", or "Intermittent"").
- The Georgia raw distinct values (repr) are exactly `'Intermittent'`, `'One-Time Occurrence'`, `'Peakload'` and `'Seasonal'`. There are no blanks and no whitespace or case variants.
- The national FY2025 counts reproduce the structure doc exactly: Peakload 9,089, Seasonal 8,069, One-Time 331, Intermittent 63, NULL 1. The single NULL is non-Georgia. The strict map would stop the run on a Georgia blank.

**`case_status`** (7 entries):

| Bronze | Gold | Correct? |
|---|---|---|
| `…Certification` | `certified` | yes |
| `…Certification (Returned)` | `certified` | yes, as DOL counts it |
| `…Partial Certification` | `partially_certified` | yes |
| `…Partial Certification (Returned)` | `partially_certified` | yes |
| `…Denied` | `denied` | yes |
| `…Rejected` | `rejected` | yes |
| `Withdrawn` | `withdrawn` | yes |

The fold is necessary for DOL's own totals. FY2020 PDF certified 8,056 = 6,759 + 976 + 282 + 39 (manifest `case_status_raw_values`). Without the fold it would be 7,041.

**`soc_occupation`** (137 entries). I checked all 137 programmatically: strip spaces, take `NN-NNNN`, look up the five codes. Result: `mismatches []`. The five named entries are:

- `37-3011.00` → landscaping
- `45-4011.00` → forest
- `51-3022.00` → meat
- `37-2012.00` → maids
- `53-7064.00` → hand packers

Every other entry, including the repairs `4 7-2061.00` and `23`, maps to `other`. The bronze `SOC_TITLE` for each named code equals `SOC_TITLES` ("Packers and Packagers, Hand", …).

**`cap_status`** (8 entries): unchanged from 1.0.0 and correct. Yes/Y → `cap_exempt`, No/N → `cap_subject`, blank → `unknown`, and the counts rules map subject>0/exempt=0 → `cap_subject`, 0/>0 → `cap_exempt`, >0/>0 → `mixed`.

**2e / 2f**: N/A, because there is no `demographic` column.

**Row counts** (3a/3b):

| FY | Bronze rows | Georgia rows (bronze = my read) | Non-GA dropped (explicit) | Gold rows |
|---|---|---|---|---|
| 2020 | 9,401 | 160 | 9,241 | 1,209 |
| 2021 | 9,798 | 172 | 9,626 | 1,209 |
| 2022 | 14,401 | 299 | 14,102 | 1,209 |
| 2023 | 15,501 | 295 | 15,206 | 1,209 |
| 2024 | 17,674 | 338 | 17,336 | 1,209 |
| 2025 | 17,553 | 330 | 17,223 | 1,209 |
| 2026 Q3 | 17,075 | 328 | 16,747 | 1,209 |

- Gold per year = 1,050 state cells (6×7×5×5) + 159 county rows.
- The parquet row count is 8,463, which equals the manifest `total_gold`.
- The manifest's `filtered` column is bronze minus gold, which is not meaningful for an aggregated topic. The explicit filter is the only row filter (99,481 non-GA).
- The expansion factors change from 1.0.0 only because the grid grew from 369 to 1,209 rows a year.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename FY token / `DECISION_DATE` | `year` | MAPPED (window asserted) |
| `WORKSITE_STATE` | (filter) | MAPPED |
| `WORKSITE_COUNTY` (+ ZIP, street, city) | `county_fips` | MAPPED (unchanged from 1.0.0) |
| `CASE_STATUS` | `case_status` | MAPPED |
| `SOC_CODE` | `soc_occupation` | MAPPED |
| `CAP_EXEMPT`, `CAP_SUBJECT_WORKERS`, `CAP_EXEMPT_WORKERS` | `cap_status` | MAPPED |
| `NATURE_OF_TEMPORARY_NEED` | `nature_of_need` | MAPPED (new in 1.1.0; the structure doc now classes it `fact_categorical`) |
| `TOTAL_WORKERS_CERTIFIED` | `num_positions_certified` | MAPPED |
| `TOTAL_WORKERS_REQUESTED` | `num_positions_requested` | MAPPED |
| `CASE_NUMBER` (count) | `num_applications` | MAPPED |
| `BASIC_WAGE_RATE_FROM/TO`, `PER` | — | CORRECTLY EXCLUDED |
| `share_certified`, cap worker-count columns (structure-doc candidates) | — | CORRECTLY EXCLUDED |
| identifiers, employer, contact and agent fields, dates, Appendix A | — | CORRECTLY EXCLUDED |

Notes on the exclusions:

- **Wage columns.** They are now projected for the sibling `h2b_wage_offers`. `prepare_applications` selects `*extra_columns` only when a caller passes them, and this topic passes none. The gold schema is the 9 contract columns.
- **Structure-doc candidates.** The transform docstring gives the reasons, unchanged from 1.0.0.

No gold column lacks a bronze source.

**Contract prose fidelity.** Checked against the structure doc and the bronze record layouts:

- **Contradictions found:**
  - Fix 1: intermittent "rarely certified". Gold and bronze show none were certified.
  - Fix 2: form item "B.9". All seven record layouts say "Form ETA-9142B Section B, Item 7".
- **Agrees:**
  - year range and partial FY2026
  - no suppression and real zeros
  - the returned per-year figures (bronze reproduces them exactly: 14/399, 5/52, 6/195, 7/88, 6/121, 37/1,198)
  - the SOC description
  - "Wages and employer identity are not published here" (correctly edited now that nature of need is served)

## Value-Level Spot Checks

**Extremes / whole-surface**:

- **Unchanged at 'all'.** I compared current gold at `nature_of_need = 'all'` (dropping the column) with the pre-change snapshot, whose hash equals the approved `218349c1985438e7d40ec5cb27f27edf3c8828f41f741bbccbe6627d7c02fe5e`:
  - `new at all rows 2583 old rows 2583`
  - `num_positions_certified mismatches: 0`, `num_positions_requested mismatches: 0`, `num_applications mismatches: 0`
  - `frame_equal: True`

  County rows are included: all 159 × 7 are unchanged. The global per-year maxima of every metric (the state totals 3,958 … 5,993 / 4,595 … 8,178 / 160 … 328) are therefore unchanged too, and they equal my bronze sums: `2020 160 3958.0 4595.0` … `2026 328 5993.0 8178.0`.
- **Full state cube.** My own maps (case prefix/Returned strip, `NN-NNNN` SOC, counts-then-flag cap rule, the nature map) cover all 16 combinations of 'all' across the four axes. Result: `state cells compared: 7350 gold state rows: 7350 mismatches: 0`.
- **Largest new-axis cell.** FY2026 `peakload` (all else 'all') has bronze Peakload 254 applications, 3,870 certified, 5,381 requested. Gold is `2026 | peakload | 3870 | 5381 | 254`. MATCH.
- **Minimum.** Structural zeros, for example FY2020 `intermittent` 0/0/0: bronze has no FY2020 Intermittent Georgia row. MATCH.

**Single-application cells, bronze → gold**:

| FY (era) | Bronze row (quoted) | Gold cell | Result |
|---|---|---|---|
| 2020 (era1) | `H-400-19323-155913`, 'Determination Issued - Certification', SOC '27-4031.00', CAP_EXEMPT 'No', 'One-Time Occurrence', req '1', cert '1' | certified / other / cap_subject / one_time_occurrence → 1 / 1 / 1 | MATCH |
| 2020 (era1) | `H-400-19288-088173`, 'Withdrawn', '47-2061.00', 'No', 'One-Time Occurrence', req '275', cert None | withdrawn / other / cap_subject / one_time_occurrence → 0 / 275 / 1 | MATCH (blank certified → 0) |
| 2022 (era1) | `H-400-22187-333162`, Certification, '51-2021.00', CAP_EXEMPT 'Y', 'One-Time Occurrence', 8 / 8 | certified / other / cap_exempt / one_time_occurrence → 8 / 8 / 1 | MATCH |
| 2024 (era2) | `H-400-24255-331335`, 'Determination Issued - Rejected', '11-9199.00', CAP_EXEMPT 'N/A', subject '1', exempt '1', 'Intermittent', req '2' | rejected / other / mixed / intermittent → 0 / 2 / 1 | MATCH |
| 2025 (era3) | `H-400-25184-153073`, Certification, '53-7064.00', 'N/A', subject '15', exempt '21', 'Seasonal', 36 / 36 | certified / hand_packers_packagers / mixed / seasonal → 36 / 36 / 1 | MATCH |
| 2025 (era3) | `H-400-25261-318350`, 'Withdrawn', '45-4011.00', subject '0', exempt '42', 'Seasonal', req '42' | withdrawn / forest_conservation_workers / cap_exempt / seasonal → 0 / 42 / 1 | MATCH |
| 2026 (era4) | `H-400-25335-445521`, 'Determination Issued - Partial Certification (Returned)', '47-2061.00', subject '12', exempt '0', 'Peakload', 12 / 10 | partially_certified / other / cap_subject / peakload → 10 / 12 / 1 | MATCH (Returned fold) |
| 2026 (era4) | `H-400-25325-429502`, Rejected, SOC_CODE '23', no cap fields, 'Intermittent', req '2' | rejected / other / unknown / intermittent → 0 / 2 / 1 | MATCH (repair + unknown) |

**County rows** are unchanged from 1.0.0. Sanity traces against bronze `WORKSITE_COUNTY`:

- FY2020 HALL: bronze 13 apps, 318 certified, 319 requested → gold 13139 318/319/13. MATCH.
- FY2024 GLYNN: bronze 16/240/243 → gold 13127 240/243/16. MATCH.
- FY2026 GLYNN: bronze 22/267/267 → gold 22/267/267. MATCH.

**SOC ranking pin**. Independent bronze ranking by positions certified, FY2020–FY2026 Q3:

- `37-3011 19595`, `45-4011 4671`, `51-3022 1504`, `37-2012 1099`, `53-7064 969`, `47-4051 963`
- then `47-2061 832`, `35-9021 700`

This equals `EXPECTED_SOC_RANKING` exactly, and the transform raises on any change. The named set is also robust:

- Excluding '(Returned)' certifications, which may double-count re-filed jobs, the top five are unchanged: 5th 53-7064 939 vs 6th 47-4051 823.
- On complete years FY2020–FY2025 only, the same five lead (4th/5th swap order, 909 vs 833; 6th 47-4051 763).

The contract check `named_occupations_match_pinned_ranking` passes. Prior round's Judgment Call 2 (the 6-position margin only logged a warning) is resolved.

**'(Returned)' gloss**:

- **DOL's FAQ** (the cited URL) states: "Employers may return a temporary labor certification that is no longer needed, at any time … Include the phrase "H-2B Cert Return Notification" … Example: Acme Company will not use the certification for H-400-1234-56789 due to the H-2B cap being reached." It also says "OFLC may not accept for processing a new or subsequent H-2B application covering the same employer and job opportunity unless the first labor certification is returned."
- **Record layouts.** Every layout FY2020–FY2026 Q3 lists the status without defining it, as the prose says.
- **Georgia corroboration:**
  - 66 of 75 returned certifications have a later-numbered Georgia application from the same employer for the same SOC (55 of those certified, 10 withdrawn, 1 denied). This fits "file the same job again with a later start date". The match is a same-employer/same-SOC heuristic, not proof of the same job order.
  - The filing-to-decision lag for returned certifications (median 40 days, p90 106) is the same as for other certifications (52 / 106). So `DECISION_DATE` is the certification date, not the return date, and fiscal-year attribution is unaffected.
  - FY2026's 37 returned certifications are all decided 2025-11-28 to 2026-04-30.
- **Verdict.** The correction is right. The old "returned to the employer for filing with USCIS" had no source. Two nuances are judgment calls below.

**4c Sentinel year-attribution**: PASS. `year` comes from the filename token and is asserted row by row against `DECISION_DATE`. The manifest `decision_windows` shows every file inside its window (for example FY2026_Q3 min 2025-11-03, max 2026-06-30). No year is parsed from a data string.

**4d Aggregate reconciliation**: PASS. The state and county rows are derived by `cube_aggregate` sums. There is no `.mean()`. The contract checks `county_rows_reconcile_to_state_rows` and the four `*_parts_sum_to_all` pass, and my independent cube matches every cell.

**4e Dedup**: N/A. Each file is one fiscal year, `CASE_NUMBER` is unique per file (asserted), and the manifest has `georgia_cases_in_more_than_one_year: 0`.

**4f Suppression**: N/A. There is none. The blank certified count on withdrawn, denied and rejected rows → 0 is traced above (`H-400-19288-088173`).

## Validation Cross-Read

- `_validation.json`: passed. 22 pass / 0 fail / 0 warn. `contract_parquet_schema`, `grain_uniqueness` (6-column grain incl. `nature_of_need`), `contract_quality_sql` ("All 24 contract quality checks pass") and `foreign_keys` (159/159) all pass.
- Artifacts are fresh: transform 03:47:53 < manifest 03:48:39 < validation 03:54:25 (UTC). There are no `read_loss`, `masked_values` or unacknowledged events.
- `schema_hash` is `216345ac14729403ae6ab11d8e2adff7c22df3df2836dcf0602f9d6b369ee90e` (1.0.0 was `fcb4caec…`). The version is 1.1.0.
- **§4b masking audit**: there are no `_null_*` helpers and no `masked_values`. PASS.
- **§15b coverage**: the 1.1.0 invariants are all present. PASS.
  - `nature_of_need_in_allowed_values`
  - `nature_of_need_parts_sum_to_all`
  - `grids_complete_every_year` (1,050 + 159)
  - `county_rows_categoricals_all` (now 4 columns)
  - `named_occupations_match_pinned_ranking`
  - the pinned state totals, filtered with `nature_of_need = 'all'`

  No obvious invariant is missing.
- **v1 parity** (verbatim): `DIFFERS from v1` / `v1:  None` / `now: 8c731ac7737078e5dfd1178c8359cf546c86698e4418730d2339d8aefda20ee4`. There is no v1 entry (the immigration domain postdates v1), so this is **N/A — no v1 baseline**.

## Cross-Era Consistency

- **Overlap years**: none.
- **Cross-year NULL sweep**: nothing flagged. Every metric is non-null in every year.
- **Era boundaries**: `NATURE_OF_TEMPORARY_NEED` has the same name and value set in all four header eras. `READ_COLUMNS` makes it required, so a rename would fail the read rather than NULL out.
- **Georgia nature-of-need totals** (certified / requested / applications), all else 'all':
  - peakload: 1,844 / 1,852 / 3,310 / 3,109 / 3,758 / 3,463 / 3,870 (partial)
  - seasonal: 2,113 / 1,875 / 2,437 / 2,624 / 2,492 / 2,671 / 2,123 (partial)
  - one_time_occurrence: 1 / 18 / 123 / 11 / 21 / 155 / 0 certified. This is volatile, but n is 3–31 applications a year.
  - intermittent: 0 certified every year (0, 0, 4, 7, 9, 0, 2 applications)
- **Continuity (3d)**: no >10x jump and no reverting 1.5–2x shift in the large buckets. The state totals are unchanged from the approved release.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | The wage columns are projected but never selected into gold. The 9 gold columns equal the contract |
| Era routing | PASS | `ERA_SIGNATURES` + `_verify_cap_columns`. The nature column is era-invariant and required |
| Filter logic logged and justified | PASS | GA-only, 99,481 dropped, all recorded. A 'GEORGIA' variant raises |
| Normalization map completeness | PASS | Nature 4/4 documented values, `replace_strict`, a blank raises |
| `strict=False` casts | PASS | None in `transform.py`. `parse_positions` raises on present-but-unparseable counts |
| Dedup keys + tie-break | N/A | Unique case numbers asserted |
| Year extraction | PASS | Filename FY + decision-date window assertion |
| SOC ranking pin | PASS | Order and counts pinned and raised on drift. The contract check pins the five totals |
| §4b masks (5b) | PASS | None |

## Required Fixes

### Fix 1: `nature_of_need` description says intermittent is "rarely certified in Georgia", but none was ever certified
- **Severity**: MEDIUM
- **Issue**: The served column description (REST schema, MCP `describe_dataset`, Data Talk grounding) reads "'intermittent' (occasional short-term needs, rarely certified in Georgia)". "Rarely" implies some certifications. In fact no Georgia intermittent application was certified in any year FY2020–FY2026 Q3. A grounded answer quoting the description would contradict the table.
- **Evidence**:
  - Bronze (my Georgia extract): `intermittent ┆ 22 ┆ 0.0 ┆ 1147.0 ┆ 0`, meaning 22 applications, 0 positions certified, 1,147 requested, 0 certified or partially certified applications. All 22 are denied, withdrawn or rejected.
  - Gold state rows at intermittent, all else 'all': `num_positions_certified` = 0 in 2020–2026, with applications 0, 0, 4, 7, 9, 0, 2.
  - The phrase is a hardcoded literal: transform.py line 2323, contract line 427.
- **Location**: `build_columns()`, the `nature_of_need` entry, in `src/etl/immigration/dol_oflc/h2b_certifications/transform.py`.
- **Suggested fix**: Replace "rarely certified in Georgia" with a fact computed in-run. For example, record per-value certified applications and positions on `facts`, and render "no Georgia intermittent application was certified FY2020–FY2026 (22 filed; all denied, withdrawn or rejected)" from them, so a refresh cannot leave it stale. Alternatively, drop the Georgia-specific clause. Re-run the transform. This is prose only: no version bump.

### Fix 2: `nature_of_need` cites the wrong form item ("Form ETA-9142B item B.9"). DOL's record layouts and the form say Section B, Item 7
- **Severity**: LOW
- **Issue**: The served description and the transform comments cite item B.9. All seven bronze record layouts, and the form itself, place Nature of Temporary Need at Section B, Item 7. B.8 is the Statement of Temporary Need, and Section B has no item 9. The citation is wrong, but no value changes.
- **Evidence**:
  - `pdftotext` of every `H-2B_Record_Layout_FY20*.pdf` (FY2020 … FY2026_Q3): `NATURE_OF_TEMPORARY_NEED … or "Intermittent". Form ETA-9142B Section B, Item 7.`
  - DOL's Form ETA-9142B (OMB 1205-0509) reads: "B. Temporary Need Information 1. Job Title 2. SOC Code 3. SOC Occupation Title 4. Number of Workers 5. Begin Date 6. End Date 7. Nature of Temporary Need (Choose only one) … 8. Statement of Temporary Need".
  - Gold contract line 424: "(Form ETA-9142B item B.9, NATURE_OF_TEMPORARY_NEED; …".
- **Location**: `build_columns()` (the `nature_of_need` description, transform.py line 2318). Also transform.py line 126 (module docstring) and line 555 (the `NATURE_OF_NEED_MAP` comment).
- **Suggested fix**: Change "item B.9" to "Section B, item 7" (or "item B.7") in all three places. Re-run. This is prose only.

### Fix 3: The 1.1.0 prose update missed two places: the served `purpose` omits the new breakdown, and the docstring still says 210 state rows
- **Severity**: LOW
- **Issue**:
  - The contract `description.purpose` still lists the statewide breakdowns as "by case outcome, occupation (SOC) and whether the workers are subject to the H-2B visa cap". It omits `nature_of_need`, although the summary, usage and grain now include it. `purpose` is the lead text in `describe_dataset`.
  - Not served: the module docstring's quality-check paragraph still says "complete grids (210 state + 159 county rows a year …)". The grid is now 1,050, correctly stated elsewhere in the docstring and in the contract check.
- **Evidence**:
  - The `CONTRACT_DESCRIPTION` constant is at transform.py lines 2174–2182.
  - The contract `purpose` line is "Statewide by case outcome, occupation (SOC) and whether the workers are subject to the H-2B visa cap, and by the county …".
  - transform.py line 204: "complete grids (210".
- **Location**: `CONTRACT_DESCRIPTION`; the module docstring "Quality checks (§15b)" paragraph.
- **Suggested fix**: Add "and the stated nature of the temporary need (seasonal, peakload, one-time, intermittent)" to the purpose, and change 210 to 1,050 in the docstring. Re-run. This is prose only.

## NEEDS_JUDGMENT

### Judgment Call 1: Is adding `nature_of_need` to the grain a minor (1.1.0) or a major (2.0.0) change?
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The root CLAUDE.md contract policy says "bump major for breaking changes (renamed/removed/retyped column, **changed grain**, renamed enum value)". The grain went from 5 to 6 columns, so any 1.0.0 consumer that pinned the three categoricals now silently double-counts.
- **Evidence available**: DuckDB, FY2025 state rows, `case_status = soc_occupation = cap_status = 'all'`:
  - 1.1.0 gold → `[(2025, 5, 12578)]`
  - 1.0.0 gold → `[(2025, 1, 6289)]`

  REST fact queries do not default-pin unfiltered has-total categoricals, while MCP `recommended_query` and the Data Explorer pin totals. Against the policy, the immigration domain CLAUDE.md says deferred categoricals are "deferred, not lost … a later minor-version bump can add one". `new_permanent_residents` makes the same choice in this batch (1.1.0 adds `region_of_birth` to its grain).
- **Why uncertain**: The two policy documents conflict. The served surfaces that pin totals are unaffected. The topic was approved on 2026-09-24, so few external consumers can exist.
- **Location**: `CONTRACT_VERSION` in transform.py. The version policy in the root `CLAUDE.md` versus `src/etl/immigration/CLAUDE.md` (the "Categorical budget" and shared-vocabularies paragraphs).
- **If confirmed, suggested fix**: My recommendation is to keep 1.1.0 and reconcile the root policy. Add a stated exception: adding a has-total categorical to the grain is minor, because every prior row survives unchanged at the total. This review proves that property here (`frame_equal: True`). The alternative is 2.0.0 for this topic and `new_permanent_residents`. Either way, the same decision should apply to both.

### Judgment Call 2: The '(Returned)' prose claims more than DOL's wording ("returned them to DOL unused", "never filled under that certification")
- **Severity if confirmed**: LOW
- **Suspicion**: DOL's FAQ says employers "may return a temporary labor certification that is no longer needed, **at any time**". It does not say the option exists only for unused certifications, which is the structure doc's wording. "Never filled under that certification" is an inference.
- **Evidence available**:
  - The FAQ quote above. Its example ("will not use the certification … due to the H-2B cap being reached") supports "unused" in the cap case.
  - Georgia's re-filing pattern (66/75) and decision timing are consistent with that case.
- **Why uncertain**: The cap case, which is the one DOL describes, is exactly the unused case. No DOL source says a partly used certification is ever returned.
- **Location**: `_returned_prose()`, the `case_status` description, and the `CASE_STATUS_MAP` comment.
- **If confirmed, suggested fix**: Soften the wording to "returned to DOL as no longer needed, typically unused because the visa cap was reached …". Otherwise leave it as is.

### Judgment Call 3: FY2021 carries no '(Returned)' status at all nationally, and the served per-year list skips it silently
- **Severity if confirmed**: LOW
- **Suspicion**: The FY2021 file has 0 '(Returned)' rows among 9,798 national rows. Other years have 258–1,294 (manifest `case_status_raw_values`: FY2021 has only Certification 8,227 / Denied 499 / Partial 252 / Rejected 130 / Withdrawn 690). FY2021's record layout still lists the "(Returned)" values. FY2021 also had a reached cap and supplemental visas, so zero returns is more likely a DOL labeling gap than a true zero. The served limitation lists "FY2020 …; FY2022 …" with no word on FY2021, and a reader may take FY2021 as zero returns.
- **Evidence available**:
  - My read of the FY2021 national `CASE_STATUS` distribution shows the five values above.
  - `H-2B_Record_Layout_FY2021.pdf` lists "Determination Issued – Certification (Returned)".
- **Why uncertain**: DOL may genuinely have recorded no returns that year. The fold means no count is affected.
- **Location**: `_returned_prose()`.
- **If confirmed, suggested fix**: Append "DOL's FY2021 file marks no certification '(Returned)' nationally, so returns that year cannot be identified". Derive the list from `case_status_raw_values` so it adapts.

### Judgment Call 4: The domain budget says "at most three topic categoricals"; this topic now has four
- **Severity if confirmed**: LOW
- **Suspicion**: `src/etl/immigration/CLAUDE.md`: "At most three topic categoricals plus `demographic` at state grain, and the product of their (values + 1) at most ~3,000". The transform reads this as four grain axes, since work-visa topics have no `demographic`. The product is 1,050, well under 3,000.
- **Evidence available**: The transform docstring states the reading explicitly. The manifest `categorical_budget` product is 1,050.
- **Why uncertain**: The reading keeps the rule's intent (row volume, axis count), but it departs from the rule's letter.
- **Location**: The domain CLAUDE.md "Categorical budget" paragraph.
- **If confirmed, suggested fix**: No data change. Either accept it and reword the domain rule ("at most four grain categoricals including `demographic`"), or drop one axis.

## Notes

- **Validation summary**: 22 pass / 0 fail / 0 warn, 24/24 contract quality checks, and no read loss, masks or unmapped values. `schema_hash` is `216345ac14729403ae6ab11d8e2adff7c22df3df2836dcf0602f9d6b369ee90e`.
- **Manifest differences vs 1.0.0**, other than the new axis: the only change is the order of `address_placement.county_moves`, a sort tie-break. The 22 entries are identical as a set.
- **Prior round**: the 1.0.0 review's Fix 1 (half-plural "sits in ZIP codes") is fixed. The served text now reads "1 of them sits in a ZIP code that straddles a county line".
- **Emitter-wide, not this topic**: the new `value_coverage` counts zero-filled cells as covered. `cap_status = 'mixed'` and `nature_of_need = 'intermittent'` both show `first_year: 2020`, although no mixed application can exist before FY2024 and no intermittent application was filed in FY2020, FY2021 or FY2025. Consumers pin has-total columns to 'all', so the impact is small. It is worth a look for zero-is-real grids repo-wide.
- **Commit hygiene** (not a data issue): `transform.py` now imports `src/etl/immigration/_grid.py`, which is untracked (`??`). `deportation_data/_shared.py` has the helpers removed. Both must be committed together, or the transform will not import.
- **Scratch**: independent extracts and scripts are in `h2b_review/` in the session scratchpad. Employer names were read only for the re-filing heuristic and are not recorded here. No repo file other than this report was edited.
