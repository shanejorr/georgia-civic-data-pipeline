# Data Review: medicare_dual_eligibles

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is accurate. An independent rebuild from bronze matched all 253,440 gold rows: every count, every denominator and every share. There were 0 mismatches, 0 rows only in bronze and 0 only in gold. The `dual_status` map matches CMS's data dictionary on all 9 entries, and every check that CMS's suppression and the dual hierarchy rely on holds.

One LOW fix: the monthly rule "state row ≥ sum of published county rows" holds on all 1,467 state cells but has no quality check. Three LOW judgment calls cover prose and serving, not values:
- a 2017–2018 shift among the program groups;
- Data Talk's 500-character cut of `limitations`, which ends mid-sentence;
- the January county re-assignment shared with the sibling topic.

v1 parity: N/A. This is a health topic, and `docs/rebuild/v1-baseline.yaml` has no entry for it.

## Manifest Verification

Preconditions: FRESH.
- transform mtime 2026-10-28T10:22:04Z is before the manifest's `generated_at` 10:22:16Z.
- `_validation.json` was written at 10:26:49Z with `passed: true`.
- 0 `read_loss` events.
- The shared helper `_medicare_enrollment.py` (mtime 10:17Z) is older than the manifest.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| dual_status | 9 (CMS column → value, via unpivot) | 9 (all 9 dual columns in the bronze doc except NODUAL_TOT_BENES, which is left out by design) | 0 | PASS |
| month | 13 (`January`…`December` → `01`…`12`, `Year` → `all`) | 13 (matches the bronze doc's MONTH list) | 0 | PASS |

Both columns' `gold_values_produced` equal the contract `enum` exactly: 9 dual_status values and 13 month values (2c). `unmapped_count` is 0 for both (2d).

**dual_status, every entry, checked against `Medicare Monthly Enrollment Data Dictionary.pdf`:**

| Bronze (CMS column) | Gold | Correct? |
|---|---|---|
| DUAL_TOT_BENES ("Count of all beneficiaries qualified to receive Medicare and Medicaid benefits") | all | Yes. The contract states that 'all' is every dual eligible, not every beneficiary. |
| FULL_DUAL_TOT_BENES ("…Medicare and full Medicaid benefits") | full_dual | Yes |
| PART_DUAL_TOT_BENES ("…Medicare and partial Medicaid benefits") | partial_dual | Yes |
| QMB_PLUS_BENES ("Qualified Medicare Beneficiaries with full-benefit Medicaid") | qmb_plus | Yes |
| SLMB_PLUS_BENES ("Specified Low-Income Medicare Beneficiaries with full-benefit Medicaid") | slmb_plus | Yes |
| OTHR_FULL_DUAL_MDCD_BENES ("qualify for full Medicaid benefits, but not the QMB or SLMB groups") | other_full_dual | Yes |
| QMB_ONLY_BENES ("not otherwise eligible for full-benefit Medicaid… pays their Part A premiums, if any, and Medicare Part B premiums") | qmb_only | Yes. The contract quotes the dictionary's wording. |
| SLMB_ONLY_BENES ("without other Medicaid… 100 and 120 percent… pays only the Medicare Part B premiums") | slmb_only | Yes |
| QDWI_QI_BENES ("Qualified Disabled and Working Individuals/Qualifying Individuals… Part A premiums only… 120 but less than 135 percent… Part B premiums") | qdwi_qi | Yes |

The groups nest as the names claim. In bronze, the three "Plus/Other" groups sum to FULL_DUAL and the three "Only/QDWI_QI" groups sum to PART_DUAL. This is exact on every fully published monthly row (manifest `identity_full_dual_groups_monthly`: 19,457 county and 163 state rows, `rows_off` 0; `identity_partial_dual_groups_monthly`: 25,888 and 163, `rows_off` 0). So no group is assigned to the wrong subtotal.

**month:** each month name maps to its own number, and `Year` → `all`. The `all` row is CMS's person-year figure (methodology PDF: "summing the total number of months that each beneficiary is enrolled during the year and dividing by 12"). It is never December. The manifest's `annual_vs_month_average` shows a maximum gap of 0.5 on every column (2,080 cells for the never-suppressed columns), which is the rounding limit. PASS.

**2e Asian/PI**: N/A. There is no `demographic` column (validator: "No demographic column (skipped)").
**2f mutual exclusivity**: N/A for demographics. The analogous risk is the nesting of `dual_status` values. The contract declares it `non_additive` with the correct reason, and the quality checks enforce the four sums. PASS.

**Row-count reconciliation (3a/3b):**

| Year | Bronze rows (state + county) | Filtered (Unknown 13999) | Served rows × 9 statuses | Gold |
|---|---|---|---|---|
| 2013–2025 (each) | 2,093 (13 + 2,080) | 13 | 2,080 × 9 | 18,720 |
| 2026 | 1,127 (7 + 1,120) | 7 | 1,120 × 9 | 10,080 |
| Total | 28,336 | 176 | 28,160 × 9 | 253,440 |

The expansion factor is the same in every year (8.944 = 9 × 2080/2093). The gold Parquet holds 253,440 rows, equal to the manifest's `total_gold`. All 14 years are present, as the bronze doc says (2013–2025 complete, 2026 January–July).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| YEAR | year | MAPPED (strict Int32) |
| MONTH | month | MAPPED (`01`–`12`, `all`) |
| BENE_FIPS_CD | county_fips | MAPPED (NULL on the state row; 13999 dropped and recorded) |
| BENE_GEO_LVL | detail_level → file split | CORRECTLY EXCLUDED (structural) |
| BENE_STATE_ABRVTN, BENE_STATE_DESC, BENE_COUNTY_DESC | none | CORRECTLY EXCLUDED (labels; county names checked against the counties dimension) |
| TOT_BENES | num_beneficiaries | MAPPED (denominator) |
| DUAL_TOT_BENES | num_dual_eligible @ dual_status='all' | MAPPED (bronze doc: `num_dual_eligible`) |
| FULL_DUAL_TOT_BENES, PART_DUAL_TOT_BENES | num_dual_eligible @ full_dual / partial_dual | MAPPED. The bronze doc proposed wide columns; the long shape is decision 2 and is lossless. |
| QMB_ONLY, QMB_PLUS, SLMB_ONLY, SLMB_PLUS, QDWI_QI, OTHR_FULL_DUAL_MDCD | num_dual_eligible @ six dual_status values | MAPPED (the bronze doc recommends a categorical) |
| NODUAL_TOT_BENES | none | CORRECTLY EXCLUDED. It equals TOT − DUAL: exact on every monthly row, within 1 annually (manifest `identity_total_is_dual_plus_nondual_*`). |
| (derived) pct_dual_eligible | pct_of_beneficiaries | MAPPED. Renamed because the share now covers every group (§16). |
| Family 1 and 3 columns (delivery system, demographics, Part A/B, Part D) | none | CORRECTLY EXCLUDED (other topics) |

No gold column lacks a bronze source. The rename map `COUNT_RENAMES` has no typos (the full rebuild matched every cell).

**Contract prose fidelity**: no contradictions with `bronze-data-structure.md`, the data dictionary or the methodology PDF.
- Year range 2013–2026, with 2026 partial (January–July): matches.
- Suppression: "1-10 … counter-suppressed … `*`" matches the methodology's wording.
- Proportion scale 0–1 matches.
- `not_in_gold` NODUAL holds.
- "qmb_plus on 25% and slmb_plus on 25%" matches the manifest `county_rows_suppressed_share` (0.2505 and 0.2462).
- "mostly 2013-2017": qmb_plus 4,588 of 7,011 hidden cells fall in 2013–2017.
- "the others on under 1%" holds (other_full_dual 0.44%, slmb_only and qdwi_qi 0.11%, qmb_only 0).
- "state row minus the 159 counties is 0 to 3 in monthly rows and -10 to 3 in annual rows" matches the manifest `state_minus_counties_DUAL_TOT_BENES`.
- The continuous-enrollment sentence matches the data: the monthly peak is June 2023 (409,008), and the series falls every month from July 2023 to 367,946 in August 2024.

## Value-Level Spot Checks

All bronze quotes are from the raw page JSON. Extreme rows come first.

1. **Global max `num_dual_eligible`.** Source: `enrollment_state_p001.json`, `{"YEAR": "2023", "MONTH": "June", "BENE_FIPS_CD": "13", "TOT_BENES": "1895699", "DUAL_TOT_BENES": "409008", "FULL_DUAL_TOT_BENES": "169882", "PART_DUAL_TOT_BENES": "239126", "QMB_ONLY_BENES": "132543", "QMB_PLUS_BENES": "39635", "SLMB_ONLY_BENES": "60963", "SLMB_PLUS_BENES": "8682", "QDWI_QI_BENES": "45620", "OTHR_FULL_DUAL_MDCD_BENES": "121565"}`.
   Gold (2023, NULL, '06'): all 409,008; full_dual 169,882; partial_dual 239,126; qmb_only 132,543; qmb_plus 39,635; slmb_only 60,963; slmb_plus 8,682; qdwi_qi 45,620; other_full_dual 121,565. num_beneficiaries is 1,895,699 on all 9 rows, and pct for 'all' is 0.215756. MATCH.
2. **Global max `pct_of_beneficiaries`.** Source: `enrollment_county_p005.json`, Stewart County 13259, `{"YEAR": "2022", "MONTH": "October", "TOT_BENES": "1121", "DUAL_TOT_BENES": "498", "FULL_DUAL_TOT_BENES": "184", "PART_DUAL_TOT_BENES": "314", "QMB_ONLY_BENES": "188", "QMB_PLUS_BENES": "35", "SLMB_ONLY_BENES": "91", "SLMB_PLUS_BENES": "11", "QDWI_QI_BENES": "35", "OTHR_FULL_DUAL_MDCD_BENES": "138"}`.
   Gold: 'all' 498/1121 = 0.444246, and the other 8 counts are identical to bronze. MATCH. The largest group share is partial_dual at 0.281753 (Stewart, December 2022).
3. **Global min `num_dual_eligible` / `pct_of_beneficiaries` (0).** Source: `enrollment_county_p001.json`, Chattahoochee 13053, `{"YEAR": "2013", "MONTH": "January", "TOT_BENES": "548", "FULL_DUAL_TOT_BENES": "65", "QMB_PLUS_BENES": "12", "SLMB_PLUS_BENES": "0", "OTHR_FULL_DUAL_MDCD_BENES": "53"}`.
   Gold slmb_plus is 0 with pct 0.0. MATCH. This 0 is real: 12 + 0 + 53 = 65. All 243 published 0s are slmb_plus (17 counties, 2013–2025). On the 121 zero rows whose other full groups are published, the full_dual identity holds exactly on monthly rows (maximum |diff| 0) and within 1 on annual rows. This supports `zero_is_real=True`.
4. **Smallest positive count.** Source: Ben Hill 13017, `{"YEAR": "2013", "MONTH": "May", "TOT_BENES": "3450", "SLMB_PLUS_BENES": "11"}`. Gold is 11 with pct 0.003188. MATCH. Nothing between 1 and 10 is published, consistent with CMS's rule.
5. **Global min `num_beneficiaries`, plus suppression (4f).** Source: Taliaferro 13265, `{"YEAR": "2013", "MONTH": "January", "TOT_BENES": "435", "DUAL_TOT_BENES": "148", "FULL_DUAL_TOT_BENES": "70", "PART_DUAL_TOT_BENES": "78", "QMB_ONLY_BENES": "45", "QMB_PLUS_BENES": "*", "SLMB_ONLY_BENES": "*", "SLMB_PLUS_BENES": "*", "QDWI_QI_BENES": "*", "OTHR_FULL_DUAL_MDCD_BENES": "59"}`.
   Gold: num_beneficiaries 435 on all 9 rows. all 148 (pct 0.34023), full 70, partial 78, qmb_only 45, other 59. qmb_plus, slmb_only, slmb_plus and qdwi_qi have NULL count and NULL pct. MATCH. Two cells are hidden in each subtotal, so neither can be recovered alone; this is the counter-suppression the contract describes.
6. **Global max `num_beneficiaries` / contract example.** Source: state, `{"YEAR": "2026", "MONTH": "July", "TOT_BENES": "2033942", "DUAL_TOT_BENES": "371685"}`. Gold is 2,033,942 and 371,685, with pct 0.182741. This equals the contract examples (0.1827, 371685, 2033942). MATCH.
7. **Min 'all' share.** Source: Fayette 13113, `{"YEAR": "2016", "MONTH": "August", "TOT_BENES": "20815", "DUAL_TOT_BENES": "1357"}`. Gold is 0.065193. MATCH.
8. **Annual person-year rows.** State `{"YEAR": "2013", "MONTH": "Year", "TOT_BENES": "1412936", "DUAL_TOT_BENES": "286841", …, "SLMB_PLUS_BENES": "3153"}` → gold (2013, NULL, 'all'): all 286,841 … slmb_plus 3,153, pct 0.203011. MATCH. Fulton 13121 `{"YEAR": "2025", "MONTH": "Year", "TOT_BENES": "161656", "DUAL_TOT_BENES": "32943", "QMB_PLUS_BENES": "3572", "SLMB_PLUS_BENES": "636"}` → gold identical, pct 0.203785. MATCH.
9. **Ordinary entity (single era).** Appling 13001, `enrollment_county_p003.json`, `{"YEAR": "2019", "MONTH": "March", "TOT_BENES": "3782", "DUAL_TOT_BENES": "1020", "FULL_DUAL_TOT_BENES": "414", "PART_DUAL_TOT_BENES": "606", "QMB_ONLY_BENES": "357", "QMB_PLUS_BENES": "97", "SLMB_ONLY_BENES": "154", "SLMB_PLUS_BENES": "15", "QDWI_QI_BENES": "95", "OTHR_FULL_DUAL_MDCD_BENES": "302"}` → all 9 gold counts identical, num_beneficiaries 3,782. MATCH.
10. **Exhaustive check.** I re-derived gold directly from the 7 bronze pages: Unknown dropped, `*` → NULL, unpivot, and share = n/TOT. I joined the result to gold on (year, county_fips, month, dual_status):
    - 253,440 expected rows, 253,440 gold rows, 253,440 joined;
    - 0 rows only in bronze and 0 only in gold;
    - 0 `num_dual_eligible` mismatches (NULL-aware), 0 `num_beneficiaries` mismatches, and 0 share mismatches (|Δ| < 1e-12, NULL pattern identical).

**4c Sentinel year attribution**: N/A. `year` comes from the `YEAR` column (strict cast), and no year is parsed from a string. The page files span several years, so `files_processed.year` is the page's newest year, used for bookkeeping only. The exhaustive join on `year` matched every row.

**4d Aggregate-row reconciliation**: state rows come from bronze, not derived, so I ran the feasibility screen.
- The monthly state row is ≥ the sum of published county rows for every year × month × dual_status: 0 violations in 1,467 cells.
- The state is never below its largest county.
- For the never-suppressed statuses, state minus counties is: all 0..3 monthly and −10..3 annual; full_dual 0..2 and −14..−1; partial_dual 0..1 and −11..1. The monthly gap is the dropped Unknown county; the annual gap is person-year rounding.
- For the suppressed groups the monthly gap is positive and grows with the hidden cells: qmb_plus 397–3,381 with up to 91 hidden counties; slmb_plus 84–476 with up to 89.
- No swap or garbling.

**4e Dedup tie-break**: N/A. There is one release and no overlapping years. (YEAR, MONTH, BENE_FIPS_CD) is asserted unique, and the collision guard passed.

**4f Suppression semantics**: one marker (`*`), traced in check 5: count and share are both NULL. No other marker exists: `select_counts` stops the run on any value that is neither a whole number nor `*`.

## Validation Cross-Read

- `_validation.json`: 22 pass, 0 fail, 0 warning.
  - `contract_parquet_schema` passes (28 files).
  - `contract_quality_sql` passes (21 of 21).
  - `grain_uniqueness` passes on (year, county_fips, tract_geoid, month, dual_status).
  - `foreign_keys` passes (159 county keys resolve; tract has no populated keys).
  - `null_rate_spikes` passes.
- `schema_hash`: `868dc73986ce7c8892950e26d0b22ea7a0a5908955fccb94e6f6f22f35768325`, version 1.0.0.
- **§4b masking audit**: no `_null_*` helpers and no `masked_values` section; none is needed. `check_suppression_pattern` stops the run if any dual count exceeds the total (`dual_count_above_total` 0) or the total is ≤ 0, and the contract keeps the `[0, 1]` range check on the share. PASS.
- **§15b coverage**: strong. The checks cover:
  - the share formula and its co-null rule;
  - all four nesting sums, exact monthly with rounding tolerance on annual rows;
  - the annual row as the mean of its months, per status;
  - the counter-suppression rule (never one hidden group per subtotal);
  - headline statuses never NULL;
  - one denominator across the nine statuses;
  - completeness per status;
  - the helper's shared checks.

  The one structural fact without a check is the state-versus-counties relation (Fix 1).
- **v1 parity** output, verbatim: `entry present: False | health entries: 0` / `DIFFERS from v1 / v1: None / now: 2cf9d12c2a9ac9ca403145836758e4e6a66cf2b39210b90e6c174d5a956900e8`. **N/A — no v1 baseline** (health domain).

## Cross-Era Consistency

- One schema (era_1), January 2013 to July 2026, so there are no overlap years and no era boundaries.
- Cross-year NULL sweep (3c): no column is ~100% NULL in any year, and no column is NULL in every year. The heaviest suppression is 2016: qmb_plus NULL on 52.6% and slmb_plus on 51.8% of all rows. That is CMS's small-cell suppression, not a rename bug; the manifest notes `county_suppressed_cells_by_year` show 2016 as the peak year.
- Year-over-year at state level (annual rows, 3d):
  - No jump above 10x, and no 1.5–2x shift that reverts.
  - 'all' moves 0.925–1.066 a year. The 2024 dip (0.925) is the Medicaid unwinding, and `limitations` explains it.
  - qmb_plus and slmb_plus rise sharply in 2017–2018 and stay up: qmb_plus 1.244 then 1.322, slmb_plus 1.665 then 1.568 (see Judgment Call 1).
- County month-over-month: 4 changes of more than 25% on bases of 100 or more, all in January (for example Echols 13101 'all' 129 → 97 in January 2024 and 104 → 135 in January 2026). This is the sibling's re-assignment signature (Judgment Call 3). No county has an annual jump above 10x.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `select_counts` raises on a missing source column, and each page's keys are checked against `dataset_meta.json` headers. |
| Era routing | N/A | One schema. |
| Filter logic logged and justified | PASS | Unknown 13999 is dropped only while every cell is `*` (the run stops otherwise), and the 176 rows are recorded as `unknown_county_13999`. |
| Normalization map completeness | PASS | `replace_strict` on both maps; all 9 dual columns and all 13 MONTH labels covered. |
| `strict=False` casts | PASS | None. `*` → NULL first, then a strict Int64 cast; any other text stops the run. This is stricter than the bronze doc's suggestion. |
| Dedup keys and tie-break | PASS | Keys are unique by assertion. `deduplicate_by_levels` is a no-op, and the collision guard runs first. |
| Year extraction | PASS | `YEAR` column, strict Int32. |
| Share computation | PASS | Int64/Int64 true division, computed only where the count is published. Exact to 1e-12 against bronze on every row. |
| §4b masks (Step 5b) | N/A | None needed; guarded by `check_suppression_pattern`. |
| Prose guards | PASS | `check_prose_facts` re-derives the suppression facts each run, and the state-gap prose is generated from the manifest, so neither can go stale silently. |

## Required Fixes

### Fix 1: Author a quality check that the monthly state row is at least the sum of published county rows
- **Severity**: LOW
- **Issue**: Every dual_status's monthly state row is ≥ the sum of its published county rows. The dropped Unknown county and suppressed cells can only add to the state. `limitations` relies on this ("a sum of program groups across counties is a floor"; "state row minus the 159 counties is 0 to 3 in monthly rows"). But nothing enforces it: `note_state_vs_counties` only records the gap for the three headline statuses. The guard would catch a state page and county pages from different CMS releases. They are fetched as separate API pages from a "latest" pointer that CMS replaces monthly, and today no check would notice a mismatch. LOW, not MEDIUM: the gold is correct now, and the gap is noted on every run.
- **Evidence**: Executed against gold with DuckDB using the query below: `violations: (0,)` over `cells checked: (1467,)` (163 months × 9 statuses). Manifest `state_minus_counties_*` monthly minimums are 0 for DUAL, FULL_DUAL and PART_DUAL.
- **Location**: `_suppression_and_shape_checks()` (or `topic_quality_checks()`) in `transform.py`. This is topic-local, so the shared helper is not touched.
- **Suggested fix**: Add the following check. Leave annual rows out, because person-year rounding makes the state up to 14 below the counties there.
  ```python
  {
      "name": "monthly_state_at_least_published_counties",
      "description": (
          "Each monthly state row is at least the sum of its published county "
          "rows, per dual_status: the dropped Unknown county and suppressed "
          "county cells only add to the state. Annual rows are exempt "
          "(person-year rounding)."
      ),
      "dimension": "consistency",
      "query": (
          "SELECT COUNT(*) FROM (SELECT s.year, s.month, s.dual_status,"
          f" MAX(s.{NUMERATOR}) AS state_n, SUM(c.{NUMERATOR}) AS county_n"
          " FROM {object} s JOIN {object} c ON c.year = s.year"
          " AND c.month = s.month AND c.dual_status = s.dual_status"
          " AND c.county_fips IS NOT NULL"
          " WHERE s.county_fips IS NULL AND s.month <> 'all'"
          " GROUP BY s.year, s.month, s.dual_status) WHERE state_n < county_n"
      ),
      "mustBe": 0,
  }
  ```
  Re-run the transform. The contract gains one quality entry (prose only, outside `schema_hash`), and validation should report 22 of 22 contract checks.

## NEEDS_JUDGMENT

### Judgment Call 1: QMB Plus and SLMB Plus jump in 2017–2018 while other full-benefit duals fall
- **Severity if confirmed**: LOW
- **Suspicion**: Over 2017 the state's full-benefit duals move from `other_full_dual` into `qmb_plus` / `slmb_plus`, and the move does not reverse. A user comparing program groups across 2017 would read a 64% (QMB Plus) or 161% (SLMB Plus) rise as real growth, when part of it is a re-classification. `limitations` says nothing about it.
- **Evidence available**:
  - Executed, state annual rows: qmb_plus 16,922 (2016) → 21,044 (2017) → 27,816 (2018); slmb_plus 2,666 → 4,440 → 6,962; other_full_dual 119,785 → 119,053 → 115,290; full_dual 139,372 → 144,537 → 150,069.
  - The change builds gradually through the months: slmb_plus is 2,809 in January 2017 and 6,923 in January 2018, while other_full_dual falls from 123,617 to 116,079.
  - October 2017 shows a one-month qmb_plus jump (21,771 → 25,913) with a matching qmb_only dip (98,853 → 96,541).
  - Gold equals bronze on all of these. The same change drives the drop in county suppression, from 1,095 hidden qmb_plus cells in 2016 to 336 in 2018.
- **Why uncertain**: The cause is not in the bronze documentation. The offsetting moves point to a change in how Georgia's Medicaid eligibility system reports dual status in 2017. That is inference, not confirmed. 'all', full_dual and partial_dual are hardly affected.
- **Location**: `build_limitations()` in `transform.py` (prose only).
- **If confirmed, suggested fix**: One sentence, for example: "In 2017 many full-benefit dual eligibles moved from other_full_dual into qmb_plus and slmb_plus (statewide, qmb_plus 16,922 to 27,816 and slmb_plus 2,666 to 6,962 person-years, 2016 to 2018, while other_full_dual fell), so compare program groups across 2017 with care; full_dual and all are little affected." Optionally pin the 2016→2018 ratios in `check_prose_facts` so a re-pull that changes them stops the run.

### Judgment Call 2: Data Talk's cut of `limitations` ends mid-sentence and misses the suppression and partial-year caveats
- **Severity if confirmed**: LOW
- **Suspicion**: Data Talk's narrator sees `_truncate_at_sentence(limitations, 500)`. The last full stop before character 500 is at character 243, which is below the function's 250 floor. So the cut is a hard 500-character slice ending "…someone enrolled…". The narrator never sees the 2026 partial-year sentence or that only the program groups are suppressed, so a cross-county sum of a group is a floor.
- **Evidence available**: Executed: `_truncate_at_sentence(...)` returns 500 characters ending "someone enrolled…". The sentence spans are 0–137, 138–244, 245–560 (person-year), 561–772 (2026 partial) and 773+ (suppression).
  The `src/etl/health/CLAUDE.md` rule: "A caveat it must see … belongs in a complete sentence that ends before then." The sibling `medicare_enrollment` review raised the mirror case as its Judgment Call 2, from the opposite ordering: it keeps the partial year and cuts the person-year sentence.
- **Why uncertain**: `total_row_years` already keeps 2026 from being pinned to `all`, and blank-means-suppressed is a standing narrator rule. So the narrator may not need either caveat. A mid-sentence ellipsis is cosmetic.
- **Location**: `build_limitations()` in `transform.py`. A transform-local reorder avoids touching the shared `person_year_sentence()`.
- **If confirmed, suggested fix**: Put a short suppression clause in the first sentence (for example "…for 2013-2025; CMS hides small counts, so QMB Plus and SLMB Plus county figures are often blank."). Move `person_year_sentence()` after the partial-year sentence, or shorten the cut text so a sentence ends between characters 250 and 500. Re-check with `_truncate_at_sentence`. Decide with the sibling so the two topics read alike.

### Judgment Call 3: County dual counts step in January when CMS re-assigns county of residence (mirror of the sibling's Judgment Call 1)
- **Severity if confirmed**: LOW
- **Suspicion**: The same January re-assignment the sibling review found in totals shows in dual counts too. A county's December-to-January change can be a residence re-coding, not enrollment change.
- **Evidence available**: Executed: all 4 county month-over-month changes above 25% on a base of 100 or more fall in January:
  - Echols 13101 'all' 129 → 97 (January 2024) and 104 → 135 (January 2026);
  - Jones 13169 partial_dual 641 → 487 (January 2024; Jones is one of the counties the sibling saw losing beneficiaries to Bibb that month);
  - Lincoln 13181 full_dual 156 → 213 (January 2025).

  Gold equals bronze on all of these. The share moves less than the counts, because the denominator moves with them.
- **Why uncertain**: The cause is inferred (same as the sibling), and the effect on the key metric is small.
- **Location**: `build_limitations()` in `transform.py`.
- **If confirmed, suggested fix**: If Shane adopts the sibling's January sentence, add the same sentence here (or move it into the shared helper as a new additive prose function) so both C3 topics carry it.

## Notes

- `schema_hash` `868dc73986ce7c8892950e26d0b22ea7a0a5908955fccb94e6f6f22f35768325`, version 1.0.0. Validation: 22 pass, 0 fail, 0 warning; 21 of 21 contract quality checks pass.
- The exhaustive bronze → gold rebuild (253,440 rows, 0 mismatches) used a projected copy of the 16 key and dual columns from the 7 bronze pages, written to the session scratchpad. No bronze, gold, contract or transform file was modified.
- **Unknown county residual (not raised):** the prose "state row minus the 159 counties is 0 to 3 in monthly rows" is the CMS-suppressed Unknown county's dual count. It is not raised as a disclosure issue for three reasons:
  1. Anyone can compute it exactly from CMS's own published state and county rows.
  2. The Unknown county has no geography, so it identifies no place or person.
  3. The prose gives only a range.

  The sibling contract carries the same sentence for totals.
- `dual_status = 'all'` means every dual eligible, not every beneficiary. The contract says so in the column description and `null_meaning`, and the label "Dual-Eligible Beneficiaries" helps. Watch for a narrator reading "all" as all beneficiaries when the topic is served.
- Pooled shares of a program group across counties: `usage` correctly says to pool only rows where the count is published. That makes the pooled figure a share of the counties with published counts (small counties drop out, mostly 2013–2017). This is consistent with MCP `weighted_rate` ("rows carrying both parts").
- `bronze-data-structure.md` says the annual rows "are not December or average-of-month figures exactly". The data shows they are the 12-month mean rounded (maximum |diff| 0.5 on every column), as the sibling review also noted. The contract states this correctly.
- The `qmb_only` description repeats the CMS dictionary in saying Medicaid pays the Part A and Part B premiums. The QMB program also covers Medicare cost sharing. The wording is faithful to the source, so it is not a finding.
