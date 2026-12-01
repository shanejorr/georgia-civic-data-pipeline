# Data Review: state_charter_accountability_designations

**Date**: 2026-10-27
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is a faithful recode of the bronze file: an independent unpivot and recode of all 240 bronze rows reproduces all 720 gold rows with 0 mismatches. SCSC's 2025 headline holds exactly (academic exceeds 19 + meets 9 = 28 of 48, financial meets 22, operations meets 42; the CPF page and the 2024-25 presentation pp.16, 22, 40 and 43 all agree). All 240 financial designations follow the ETL Consideration 8 rule over the sibling gold indicator totals. A parse of the cover page of every school in the six all-schools CPF reports agrees with gold in 237 of 240 school-years. The other three are the documented Excelsior 2025 conflict and two 2024 late-audit financial designations the contract does not mention. v1 parity: N/A, no v1 baseline (new sub_topic). Two MEDIUM contract-prose fixes and one LOW fix. Neither MEDIUM fix changes any gold value. (1) The data download leaves out 3 schools SCSC rated in 2019-20 and 4 in 2020-21, so counts for 2020 and 2021 are not SCSC's full portfolio. (2) The Zest and RISE 2024 financial conflict is not stated. One judgment call covers the served surfaces: a metric-free table makes `recommended_query` demand a single `designation` pin, with default 'exceeds'.

## Manifest Verification

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| area | 3 | 3 (`academic_designation`, `financial_designation`, `ops_designation`) | 0 | PASS |
| designation | 6 | 6 (`(empty or NA)`, Approaches, Does Not Meet, Exceeds, Meets, Varied) | 0 | PASS |

**2a Completeness.** The structure doc lists academic values Meets 117, Exceeds 36, Does Not Meet 21, Approaches 20, Varied 13, NA 1 and (empty) 32. It lists financial values Meets 163, Approaches 51, Does Not Meet 26, and ops values Meets 164, Approaches 48, Does Not Meet 28. An independent all-string read (`null_values=[]`) gives exactly these counts. The shared reader reads both the empty cell and `NA` as NULL, so the manifest records them under the single label `(empty or NA)`. The per-year note (2020: 30, 2023: 1, 2024: 1, 2025: 1 = 33) equals the doc's 32 empty + 1 NA. Every documented value was encountered.

**2b Correctness (every entry).**
- area: `academic_designation` → `academic` correct. `financial_designation` → `financial` correct. `ops_designation` → `operations` correct.
- designation:
  - `Exceeds` → `exceeds`: correct. 2023-24 framework: "Outperforms its comparison zone by 10 or points"; 2024-25: "Outperforms by 10 or more points in all grades bands served".
  - `Meets` → `meets`: correct.
  - `Approaches` → `approaches`: correct.
  - `Does Not Meet` → `does_not_meet`: correct.
  - `Varied` → `varied`: correct. 2023-24 framework: "the school earns a Meets in one grade band(s) and Does Not Meet in the other(s)".
  - `(empty or NA)` → `not_rated`: correct. All 33 cells are academic cells. For every one of them, SCSC's report cover says NA or "Not Available": 2019-20 "Academic Performance NA" for all 30 schools; DeKalb Brilliance 2022-23 p.99 "Academic Performance  Not Available"; Sankofa 2023-24 p.306 "Academic Performance  Not Available". The exception is Excelsior 2025, which the bronze doc records with evidence (see the spot checks).
- No semantically wrong entry. `whitespace` variants: none (raw distinct values are exactly the seven labels above).

**2c Contract cross-check.** `gold_values_produced` for area = contract enum {academic, financial, operations}. For designation it = contract enum {exceeds, meets, approaches, does_not_meet, varied, not_rated}. PASS.

**2d Unmapped.** 0 for both columns. PASS.

**2e Asian/PI conflation.** N/A: no demographic column. The script printed `SKIP: no demographic column`.

**2f Demographic mutual exclusivity.** N/A: no demographic column.

**Row-count reconciliation** (manifest `row_counts`; expansion is the documented 3x unpivot; 0 filtered):

| year | bronze | gold | factor | doc rows |
|---|---|---|---|---|
| 2020 | 30 | 90 | 3.0 | 90 |
| 2021 | 35 | 105 | 3.0 | 105 |
| 2022 | 37 | 111 | 3.0 | 111 |
| 2023 | 41 | 123 | 3.0 | 123 |
| 2024 | 49 | 147 | 3.0 | 147 |
| 2025 | 48 | 144 | 3.0 | 144 |
| total | 240 | 720 | | 720 |

The actual parquet count is 720 (6 `districts.parquet` files), which equals the manifest's `total_gold`. All six documented years are present. `(system_id, school_year)` has 0 duplicates in bronze.

## Column Coverage

| bronze column | gold column | status |
|---|---|---|
| system_id | district_code | MAPPED (7-digit, `^78[23]\d{4}$` guard; all 51 resolve in the districts dim) |
| school_year | year | MAPPED (ending year; verified independently with `str.slice(5,4)` in the 720-row join) |
| academic_designation / financial_designation / ops_designation (names) | area | MAPPED (unpivot) |
| academic_designation / financial_designation / ops_designation (values) | designation | MAPPED |
| (none) | school_code | MAPPED (always NULL; quality check `school_code_always_null`) |
| school_name | — | CORRECTLY EXCLUDED (dimension attribute) |
| grades_served, address, city, zip, grade_band, charter_term, attendance_zone | — | CORRECTLY EXCLUDED: one value per school in every column (executed: 0 schools with >1 distinct value in any of the eight attribute columns, 51 schools), so they are current attributes, not yearly outcomes |

There is no fabricated gold column. The single era signature is the full 13-column header, so a missing column raises.

**Contract prose fidelity** (contradictions only):
- Year range, the 3x shape, "This source has no suppression", the not_rated reasons, exceeds and varied from 2024, and the financial-designation agreement all hold against the bronze doc and the executed checks.
- One served claim is contradicted by SCSC's own reports, and the bronze doc does not record it. The purpose says "Each year SCSC rates every state charter school in three areas" and "the rows grouped by designation answer 'how many schools met the standard?'", but the download omits schools SCSC rated in 2019-20 and 2020-21 (Fix 1).
- One conflict of the same kind as the documented Excelsior case is unstated: the Zest and RISE 2024 financial designations (Fix 2).

## Value-Level Spot Checks

**4a Extreme-row traces.** N/A: the table has no metric column (`metric_stats: {}`). The metric-free substitute was two full-coverage reconciliations.

1. **Full bronze → gold recode** (all rows). The bronze file was re-read all-string with empty strings kept, unpivoted independently, and recoded with {Exceeds, Meets, Approaches, Does Not Meet, Varied, '' and 'NA' → not_rated}. It was then joined to gold on (year, district_code, area). Output: `joined 720 missing gold 0 missing bronze 0` / `mismatch 0`.
2. **SCSC all-schools CPF report cover pages vs gold** (all six years, every school; `pdftotext -layout`, "Section / Determination" block per school).
   - 2019-20: 30 bronze schools matched one cover each, 0 mismatches. The report has 3 more schools (Fix 1).
   - 2020-21 to 2024-25: 0 mismatches except three. 2023 Cirrus Academy (7830611) was checked from the 2022-23 summary table, because its cover name did not parse: "Cirrus Academy Charter School … Meets 80 64" = gold meets / meets (80) / does_not_meet (64).
   - The three disagreements:
     - Excelsior Village Academies (7830648) 2025, academic. The report gives DNM; gold has not_rated. This is documented in the bronze doc and the contract. The data download says `NA`. **SCSC's own 2024-25 presentation also counts it as NA**: its p.16 2024-25 column reads NA 1, DNM 7, Varied 4, Approaches 8, Meets 9, Exceeds 19, which is gold's 2025 academic distribution exactly. That supports the transform's choice.
     - Zest Preparatory Academy (7830645) 2024, financial. Report cover p.377: "Financial Performance  Not Available*", "No Financial scores are available because the school has failed to submit an independent financial audit for fiscal year 2024". Gold: does_not_meet. Fix 2.
     - RISE Preparatory Charter School (7830647) 2024, financial. Report cover p.291: same "Not Available*" text. Gold: does_not_meet. Fix 2.

**Headline verification (2025).**
- Gold 2025 counts: academic exceeds 19, meets 9, approaches 8, does_not_meet 7, varied 4, not_rated 1; financial meets 22, approaches 21, does_not_meet 5; operations meets 42, approaches 4, does_not_meet 2.
- The CPF page (fetched 2026-10-27), "2024-2025 Performance Highlights", reads: "58% (28 of 48) … outperformed the schools their students would otherwise attend / 46% (22 of 48) … met financial standards / 88% (42 of 48) … met operational standards". MATCH.
- Presentation p.40: "88% (42 of 48) of schools met standards, up from 63% in 2024". Gold 2024 operations meets is 31 of 49 = 63%. MATCH.
- Presentation p.22, 2024-2025 Overall Designation: Meets 22, Approaches 21, DNM 5. MATCH.
- Presentation p.43, "Meets or Exceeds in All Sections – 2024-2025 SY", lists 16 schools. Gold schools with academic ∈ {exceeds, meets}, financial meets and operations meets in 2025 are exactly 16, and they are the same schools: ACE, Atlanta SMART, Brookhaven, Genesis Boys, Genesis Girls, GSIC, ICAG, ICS Atlanta, Liberty Tech, Northwest Classical, Pataula, Resurgence Hall, Resurgence Hall Middle, Scintilla, Southwest Georgia STEM, The Anchor School. MATCH.

**Financial cross-topic check (ETL Consideration 8).**
- Method: sibling gold `state_charter_financial_performance`, measure='all' rows pivoted by indicator (fiscal_management_and_oversight is NULL for all of 2020-2023 and populated in 2024-2025). Rule: through 2023, fiscal_viability ≥ 80 meets, 70-79 approaches, < 70 does_not_meet; from 2024, both ≥ 80 meets, both < 70 does_not_meet, else approaches.
- Output: `unmatched 0`, `rows 240 mismatches 0`.
- The test can tell right from wrong rules: the alternative "either < 70 → does_not_meet" rule gives `alt-rule mismatches 2024+ 26`.
- The thresholds match `scsc_cpf_framework_2024-25.pdf`: "Meets Performance Standards 80 points or more on both indicators … Does Not Meet Performance Standards 69 points or less on both indicators".
- Boundary rows land correctly. Through 2023 the score ranges are: meets 80-100 (118 rows), approaches 70-75 (8), does_not_meet 45-65 (17).

**4b Ordinary trace** (single era; one entity, all years). Academy for Classical Education, 7830623. Bronze lines 2-7 (`school_year,academic,financial,ops`):

| bronze line | bronze values | gold |
|---|---|---|
| 2 | `2019-2020,,Meets,Meets` | 2020 not_rated / meets / meets |
| 3 | `2020-2021,Meets,Meets,Meets` | 2021 meets / meets / meets |
| 4 | `2021-2022,Meets,Meets,Meets` | 2022 meets / meets / meets |
| 5 | `2022-2023,Meets,Meets,Approaches` | 2023 meets / meets / approaches |
| 6 | `2023-2024,Exceeds,Meets,Meets` | 2024 exceeds / meets / meets |
| 7 | `2024-2025,Exceeds,Meets,Meets` | 2025 exceeds / meets / meets |

MATCH for every year. The 2020-21 report cover p.25 agrees: "Academic Performance Meets Standards / Financial … Meets Standards 95 / Operational … Meets Standards 89".

**4c Sentinel year-attribution.** N/A as a risk. The year literals in transform.py are only the quality-check and guard constants (2020, 2024). `year` comes from `school_year` through `_shared.school_year_map`, which requires two consecutive 4-digit years. It was checked independently by the 720-row join.

**4d Aggregate-row reconciliation.** N/A: no state or aggregate rows, none derived, and the bronze file has none. Every row is a single-school charter district.

**4e Dedup tie-break.** N/A: one file, no overlapping years, 0 duplicate keys. The transform raises if dedup removes a row.

**4f Suppression semantics.** No suppression markers. The empty and `NA` academic cells were traced:
- Bronze line 60 `7830637,DeKalb Brilliance Academy,…,2022-2023,,Meets,Does Not Meet` → gold 2023 not_rated / meets / does_not_meet. Report p.99: "Academic Performance Not Available / Financial … Meets Standards 85 / Operational … Does Not Meet Standards 61". MATCH.
- Bronze line 200 `7830646,Sankofa Montessori,…,2023-2024,,Approaches,Approaches` → gold 2024 not_rated / approaches / approaches. Report p.306: "Academic Performance Not Available". MATCH.
- Bronze line 78 `7830648,Excelsior Village Academies,…,2024-2025,NA,Does Not Meet,Approaches` → gold 2025 not_rated / does_not_meet / approaches. MATCH with the download (the report conflict is documented).

## Validation Cross-Read

- `_validation.json`: passed true, 20 pass / 0 fail / 0 warning. `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql` ("All 9 contract quality checks pass") and `foreign_keys` ("district_code -> districts: all 51 keys resolve") all pass. The `percentage_scale` and `null_rate_spikes` checks pass vacuously (no metric columns).
- Freshness: transform mtime 2026-10-27T16:58:42Z ≤ manifest 16:59:00Z ≤ validation 16:59:30Z. FRESH. read_loss: 0 events.
- Contract `schema_hash`: `943b7ac448d370ab3c5e83be73d3ab2b1ef91a7377979b0272928b96f858733b`.
- §4b masking audit: transform.py has no `_null_*` helper and the manifest has no `masked_values` section. There are no numeric values to mask. PASS.
- §15b coverage: the six authored checks are school_code NULL, one row per (year, district, area), all three areas per school-year, academic-only values, exceeds/varied only from 2024, and 2020 academic all not_rated. They cover the table's within-table invariants. The cross-topic invariant cannot be a contract quality SQL (Fix 3).
- v1 parity output, verbatim:
  ```
  DIFFERS from v1
    v1:  None
    now: eb487f4d0f18a2452385bd9970a0f5ecc1769575c5484b17c98740d1b0c88476
  ```
  This means no baseline entry (new sub_topic), so v1 parity is **N/A**, not a difference.

## Cross-Era Consistency

There is one column era. The vocabulary change in 2024 (exceeds and varied appear) is documented and enforced by the `exceeds_and_varied_only_from_2024` quality check and `_check_area_vocabulary`. There are no overlap years.

The cross-year NULL sweep (skill Step 3c script) printed no FLAG or INVESTIGATE lines: area and designation are non-NULL in every year, and school_code is NULL by design (an ID column).

Per-year gold distributions equal the structure doc's by-year table cell for cell. For example, 2023 operations is meets 13, approaches 16, does_not_meet 12, and 2024 financial is meets 23, approaches 22, does_not_meet 4.

Year-over-year metric continuity (3d) is N/A: no metric.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | Full 13-column era signature; `_require_populated` raises on a NULL system_id, school_year, financial or ops cell |
| Era routing | PASS | One era, one file; `len(paths) != 1` raises |
| Filter logic | PASS | No filters (0 filtered rows) |
| Normalization map completeness | PASS | Both maps cover every bronze value; `replace_strict(default=None)` plus the manifest unmapped guard |
| `strict=False` casts | PASS | None; year uses `replace_strict` over a validated map |
| Dedup keys / tie-break | PASS | Collision guard on (year, district, area) with designation as the value that must agree; dedup asserted to remove 0 rows |
| Year extraction | PASS | Consecutive-year guard; verified independently |
| Area-bound vocabulary | PASS | `_check_area_vocabulary` raises before export; repeated in the contract |
| §4b masks (5b) | N/A | No numeric values |
| Coverage of SCSC's rated schools | FLAG | Download omits 3 schools in 2019-20 and 4 in 2020-21 (Fix 1); not a transform bug, a source-coverage disclosure gap |

## Required Fixes

### Fix 1: Contract claims full coverage but the download omits schools SCSC rated in 2019-20 and 2020-21
- **Severity**: MEDIUM
- **Issue**: The data download (and therefore gold) has no rows for four schools that SCSC rated in its own CPF reports. Three are Coastal Plains Charter High School, Foothills Education Charter High School and Mountain Education Charter High School (both 2019-20 and 2020-21); the fourth is Harriet Tubman School of Science and Tech (2020-21). Gold therefore has 30 of SCSC's 33 rated schools for 2020 and 35 of 39 for 2021. The served contract does not say so. Its purpose says "Each year SCSC rates every state charter school in three areas" and "the rows grouped by designation answer 'how many schools met the standard?'", so a 2020 or 2021 count reads as SCSC's full portfolio when it is not.
- **Evidence**:
  - `scsc_cpf_report_all_schools_2020-21.pdf` cover pages:
    - p.60 "Coastal Plains Charter High School … Academic Performance Does Not Meets Standards / Financial Performance Meets Standards 100 / Operational Performance Does Not Meet Standards 69"
    - p.90 Foothills Education: Meets / Meets 100 / Meets 93
    - p.160 Mountain Education: Meets / Meets 100 / Meets 92
    - p.130 "Harriet Tubman School of Science and Tech … Academic Performance Undeterminable / Financial … Meets Standards 100 / Operational … Does Not Meet Standards 53"
  - `scsc_cpf_report_all_schools_2019-20.pdf`: school sections at pp.134, 218 and 470 (Coastal Plains, Foothills, Mountain Education), each with Appendix B scores NA / Meets / Meets.
  - Bronze has 0 rows matching `coastal|foothills|mountain|tubman` in any year. The 2019-20 school_year list has 30 schools and the 2020-21 list has 35.
  - Harriet Tubman (7830629) does appear in the same zip's `scsc_enrollment_data.csv` for 2020-2021 ("Harriet Tubman School of Science & Technology,"7830629","2020-2021","116",…"), so the omission is in the summary file itself.
  - From 2021-22 on, the report school counts equal bronze (37, 41, 49, 48).
- **Location**: `_emit_contract` (description and `limitations_extra`) in transform.py; also `bronze-data-structure.md` (Detail Levels or a new ETL Consideration).
- **Suggested fix**: Add one limitation sentence and qualify the purpose. Something like: "SCSC's data download leaves out four schools its 2019-20 and 2020-21 CPF reports rated (Coastal Plains, Foothills Education and Mountain Education Charter High Schools in both years; Harriet Tubman School of Science and Tech in 2020-21), so 2020 and 2021 counts cover 30 of 33 and 35 of 39 rated schools; from 2022 the rows cover every school SCSC rated." Record the evidence in the bronze doc. Adding the missing rows from the PDFs is possible but is the owner's call, since it would mix sources; documenting the gap is the minimum.

### Fix 2: Zest and RISE 2024 financial designations conflict with SCSC's 2023-24 report, unstated in this contract
- **Severity**: MEDIUM
- **Issue**: Gold (following the download) has `financial = does_not_meet` for Zest Preparatory Academy (7830645) and RISE Preparatory Charter School (7830647) in 2024. SCSC's 2023-24 CPF report covers give both schools no financial designation because their FY2024 audits were late. This contract documents the analogous Excelsior academic conflict but not this one, and it says without qualification that financial designations are meets, approaches or does_not_meet every year. The sibling `state_charter_financial_performance` contract already documents the same two schools' late audits.
- **Evidence**:
  - Bronze line 240: `7830645,Zest Preparatory Academy Charter School,…,2023-2024,Does Not Meet,Does Not Meet,Approaches`.
  - Bronze line 176: `7830647,RISE Preparatory Charter School,…,2023-2024,Varied,Does Not Meet,Does Not Meet`.
  - `scsc_cpf_report_all_schools_2023-24.pdf` p.377 (Zest) and p.291 (RISE) covers: "Financial Performance  Not Available*" / "No Financial scores are available because the school has failed to submit an independent financial audit for fiscal year 2024."
  - The same report's summary table (p.30) shows "Zest … DNM 65/55 73" and "Rise Preparatory … Varied 65/35 51".
  - Sibling gold totals are fiscal_viability 30 / fiscal_management_and_oversight 35 (Zest) and 35 / 15 (RISE).
  - Every numeric source implies Does Not Meet; only the cover says no designation.
- **Location**: `_emit_contract` (the `designation` column description and `limitations_extra`) in transform.py; bronze doc ETL Consideration 4 (add the financial case).
- **Suggested fix**: State it like the Excelsior case. For example: "In 2024 (2023-24) SCSC's report gives Zest Preparatory Academy (7830645) and RISE Preparatory Charter School (7830647) no financial designation (late FY2024 audits, 'Not Available'); these rows follow the data download (does_not_meet), which the indicator totals in State Charter Financial Performance also imply." Keep the value unless the owner prefers `not_rated`. That would put not_rated outside academic and break the `academic_only_designations` check and the "every financial designation matches" claim, so the default is to document.

### Fix 3: The served cross-topic claim is verified once by hand and not enforced on re-run
- **Severity**: LOW
- **Issue**: The contract says "every financial designation here matches the one implied by that dataset's indicator totals". This review confirms it today (240/240). Nothing enforces it when SCSC republishes the zip, and a contract quality SQL cannot reach the sibling table, so a future download could make the served sentence false silently.
- **Evidence**: The bronze doc records the claim as "Verified for all 240 school-years from bronze on 2026-10-27". transform.py reads only `scsc_school_summary_data.csv`, and none of the 9 contract quality checks touches it. Executed today: `rows 240 mismatches 0`.
- **Location**: `main()` / `_quality_checks()` in transform.py (or a test beside the scsc transforms).
- **Suggested fix**: Either assert the rule at transform time against the sibling bronze `../state_charter_financial_performance/scsc_financial_data.csv` (raise on any disagreement, the same way `_check_area_vocabulary` raises), or date the claim in the contract ("checked 2026-10-27 for 2020-2025"). The first is preferable because the sentence is grounding text for MCP and Data Talk.

## NEEDS_JUDGMENT

### Judgment Call 1: Served surfaces steer consumers to a single-designation pin (default 'exceeds')
- **Severity if confirmed**: MEDIUM
- **Suspicion**: With no key metric, the emitter still marks `area` and `designation` as `key_metric_grain_contributor: true` with `has_total: false`. The shared planner therefore treats both as required single-selects.
  - MCP `describe_dataset` would steer an agent to `area='academic' AND designation='exceeds'`. That returns only the 19 schools that exceeded; for a financial or operations question it returns an empty result, because exceeds is academic-only.
  - Data Talk's executor pins those same defaults on any plain query that does not name or group them. A one-school question ("How did Atlanta Heights do in 2024?") first comes back empty under academic + exceeds. `_repick_required_defaults` then re-picks a single combination, so the answer covers one area with a "no rows for the usual default designation" note, never all three areas.
  - The correct query shapes work when a consumer chooses them: `aggregate(agg='count', group_by=['area','designation'], year=2025)`, or a query grouped by both columns (the executor drops pins on grouped columns). The contract's three example queries also show the right shapes.
- **Evidence available**: Executed against this contract (`load_contract` + `src/mcp/planning.recommended_query` with `contract_total_years`):
  ```
  "metric": null, "filters": {},
  "required_choices": [{"column": "area", ..., "suggested_default": "academic"},
                       {"column": "designation", ..., "suggested_default": "exceeds"}],
  "ranking": null, "reason": "pick one value for: area, designation"
  ```
  For target_year 2020 and 2023 the designation default is 'meets'. The Data Talk digest block built for this spec reads `must pick one area value (default: academic)` and `must pick one designation value (default: exceeds)`. The MCP server instructions tell clients to "Keep the recommended_query pins (demographic total, required single-selects)". `topic_detail` serves `key_metric: ""` (empty string, not null). `executor._probe_combos` falls back to `agg="count"` with no key metric, so the re-pick does not crash.
- **Why uncertain**: This is shared served-surface behavior, not a gold defect, and it matters only once the topic is approved (it is not served today; `explorer: false`). The right remedy is a product decision for this first metric-free topic.
- **Location**: `src/mcp/planning.py` `recommended_query` (required_choices for no-total grain contributors), `src/datatalk/digest.py` `_topic_block` (the "must pick one" lines), `src/datatalk/executor.py` (default-pin merge), and `src/utils/contract_emitter.py` (`key_metric_grain_contributor` emitted when there is no key metric).
- **If confirmed, suggested fix**: Make the smallest general fix in shared code (ETL Consideration 5 anticipates this). When `spec.key_metric` is empty, `recommended_query` should emit no required choices. It should leave the no-total grain columns open and give a `count` recipe instead: `aggregate(agg='count', group_by=<those columns>)`, one year at a time, with the "count within one area" caveat. The digest would then print that recipe in place of "must pick one", and the emitter would stop flagging grain contributors when there is no key metric. Add tests beside the existing planning and digest tests. The alternative, making `designation` a categorical key metric through the emitter's `key_metric_categorical` opt-in, would also fix the steering, but it overrides the owner's metric-free decision and changes the grain.

## Notes

- **Contract and validation.** schema_hash `943b7ac448d370ab3c5e83be73d3ab2b1ef91a7377979b0272928b96f858733b`. Gold sha256 `eb487f4d0f18a2452385bd9970a0f5ecc1769575c5484b17c98740d1b0c88476`. Validation 20 pass / 0 fail / 0 warning.
- **SCSC's presentation restates earlier years.** The 2024-25 presentation p.16 restates 2022-23 and 2023-24 academic designations under the 2024-25 rules:
  - 2022-23 column: Exceeds 16, Meets 13, Approaches 2, Varied 8, DNM 1, NA 1 (41). Exceeds and Varied did not exist that year.
  - 2023-24 column: Exceeds 17, Meets 6, Approaches 5, Varied 11, DNM 7, NA 1 (47 schools).
  - Gold has the designations as given each year, and the original 2023-24 report covers agree with gold for all 49 schools.
  - Optional: one contract sentence ("SCSC's later presentations restate earlier years under newer rules, so their counts for 2023 and 2024 differ from these rows") would pre-empt a user comparing with that chart. The p.22 2023-24 financial column (46 schools) is restated the same way.
- **Excelsior 2025.** The presentation p.16 2024-25 column counts the school as NA, matching gold, not as DNM like the report cover. This could be added to the contract as SCSC's own support for following the download.
- **Where the review skill breaks on a metric-free table** (the owner asked):
  1. Step 4a (extreme-row traces) is driven entirely by manifest `metric_stats`, which is `{}` here, and the skill offers no categorical substitute. I used a full 720-row bronze→gold recode join plus a parse of every school's report cover. The skill could say: "metric-free: reconcile every row and check the published headline counts".
  2. Step 3d (year-over-year level continuity) is metric-only, with no categorical-distribution analogue. I compared the per-year designation distributions to the structure doc instead.
  3. The Step 5d parity script prints "DIFFERS from v1 / v1: None" when there is no baseline entry. That wording is misleading for any new topic, not only metric-free ones.
  4. Everything else ran unchanged. Step 2 (the core categorical verification), the 2e and 3c scripts (2e printed SKIP), 5a-5c and the Step 9 format all worked.
- **Validator, emitter and served-surface details on a metric-free table.**
  - The validator passes `percentage_scale` and `null_rate_spikes` vacuously ("No metric columns or year column to check").
  - The contract carries `null_semantics.zero_is_real: true`, a meaningless field with no metric. It is harmless; the limitations prose already drops the zero clause after commit 5ab41075.
  - The contract also carries `key_metric_grain_contributor: true` on area and designation. That flag is what drives Judgment Call 1.
  - MCP `describe_dataset` serves `key_metric: ""` rather than null.
  - Data Talk handles no key metric gracefully elsewhere: `select_display_columns` returns None (all columns), chartable is false, the digest says "analysis: not supported (no headline metric)", and `_probe_combos` falls back to count.
- **Scope of the PDF check.** The cover parse used fuzzy name matching with manual aliases for renamed schools (Brookhaven = BIA Charter School 7830613; International Academy of Smyrna = Jonquil 7830619; Georgia Fugees Academy = 7830634). Each disagreement it raised was confirmed by reading the page.
