# Data Review: daca_recipients

**Date**: 2026-09-26
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Gold is accurate and the change does what it claims. All 34 `as_of_date` values match the "As of" heading of the bronze State table they were read from. I checked them with two engines: `pdftotext`/fastexcel/latin-1 CSV, then pdfplumber/openpyxl/`csv`. Every date also sits in its row's federal fiscal (year, quarter), and every date equals the contract's pinned release date. Every other column is byte-for-byte what was approved: the previously approved R2 gold hashes to the `approved_gold_sha256` baseline (`ef2e148e…`), and after dropping `as_of_date` the new gold `equals()` it. The manifest is identical apart from `generated_at`. v1 parity is **N/A — no v1 baseline**, because the immigration domain postdates v1.

There is one HIGH required fix, and it is in the serving layer, not the transform. This is the platform's first `date`-typed gold column. Data Talk's `data_result` SSE frame goes through `json.dumps` with no `default`, so it cannot encode the `datetime.date` values that `query_dataset` returns. Reproduced on the real executor path: every Data Talk turn that fetches this dataset would abort mid-stream. REST (JSON/CSV/Parquet), MCP over HTTP and the Data Talk Excel export all handle the date correctly.

## Manifest Verification

Preconditions (executed):

```
transform mtime : 2026-09-26T04:15:56.481781+00:00
manifest gen    : 2026-09-26T04:16:16.552955+00:00
validation ts   : 2026-09-26T04:17:38.068857+00:00
validation pass : True
FRESH
read_loss events: 10 (0 unacknowledged)
```

- All 10 `read_loss` events are CSVs. In each one, raw − parsed equals the number of line breaks inside quoted title/header cells, and `read_csv_grid` asserts that equality before it writes the note.
- The bronze freshness gate passes: `PASS: all 50 bronze file checksums match; no unanalyzed files`. The only working-tree edit to `bronze-data-structure.md` is prose in "Year representation"; the checksum table is untouched.

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `quarter` | 12 (as-of month `01`–`12`) | `01 02 03 04 05 06 08 09 11 12` | 0 | PASS |

Full map review (`FISCAL_QUARTER_BY_MONTH`, snapshot month → federal fiscal quarter). FY N runs from Oct 1 of N−1 to Sep 30 of N.

| Bronze (as-of month) | Gold | Correct? |
|---|---|---|
| `10`, `11`, `12` | `q1` | Yes. Oct–Dec is FY q1, and `year` is bumped +1 (`year + (month >= 10)`), so 2018-11-30 becomes FY2019 q1 and 2025-12-31 becomes FY2026 q1 |
| `01`, `02`, `03` | `q2` | Yes |
| `04`, `05`, `06` | `q3` | Yes |
| `07`, `08`, `09` | `q4` | Yes |

- **2a Completeness.** The structure doc's cadence produces exactly the 10 months seen: month-ends 2017-09, 2018-01/03/05/08/11 and 2019-01/02/04, then quarter-ends. `07` and `10` never occur. PASS.
- **2c Contract.** `gold_values_produced` `[q1,q2,q3,q4]` equals the contract `enum`. PASS.
- **2d Unmapped.** `unmapped_count` is 0. PASS.
- **Filename labels.** USCIS's own labels independently confirm the derived fiscal quarter for 20 files (`filename_fiscal_quarter_labels_agree`). Examples:
  - `Active_DACA_Recipients_Dec_FY23_qtr1.pdf` → "FY2023 q1 (as of 2022-12-31)"
  - `active_daca_recipients_fy2026_q1_v1.xlsx` → "FY2026 q1 (as of 2025-12-31)"
- **2e Asian/PI.** N/A. Script output: `SKIP: no demographic column`.
- **2f Mutual exclusivity.** N/A for the same reason.

Row-count reconciliation (manifest `row_counts`; bronze counts State-table readings):

| FY | Bronze | Filtered | Gold | Explanation |
|---|---|---|---|---|
| 2017 | 2 | 1 | 1 | 2017-09-04 CSV plus its PDF companion (the PDF is the cross-check) |
| 2018 | 5 | 2 | 3 | 2018-01-31 superseded by 03-31 (q2); the 08-31 PDF cross-checks the CSV |
| 2019 | 6 | 2 | 4 | 2019-01-31 superseded by 02-28 (q2); 2019-04-30 superseded by 06-30 (q3) |
| 2020 | 4 | 0 | 4 | |
| 2021 | 5 | 1 | 4 | the 2021-09-30 PDF cross-checks the full-table CSV |
| 2022 | 4 | 0 | 4 | |
| 2023 | 3 | 0 | 3 | FY2023 q3 was never published |
| 2024, 2025 | 4 each | 0 | 4 each | |
| 2026 | 3 | 0 | 3 | through q3 |
| **Total** | **40** | **6** | **34** | parquet row count 34 = manifest `total_gold` |

- The other 10 bronze files carry only the expiration-month table: three era-2 one-page PDFs and seven era-4 `Current_DACA_Pop*` / `…_qtr4.csv`. My independent scan found no State heading in any of them, and `file_accounting` marks them `skipped`.
- The manifest is unchanged by this edit. Comparing it with the approved copy on R2, `categorical_mappings`, `files_processed`, `metric_stats`, `notes`, `read_loss` and `row_counts` are all identical; only `generated_at` differs.

## Column Coverage

| Bronze field | Gold column | Status |
|---|---|---|
| `As of <date>` | `year` (FFY), `quarter`, **`as_of_date`** (new, `date`, `exclude_from_grain`) | MAPPED. Matches the structure doc's Gold Schema Classification (`year` (+ `quarter`, `as_of_date`)) and the domain rule that a point-in-time count "also names its snapshot date" |
| State table row `Georgia` | `num_active_recipients` (state row, `county_fips` NULL) | MAPPED |
| CBSA row `Atlanta-Sandy Springs-Roswell, GA` | — | CORRECTLY EXCLUDED: no CBSA key; named in `limitations` |
| Country of Birth / Sex / Age / Marital / Expiration-month tables | — | CORRECTLY EXCLUDED: national only |
| `Average/Median Age`, `Interquartile Range` | — | CORRECTLY EXCLUDED: national only |
| `Number with Renewal Pending` (2019–2020) and the era-3 I-821D tables | — | CORRECTLY EXCLUDED: application counts. Only State-headed sections are scanned |
| `Percent` (2017) | — | CORRECTLY EXCLUDED: derivable |
| National `Total` rows | — | CORRECTLY EXCLUDED from gold. Used only as the `national_total_parse_check` |

Every gold column traces to bronze; nothing is fabricated.

**Contract prose fidelity (as_of_date text).** No contradictions. Every date list is compared by script against the gold rows:

- **`limitations`.** The list introduced by "also served as the as_of_date column: …" equals the 34 gold `(year, quarter, as_of_date)` rows exactly (`limitations list == gold rows: True 34`).
- **`as_of_date` and `quarter` descriptions.** The irregular-date list in each equals the gold rows whose date is not a fiscal quarter-end: `FY2017 q4 = 2017-09-04; FY2018 q3 = 2018-05-31; FY2018 q4 = 2018-08-31; FY2019 q1 = 2018-11-30; FY2019 q2 = 2019-02-28` (script check: `True` for both).
- **"from the report's 'As of' heading".** True for every row. For FY2021 q4 the State table of the source CSV carries a `0` in place of its As-of cell (see spot checks), so the date comes from the same report's other headings, which read `As of September 30, 2021`.
- **"Determined by year and quarter … not a breakdown".** True: 34 rows, 34 distinct dates, strictly increasing in (year, quarter) order.
- **`purpose` / `summary`.** "FY2017 q4 (as of 2017-09-04) to FY2026 q3 (as of 2026-06-30); FY2018 q1 and FY2023 q3 have no release" matches gold and `series_gaps`. The prior review's Fix 1 (cadence prose) is resolved.
- **`quarter` value_coverage.** The new `missing_years: [2023]` on `q3` is correct: FY2023 q3 was never published.
- **Version.** `version: 1.1.0` is a minor bump for an additive column, per the schema-evolution policy. `schema_hash` changed from `3f676937…` to `224ea3d8…` as expected.

## Value-Level Spot Checks

### as_of_date: every row against bronze

Method: for each published row's source file I located the State table's heading (`State (or Territory) of Residence` / `By State or Territory`) and read the As-of line under it.

- First engine (`state_section.py`): `pdftotext -layout`, fastexcel State-sheet A1–A4, and latin-1 CSV.
- Second engine (`engine2.py`, independent of both the transform and the first engine): pdfplumber page text and openpyxl `data_only`.
- Fiscal placement uses a method different from the transform's month map: explicit date intervals per fiscal quarter.

Result: `pinned cells: 34 gold rows: 34 mismatches: 0`.

| FY q | Gold `as_of_date` | Bronze State-table heading (quoted) | Source file | Gold / bronze Georgia |
|---|---|---|---|---|
| 2017 q4 | 2017-09-04 | CSV `"�As of September 4, 2017",,` under `State of Residence`; PDF `As of September 4, 2017` | `daca_population_data.csv` | 21600 / `Georgia,"21,600",3.1` |
| 2018 q2 | 2018-03-31 | `As of March 31, 2018` (pdfplumber p.6) | `DACA_Population_Data_Mar_31_2018.pdf` | 21880 / `Georgia 21,880` |
| 2018 q3 | 2018-05-31 | `As of May 31, 2018` (p.6) | `…May_31_2018.pdf` | 22150 / `22,150` |
| 2018 q4 | 2018-08-31 | CSV title cell `…State or Territory of Residence\nAs of August 31, 2018` | `DACA_Population_Data_August_31_2018.csv` | 22180 / `Georgia,"22,180"` |
| 2019 q1 | 2018-11-30 | `As of November 30, 2018` (p.6) | `…Nov_30_2018.pdf` | 21910 / `21,910` |
| 2019 q2 | 2019-02-28 | `As of February 28, 2019` (p.6) | `2_…Demographics_-_Feb_28_2019.pdf` | 21480 / `21,480` |
| 2019 q3 | 2019-06-30 | `As of June 30, 2019` (p.9) | `…Injunction_Jun_30_2019.pdf` | 21110 / `21,110` |
| 2019 q4 | 2019-09-30 | `As of September 30, 2019` | `…Injunction_Sep_30_2019.pdf` | 20900 / `20,900` |
| 2020 q1 | 2019-12-31 | `As of December 31, 2019` | `…Injunction_Dec_31_2019.pdf` | 20810 / `20,810` |
| 2020 q2 | 2020-03-31 | `As of March 31, 2020` | `Approximate Active DACA Receipts - March 31, 2020.pdf` | 20610 / `20,610` |
| 2020 q3 | 2020-06-30 | `As of June 30, 2020` | `…Injunction_Jun_30_2020.pdf` | 20640 / `20,640` |
| 2020 q4 | 2020-09-30 | `As of September 30, 2020` | `…Injunction_Sep_30_2020.pdf` | 20480 / `20,480` |
| 2021 q1 | 2020-12-31 | `As of Dec. 31, 2020` | `Active_DACA_Recipients–December31,2020.pdf` | 20380 / `Georgia 20,380 Rhode Island 880` |
| 2021 q2 | 2021-03-31 | `As of March 31, 2021` | `Active DACA Recipients –March 31, 2021.pdf` | 19790 / `19,790` |
| 2021 q3 | 2021-06-30 | `As of June 30, 2021` | `Active DACA Recipients – June 30, 2021.pdf` | 18960 / `18,960` |
| 2021 q4 | 2021-09-30 | See note (a) | `Active_DACA_Recipients_September_30_2021.csv` | 19630 / `Georgia,"19,630",Rhode Island,830` |
| 2022 q1 | 2021-12-31 | `As of December 31, 2021` | `Active_DACA_Recipients_December_31_2021.pdf` | 19700 / `North Carolina 22,950 Georgia 19,700` |
| 2022 q2 | 2022-03-31 | `As of March 31, 2022` | `…March_31_2022.pdf` | 19800 / `19,800` |
| 2022 q3 | 2022-06-30 | `As of June 30, 2022` | `…June_30_2022.pdf` | 19460 / `19,460` |
| 2022 q4 | 2022-09-30 | `As of September 30, 2022`; see note (b) | `Active_DACA_Recipients_Sept_FY22_qtr4.pdf` | 19310 / `Arizona 22,360 Georgia 19,310` |
| 2023 q1 | 2022-12-31 | `As of December 31, 2022` | `…Dec_FY23_qtr1.pdf` | 19040 / `19,040` |
| 2023 q2 | 2023-03-31 | `As of March 31, 2023` | `…March_FY23_qtr2.pdf` | 19050 / `19,050` |
| 2023 q4 | 2023-09-30 | `As of September 30, 2023` | `active_daca_recipients_fy23_q4.pdf` | 17910 / `17,910` |
| 2024 q1 | 2023-12-31 | `[Demographics - FY23 State]` A3 `As of December 31, 2023` | `…fy2024_q1.xlsx` | 17430 / `Arizona \| 20130 \| Georgia \| 17430` |
| 2024 q2 | 2024-03-31 | `[Demographics_FY23_State]` A3 `As of March 31, 2024` | `…fy2024_q2.xlsx` | 16970 / `16970` |
| 2024 q3 | 2024-06-30 | A3 `As of June 30, 2024` | `…fy2024_q3.xlsx` | 17590 / `17590` |
| 2024 q4 | 2024-09-30 | A3 `As of September 30, 2024` | `…fy2024_q4.xlsx` | 17680 / `17680` |
| 2025 q1 | 2024-12-31 | A3 `As of December 31, 2024` | `…fy2025_q1.xlsx` | 17540 / `17540` |
| 2025 q2 | 2025-03-31 | A3 `As of March 31, 2025` | `…fy2025_q2.xlsx` | 17290 / `17290` |
| 2025 q3 | 2025-06-30 | A3 `As of June 30, 2025` | `…fy2025_q3.xlsx` | 17120 / `17120` |
| 2025 q4 | 2025-09-30 | A3 `As of September 30, 2025` | `…fy2025_q4_v1.xlsx` | 16800 / `16800` |
| 2026 q1 | 2025-12-31 | A3 `As of December 31, 2025` | `…fy2026_q1_v1.xlsx` | 16470 / `16470` |
| 2026 q2 | 2026-03-31 | A3 `As of March 31, 2026` | `…fy2026_q2_v1.xlsx` | 15180 / `15180` |
| 2026 q3 | 2026-06-30 | `[Demographics_FY26_State]` A3 `As of June 30, 2026` | `…fy2026_q3_v1.xlsx` | 14070 / `Arizona \| 16200 \| Georgia \| 14070` |

Notes to the table:

- **(a) FY2021 q4.** The CSV's State table has no As-of text: rows 168–169 read `By State or Territory` then `0`, an exported-formula artifact that also appears under COB, CBSA and Gender. The same report's other headings (rows 3, 306, 332) read `As of September 30, 2021`. The PDF companion's State page (pdfplumber p.5) reads `Count of Active DACA Recipients / By State or Territory / As of September 30, 2021` with `Georgia 19,630 Rhode Island 830`. The companion pairing in `resolve_companions` groups by `as_of_date`, so this is itself a cross-check of the CSV's date. MATCH.
- **(b) FY2022 q4 trap.** Line 40 of this PDF (and CSV line 41) is a note carrying the wrong year: `3) This report reflects … on or after Sep. 30, 2021 as of Sep. 30, 2021.` The `AS_OF` regex is anchored to the start of a heading line, so the note never reaches `as_of_date()`. That function found exactly one date, 2022-09-30, and gold carries 2022-09-30. PASS.

**Fiscal placement.** The interval method reproduced gold `(year, quarter)` for all 34 rows, including every October–December date → FY N+1 q1: 2018-11-30 → FY2019 q1, 2019-12-31 → FY2020 q1, and so on through 2025-12-31 → FY2026 q1.

**Contract pins.** The 34 `(year, quarter, DATE)` tuples in `as_of_date_matches_release` equal the gold rows exactly.

**Superseded snapshots.** Bronze State-table As-of reads:
- `6._…Demographics_-_Jan_31_2019.pdf`: `As of January 31, 2019` (FY2019 q2).
- `…Demographics_-_Apr_30_2019.pdf`: `As of April 30, 2019` (FY2019 q3).
- `DACA_Population_Data_Jan_31_2018.pdf`: the State table has no own As-of line. The document's single heading is `As of January 31, 2018` (line 3), and `Age as of 1/31/18` is not matched.

In every quarter that held two snapshots, gold carries the later date (2018-03-31, 2019-02-28, 2019-06-30), matching the later-wins rule.

### 4a Extreme rows (metric values unchanged; re-traced)

- **Global max, FY2018 q4 = 22180, `as_of_date` 2018-08-31.** `DACA_Population_Data_August_31_2018.csv` State section `Georgia,"22,180"` and `Grand Total,"699,350"`; PDF companion `Georgia 22,180`. MATCH.
- **Global min, FY2026 q3 = 14070, `as_of_date` 2026-06-30.** `active_daca_recipients_fy2026_q3_v1.xlsx` sheet `Demographics_FY26_State`, A3 `As of June 30, 2026`, row `Arizona | 16200 | Georgia | 14070`, `Total | | | 436350`. MATCH.
- **Per-year min/max** (manifest `metric_stats`, identical to the approved manifest) are all among the 34 matched rows above.

### 4b One ordinary entity per era

All values are from the table above. Both engines agree on each.

- Era 1: May 31 2018 (22,150).
- Era 2: Feb 28 2019 Demographics (21,480).
- Era 3: Sep 30 2019 (20,900).
- Era 4, left pair: Dec 31 2020 (20,380).
- Era 4, right pair: Sep 30 2022 (19,310).
- Era 4, full-table CSV: Sep 30 2021 (19,630).
- Era 5 with a drifting sheet name: FY2024 q1, sheet `Demographics - FY23 State` (17,430).

All MATCH.

### 4c Sentinel year-attribution

`year`, `quarter` and `as_of_date` all derive from the in-file As-of heading, never from the filename. The one trap (the FY2022 q4 note carrying 2021) is traced above. PASS.

### 4d Feasibility screen (state-only analogue)

Atlanta CBSA ≤ Georgia ≤ national total, re-extracted for all 34 published snapshots: `violations of Atlanta <= Georgia <= national: 0`. Atlanta/Georgia runs 0.696–0.727 and Georgia's share of the national total 0.0313–0.0334. The three 0.727 ratios (FY2017 q4, FY2024 q2, FY2024 q3) are unchanged from the approved review.

### 4e Dedup tie-break

- FY2018 q2: 2018-01-31 (21,410) against 2018-03-31 (21,880). Gold keeps 21880, dated 2018-03-31.
- FY2019 q2: 2019-01-31 (21,650) against 2019-02-28 (21,480). Gold keeps 21480, dated 2019-02-28.
- FY2019 q3: 2019-04-30 (21,360) against 2019-06-30 (21,110). Gold keeps 21110, dated 2019-06-30.

The later snapshot wins each time, and the new `as_of_date` makes the winner visible on the row. PASS.

### 4f Suppression

No Georgia State-table cell is `D` in any reading, so there is no served NULL, and `as_of_date` has 0 NULLs. N/A for served cells.

## Validation Cross-Read

- **`_validation.json`.** 20 pass / 0 fail / 0 warning. The following all pass:
  - `contract_parquet_schema` ("All 10 parquet file(s) match the contract")
  - `data_types`
  - `column_order`: `as_of_date` sits after `county_fips`, before the metric
  - `grain_uniqueness` (`['year', 'quarter', 'county_fips']`: `as_of_date` is correctly outside the grain)
  - `contract_quality_sql` ("All 9 contract quality checks pass")
  - `foreign_keys`
  - `geography_nulling`
  - `disclosure_control` (the topic is exempt)
- **Parquet.** The physical type of `as_of_date` is `date32[day]`.
- **Contract lint.** `datacontract lint` via `check_contracts.lint_and_type_guard` returns `[]` (no errors) with the new `logicalType: date`.
- **`schema_hash`.** `224ea3d8d0d0187f3cd2b8dc1a7eee55e12fd97627a48dcf516fee492d20a97e`.
- **§4b masking audit.** There are no `_null_*` helpers and no `masked_values` section. The only `strict=False` cast (`cast_readings`) is guarded: a NULL that is not a `D`, or any NULL total, raises. PASS.
- **§15b coverage.** The two new authored checks cover the new column's real invariants. I ran them on gold (both 0) and on in-memory mutants; no file was written. Every realistic `as_of_date` error is caught by at least one check:

  | Mutant | `as_of_date_in_fiscal_quarter` | `as_of_date_matches_release` |
  |---|---|---|
  | superseded date (2019-01-31) on FY2019 q2 | 0 | **1** |
  | 2019-12-31 labelled FY2019 q1 (calendar-year bug) | **1** | **1** |
  | 2018-05-31 "rounded" to 2018-06-30 | 0 | **1** |
  | NULL `as_of_date` | **1** | 0 (NULL compare; also blocked by `required: true`) |
  | off-by-one year (2025-06-30 on FY2026 q3) | **1** | **1** |
  | filled-in gap FY2023 q3 | 0 | **1** (plus coverage and gaps checks) |
  | dates swapped between FY2024 q1/q2 | **2** | **2** |

  The existing checks (county NULL, rounding to 10, known gaps, exact quarter grid) still cover the metric. Coverage is adequate. PASS.
- **Approved-baseline parity** (the meaningful comparison for this change):

  ```
  R2 prior hash : ef2e148ea6ad5c7e484302bcd4c32cef91af8b212de1b257c6a5cc34f3c2cecd
  approved hash : ef2e148ea6ad5c7e484302bcd4c32cef91af8b212de1b257c6a5cc34f3c2cecd
  local now hash: 84606cb50236285b8cf3723a6791f882039a1802ea41fbaaaaba1a83c5f1d56f
  prior rows 34 now rows 34
  non-as_of columns identical (values+dtypes): True
  added columns: ['as_of_date']
  removed columns: []
  ```

- **v1 parity output** (verbatim): `DIFFERS from v1 / v1: None / now: 84606cb50236285b8cf3723a6791f882039a1802ea41fbaaaaba1a83c5f1d56f`. `entry present: False`, so the verdict is **N/A — no v1 baseline**.

**Serving smoke tests** (local gold, in-process TestClient, working tree as found):

| Surface | Result |
|---|---|
| REST `/datasets/immigration/daca_recipients` | Serves `as_of_date` `type: date`, `role: categorical`, filter `requires_single_value: false` |
| REST `?year=2026` | Returns `"as_of_date": "2025-12-31"` and so on |
| REST `?as_of_date=2026-06-30` | Returns the single FY2026 q3 row |
| REST CSV export | `2026,q3,,2026-06-30,14070,` |
| REST Parquet export | Keeps `Date` |
| MCP `tools/call query_dataset` over `/mcp/` | HTTP 200 (FastMCP/pydantic serializes the date) |
| MCP `describe_dataset` | OK |
| Data Talk Excel (`excel.build_xlsx`) | OK |
| **Data Talk `data_result` SSE frame** | **Fails**: Fix 1 |
| Data Explorer | Only builds controls from `key_metric_grain_contributor` columns, so `as_of_date` adds no control. Not rendered, because no browser is available on this headless host |

## Cross-Era Consistency

- **Cross-year NULL sweep** over `quarter`, `as_of_date` and `num_active_recipients`: no FLAG and no INVESTIGATE lines. `as_of_date nulls: 0`.
- **Quarter-over-quarter ratios** (unchanged): 0.922–1.037. No jump over 10x and no reverting level shift. The largest moves track the national total from the same State table: FY2023 q4 −6.0% across the missing q3, FY2026 q2 −7.8%, FY2026 q3 −7.3%.
- **`as_of_date` spacing.** Consecutive gaps take the values {61, 90, 91, 92, 122, 183, 208} days:
  - 208 days is 2017-09-04 → 2018-03-31, spanning the FY2018 q1 gap and the superseded 2018-01-31.
  - 183 days is 2023-03-31 → 2023-09-30, spanning the FY2023 q3 gap.
  - 61 and 122 days are the pre-2019 month-end cadence.
  - Everything from 2019-06-30 on is 90–92 days.

  Dates rise strictly in (year, quarter) order.
- **Era boundaries** (1→2, 2→3, 3→4, 4→5) are smooth in both value and date, unchanged from the approved review.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | One cell per file plus the national total as a parse check. `as_of_date` is carried from the reading, not re-derived |
| Era routing | PASS | `detect_era` by table signature. Manifest `files_processed` is identical to the approved run |
| Filter logic logged + justified | PASS | 3 cross-check and 3 superseded rows each have a `record_filtered` reason; 10 skipped files are in `file_accounting` |
| Normalization map completeness | PASS | The `quarter` map covers all 12 months (`replace_strict`) |
| `strict=False` casts | PASS | `D` → NULL only; anything else raises. There is no Georgia `D` |
| Dedup keys + tie-break | PASS | Keys `year, quarter`; the later `as_of_ordinal` wins. The explicit drop runs before the collision guard |
| Year extraction / `as_of_date` | PASS | Line-anchored As-of heading, exactly one date per document, cast to `pl.Date`, and required non-null (`validate_output`). It equals the State-table heading on 34/34 rows and the contract pins on 34/34 |
| Reader refactor to `_readers` | PASS | `pdf_layout_lines` keeps the same `-layout -nopgbrk` flags, and `xlsx_sheet_grid` keeps the same suffix predicate plus headerless all-string load. Proof: every manifest section other than `generated_at` is identical to the approved run |
| §4b masks (5b) | N/A | None |
| Serving compatibility of the first `date` column | **FAIL** | Data Talk SSE cannot encode it: Fix 1 |

## Required Fixes

### Fix 1: Data Talk cannot serialize the new `date` column, so every Data Talk turn on this dataset aborts
- **Severity**: HIGH
- **Issue**: Gold and the contract are correct. `as_of_date` is the platform's first `date`-typed gold column, though, and Data Talk's `data_result` SSE frame cannot encode it:
  - `mcp_tools.query_dataset` returns rows holding `datetime.date` objects.
  - `executor._stored_result` stores those rows unchanged.
  - The orchestrator emits `yield fmt_sse("data_result", _data_result_event(...))` outside any `try`.
  - `fmt_sse` calls `json.dumps(data, ensure_ascii=False)` with no `default`, so it raises `TypeError`.

  The result is that the SSE stream dies mid-turn: no `message_error` frame and no answer. That would happen for any Data Talk question about DACA recipients once this gold and the 1.1.0 contract are live. Production is unaffected today because R2 gold has no `as_of_date` column. REST, MCP-over-HTTP and the Excel export handle the date correctly. The narrator's `rows:` line already uses `json.dumps(..., default=str)`.
- **Evidence**: Real Data Talk executor path (`execute_plan` on `{'topic': 'immigration/daca_recipients', 'year_min': 2025, 'year_max': 2026}` with `DATATALK_ENABLED=true`, no LLM call), then the orchestrator's own frame builder:
  ```
  kind: data | rows: 2
  row0: {'as_of_date': (datetime.date(2024, 12, 31), 'date'), 'num_active_recipients': (17540, 'int')}
  data_result frame: TypeError -> Object of type date is not JSON serializable
  ```
  For contrast, MCP `tools/call query_dataset` over HTTP returns 200, and REST returns `"as_of_date": "2025-12-31"`. `grep` finds no other `date`/`timestamp` column in any contract, so no other topic has exercised this path.
- **Location**: `src/datatalk/sse.py` `fmt_sse()`, reached through `src/datatalk/orchestrator.py` `_run_turn` (`data_result` emission) and `src/datatalk/executor.py` `_stored_result()`. **Not** `transform.py`.
- **Suggested fix**:
  - Serialize dates in the serving layer: `json.dumps(data, ensure_ascii=False, default=str)` in `fmt_sse`, or ISO-format `date`/`datetime` values in `_stored_result` so session rows are JSON-native.
  - Add a regression test in `tests/datatalk/` that encodes a `data_result` frame with a `date` cell.
  - Do **not** "fix" this by retyping `as_of_date` to a string in the transform. `date` is the right physical type, REST and MCP already emit ISO strings, and a retype would be a breaking contract change (2.0.0).
  - `fix-from-reviews` edits `transform.py` only, so this needs a separate platform change. Land it before the gold is copied to R2 and Railway restarted.

## Notes

- **Contract.** `schema_hash` `224ea3d8d0d0187f3cd2b8dc1a7eee55e12fd97627a48dcf516fee492d20a97e`; version 1.1.0; validation 20/0/0 with 9/9 quality SQL; gold 34 rows in 10 year partitions (`states.parquet` each); new local gold sha256 `84606cb5…`. `topic-status.yaml` still carries the prior `ef2e148e…` baseline, so the drift check will flag this topic until it is re-approved (expected).
- **`column_role: categorical`.** The emitter's `column_role` classifies every non-numeric, non-FK column as `categorical`, so `as_of_date` is served as a free categorical filter (`enum_enforced: false`, no `value_coverage`), even though its description calls it "not a breakdown". That is harmless: the Data Explorer ignores non-grain columns, MCP's `recommended_query` still requires only `quarter`, and the REST date filter works. Uncommitted work in the tree (`src/api/router_factory.py` `_validate_typed_filter`) adds typed validation for `?as_of_date=` values. I made no changes to it.
- **Prose nit (not a contradiction; not raised).** The `as_of_date` and `quarter` descriptions call 2017-09-04 one of the "irregular early month-end releases", but September 4 is not a month-end. `limitations` describes it precisely ("26 days short of the quarter's end"), and the structure doc uses the same loose wording.
- **Structure-doc nit (not served).** "Year representation" says "FY = calendar year of the snapshot, +1 for December snapshots". The correct rule is +1 for October–December, which the doc's own inventory (2018-11-30 → FY2019 Q1), the transform and the contract all use.
- **Carried from the approved review, not re-raised.** The FY2024 q2 Georgia dip (16,970; Atlanta/Georgia 0.727) is a faithful read of USCIS's published cell. It was adjudicated at approval with a "no change" default, and this change leaves it untouched.
- Scratch scripts live in the session scratchpad under `daca_asof/claude_review/` (not in the repo). The prior approved gold was read from R2 into that scratchpad and nothing was written to R2.
