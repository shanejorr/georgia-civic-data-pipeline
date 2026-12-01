# Data Review: refugee_arrivals

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Every gold value is correct. All 1,035 gold cells (15 fiscal years × 69 nationality values) match bronze. They were checked two ways, neither of which reuses the transform's reader or its OCR cache:
- FY2012–FY2020: the reviewer read the spreadsheets directly with `xlrd`/`openpyxl`.
- FY2021–FY2026: the reviewer rendered Georgia's pages with `pdftoppm` and read them visually. The OCR'd FY2022 and FY2024 pages were also re-read with the reviewer's own `tesseract` run.

Each year's `all` row equals the printed Georgia total (FY2025 has no printed state total, so there it equals the rows' sum). Every printed nationality row matches its gold cell, and every gold cell with no printed row is 0.

There is one required fix, LOW: an ambiguous count ("68 values … plus 'all'") in the served `limitations`. There is one LOW judgment call, about the nationality concept changing at FY2021 (`Nationality` → `PA Nationality`).

v1 parity: N/A. There is no v1 baseline for this topic; `docs/rebuild/v1-baseline.yaml` has no `immigration/state_rpc/refugee_arrivals` entry.

## Manifest Verification

Preconditions: artifacts fresh. Timestamps (UTC):

| Artifact | Timestamp |
|---|---|
| `transform.py` mtime | 01:43:36 |
| `_extract.py` mtime | 01:46:15 |
| manifest `generated_at` | 01:46:28 |
| `_validation.json` | 01:49:45 |

`_validation.json` shows `passed: true` (20 pass / 0 fail / 0 warning). The manifest has no `read_loss` section, so there were zero read-loss events. `check_bronze_freshness.py`: `PASS: all 15 bronze file checksums match; no unanalyzed files`.

| Column | Map entries | Bronze values seen | Unmapped | Gold values | Status |
|---|---:|---:|---:|---:|---|
| `nationality` | 75 | 74 | 0 | 69 (68 nationalities + `all`) | PASS |

`gold_values_produced` equals the contract `enum` exactly (69 values, incl. `all`) — **2c PASS**. `unmapped_count` 0 — **2d PASS**.

**2a completeness.** The structure doc's nationality list (110 Excel + PDF additions) is nationwide. The transform maps only Georgia's rows, so documented labels never seen are other states' nationalities, not a routing bug.

Independent check: the reviewer's own read of Georgia's block in all 15 reports gives 73 distinct printed labels. Adding `Total` gives the 74 in `bronze_values_seen`, and every one of them is mapped.

The one map entry never seen is `Georgia` → `georgia_country`, the country. It occurs only in other states' rows:
- FY2012 California 3 and Oregon 4
- FY2019 California 1 and Washington 25
- plus other years, and FY2025 page 1 at x0 74.6, which is the nationality column

It never appears in Georgia's block, so it is correctly absent from the vocabulary.

**2b semantic review — every entry.**

| Bronze label(s) | Gold | Correct? |
|---|---|---|
| `Afghanistan`, `Algeria`, `Bangladesh`, `Belarus`, `Bhutan`, `Burundi`, `Cambodia`, `Cameroon`, `Chad`, `China`, `Colombia`, `Cuba`, `Ecuador`, `Egypt`, `El Salvador`, `Eritrea`, `Ethiopia`, `Ghana`, `Guatemala`, `Guinea`, `Haiti`, `Honduras`, `India`, `Indonesia`, `Iran`, `Iraq`, `Jamaica`, `Kazakhstan`, `Kenya`, `Kuwait`, `Kyrgyzstan`, `Liberia`, `Mali`, `Moldova`, `Mongolia`, `Nepal`, `Nicaragua`, `Niger`, `Nigeria`, `Pakistan`, `Russia`, `Rwanda`, `Senegal`, `Sierra Leone`, `Somalia`, `South Africa`, `Sudan`, `Syria`, `Thailand`, `Togo`, `Turkey`, `Uganda`, `Ukraine`, `Uzbekistan`, `Venezuela`, `Vietnam`, `Yemen`, `Zimbabwe` (58) | the same name in snake_case (`el_salvador`, `sierra_leone`, `south_africa`, …) | Yes. Each is a direct rename of the country name. `niger` ≠ `nigeria` and `guinea` ≠ the other Guineas; all stay distinct |
| `Burma` | `burma` | Yes. RPC's name for Myanmar, stated in the contract |
| `Central African Republic`, `Central African..` | `central_african_republic` | Yes. The truncation is unambiguous: no other RPC label starts "Central African" |
| `Congo` | `congo` | Yes. This is the Republic of the Congo (Brazzaville), kept distinct from DRC. FY2024 prints both (Congo 17, Dem. Rep. Congo 531) |
| `Dem. Rep. Congo`, `Dem. Rep. Con..` | `dem_rep_congo` | Yes |
| `Gambia`, `The Gambia` | `gambia` | Yes. Same country; the Excel era prints `Gambia`, FY2024+ prints `The Gambia` |
| `Ivory Coast` | `ivory_coast` | Yes (Côte d'Ivoire) |
| `Korea, North` | `north_korea` | Yes. RPC's comma form is inverted correctly |
| `Palestine` | `palestine` | Yes. `Gaza Strip` never occurs in a Georgia row |
| `Republic of South Sudan`, `Republic of Sou..` | `republic_of_south_sudan` | Yes. The FY2021 and FY2023 PDFs contain no other "Republic of Sou…" label. RPC's South Africa label is plain `South Africa` (FY2025 prints both labels), so the truncation cannot be South Africa. Kept distinct from `sudan` |
| `Sri Lanka (Ceylon)`, `Sri Lanka (Ceyl..` | `sri_lanka` | Yes |
| `Georgia` (country) | `georgia_country` | Yes. The naming follows Shane's decision; the label never occurs in Georgia's rows |
| `Total` (state total row) | `all` | Yes. It is Georgia's total; the national `Grand Total` / `Total` row is dropped |

No entry is semantically wrong.

**2e Asian/PI conflation:** N/A. The script printed `SKIP: no demographic column`; the only categorical is `nationality`. **2f mutual exclusivity:** N/A for demographics. The nationality analogue passes: each truncated or variant label resolves to exactly one token, `map_nationalities` raises if two printed labels map to one token in a year, and the contract `all_equals_sum_of_nationalities` check passes.

**Row-count reconciliation** (manifest `row_counts`). "Georgia rows" = bronze − `filtered_explicit`, i.e. Georgia's total row plus its nationality rows (FY2025 has no total row). "Zero-filled" = 68 − nationality rows.

| FY | Bronze rows read | Filtered (other states + national) | Georgia rows | Georgia nationality rows | Gold | Zero-filled |
|---|---:|---:|---:|---:|---:|---:|
| 2012 | 812 | 783 | 29 | 28 | 69 | 40 |
| 2013 | 849 | 823 | 26 | 25 | 69 | 43 |
| 2014 | 851 | 820 | 31 | 30 | 69 | 38 |
| 2015 | 935 | 901 | 34 | 33 | 69 | 35 |
| 2016 | 1,024 | 992 | 32 | 31 | 69 | 37 |
| 2017 | 989 | 954 | 35 | 34 | 69 | 34 |
| 2018 | 731 | 707 | 24 | 23 | 69 | 45 |
| 2019 | 755 | 724 | 31 | 30 | 69 | 38 |
| 2020 | 633 | 612 | 21 | 20 | 69 | 48 |
| 2021 | 585 | 563 | 22 | 21 | 69 | 47 |
| 2022 (OCR, pp. 1–4) | 26 | 1 | 25 | 24 | 69 | 44 |
| 2023 | 1,118 | 1,084 | 34 | 33 | 69 | 35 |
| 2024 (OCR, pp. 1–6) | 44 | 1 | 43 | 42 | 69 | 26 |
| 2025 | 981 | 950 | 31 (no total row) | 31 | 69 | 37 |
| 2026 YTD | 106 | 104 | 2 | 1 | 69 | 67 |

The row counts reconcile exactly: 1 `all` + 68 vocabulary cells = 69 per year, and zero-filled cells = 68 − printed nationality rows, which matches `zero_filled_cells_by_year`. The manifest's derived `filtered` field (bronze − gold) reads 0 for FY2022/FY2024 and the "expansion factor" exceeds 1 there. That is expected: the OCR route reads only through Georgia's block, and the grid then zero-fills. The authoritative figures are the `filtered_explicit` numbers above.

**3b:** actual parquet rows = 1,035 = manifest `total_gold`. There are 15 `year=YYYY/states.parquet` files.

## Column Coverage

| Bronze column | Gold column | Verdict |
|---|---|---|
| `Placement State` / `Affiliate State Name` / `Actual Destination State Name` / `Actual Destin..` | (filter `Georgia`; `county_fips` NULL, `states.parquet`) | MAPPED. The state concept change is disclosed in `limitations` |
| `Nationality` / `PA Nationality` | `nationality` | MAPPED |
| `FY 20xx` (Excel) | `num_arrivals` | MAPPED. Named `num_arrivals` per Shane's decision (the doc proposed `num_refugee_arrivals`) |
| `Cumulative Total` / `Total` (Excel col D) | — | CORRECTLY EXCLUDED. `read_excel_report` raises if C ≠ D on any row; the reviewer's read asserted C == D on every Georgia row |
| `Oct` … `Sep` (PDF) | — | CORRECTLY EXCLUDED. The month grain is deferred by decision; months are read and used to verify every PDF row |
| `Grand Total` column (PDF) | `num_arrivals` | MAPPED |
| state `Total` row | `nationality = 'all'` | MAPPED |
| national `Total` / `Grand Total` row | — | CORRECTLY EXCLUDED. Used only as a reconciliation gate |
| fiscal year (title / filename) | `year` | MAPPED. Taken from the title period and checked against the filename `FY` |
| header block, footnotes, `Data as of` | — | CORRECTLY EXCLUDED. They go into `limitations` |

Gold columns are `year, county_fips, nationality, num_arrivals`. Each traces to bronze, and nothing is fabricated.

**Contract prose fidelity.** The served text agrees with `bronze-data-structure.md`, with no contradictions, on:
- fiscal-year semantics
- the FY2026 window 2025-10-01 → 2026-08-31
- the state-concept eras (Placement FY2012–FY2020 / Affiliate FY2021–FY2023 / Actual Destination FY2024+)
- no suppression
- the FY2025 no-state-total rule
- the `_updated` FY2024 re-issue
- all six `Data as of` stamps
- the Doe v. Trump note
- the SIV exclusion

The SIV exclusion is corroborated beyond the Excel footnote. Every national total equals the official USRAP refugee-admissions figure for its year (e.g. FY2022 25,465, FY2023 60,014, FY2024 100,034), so Afghan SIV arrivals are not in these counts.

The one internal inconsistency found is Fix 1, the 68/69 count.

## Value-Level Spot Checks

All traces compare the reviewer's own bronze read with gold. In addition to the traces below, **every** Georgia cell in all 15 years was compared. The summary line per year was:

```
FY2012 [xls] bronze total=2520 rows=28 sum=2520 | gold all=2520 nonzero parts=28 -> MATCH
FY2013 [xls] bronze total=2710 rows=25 sum=2710 | gold all=2710 nonzero parts=25 -> MATCH
FY2014 [xls] bronze total=2694 rows=30 sum=2694 | gold all=2694 nonzero parts=30 -> MATCH
FY2015 [xls] bronze total=2889 rows=33 sum=2889 | gold all=2889 nonzero parts=33 -> MATCH
FY2016 [xls] bronze total=3017 rows=31 sum=3017 | gold all=3017 nonzero parts=31 -> MATCH
FY2017 [xls] bronze total=1872 rows=34 sum=1872 | gold all=1872 nonzero parts=34 -> MATCH
FY2018 [xls] bronze total=829 rows=23 sum=829 | gold all=829 nonzero parts=23 -> MATCH
FY2019 [xls] bronze total=1189 rows=30 sum=1189 | gold all=1189 nonzero parts=30 -> MATCH
FY2020 [xls] bronze total=375 rows=20 sum=375 | gold all=375 nonzero parts=20 -> MATCH
FY2021 [rendered page, read visually] bronze total=385 rows=21 sum=385 | gold all=385 nonzero parts=21 -> MATCH
FY2022 [rendered page, read visually] bronze total=818 rows=24 sum=818 | gold all=818 nonzero parts=24 -> MATCH
FY2023 [rendered page, read visually] bronze total=2227 rows=33 sum=2227 | gold all=2227 nonzero parts=33 -> MATCH
FY2024 [rendered page, read visually] bronze total=3227 rows=42 sum=3227 | gold all=3227 nonzero parts=42 -> MATCH
FY2025 [rendered page, read visually] bronze total=1442 rows=31 sum=1442 | gold all=1442 nonzero parts=31 -> MATCH
FY2026 [rendered page, read visually] bronze total=286 rows=1 sum=286 | gold all=286 nonzero parts=1 -> MATCH
```

"MATCH" means three things: every printed row equals its gold cell under the reviewer's own label→token rule; `all` equals the printed total; and no gold cell is nonzero without a printed row.

**Extreme rows (4a)**

| Trace | Bronze (quoted) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max `all` | FY2024 PDF p.5 (rendered 300 dpi): `Georgia Total 247 320 198 278 426 267 194 263 177 215 234 408 3,227` | 3,227 | (2024, all) = 3227 | MATCH |
| Global min `all` | FY2026 YTD PDF p.1: `Georgia Total … 11 26 12 29 32 14 34 46 82 286` (no Nov), `South Africa … 286` | 286 | (2026, all) = 286 | MATCH (partial year, flagged) |
| Global max nationality cell | FY2015 xls, Georgia block from sheet row 187: `['', 'Burma', 963.0, 963.0]` | 963 | (2015, burma) = 963 | MATCH |
| 2nd-largest cell | FY2012 xls (Georgia row 178): `Bhutan 907` | 907 | (2012, bhutan) = 907 | MATCH |
| Global min nationality (zero-fill) | FY2026 report: Georgia's block has only `South Africa`, while `Afghanistan` rows exist for other states | 0 | (2026, afghanistan) = 0 | MATCH |

**Ordinary traces, one per era (4b)**

| Era | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| X1 FY2015 xls | `Iraq 263` (Georgia block, row 187 onward) | (2015, iraq) = 263 | MATCH |
| X2 FY2020 xlsx | Georgia row 116; `Burma 128` | (2020, burma) = 128 | MATCH |
| P1 FY2021 PDF p.3 | `Dem. Rep. Con.. 5 5 5 25 50 15 18 57 180` | (2021, dem_rep_congo) = 180 | MATCH |
| P1 FY2023 PDF p.6 (continuation) | `Georgia China … Apr 1 … 1` | (2023, china) = 1 | MATCH. The page-break label split is handled |
| P1-image FY2022 PDF p.4 (OCR) | rendered: `Syria 20 25 6 29 11 20 15 8 10 11 155`; the reviewer's own tesseract read `iss` for the total, and the months sum to 155 | (2022, syria) = 155 | MATCH |
| P1-image FY2022 (OCR re-read) | rendered `Afghanistan … Nov 5 …` (tesseract read `=`) | (2022, afghanistan) = 44 | MATCH |
| P2 FY2024 PDF p.6 (OCR) | `Venezuela 13 18 3 15 98 23 15 25 43 28 81 150 512` | (2024, venezuela) = 512 | MATCH |
| P2 FY2024 (OCR re-read) | rendered `Congo … 2 3 6 5 1 … 17` (tesseract read `3)`); `Nicaragua … 5 …` (read `Ss`) | congo 17, nicaragua 123 | MATCH |
| P2 FY2024 variant label | `The Gambia … Mar 2 … 2` | (2024, gambia) = 2 | MATCH |
| P3 FY2025 PDF p.3 | `Georgia Afghanistan 36 50 50 42 · 6 · … 184` (no state total row) | (2025, afghanistan) = 184; `all` 1442 = row sum | MATCH |
| P3 FY2025 | `South Africa … Sep 10 … 10` | (2025, south_africa) = 10 | MATCH |
| P4 FY2026 YTD | `South Africa 11 26 12 29 32 14 34 46 82 286` | (2026, south_africa) = 286 | MATCH |

The transform recorded 7 OCR cells as re-read: FY2022 Afghanistan Nov, Burma Feb, DRC Jun, Honduras Sep, and Syria's total; FY2024 Congo Feb and Nicaragua Mar. The reviewer checked each against the rendered page. The rendered digits are 5, 5, 4, 3, 155, 3 and 5, which equal the manifest's `reread_values`. No row was left doubtful (`null_cells: []`).

**4c Sentinel year-attribution:** PASS. The year is parsed from each report's title period by `_fiscal_period`, checked against the filename `FY` by `FILENAME_FY_RE`, and each Excel value header `FY 20xx` must equal the title year. The FY2026 file has no FY in its name; its title `October 1, 2025 through August 31, 2026` gives FY2026, and gold `year = 2026` holds its 286. No bronze string carries a second embedded year.

**4d Aggregate reconciliation:** PASS.
- Georgia's `all` comes from bronze in 14 years. In every one of them the printed total equals the sum of the printed nationality rows (reviewer's read, table above).
- FY2025, the one derived year, is a straight sum of printed integer counts, with no averaging. The FY2025 report's nationality rows reconcile to the national `Grand Total` 38,102 (manifest reconciliation).
- The reviewer's Excel read reproduced the national totals: 58,238 / 69,926 / 69,987 / 69,933 / 84,994 / 53,716 / 22,491 / 30,000 / 11,814.

**4e Dedup tie-break:** N/A. There are 15 files for 15 distinct fiscal years and no overlap year; manifest `superseded_reports: []`.

**4f Suppression semantics:** N/A. RPC publishes exact counts and has no suppression markers; the validator's `no_suppression_markers` check passes. Gold has 0 NULLs.

## Validation Cross-Read

`_validation.json`: passed, 20 pass / 0 fail / 0 warning. `contract_parquet_schema` (15 files), `contract_quality_sql` (8 checks), `grain_uniqueness` (`['year','county_fips','nationality']`) and `foreign_keys` (`county_fips -> counties: no populated keys`) all pass. `disclosure_control` passes: `refugee_arrivals` is listed in `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` with the comment "State Department (RPC) published tables" (`src/utils/validators.py:282,293`). Contract `schema_hash`: `c88782239d7319c3ef448270d77ef052934fbbd4fc0ea1693f86545aed3d39d7`.

**§4b masking audit:** PASS, with nothing to audit. There are no `_null_*` helpers in `transform.py` or `_extract.py`, the manifest has no `masked_values` section, and `null_cells` is `[]`. `null_meaning` is limited to the OCR-doubtful case, with none in this release.

**§15b coverage:** PASS. The authored checks cover the topic's real invariants:
- `all_equals_sum_of_nationalities` (the partition sum)
- `complete_grid_every_year` (the structural grid)
- `state_rows_only`
- `no_null_outside_doubtful_cells`
- `georgia_totals_match_rpc` (pins the published series and the exact year set)

Auto-derived checks cover the enum and non-negativity. No obvious invariant is missing.

**v1 parity (verbatim):**
```
baseline entry: False
DIFFERS from v1
  v1:  None
  now: 4e1ec7dcf1b7a46c79497120d42d82dce392acd17e81467f92a9df948dce20b4
```
→ **N/A — no v1 baseline.** The "DIFFERS" line is an artifact of the missing entry (`v1: None`). This is a new immigration topic, and the baseline predates the domain.

## Cross-Era Consistency

- **Overlap years:** none. There is one report per fiscal year.
- **Era-boundary continuity (3d).** Georgia's share of U.S. arrivals, by year:

  | FY | Georgia share |
  |---|---|
  | 2012 | 4.33% |
  | 2013 | 3.88% |
  | 2014 | 3.85% |
  | 2015 | 4.13% |
  | 2016 | 3.55% |
  | 2017 | 3.48% |
  | 2018 | 3.69% |
  | 2019 | 3.96% |
  | 2020 (X2) | 3.17% |
  | 2021 (P1) | 3.37% |
  | 2022 (OCR) | 3.21% |
  | 2023 | 3.71% |
  | 2024 (OCR) | 3.23% |
  | 2025 (P3) | 3.78% |
  | 2026 YTD | 2.22% |

  The share stays in a 3.2–4.3% band across every full year, including both OCR years and every reader switch. A page-break double count or a mis-OCR'd total would break it.
- **Large year-over-year moves:** 2019→2020 ×0.32, 2022→2023 ×2.72, 2025→2026 ×0.20. All of them track the national series: ×0.39, ×2.36, and a partial year plus the 2025 suspension, respectively. No move exceeds 10×, and there is no cumulative-publication (revert-next-year) signature.
- **Cross-year NULL sweep (3c):** `nationality ok: max null share 0.0`, `num_arrivals ok: max null share 0.0`. No column is NULL-heavy in any year.
- **Single-year nationalities:** 12 nationalities are nonzero in one year only: kuwait, ecuador, turkey, indonesia, north_korea, algeria, mongolia, nigeria, thailand, uzbekistan, kyrgyzstan, cambodia. All are 1–5 persons, and each was printed in that year's Georgia block (reviewer read), so none is a label typo creating a spurious token.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | The Excel reader requires 4 columns and C == D. PDF month cells are read and verified but not published; that is a documented decision |
| Era routing | PASS | The Excel era is chosen by sub-header signature and the PDF era by (route, state header). The manifest's `files_processed` eras (X1 ×8, X2, P1 ×2, P1-image, P2, P3, P4) equal the doc's era table |
| Filter logic | PASS | The only filter is Georgia-only (plus dropping the national row). It is recorded with its reason (`filtered_explicit_by_reason`: 10,019) |
| Normalization map completeness | PASS | The explicit fail-closed map covers every label in Georgia's block in all 15 years (reviewer read), with unmapped 0. Truncations are checked to be prefixes of their full label (`check_label_variants`) |
| `strict=False` casts | PASS | There are no polars `strict=False` casts. The `strict=False` occurrences are Python `zip()` calls in layout code. The Excel value cast `float(c)` is strict on purpose |
| Dedup keys + tie-break | PASS (no-op) | `select_reports` keeps the latest period end per FY. `assert_no_natural_key_collisions` runs, then `deduplicate_by_levels(sort_col="_report_as_of")` as a safety net. No FY has two reports |
| Year extraction | PASS | From the title period, cross-checked against the filename and the Excel `FY 20xx` header. The FY2026 partial window is pinned in `EXPECTED_PARTIAL_YEARS` |
| OCR block boundaries | PASS | The block starts at `Georgia Total` and ends at the next state's `Total` row. The reviewer's OCR of FY2022 p.4 (`Idaho Total … 453`) and FY2024 p.6 (`Hawaii Total 1 4 5`) confirms the same boundaries, and the counts and totals gates would catch a runaway block |
| Text-layer page-break duplicates | PASS | Georgia's straddling blocks match the rendered pages exactly: FY2023 pp.5–6 (33 rows) and FY2025 pp.3–4 (31 rows) |
| §4b masks (Step 5b) | N/A | No masks |

## Required Fixes

### Fix 1: `limitations` states the nationality vocabulary size ambiguously (68 vs 69)
- **Severity**: LOW
- **Issue**: The served `limitations` text reads "nationality is RPC's recorded nationality (68 values: every nationality with a Georgia arrival in any year, plus 'all' = Georgia's total)". The natural reading is 68 values *including* `all`. The column actually has 69 values (68 nationalities + `all`), and the same contract's `nationality_in_allowed_values` check says "one of the 69 canonical codes". REST, MCP `describe_dataset` and Data Talk ground on this text, so it can produce a wrong count answer.
- **Evidence**: The contract `enum` lists 69 values; manifest `nationality_vocabulary.values = 68` (without `all`); `gold_values_produced` has 69 entries. The contract text quoted above is from `contracts/immigration/refugee_arrivals.odcs.yaml` `description.limitations`.
- **Location**: `build_limitations()` in `transform.py`, the f-string `f"nationality is RPC's recorded nationality ({vocab_size} values: ..."`
- **Suggested fix**: Reword it to state both counts, e.g. `f"nationality is RPC's recorded nationality: {vocab_size} nationalities (every one with a Georgia arrival in some year) plus 'all' = Georgia's total ({vocab_size + 1} values)."` Then re-run the transform to re-emit the contract. This is prose only, so there is no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: Nationality concept may change at FY2021 (`Nationality` → `PA Nationality`)
- **Severity if confirmed**: LOW
- **Suspicion**: The FY2012–FY2020 spreadsheets head the column `Nationality`, while every FY2021+ PDF heads it `PA Nationality`, the principal applicant's nationality. If the PDFs count a whole case (family members included) under the principal applicant's nationality while the spreadsheets use each person's own nationality, the by-nationality series has a definitional seam at FY2021. The state `all` totals are unaffected. The contract discloses the FY2021+ heading, but the `nationality` column description opens with "The refugee's nationality as RPC records it". Neither it nor `limitations` says whether the pre-FY2021 counts use the same concept, so Data Talk could present FY2020→FY2021 nationality changes as comparable without caveat.
- **Evidence available**: The bronze headers: the Excel sub-header row `| Nationality | FY 20xx | …` and the PDF header `Affiliate State Name | PA Nationality | Oct … Sep | Grand Total`. The structure doc does not discuss the change.
- **Why uncertain**: RPC's reports do not define either heading. RPC may have always tabulated by principal-applicant nationality and only relabelled the column in the Tableau era. No overlap year exists to test this. Resolving it needs an RPC definition, which is not in bronze.
- **Location**: `contract_columns()` (`nationality` description) and `build_limitations()` in `transform.py`
- **If confirmed, suggested fix**: Add a sentence to `limitations` and the `nationality` description: "The FY2012–FY2020 reports head the column 'Nationality' without defining it; the FY2021+ reports count by principal-applicant nationality. RPC does not say whether the earlier reports used the same basis, so compare individual nationalities across FY2020/FY2021 with care." Prose only; no version bump.

## Notes

- **Contract `schema_hash`:** `c88782239d7319c3ef448270d77ef052934fbbd4fc0ea1693f86545aed3d39d7`. Gold SHA-256 (approve_topic hash): `4e1ec7dcf1b7a46c79497120d42d82dce392acd17e81467f92a9df948dce20b4`.
- **Validation:** 20 pass / 0 fail / 0 warning. The 8 contract quality checks all pass.
- **How the review verified independently:**
  - It did not use the transform's OCR cache or its readers.
  - Spreadsheets were read with `xlrd`/`openpyxl`.
  - PDF pages were rendered with `pdftoppm` into the scratchpad (never into bronze) and read visually: FY2021 p.3, FY2023 pp.5–6, FY2025 pp.3–4 and FY2026 p.1 at 200–300 dpi, and FY2022 p.4 and FY2024 pp.5–6 at 300 dpi.
  - FY2022 p.4 and FY2024 pp.5–6 were also run through the reviewer's own `tesseract 5.5.0 --psm 6`, which reproduced the same damaged tokens the manifest records (`=`, `&`, `a`, `S`, `iss`, `3)`, `Ss`).
  - FY2022's Georgia block sits entirely on page 4, not pages 3–4. The transform's `pages_read` "4 of 19" is consistent with that.
- **Bronze structure-doc inaccuracies (no gold impact; worth correcting when the doc is next touched):**
  - The Categorical Columns section and the P1 FY2023 extraction test say FY2023 Georgia has **35** nationality rows, but the doc's own list names 33 and the rendered pages show 33. `transform.py` pins 33 with a comment explaining why.
  - The doc and the transform comment say the country `Georgia` occurs as a nationality in "FY2012–FY2016, FY2018 and FY2025". It also occurs in **FY2019**: California 1, Washington 25.
- **Design conformance** with Shane's decisions:
  - key metric `num_arrivals` (`unit: count`)
  - fiscal `year` and no `month`
  - a single topic-local `nationality` categorical with `all`, and `georgia_country` naming
  - a complete grid with real zeros (`zero_is_real: true`)
  - state grain only (`county_fips` NULL)
  - `suppressed_to_null: false`, `default_detail: states`
  - the disclosure exemption

  All are confirmed in the contract's `customProperties` and in gold.
- **FY2026 is year-to-date** (through 2026-08-31). The transform stops by design when a newer monthly report or the FY2026 year-end file lands (`EXPECTED_PARTIAL_YEARS`, `georgia_totals_match_rpc`), so the pins must be re-read from the new source then.
