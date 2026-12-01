# Data Review: refugee_arrivals_monthly

**Date**: 2026-09-25
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The values are correct. I re-read every Georgia cell in all six source reports independently and compared each one to gold, with **0 mismatches**. For the four text-layer PDFs (FY2021, FY2023, FY2025, FY2026) I wrote a separate pdfplumber parser: it finds columns by clustering where the numbers sit, and it does not use the sibling's `_extract.py`. That covers 86 nationality rows plus the totals. For the two OCR'd reports (FY2022, FY2024) I transcribed the cached 300 dpi page renders by eye: 24 + 42 rows plus the Total rows, 0 mismatches. I did not re-run OCR. The FY2024 cached render is pixel-identical to a fresh `pdftoppm` render of the bronze, and the FY2022 one differs by at most 2 grey levels. When the months are summed by fiscal year, they match the approved sibling `refugee_arrivals` gold on all 414 (fiscal year × nationality) pairs. The sibling's gold still hashes to its approved baseline (`4e1ec7dc…`). The sibling-topic / calendar-year design holds up under scrutiny (see Cross-Era Consistency). Two LOW fixes remain, both in served contract text: the `month` enum is listed in fiscal order, and the limitations say "2026 January-08". v1 parity: N/A (no v1 baseline for this domain).

## Manifest Verification

Preconditions: FRESH (transform mtime 03:13:43Z < manifest 03:14:06.74Z ≤ validation 03:14:06.94Z). `_validation.json` passed = true (20 pass / 0 fail / 0 warning). `read_loss`: 0 events (section absent). `scripts/check_bronze_freshness.py immigration state_rpc refugee_arrivals_monthly`: "PASS: all 6 bronze file checksums match; no unanalyzed files".

| Column | Map entries | Bronze values seen | Unmapped | Status |
|---|---:|---:|---:|---|
| `month` | 12 | 12 (`Oct`…`Sep`) | 0 | PASS |
| `nationality` | 75 (the sibling's full `RAW_LABEL_MAP`) | 55 | 0 | PASS |

**`month` map (all 12 entries).** Each fiscal month maps to its calendar month number: `Oct→10`, `Nov→11`, `Dec→12`, `Jan→01` … `Sep→09`. The year offset in `FISCAL_TO_CALENDAR` is −1 for Oct–Dec and 0 for Jan–Sep. That is correct because FY N runs from 1 Oct of year N−1 to 30 Sep of year N. I confirmed it by converting independently: for example, FY2021 `Nov` 16 → gold `2020-11` all = 16, and FY2026 `Dec` 11 → gold `2025-12` all = 11. `gold_values_produced` (01–12) matches the contract enum. `all` is added by `build_grid` and so does not appear in the manifest map.

**`nationality` map: every entry actually seen, checked for meaning.**

| Bronze label | Gold | Correct? |
|---|---|---|
| Afghanistan, Belarus, Bhutan, Burma, Burundi, Cambodia, Cameroon, Chad, China, Colombia, Cuba, Egypt, El Salvador, Eritrea, Ethiopia, Guatemala, Guinea, Haiti, Honduras, Iran, Iraq, Ivory Coast, Jamaica, Kazakhstan, Kyrgyzstan, Liberia, Mali, Moldova, Nepal, Nicaragua, Niger, Pakistan, Palestine, Rwanda, Senegal, Somalia, South Africa, Sudan, Syria, Uganda, Ukraine, Venezuela, Vietnam, Yemen | snake_case of the same name | Yes, identity |
| Central African Republic / `Central African..` | `central_african_republic` | Yes. The truncated form is the only label with that prefix |
| Congo | `congo` (Republic of the Congo) | Yes. FY2024 Georgia prints `Congo` (17) and `Dem. Rep. Congo` (531) as separate rows, so `Congo` cannot mean the DRC |
| Dem. Rep. Congo / `Dem. Rep. Con..` | `dem_rep_congo` | Yes |
| Republic of South Sudan / `Republic of Sou..` | `republic_of_south_sudan` | Yes. FY2025 prints `South Africa` and `Republic of South Sudan` as distinct untruncated rows |
| Sri Lanka (Ceylon) / `Sri Lanka (Ceyl..` | `sri_lanka` | Yes |
| The Gambia | `gambia` | Yes (FY2024 spelling) |
| Total | `all` | Yes. Georgia's state Total row; for FY2025, which prints none, the sum of Georgia's rows (checked below) |

Map entries never seen here (`Georgia`→`georgia_country`, `Uzbekistan`, `Zimbabwe`, and others) belong to the sibling's FY2012–FY2020 vocabulary. They are unused, so they are harmless. `gold_values_produced` (50 + `all`) equals the contract enum (51 values), and every one of the 50 has at least one non-zero cell (query: "vocab values with no arrivals at all: 0"). 2e Asian/PI: **N/A**, because the table has no `demographic` column (script printed `SKIP: no demographic column`). 2f: **PASS, single convention**. `nationality` is a partition of `all`, which the authored quality SQL enforces.

**Row-count reconciliation.** Bronze counts are keyed by fiscal year and gold counts by calendar year. The manifest's `row_flow` note says so.

| Report (FY) | Bronze rows read | Georgia nationality rows | Georgia Total row | Filtered (other states + national) |
|---|---:|---:|---|---:|
| FY2021 (text) | 585 = 47 state totals + 537 nationality rows + 1 national | 21 | yes | 563 |
| FY2022 (OCR) | 26 (national + Georgia block) | 24 | yes | 1 |
| FY2023 (text) | 1,118 = 49 + 1,068 + 1 | 33 | yes | 1,084 |
| FY2024 (OCR) | 44 | 42 | yes | 1 |
| FY2025 (text) | 981 = 980 + 1 | 31 | no (summed) | 950 |
| FY2026 YTD (text) | 106 = 52 + 53 + 1 | 1 (South Africa) | yes | 104 |
| **Total** | **2,860** | 152 | 5 | **2,703** |

Gold is 51 nationality values × (months in window + 1 `all`) per calendar year. That gives 2020 = 51×(3+1) = 204, 2021–2025 = 51×13 = 663 each, and 2026 = 51×(8+1) = 459. The sum is **3,978**, which equals the parquet row count (3,978) and the manifest's `total_gold`. The per-year `filtered` values the manifest derives for 2023 (455) and 2025 (318) are just bronze − gold across two different year bases. They carry no meaning, and the `row_flow` note already warns about this. The explicit filter ledger (2,703) is the one that reconciles.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `Affiliate State Name` / `Actual Destination State Name` / `Actual Destin..` | `county_fips` (NULL) + state detail level | MAPPED (Georgia only) |
| fiscal year (title, checked against filename) + month header | `year`, `month` | MAPPED (calendar conversion verified) |
| `PA Nationality` | `nationality` | MAPPED |
| `Oct` … `Sep` cells | `num_arrivals` | MAPPED (blank = 0) |
| `Grand Total` column | — | CORRECTLY EXCLUDED (row reconciliation check; served by the sibling) |
| national `Grand Total` row, other states | — | CORRECTLY EXCLUDED (month-by-month national check only) |

Every gold column traces to bronze, with nothing fabricated. **Contract prose vs the structure doc:** I found no contradictions. Coverage, blank = 0, absent month = 0, no suppression, the change of state concept at October 2023, and the FY2025 Georgia total being a sum all agree with the structure doc. The report footnotes confirm the SIV and state-concept claims. FY2025 p.15 reads: "These values reflect Placement City/State for all Virtual R&P cases, and Affiliate City/State for all other cases". FY2026 p.3 reads: "Historical monthly arrivals are subject to change due to reconciliation." The "January-08" rendering is garbled rather than contradictory (Fix 2).

## Value-Level Spot Checks

**Full-coverage comparison (beyond sampling).**
- **Text-layer reports.** An independent pdfplumber re-read of Georgia's block (columns from x-centre clustering, rows from `top` clustering, page-continuation rows merged) was compared cell by cell to gold after my own fiscal→calendar conversion. The script printed "FY2021: 21 nationality rows … FY2023: 33 … FY2025: 31 … FY2026: 1 … PROBLEMS 0". The Georgia monthly totals it re-derived are `[0,16,11,5,13,6,7,46,65,44,34,138]`, `[85,109,119,80,80,269,191,189,262,172,240,431]`, `[307,334,440,339,0,7,0,0,0,5,0,10]` and `[0,11,26,12,29,32,14,34,46,82]`. These match the pins `EXPECTED_GEORGIA_MONTHS`.
- **OCR reports.** I transcribed the cached page renders by eye (FY2022 p.4, FY2024 pp.5–6) and compared them with gold: "FY2022: 25 transcribed rows (incl. Total), mismatches: 0" and "FY2024: 43 transcribed rows (incl. Total), mismatches: 0". Each transcribed row sums to its printed Grand Total. The set of non-zero nationalities in gold matches the image exactly.
- **Sibling cross-check.** Gold months summed by fiscal year per nationality, compared with `refugee_arrivals` gold for FY2021+, gave "fy x nationality pairs compared: 414 mismatches: 0". The sibling has no NULLs in FY2021+.

**Extreme rows (traced first).**

| Gold cell | Bronze | Verdict |
|---|---|---|
| Max nationality-month: `2023-09 syria` = 180 | FY2023 p.6, Georgia `Syria`: Oct 10, Nov 9, Dec 4, Feb 4, Mar 8, Apr 13, May 20, Jun 62, Jul 36, Aug 45, **Sep 180**, Total 391 | MATCH |
| `2024-09 venezuela` = 150 | FY2024 (OCR) p.6 image: `Venezuela 13 18 3 15 98 23 15 25 43 28 81 150 │ 512` | MATCH |
| Max monthly `all`: `2024-12` = 440 | FY2025 `Dec`: sum of Georgia's 31 rows = 440 (no Total row). The national month check passed ("compared": "nationality rows", 12 months) | MATCH |
| Max calendar year: `2024 all/all` = 3,543 | FY2024 Jan–Sep (278+426+267+194+263+177+215+234+408 = 2,462) + FY2025 Oct–Dec (307+334+440 = 1,081) | MATCH |
| Min 0: `2020-10 all` | FY2021 Georgia `Total` row has no Oct cell (`Nov 16 Dec 11 … Sep 138 │ 385`); the national Oct is 1, in another state | MATCH |
| Min 0: `2025-10 all`, `2025-11 all` | FY2026 prints no `Oct` column (header `Nov … Aug Grand Total`); Georgia `Total` row has no Nov cell (`Dec 11 … Aug 82 │ 286`) | MATCH |
| Min 0: `2025-02`, `-04`, `-05`, `-06`, `-08` all | FY2025 Georgia rows are blank in those columns (the Feb column holds one number nationally) | MATCH |

**One ordinary entity per era.**

| Era | Bronze row | Gold | Verdict |
|---|---|---|---|
| P1 FY2021 (text) | `Dem. Rep. Con..`: Nov 5, Feb 5, Apr 5, May 25, Jun 50, Jul 15, Aug 18, Sep 57 │ 180 | `dem_rep_congo` 2020-10=0, 2020-11=5, 2020-12=0, 2021-01=0, 2021-02=5, 03=0, 04=5, 05=25, 06=50, 07=15, 08=18, 09=57 | MATCH |
| P1-image FY2022 (OCR) | `Ukraine`: Oct 4, Nov 3, Feb 8, Jul 6 │ 21 | `ukraine` 2021-10=4, 2021-11=3, 2021-12=0, 2022-01=0, 2022-02=8, 2022-07=6 | MATCH |
| P1 FY2023 (text) | `Afghanistan`: 22 8 23 10 8 24 25 31 11 9 26 17 │ 214 | `afghanistan` 2022-10=22 … 2023-09=17 (all 12 equal) | MATCH |
| P2 FY2024 (OCR) | `Afghanistan`: 46 38 18 40 34 28 12 41 11 52 29 32 │ 381 | `afghanistan` 2023-10=46 … 2024-09=32 (all 12 equal) | MATCH |
| P3 FY2025 (text) | p.4 (the state label is repeated): `Venezuela`: Oct 4, Nov 33, Dec 101, Jan 53 │ 191 | `venezuela` 2024-10=4, 2024-11=33, 2024-12=101, 2025-01=53, 2025-02=0 | MATCH |
| P4 FY2026 YTD (text) | `South Africa`: Dec 11, Jan 26, Feb 12, Mar 29, Apr 32, May 14, Jun 34, Jul 46, Aug 82 │ 286 | `south_africa` 2025-10=0, 2025-11=0, 2025-12=11, 2026-01=26, 2026-08=82 | MATCH |

- **4c year attribution: PASS.** The fiscal year is read from the report title and checked against the filename FY (`read_report`). The FY2026 YTD file has no FY in its name, and its period `2025-10-01 .. 2026-08-31` comes from the title. Calendar placement was verified above: FY2026 Dec → 2025-12, FY2021 Nov → 2020-11.
- **4d aggregates: PASS.** For every report that prints Georgia's `Total` row, that row equals the month-by-month sum of Georgia's nationality rows (re-derived independently; for OCR years, from the images). The FY2025 `all` is a sum, and it is confirmed by the national month check plus the pinned 1,442. The month-`all` rows are sums of months: 2020 = 27, 2021 = 358 + 137 = 495, 2022 = 681 + 313 = 994, 2023 = 1,914 + 765 = 2,679, 2024 = 3,543, 2025 = 361 + 11 = 372, 2026 = 275. All were recomputed from the pins and match gold.
- **4e dedup: N/A.** No calendar month is covered by two reports, `superseded_reports: []`, and the transform raises if dedup removes anything (it removed 0).
- **4f suppression: PASS.** RPC suppresses nothing. The blank and absent-column zeros are traced above.

## Validation Cross-Read

- `_validation.json`: 20 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` ("All 12 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` ("county_fips -> counties: no populated keys") all pass. `disclosure_control` passes, and the topic is listed in `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` (validators.py:307).
- `schema_hash`: `0df0c7f6ff6e0945ce73f0769e67c39e74ed80c32a7acfe44b28a6a75a8c1f49`.
- **§4b masking audit: PASS.** There are no `_null_*` helpers and no `masked_values` section. `fill_null(0)` in `build_grid` only zero-fills grid cells that have no printed row. That is the documented real zero, not a mask.
- **§15b coverage: PASS.** The authored checks cover state-only rows, the coverage window (both directions), a complete grid, month-`all` = Σ months, nationality-`all` = Σ nationalities, never NULL, the 71 pinned Georgia monthly totals, and fiscal-year sums = RPC's totals. There is one invariant a single-table SQL check cannot hold: per-nationality fiscal-year sums equal the sibling's values. It holds today (414/414) because both topics share one reader and row totals are reconciled per row.
- **v1 parity** (verbatim): `DIFFERS from v1 / v1: None / now: 2eb4f524d10fdabf1a4d45059350b849d956f9c4650e8d51e86959478ed4b35e`. The key is absent from `docs/rebuild/v1-baseline.yaml`, so the result is **N/A, no v1 baseline**.

## Cross-Era Consistency

- **NULL sweep: PASS.** No column is NULL in any year except `county_fips` (NULL by design).
- **Year-over-year levels.** Calendar totals are 27 (3 months), 495, 994, 2,679, 3,543, 372, and 275 (8 months). The 2024→2025 drop (9.5×) is real. Monthly `all` goes 339 in Jan 2025, then 0 / 7 / 0 / 0 / 0 / 5 / 0 / 10, the refugee-admissions suspension that took effect in late January 2025. The bronze confirms it (FY2025's Feb column holds one number nationally). This is not a scale error and not a cumulative-publication artifact.
- **Era boundaries.** The month grid is continuous across every report boundary. At October 2023 the state concept changes from affiliate state to actual destination state; that is stated in the `limitations` and `num_arrivals` description. Calendar 2023 therefore mixes the two concepts, and the limitations make this clear by giving the boundary as a month.
- **Design review (sibling topic keyed to calendar year + month): sound.**
  - (1) The serving layer already reads immigration `year` + `month` as calendar. `src/mcp/server.py:76` says "Immigration `year` is a CALENDAR year (some topics add a `month`)", and `src/datatalk/planner.py:88-90` says "immigration datasets use calendar years, and some also carry a month". The domain doc says `month` pairs with a calendar year. A fiscal `month` on the sibling would contradict all three.
  - (2) The conversion loses nothing, because each fiscal month is exactly one calendar month. The fiscal totals can still be recovered, and `fiscal_year_sums_match_rpc_totals` enforces that.
  - (3) Months exist only from FY2021. A month column on the sibling would give FY2012–FY2020 `all`-only coverage and change a served grain. Keeping the sibling byte-identical avoids that; its hash was verified as the approved `4e1ec7dc…`.
  - (4) The main cost is two served answers to "refugees in Georgia in 2024": 3,227 (FY) vs 3,543 (calendar). This topic's `limitations` cover it. The sibling's contract does not point back here (Judgment Call 1).
  - The partial end years (2020 Oct–Dec, 2026 Jan–Aug) follow the enforcement-topic precedent (ICE 2022 = Oct–Dec) and are stated in `limitations`.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only `Grand Total` and the rows of other states are dropped, both used as checks |
| Era routing | PASS | The month set is read from each header (FY2026 has no `Oct`), and unknown month headers raise. The sibling's reader routes text vs OCR. Verified by the full re-read |
| Filter logic logged + justified | PASS | `record_filtered` per report, 2,703 rows, reason recorded |
| Normalization map completeness | PASS | 0 unmapped. An unseen label raises (`replace_strict(default=None)`, then a null check) |
| `strict=False` casts | PASS | None in the transform |
| Dedup keys + tie-break | PASS | `select_reports` keeps the latest period end (no-op today), and the dedup safety net must remove 0 |
| Year extraction | PASS | Title FY checked against the filename. The calendar offset is verified |
| §4b masks | PASS | None |
| Month enum order | LOW | The enum is in fiscal order in a calendar-year table (Fix 1) |
| Limitations month rendering | LOW | "2026 January-08 only" (Fix 2) |

## Required Fixes

### Fix 1: `month` enum is in fiscal order on a calendar-year table
- **Severity**: LOW
- **Issue**: The contract's `month` enum (and so `value_coverage`, MCP `describe_dataset` and the Data Explorer month control) lists `'all', '10', '11', '12', '01', … '09'`. In a table whose `year` is a calendar year, that ordering is wrong: within calendar 2024, October is shown before January. It is also the only immigration month topic not in calendar order.
- **Evidence**: The contract enum is `['all', '10', '11', '12', '01', '02', '03', '04', '05', '06', '07', '08', '09']`. The other seven immigration month contracts (`ice_arrests`, `ice_detainers`, `ice_removals`, `ice_detention_stays`, `ice_detention_stints`, `eoir_case_outcomes`, `deportation_detainers`) all list `'01'`…`'12'`. `web/src/lib/dashboard/labels.ts:135` `orderEnumValues` "everything else keeps contract order", so the Data Explorer month control would list October first.
- **Location**: `MONTH_TOKENS` (transform.py §2, `[m for _, m in FISCAL_TO_CALENDAR.values()]`), which feeds `contract_columns` → `month.validValues`.
- **Suggested fix**: `MONTH_TOKENS = sorted(m for _, m in FISCAL_TO_CALENDAR.values())`. Then re-run the transform, which re-emits the contract. The topic is unapproved at 1.0.0, so no version bump is needed.

### Fix 2: served `limitations` render the last partial year as "January-08"
- **Severity**: LOW
- **Issue**: The coverage sentence that Data Talk, MCP and REST ground on reads "PARTIAL YEARS: 2020 holds October-December only and 2026 January-08 only (FY2026 is year to date (2025-10-01 through 2026-08-31))". The `{m1}` token is the two-digit month code, not a month name. The structure doc and the transform docstring both say "January-August".
- **Evidence**: The contract text, verbatim: `2026 January-08 only`.
- **Location**: `build_limitations`, the f-string `f" October-December only and {y1} January-{m1} only ({partial}), so"`.
- **Suggested fix**: Render the name, e.g. `calendar.month_name[int(m1)]` → "2026 January-August only". Optionally remove the nested parentheses: "(FY2026 is year to date, 2025-10-01 through 2026-08-31)".

## NEEDS_JUDGMENT

### Judgment Call 1: the served sibling contract does not point to this topic
- **Severity if confirmed**: LOW
- **Suspicion**: Once both topics are served, "how many refugees came to Georgia in 2024" has two grounded answers: 3,227 (FY2024, `refugee_arrivals`) and 3,543 (calendar 2024, this topic). This topic's `limitations` and `usage` name the sibling and explain the difference. The sibling's contract names nothing back, so a consumer landing on the annual topic (for example, a monthly question routed there) is never told that monthly or calendar figures exist.
- **Evidence available**: `grep -c refugee_arrivals_monthly contracts/immigration/refugee_arrivals.odcs.yaml` → 0. The name appears only in the sibling's manifest note and docstring (working-tree edits).
- **Why uncertain**: This is a catalog and product-copy decision that sits outside this topic's transform. The sibling must stay byte-identical, but contract prose is outside both `schema_hash` and gold, so adding a sentence would not break that guarantee.
- **Location**: `src/etl/immigration/state_rpc/refugee_arrivals/transform.py`, `write_contract` `usage=` / `build_limitations`.
- **If confirmed, suggested fix**: Add one sentence to the sibling's `usage`: "For arrivals by calendar month (October 2020 onward) use refugee_arrivals_monthly; its calendar-year totals differ from these fiscal-year figures." Then re-run the sibling transform and confirm `approved_gold_sha256` is unchanged.

## Notes

- `schema_hash`: `0df0c7f6ff6e0945ce73f0769e67c39e74ed80c32a7acfe44b28a6a75a8c1f49`. Validation: 20 pass / 0 fail / 0 warning, 12/12 contract quality checks.
- **Domain doc drift (for Shane, not the fix loop).** `src/etl/immigration/CLAUDE.md` § Year semantics says legal-status topics "use the federal fiscal year … These topics carry no `month`." This topic is the first legal-status exception: calendar year + month, because RPC's PDF-era reports publish months. The rationale is sound, but that paragraph should name the exception when the topic is approved. Approving it also adds a served monthly refugee series, so the org-wiki positioning note may need a coverage line.
- `description.purpose` hardcodes "October 2020 through August 2026", while `limitations` derives the window. A new report already stops the run through `EXPECTED_GEORGIA_MONTHS`, so the purpose text is only a maintenance item to update alongside the pins.
- OCR years were verified from the cached renders under `src/etl/immigration/state_rpc/refugee_arrivals/__pycache__/ocr_cache/<bronze sha256>/`. The cache directories are keyed by the same SHA-256 as the checksum table (`f092480c…`, `63ae2e25…`, confirmed with `sha256sum`). The FY2024 p.6 render is pixel-identical to a fresh `pdftoppm -r 300` render, and FY2022 p.4 differs only by grey-level rounding (max 2/255). I ran no tesseract.
- The manifest's per-year `filtered` / `expansion_factor` values are not meaningful here, because fiscal-year bronze is set against calendar-year gold. Use `filtered_explicit_by_reason` (2,703) and the table above.
