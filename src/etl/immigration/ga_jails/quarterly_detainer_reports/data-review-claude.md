# Data Review: quarterly_detainer_reports

**Date**: 2026-09-08
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The **numbers are right**. This topic has no bronze columns — every figure was
transcribed from the rendered page into `readings.csv` — so the review's centre of
gravity was value-level verification against the source documents themselves. I traced
14 filings (every global metric extreme, both dedup families, the facility sum, the
period override, all three parser-blind classes, and one filing per layout family /
file format) back to the cached page renders: **14 of 14 MATCH, digit for digit**,
including handwritten scans, a JPEG photo, a PNG infographic, an Excel workbook, and the
two documents whose PDF text layer is corrupt. The transcription record is exceptionally
disciplined — 36 distinct printed wordings for `num_inmates_booked` alone, all correctly
resolved; every non-statutory row the bronze doc warned about (foreign-born booked,
countries of origin, warrants for removal, offence breakdowns) is parked in
`extra_fields` and kept out of gold.

The nine Required Fixes are **metadata and disclosure**, not arithmetic. One is
functionally serious: `write_data_dictionary()` is never given `year_range=`, so the
contract ships `year_range: None-None`, the registry resolves the topic's coverage to
**0–0**, and `src/datatalk/executor.py` would pin `year = 0` on any un-yeared Data Talk
aggregate or ranking — returning zero rows on a dataset whose numbers are correct. The
rest are contract prose that the transform's own output refutes (an "about a fifth"
coverage claim that is really 2.9%, two `null_meaning` strings naming the wrong
sources), two undisclosed label ambiguities the transcriber explicitly deferred to this
review, and the missing authored quality check the bronze doc asked for by name.

**v1 parity: N/A — no v1 baseline.** `docs/rebuild/v1-baseline.yaml` contains no
`immigration/*` entries at all; the baseline predates the domain.

## Manifest Verification

### Categorical map

| column | entries | bronze seen | unmapped | status |
|---|---|---|---|---|
| `quarter` | 4 | `1`, `2`, `3`, `4` | 0 | PASS |

Full map review — every entry:

| bronze → gold | correct? |
|---|---|
| `1` → `q1` | YES — forms label it "Quarter 1 (January, February, March)"; verified on `fulton_2025_q3_p1.png`, `appling_2025_q1_p1.png`, `spalding_2025_q1_p1.png` |
| `2` → `q2` | YES — "Quarter 2 (April, May, June)"; corroborated by the explicit date ranges in Family B/D/G (`atkinson`: "from 04/01/2026 to 06/30/2026"; `hall_2026_q2`: "APRIL 1, 2026, through JUNE 30, 2026") |
| `3` → `q3` | YES — "Quarter 3 (July, August, September)"; verified on `fulton_2025_q3_p1.png` (☒ Quarter 3) and `barrow_2025_q3_p1.png` ("3rd Quarter Reporting (JUL-SEP 2025)") |
| `4` → `q4` | YES — "Quarter 4 (October, November, December)"; verified on `worth_2024_q4_p1.png` (radio filled on Q4) and `chatham_2025_q4_p1.png` ("4TH Quarter Reporting (Oct-Dec)") |

`gold_values_produced` = `["q1","q2","q3","q4"]` = the contract `enum` for `quarter`
(contract lines 128-142). `unmapped_count` = 0. **2a/2b/2c/2d all PASS.**

**2e Asian/PI conflation** — `N/A`. No `demographic` column; the validator's
`demographics` check records "No demographic column (skipped)". § 42-4-16 mandates five
counts and no demographic breakdown; the only race-adjacent fields any county publishes
(`HOME COUNTRIES / MEXICO`, `IMMIGRATION STATUS: ILLEGAL/LEGAL/UNDETERMINED`) are
`extra_fields` and correctly excluded.

**2f Mutual exclusivity** — `N/A`, same reason.

### Row-count reconciliation

| stage | rows | note |
|---|---|---|
| `readings.csv` | 354 | one row per (filing, reporting period); 323 documents, 8 of which carry several periods |
| explicit exclusions | −8 | 4 Douglas monthly JMS printouts, 3 Newton monthly-on-a-Q4-form pages, 1 Madison six-month filing |
| `total_bronze` (manifest) | **346** | ✓ 354 − 8 |
| republications collapsed | −5 | 4 Decatur bundle/individual pairs, 1 Forsyth page pair |
| facilities summed | −1 | Fulton 2025 Q3: county jail + East Point PD → one county row |
| `total_gold` (manifest) | **340** | ✓ 346 − 6 |
| actual parquet rows | **340** | ✓ **3b PASS** — `pl.read_parquet(...).shape == (340, 8)` |

Per-year: 2024 15/15, 2025 223→218, 2026 108→107. Expansion factors 1.00 / 0.978 / 0.991
— all ≤ 1 and fully explained by the 13 itemised `filtered_explicit_by_reason` entries.
Years present: 2024, 2025, 2026 = the whole collected window (2024 Q1 – 2026 Q2), and the
2024 rows are the 8 voluntary early filers the bronze doc's consideration 11 predicts
(Barrow Q1–Q4 plus Bartow, Cherokee, Clarke, Gilmer, Gwinnett, Oglethorpe, White, Worth
for Q3/Q4). **3a PASS.**

**3c cross-year NULL sweep**: no column is ~100% NULL in any year while populated in
others, and none is NULL in every year. **PASS** (script output: no flags).

**3d level continuity**: quarter-over-quarter state means move smoothly across all nine
adjacent pairs. Five >10× single-county jumps exist, every one traceable to a published
figure I verified or that `readings.csv` flags in its per-filing note:

| county | jump | verdict |
|---|---|---|
| Paulding 2025 q3→q4 inquiries 35→907 | the anomaly bronze consideration 9 names | preserved as published, correct (2026 Q1/Q2 continue at 912/912 and 901/901) |
| Dade 2025 q1→q2 booked 12→207 | `readings.csv` note: "12 total inmates booked in a quarter is implausibly low… transcribed as printed" | preserved; covered by the limitations' "a few appear to report a foreign-born or screened subtotal in the total-bookings row" |
| Upson 2025 q3→q4 booked 13→317 | same pattern; the q1 value 6 was verified handwritten on `upson_2025_q1_p1.png` | preserved, covered by the same clause |
| Burke 2025 q3→q4 responses 10→176 | published | preserved |
| Bartow 2025 q1→q2 illegal-alien 10→140 | Bartow's workbook layout changes between filings | preserved |

## Column Coverage

Derived from the bronze doc's Gold Schema Classification (there are no bronze columns —
these are document fields).

| document field | gold column | status |
|---|---|---|
| County of the filing jail | `county_fips` | MAPPED — FK resolves for all 91 keys; `13013`→Barrow, `13059`→Clarke, `13121`→Fulton, `13147`→Hart, `13269`→Taylor all verified against the counties dim |
| Reporting calendar year | `year` | MAPPED (`pl.Int32`) |
| Reporting quarter | `quarter` | MAPPED (`q1`–`q4`); `IMMIGRATION_DOMAIN_CONFIG["expected_column_prefix"]` was extended to admit it, with the reasoning in a code comment |
| § 42-4-16(a)(1) inmates booked | `num_inmates_booked` | MAPPED |
| (a)(2) LESC inquiries | `num_lesc_inquiries` | MAPPED |
| (a)(3) LESC responses | `num_lesc_responses` | MAPPED |
| (a)(4) responses indicating illegal alien | `num_responses_illegal_alien` | MAPPED — but see Fix 5 (two printed concepts share the column) |
| (a)(5) immigration detainers | `num_detainers` | MAPPED, `key_metric: True` |
| (a)(6) sworn affidavit | — | CORRECTLY EXCLUDED (prose, not a measurement) |
| Canonical reporting facility | — | **DELIBERATE DEVIATION, accepted.** The bronze doc proposes `reporting_facility` as a fact_key; the transform chose county grain and summed instead, which consideration 13 explicitly sanctions ("if county grain is chosen instead, the transform must deliberately sum every facility in the county rather than pick one"). Verified it sums rather than picks: Fulton 2025 Q3 = 5984+1605=**7589** booked, 50+9=**59**, 41+9=**50**, 19+9=**28**, 14+4=**18** — matches gold exactly. Disclosed in `limitations`, naming both East Point and Hartwell. |
| Facility name as printed | — | CORRECTLY EXCLUDED (OCR-noisy; kept in `readings.facility_header`) |
| Signer name / rank / date | — | CORRECTLY EXCLUDED (named individuals) |
| Total foreign-born inmates booked | — | CORRECTLY EXCLUDED — 24+5 occurrences parked in `extra_fields`; verified on `hall_2026_q2_p1.png` that the 371 foreign-born row was **not** read into `num_inmates_booked` (2450 was) |
| Country of citizenship / home country | — | CORRECTLY EXCLUDED — `HOME COUNTRIES / MEXICO` etc. in `extra_fields`; verified on `muscogee_2026_q2_p1.png` |
| Warrants for removal | — | CORRECTLY EXCLUDED — all 6 Forsyth quarters in `extra_fields`; `num_detainers` correctly reads `Detainers for Immigration & Customs Enforcement` instead |
| Immigration status / offence breakdown | — | CORRECTLY EXCLUDED — verified on `gwinnett_2026_q2_p1.png` that the O.C.G.A. 42-1-11.4 block (ILLEGAL 804 / LEGAL 681 / UNDETERMINED 321, AGGRAVATED ASSAULT 41…) did not leak; note 804 also appears as the legitimate (a)(4) value on the same page and the correct one was taken |
| Annual totals printed alongside | — | CORRECTLY EXCLUDED (Barrow only) |

No fabricated columns: gold has exactly the 8 columns above.

### Label audit (the substitute for a bronze-column map)

Because a "map entry" here is *printed label → gold column*, I enumerated every distinct
label recorded in `readings.csv`: 36 for `num_inmates_booked`, 33 for
`num_lesc_inquiries`, 27 for `num_lesc_responses`, 36 for `num_responses_illegal_alien`,
30 for `num_detainers` — **162 label→column assignments, reviewed individually.**
158 are unambiguously correct (including the sic misspellings `Inquires` (16+29+14),
`Numer of Inmates Booked`, `Total Number of LESC Rosponses Received`,
`Total Number of Immigra on Detainers issued by USDHS`, and the vocabulary drifts
`Immigration Alien Queries` → (a)(2) and `Holds placed by ICE` → (a)(5), both of which
the bronze doc sanctions).

Four are not, and are Fixes 5 and 6:
`Total # of Responses of Foreign-Born` / `Total Number of Responses of Foreign- Born`
→ `num_responses_illegal_alien` (14 filings), and `Detainers / Confirmations` → **both**
`num_responses_illegal_alien` and `num_detainers` (4 filings).

## Value-Level Spot Checks

Every verdict below was reached by opening the cached page render
(`.detainer-extract-cache/rendered/…`) and reading the printed figures.

### Extreme rows (4a)

| # | gold row | metric extreme | source | printed on the page | gold | verdict |
|---|---|---|---|---|---|---|
| 1 | 2026 q2 · 13135 Gwinnett | **global max** `num_detainers` 507 **and** `num_responses_illegal_alien` 804 | `gwinnett_2026_q2_p1.png` | "The report period is from March 30, 2026, through June 29, 2026" · Total Number of Inmates **7157** · LESC Inquires **1813** · LESC Responses Received **1807** · LESC Responses Indicating Foreign-Born Inmates are Illegal Alien **804** · Immigration Detainers Issued **507** | 7157 / 1813 / 1807 / 804 / 507 | **MATCH** |
| 2 | 2025 q3 · 13121 Fulton | **global max** `num_inmates_booked` 7589 (a derived sum) | `fulton_2025_q3_p1.png` + `fulton_2025_q3_v2_p1.png` | County: "Calendar Year: 2025 / ☒ Quarter 3" · Booked **5,984** · Inquiries **50** · Responses **41** · Illegal Alien **19** · Detainers **14**. East Point: "3RD Quarter Reporting (July through September 2025)" · Booked into the East Point Jail **1605** · Inquiries **9** · Responses **9** · Foreign-Born **9** · Detainers **4** | 7589 / 59 / 50 / 28 / 18 | **MATCH** (sum, not pick) |
| 3 | 2025 q1 · 13293 Upson | **global min** `num_inmates_booked` 6 | `upson_2025_q1_p1.png` | "[AGENCY]" header · Calendar Year 2025 · ☒ Quarter 1 · handwritten **6 / 6 / 6 / 5 / 5** | 6 / 6 / 6 / 5 / 5 | **MATCH** |
| 4 | 2024 q3 · 13015 Bartow | **global max** `num_lesc_inquiries` **and** `num_lesc_responses` 2492 | `bartow_2024_q4.xlsx` (`data_only=True`) | "This report is form July 1, 2024 through October 1, 2024" · `Total number of Inmates Booked` **2492** · `Total Number of LESC Inquires` **2492** · `Total Number of LESC Responses received` **2492** · `…Indicating Foreign-Born Inmates are illegal allen (Unlawful Entry)` **2** · `Total number of Immigration Detainers issued` **2**. Also present and correctly excluded: `Total number of Foreign-born Inmates Booked` 452 | 2492 / 2492 / 2492 / 2 / 2, year 2024 q3 | **MATCH** |
| 5 | 2024 q4 · 13321 Worth | **global min** of four metrics (0) | `worth_2024_q4_p1.png` | Calendar Year: 2024 · Q4 radio filled · **196 / 0 / 0 / 0 / 0** | 196 / 0 / 0 / 0 / 0 | **MATCH** — confirms `zero_is_real: true`: a printed 0 is a real "we made no inquiries", not suppression |
| 6 | 2026 q2 · 13067 Cobb | max `num_detainers` among rows with a NULL | `cobb_2026_q2_p1.png` | Four bullets only, no (a)(3) row · booked **4,896** · inquiries **516\*** · "responses… is an illegal alien" **516** · detainers **221** | 4896 / 516 / **NULL** / 516 / 221 | **MATCH** — the 516/516 repeat really is printed twice by Cobb, and the missing (a)(3) is NULL not 0 |
| 7 | 2026 q2 · 13139 Hall | worst `detainers > illegal_alien` gap (139 vs 21) | `hall_2026_q2_p1.png` | "APRIL 1, 2026, through JUNE 30, 2026" · Inmates Booked **2450** · Foreign-Born Inmates Booked **371** · LESC Inquires **195** · LESC Responses Received **163** · …Illegal Alien **21** · Detainers Issued **139** | 2450 / 195 / 163 / 21 / 139 | **MATCH** — funnel violation is the county's own; 371 correctly not read as (a)(1) |

### Ordinary traces, one per layout family / file format (4b)

| family / format | file | printed | gold | verdict |
|---|---|---|---|---|
| A, handwritten scan (JPEG) | `appling_2025_q1.jpg` | Calendar Year 2025, ☑ Q1 · **224 / 14 / 11 / 6 / 6** | 224/14/11/6/6 | **MATCH** |
| C, prose affidavit | `barrow_2025_q3.pdf` | "3rd Quarter Reporting (JUL-SEP 2025)" · Inquires **80** · Responses **74** · Detainers / Confirmations **9** · "Total inmates booked 1st quarter- 1055" | 1055 / 80 / 74 / 9 / 9 | **MATCH** (see Fix 6 on the combined row; the "1st quarter" copy-paste is flagged in the reading note and correctly overridden by the heading + 10/01/2025 signature) |
| C, letterhead list | `clarke_2025_q1.pdf` | "1st Quarter Reporting (Jan-Mar 2025)" · booked **1654** · Inquiries **174** · Responses **174** · **Responses of Foreign-Born 96** · Detainers **11** | 1654/174/174/96/11 | **MATCH** on the digits (see Fix 5 on the label) |
| E, HTML accumulating table | `paulding_period_unknown.html` | six periods; 2025 Q3 **901/35/34/32/32**, 2025 Q4 **907/907/13/12/12** | identical, one gold row per period | **MATCH** — also matches the bronze doc's own Paulding table verbatim |
| G, Excel | `bartow_2024_q4.xlsx` | see trace 4 | | **MATCH** |
| H, alternate statistical report | `chatham_2025_q4.pdf` | "4TH Quarter Reporting (Oct-Dec)" · **3492 / 253 / 214** · no (a)(4) row · Detainers **93** | 3492/253/214/NULL/93 | **MATCH** — and confirms the reading beats the PDF's own corrupt OCR text layer, which reads 274 |
| A, corrupt text layer | `taylor_2025_q1.pdf` | ☒ Q1 2025 · **141 / 41 / 41 / 12 / 3** | 141/41/41/12/3 | **MATCH** — text layer says 47 responses; the page says 41; gold has 41 |
| image (PNG infographic) | `muscogee_2026_q2.png` | "SECOND QUARTER OF 2026 (APRIL 1ST – JUNE 30TH)" · Total Inmates Booked **2,104** · Foreign Nationals 17 · LESC Inquiries **63** · Answered LESC Inquiries **55** · Responses Indicating Illegal Alien **13** · Holds Placed by ICE **5** | 2104/63/55/13/5 | **MATCH**; countries-of-origin pie correctly excluded |

### 4c Sentinel year-attribution

`grep` finds year literals in `PERIOD_OVERRIDES`, `COVERAGE_FIRST/LAST`. Traced the one
override: `coffee_2026_q4.pdf` prints "Calendar Year: 2026" with Quarter 4 ticked and is
certified `001/06/2025`. Gold carries it as **2024 q4** (714 / 714 / 714 / 20 / 18) — the
signature date, not the year printed in the field. The manifest records it as a
`reclassified` event with the full reasoning. **PASS.**

Elbert is the harder case and is handled upstream: every Elbert *filename* is off by one
quarter (`elbert_2026_q3.pdf` is the 2026 Q2 form), and `readings.csv` records the
document's own checkbox with a MAJOR PERIOD DISAGREEMENT note on each. No gold row is
attributed from a filename or a URL path. **PASS.**

### 4d Aggregate reconciliation

The only aggregation is `sum_facilities`. One multi-filer county-quarter exists in the
whole corpus and it reconciles exactly (trace 2 above). No `.mean()` anywhere; NULL is
propagated rather than treated as 0 (`pl.when(col.is_null().any()).then(None)`). No
state rollup rows exist, so the county-vs-state variant is `N/A`. **PASS.**

### 4e Dedup tie-break

Two republication families; `collapse_duplicate_filings` raises on disagreement before
picking, so tie-break order is not load-bearing — but I verified the values agree anyway:

- **Decatur**: `decatur_2025_q1.pdf` is a 4-page bundle (Q1–Q4 2025);
  `decatur_2025_q1_v2.pdf` repeats Q2 and Q1; `decatur_2025_q3.pdf` / `_q4.pdf` repeat
  those quarters individually. All overlapping values identical (383/11/11/4/4 for Q1,
  436/5/5/1/1 for Q2, 511/10/10/9/9 for Q3, 354/19/18/5/5 for Q4). Gold has exactly 6
  Decatur rows, one per quarter. **PASS.**
- **Forsyth**: `forsyth_period_unknown.html` (2026 Q2 only) vs the 2026 Q2 block of
  `forsyth_period_unknown_v2.html` — both 1196 / 273 / NULL / 161 / 52. **PASS.**

### 4f Suppression semantics

There is no suppression scheme in this source (no markers; the validator's
`no_suppression_markers` check passes vacuously). NULL means "not reported", in two
distinct flavours, and I traced one of each:

- **Row absent from the form**: `cobb_2026_q2_p1.png` prints four bullets with no (a)(3)
  row → `num_lesc_responses` NULL. Verified. Same for Hart (no (a)(3)) and Forsyth (own
  vocabulary, no (a)(3)).
- **Row present, value non-numeric**: `spalding_2025_q1_p1.png` prints the word
  **PENDING** in the (a)(2) and (a)(3) value cells → both NULL, not 0. Verified. Q2/Q3
  print `N/A`. This flavour is **not** covered by the contract's `null_meaning` — Fix 4.

## Validation Cross-Read

`_validation.json`: **20 pass, 0 fail, 0 warning**, `passed: true`. `contract_parquet_schema`,
`contract_quality_sql` (7 checks), `grain_uniqueness` (`['year','quarter','county_fips']`),
and `foreign_keys` (`county_fips -> counties: all 91 keys resolve`) all pass, as
precondition 3 requires. `disclosure_control` records "No disclosure-control rule for
detail level 'counties'" — the topic is exempted **by name** in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` with a 12-line
justification (there is no person-level bronze; the source *is* a published government
aggregate the statute ordered onto a public website). I read the reasoning and agree:
this is the opposite case from ICE/EOIR and the exemption is correct.

`schema_hash`: `8bdd2bc85a9dfb0f472261a59e656a96e23531c61f996ad6cbaf436848a3153b`.
`version: 1.0.0`. `available_years: [2024, 2025, 2026]`, `year_gaps: []` — both correct.
`quarter` `value_coverage` is right and load-bearing: `q3` and `q4` are pinned
`last_year: 2026 → 2025`, so no consumer will suggest 2026 Q3/Q4, which do not exist.

**Freshness**: transform mtime `2026-09-08T11:18:41Z` < manifest `11:18:48Z` <
validation `11:18:57Z` (re-stamped `11:20:27Z` mid-review by a concurrent run, same
result). FRESH. `read_loss`: section absent = 0 events.

**Bronze freshness gate** (re-run): `PASS: all 324 bronze file checksums match; no
unanalyzed files`.

### §4b masking audit

One `_null_*`-equivalent helper exists: `NON_STATUTORY_BOOKED` (Hartwell).

| requirement | status |
|---|---|
| recorded in the manifest's `masked_values` | **FAIL** — no `masked_values` section exists. `record_masked` never fires because `readings.csv` already carries NULL for that cell, so `masked` computes 0. See Fix 8. |
| handling documented in the column `description` / `null_meaning` | PASS — `num_inmates_booked.null_meaning` names Hartwell and "criminal aliens booked" explicitly |
| range guard present | PASS — `unit: count` derives `>= 0`, enforced by `num_inmates_booked_non_negative` |

### §15b coverage judgment

The `quality` list holds **only the 7 auto-derived checks** (`non_empty`,
`quarter_in_allowed_values`, five `*_non_negative`). No authored cross-column invariant
exists, even though the bronze doc asks for one by name. See Fix 7.

### v1 parity

```
baseline exists: True
entry present: False
immigration keys: []
```

**N/A — no v1 baseline.** `docs/rebuild/v1-baseline.yaml` has no `immigration/*` entries;
the baseline predates the domain, exactly as the skill anticipates for non-education
topics.

## Cross-Era Consistency

There are no year-based eras — the series is under two years old. The analogue is
**layout family**, and I checked all eight (A, B, C, D, E, F, G, H) plus all five file
formats; traces above cover A, C, E, G, H and the image/XLSX/HTML/DOCX paths, and the B
and D families are covered by the Atkinson and Gwinnett/Hall traces.

- **Overlap "years"**: the two republication families (Decatur, Forsyth), both verified
  agreeing above.
- **Coverage composition, not trend**: state-level `num_detainers` mean rises 10.8 → 13.2
  → 14.4 → 15.6 → 20.8 → **32.4** across 2025 Q1 – 2026 Q2, while the county count moves
  58 → 53 → 55 → 52 → 48 → 59. Gwinnett alone (313 then 507 detainers) supplies ~8.6 of
  the final quarter's 32.4. This is disclosed — `limitations` says a statewide total over
  time "would trace the sweep's reach as much as any trend" — so it is **explained, not a
  finding**. No >10× jump appears at any adjacent quarter pair at state level.
- **Funnel integrity by link** (37 rows / 10.9% violate somewhere):
  `inquiries > booked` 1 · `responses > inquiries` 6 · `illegal_alien > responses` 10 ·
  `detainers > illegal_alien` 20 · **`detainers > booked` 0 / 340**. That last one is the
  invariant Fix 7 asks to author.
- **Cross-year NULL sweep**: clean, no era-localised rename signature.

## Transform Logic Risks

| risk | severity | details |
|---|---|---|
| Silent column drops | PASS | No bronze columns. All 31 `readings.csv` columns are accounted for: 9 feed gold, 12 are evidence (`period_label`, `date_range`, `calendar_year_field`, `checked_quarter`, `signature_date`, 5 `*_label`, `facility_header`, `county_name`), 5 are `*_null_reason`, and `extra_fields` / `confidence` / `source` / `notes` are provenance. |
| Era routing correctness | PASS | No eras; per-family handling lives in the transcription, and `_extract.py` re-parses independently as a cross-check |
| Filter logic logged + justified | PASS | All 13 filtered rows carry a per-file reason on the manifest. The 8 exclusions are the right call: the 3 Douglas monthlies sum exactly to the Q2 quarterly form Douglas also filed (699+790+705 = 2,194 inquiries), proving they are components not quarters; Newton's Oct and Nov pages both print 336 bookings, proving they cannot be assumed to partition Q4 |
| Normalization map completeness | PASS | 4/4 quarters, `unmapped_count: 0`, `replace_strict` on `FACILITY_OVERRIDES` raises on an unknown key |
| `strict=False` casts | PASS | `cast(pl.Int64, strict=False)` is applied to the 5 metrics + `stated_year`/`stated_quarter`. I re-read `readings.csv` with the raw `csv` module: **0 non-integer cells** across all 354 rows × 9 numeric columns, so nothing was silently NULLed. Blank counts (5/3/15/10/0 + 1 blank `stated_quarter`) reconcile exactly with the recorded `*_null_reason` values and the Madison exclusion. |
| Dedup keys + tie-break | PASS | Keys `(county_fips, year, quarter, reporting_facility)`; disagreement **raises** rather than picking, so `.first()` is never a silent choice |
| Year extraction | PASS | Always from the document (via `readings.stated_year`), never the filename or URL path — the trap bronze consideration 4 names. Elbert's off-by-one filenames and Coffee's impossible 2026 Q4 both resolve correctly. |
| §4b mask recording | **FLAG** | Fix 8 |
| Second period override bypasses `PERIOD_OVERRIDES` | **FLAG** | Fix 9 |
| Parser cross-check | PASS | 664/668 fields agree (99.4%) on 150 machine-readable single-period documents; 0 hard conflicts. I re-ran it: all 8 disagreements fall on `PARSER_BLIND` files, and I verified the two that matter visually (Chatham 214 not 274; Taylor 41 not 47) — **the readings are right and the machine text is wrong in both cases**, which is the transform's central premise, demonstrated. |

## Required Fixes

### Fix 1: `year_range` is never passed — the topic ships year coverage `0–0` and Data Talk would pin `year = 0`
- **Severity**: HIGH
- **Issue**: `write_data_dictionary()` is called without `year_range=`, so the emitter
  falls back to `yr = year_range or [None, None]` and writes the literal string
  `None-None`. `_parse_year_range` in `src/api/registry.py` then fails `int("None")` and
  returns `(0, 0)` — an **int**, not None. Every serving surface reads 0–0, and one of
  them acts on it. It also suppresses the contract's example queries.
- **Evidence**:
  ```
  contracts/immigration/quarterly_detainer_reports.odcs.yaml:351
  - property: year_range
    value: None-None
  ```
  Every peer: `eoir_case_outcomes 1997-2026`, `ice_arrests 2022-2026`,
  `ice_detainers 2022-2026`, … `quarterly_detainer_reports None-None`.
  ```
  $ spec_from_contract(...) -> year_min 0 year_max 0
  type(year_max)= <class 'int'> value= 0
  spec.year_max is not None -> True
  ```
  Consequences, each in code:
  - `src/datatalk/executor.py:353-359` — `if no_years and "year" not in group_by and
    spec.year_max is not None: common["year"] = spec.year_max`. `0 is not None` is True,
    so an un-yeared Data Talk `aggregate` pins `year = 0` → **zero rows**. Same at
    `:374-375` for the top/bottom-N ranking path.
  - `src/datatalk/digest.py:80` — `years = f"{spec.year_min}-{spec.year_max}"` puts
    `years: 0-0` in the cached catalog digest the planner reads.
  - `src/api/router_factory.py:156` — the REST route description renders
    `**Year coverage:** 0–0`.
  - `src/api/routers/datasets.py:43-44` and `src/mcp/serializers.py:96-97,147-148` —
    catalog and `describe_dataset` serve `year_min: 0, year_max: 0`.
  - `src/utils/contract_emitter.py:1178-1179` — `_build_example_queries` returns `[]`
    when `year_max is None`, which is why this contract alone carries
    `example_queries: []` while all seven peers carry 2–3.
  Note `available_years: [2024, 2025, 2026]` is correct, so the defect is invisible to
  the validator and to `check_contracts.py`.
- **Location**: `main()` → the `write_data_dictionary(...)` call in `transform.py`
- **Suggested fix**: add `year_range=(COVERAGE_FIRST[0], COVERAGE_LAST[0])` (i.e.
  `(2024, 2026)`), keeping it derived from the coverage constants so it cannot drift.

### Fix 2: `limitations` and a column description claim "about a fifth" of filings omit § 42-4-16(a)(4); the shipped data says 2.9%
- **Severity**: MEDIUM
- **Issue**: Two served strings assert a coverage gap roughly seven times larger than the
  one in gold. This is grounding context for the REST schema endpoint, MCP
  `describe_dataset` and Data Talk, so it ships a cited-but-wrong caveat.
- **Evidence**: contract `limitations`: "about a fifth omit section 42-4-16(a)(4)
  entirely"; `num_responses_illegal_alien.description`: "Absent from about a fifth of
  filings, whose forms simply do not carry the row."
  The transform's own manifest refutes both — `metric_stats.num_responses_illegal_alien`
  `null_count` 2024: **0**, 2025: **6**, 2026: **4** = **10 of 340 rows (2.9%)**; in
  `readings.csv`, 10 of 354 filings (2.8%). The complete list is
  Appling 2025 Q3, Atkinson 2026 Q2, Baldwin 2026 Q1 (blank cell), Chatham 2025 Q4,
  Glynn 2026 Q2, Jasper 2025 Q2/Q3/Q4, Tift 2026 Q2, Ware 2025 Q1 — i.e. exactly Family B
  plus Chatham/Glynn plus two one-offs, which is what the bronze doc's *narrative* says
  ("Absent from Family B and the Chatham/Glynn alternate reports"). The 81% figure in the
  bronze doc's Fields table came from the automated label matcher, which missed the 36
  distinct wordings the transcription found; it is superseded.
- **Location**: `LIMITATIONS` (paragraph 4) and `CONTRACT_COLUMNS` →
  `num_responses_illegal_alien.description`
- **Suggested fix**: restate as "about 3% of county-quarters (10 of 340)" and name the
  actual omitters — the jail-management-system printouts (Atkinson, Jasper, Tift, Ware)
  and the Chatham/Glynn alternate statistical reports.

### Fix 3: `num_lesc_responses.null_meaning` names sources that do not omit the row
- **Severity**: MEDIUM
- **Issue**: The served `null_meaning` tells a reader the (a)(3) NULLs come from the
  jail-management-system printouts. They do not — that family reports (a)(3) and omits
  (a)(4). The reader is pointed at the wrong counties.
- **Evidence**: contract: `"the filing's form has no responses-received row - the
  jail-management-system printouts and Forsyth's own layout omit it"`.
  Family B **does** publish it — the bronze doc's own Family B block prints
  `Total number of responses received from LESC: 5`, and `readings.csv` records
  `atkinson_2026_q2.pdf` `num_lesc_responses = 5`. The actual NULL sources in gold are
  Forsyth (7 filing-periods), Cobb 2026 Q2, Hart 2026 Q2, and Spalding 2025 Q1–Q3.
  (By contrast `num_responses_illegal_alien.null_meaning`, which *does* name the JMS
  printouts, is correct — the claim appears to have been copied to the wrong column.)
- **Location**: `CONTRACT_COLUMNS` → `num_lesc_responses.null_meaning`
- **Suggested fix**: "the filing's form has no responses-received row (Forsyth's own
  layout, Cobb's four-bullet letter, and Hartwell Municipal Jail), or the row is printed
  as a non-numeric placeholder".

### Fix 4: `num_lesc_inquiries.null_meaning` misses the only NULL flavour that exists
- **Severity**: MEDIUM
- **Issue**: The served `null_meaning` says the row is absent. In every one of the three
  NULL cases the row is **present** and the county printed the word `PENDING` or `N/A` in
  it. A reader is told "not asked for" when the truth is "asked for, answer withheld".
- **Evidence**: contract: `"the filing's form has no LESC-inquiries row"`. All three
  NULLs are Spalding, and `readings.csv` records the printed label
  `Number of Inquiries made to Law Enforcement Support Center (LESC)` alongside
  `num_lesc_inquiries_null_reason = non_numeric:PENDING` (2025 Q1) and
  `non_numeric:N/A` (2025 Q2, Q3). Verified on `spalding_2025_q1_p1.png`, which prints:
  `Number of Inquiries made to Law Enforcement Support Center (LESC) | PENDING` and
  `Number of Responses Received from LESC | PENDING`, with 1080 / 10 / 4 in the other
  three rows.
- **Location**: `CONTRACT_COLUMNS` → `num_lesc_inquiries.null_meaning`
- **Suggested fix**: "the filing's form has no LESC-inquiries row, or prints a
  non-numeric placeholder in it (Spalding filed 'PENDING' and 'N/A' for three quarters)".

### Fix 5: `num_responses_illegal_alien` silently mixes two different printed concepts
- **Severity**: MEDIUM
- **Issue**: 14 gold county-quarters carry a value whose printed label is
  "Total # of Responses of Foreign-Born" — responses **about a foreign-born inmate**,
  which is a strictly broader set than § 42-4-16(a)(4), "responses that indicated a
  foreign-born inmate… is an illegal alien". A foreign-born person can be lawfully
  present. Nothing in the served contract distinguishes them, so Data Talk will narrate
  "96 LESC responses indicated an inmate is an illegal alien in Clarke County" from a
  form that says nothing of the kind. The transform already established the right
  precedent for exactly this — `NON_STATUTORY_BOOKED` NULLs Hartwell's (a)(1) cell
  because its printed label is "Number of Criminal Aliens Booked" — and did not apply it
  here.
- **Evidence**: `clarke_2025_q1_p1.png` prints, in full:
  `Total # of inmates booked into the Jail: 1654` / `Total # of Inquiries: 174` /
  `Total # of Responses: 174` / **`Total # of Responses of Foreign-Born: 96`** /
  `Total # of Detainers: 11`. Gold 2025 q1 · 13059 = 1654 / 174 / 174 / **96** / 11. The
  96-vs-11 gap is consistent with "foreign-born" being the broader category.
  Affected: **Clarke 7 quarters (13059, 2024 Q4 – 2026 Q2), Stephens 6 quarters
  (13257, 2025 Q1 – 2026 Q2)**, and the East Point half of Fulton 2025 Q3
  (`fulton_2025_q3_v2.pdf`, label `Total Number of Responses of Foreign- Born`, 9 of the
  county row's 28).
  `readings.csv` flagged this and deferred it to review — the East Point note reads:
  *"LABEL CAUTION: the (a)(4) row is printed only as 'Total Number of Responses of
  Foreign- Born' and omits the statutory 'is an illegal alien' wording; it is the fourth
  of five rows in statutory order, so it was mapped to num_responses_illegal_alien, but a
  reviewer may prefer to treat it as ambiguous."* This review is that reviewer.
- **Location**: `readings.csv` label column / `NON_STATUTORY_BOOKED`-style handling in
  `load_readings()`, and `CONTRACT_COLUMNS` → `num_responses_illegal_alien`
- **Suggested fix**: preferred — extend the §4b mask pattern to (a)(4): add a
  `NON_STATUTORY_ILLEGAL_ALIEN` map keyed on the Clarke/Stephens/East Point filings,
  NULL the cell, and record the mask on the manifest (the row and the other four metrics
  survive). Minimum acceptable — leave the values and add the disclosure to
  `num_responses_illegal_alien.description` and `limitations`, naming the counties and
  the printed wording.

### Fix 6: four Barrow rows publish one printed number as two metrics, undisclosed
- **Severity**: MEDIUM
- **Issue**: From 2025 Q3 Barrow collapsed its separate "Confirmations" and "Detainers"
  bullets into a single printed row, `Detainers / Confirmations N`. Gold writes `N` into
  **both** `num_responses_illegal_alien` and `num_detainers`. The (a)(4) figure for those
  four quarters is therefore an inference, not a reading — and it makes the
  `detainers <= illegal_alien` link of the funnel hold by construction for those rows.
  The contract's `limitations` asserts the opposite: "Every value is published as the
  jurisdiction filed it".
- **Evidence**: `barrow_2025_q3_p1.png` prints exactly three bulleted numbers:
  `Inquires 80` / `Responses 74` / **`Detainers / Confirmations 9`**, plus
  `Total inmates booked 1st quarter- 1055`. Gold 2025 q3 · 13013 =
  1055 / 80 / 74 / **9** / **9**. Same shape for `barrow_2025_q4.pdf` (12/12),
  `barrow_2026_q1.pdf` (26/26), `barrow_2026_q2.pdf` (32/32).
  `readings.csv` flags it: *"COMBINED ROW - reviewer should check… One number covers both
  statutory fields, so 9 is recorded for both (a)(4) and (a)(5); in every earlier Barrow
  filing the two were printed separately and were always equal."* The supporting claim is
  true — Barrow's six earlier filings print `Confirmations` and `Detainers` separately
  and they match every time (3/3, 3/3, 3/3, 4/4, 7/7, 5/5) — but note the same argument
  fails for Murray, whose separately-printed `Confirmations` and `Detainers` differ in
  4 of 6 quarters (6 vs 5, 8 vs 9, 21 vs 18, 12 vs 11).
- **Location**: `load_readings()` / `CONTRACT_COLUMNS` → `num_responses_illegal_alien`,
  and `LIMITATIONS`
- **Suggested fix**: preferred — NULL `num_responses_illegal_alien` for those four
  Barrow rows (the form stopped reporting it separately) and record the mask on the
  manifest. Alternative — keep the duplication and say so in the column description and
  `limitations`, so the "published as filed" claim stops being unqualified.

### Fix 7: no authored quality check, though the bronze doc asks for the funnel one by name
- **Severity**: MEDIUM
- **Issue**: The contract's `quality` list contains only the 7 auto-derived checks. The
  topic's one real cross-column invariant — the statutory funnel — is enforced nowhere,
  so a future refresh that swaps two rows or reads a screened subtotal into `(a)(1)`
  would ship silently. The bronze doc asked for this explicitly.
- **Evidence**: `bronze-data-structure.md`, ETL consideration 14: *"a per-file sanity
  check (bookings ≥ inquiries ≥ responses ≥ illegal-alien responses ≥ detainers) should
  be an authored quality check, not an assumption."* The contract's `quality:` block
  (lines 290-337) holds `non_empty`, `quarter_in_allowed_values`, and five
  `*_non_negative` — all emitter-derived. Two checks are authorable today:
  - **strict**: `num_detainers <= num_inmates_booked` — **0 violations in 340 rows**, and
    it is precisely the check that catches the Hartwell-class error (a form whose (a)(1)
    row counts something far smaller than total bookings).
  - **bounded**: the full funnel, `mustBeLessThan` ~45 — currently 37 rows (10.9%),
    itemised per link above; this documents the known exception rate instead of
    asserting a false invariant, and fires if the rate moves.
- **Location**: `write_data_dictionary(...)` — no `quality_checks=` kwarg is passed
- **Suggested fix**: author both, and cross-reference `FUNNEL_NOTE` from the bounded
  check's `description` so the threshold's provenance is on the contract.

### Fix 8: the §4b mask is a no-op and no null event reaches the manifest
- **Severity**: LOW
- **Issue**: `NON_STATUTORY_BOOKED` reads as though it masks Hartwell's bookings cell and
  records the count. It does neither: `readings.csv` already carries NULL for that cell,
  so `masked = df.filter(hit & col.is_not_null()).height` evaluates to **0**,
  `record_masked` never fires, and the manifest has **no `masked_values` section at all**.
  A reviewer following the §4b audit path finds nothing to verify. More broadly, all 33
  null events that `readings.csv` records with a reason are invisible on the manifest.
- **Evidence**: manifest top-level keys are
  `['generated_at','topic','files_processed','row_counts','categorical_mappings','metric_stats','reclassified','notes']`
  — no `masked_values`. `readings.csv` for `hart_2026_q2.pdf` has
  `num_inmates_booked = ''`, `num_inmates_booked_null_reason = not_reported`, and an
  **empty** `num_inmates_booked_label` — so the printed wording that justifies the mask
  ("Number of Criminal Aliens Booked: 1") survives only in the free-text `notes`, not in
  a structured field. Reason counts across the file: `not_reported` 5 + 12 + 9,
  `non_numeric:PENDING` 1 + 1, `non_numeric:N/A` 2 + 2, `blank` 1 = 33.
- **Location**: `load_readings()` → the `NON_STATUTORY_BOOKED` loop
- **Suggested fix**: drive the manifest from the `*_null_reason` columns —
  `record_masked(column=…, count=…, reason=…)` per (column, reason) group — so the
  masking audit has something to read, and either populate `hart_2026_q2.pdf`'s
  `num_inmates_booked_label` with the printed wording or keep the mask's justification in
  `NON_STATUTORY_BOOKED` alone rather than half in each place.

### Fix 9: the second period override bypasses `PERIOD_OVERRIDES` and never reaches the manifest
- **Severity**: LOW
- **Issue**: The module docstring says "**Two** misdated forms are overridden from their
  signature date", and `PERIOD_OVERRIDES`' comment says "`readings.csv` keeps what the
  form actually prints; this is the correction." Only Coffee is in the dict. Bartow's
  correction is baked into `readings.csv` instead, so for that one file
  `stated_year`/`stated_quarter` are **not** what the form prints — the invariant the
  comment asserts — and the manifest shows one `reclassified` period event where the
  corpus had two.
- **Evidence**: `readings.csv` row `bartow_2025_q2.xlsx` carries
  `stated_year = 2026, stated_quarter = 2` with `period_label = "form says Calendar Year
  2025 / Quarter 2; resolved to 2026 Q2"` and `signature_date = 2026-07-01`. The bronze
  doc's consideration 3 lists this as one of the contradictions needing "explicit
  overrides or exclusion". The correction is load-bearing and I believe it is right —
  `bartow_2025_q3.xlsx` already covers 2025 Q2 ("from April 1,2025 through July 1, 2025")
  with different figures (1526/12 vs 1504/26), so without it
  `collapse_duplicate_filings` would raise — but a reader of the manifest cannot see that
  a period was reassigned. Manifest `reclassified` contains only the Coffee entry (plus
  the Fulton multi-filer note).
- **Location**: `PERIOD_OVERRIDES` / `readings.csv`
- **Suggested fix**: move Bartow into `PERIOD_OVERRIDES` (leaving `readings.csv` with the
  printed 2025 Q2) so both corrections are declared in one place and both land on the
  manifest. Also worth tidying the Coffee override's `why` string, which ships a visible
  self-correction to the manifest: *"six days after 2025 Q4 closed... no: six days after
  2024 Q4 closed"*.

## Notes

- `schema_hash`: `8bdd2bc85a9dfb0f472261a59e656a96e23531c61f996ad6cbaf436848a3153b`;
  `version: 1.0.0`. None of the nine fixes touches the schema: Fixes 2-6 are prose and
  `null_meaning` (outside `schema_hash`), Fix 7 adds quality checks (also outside), and
  Fixes 1/8/9 change custom properties and the manifest. **No `version` bump is
  warranted.**
- Validation summary: 20 pass / 0 fail / 0 warning. Bronze freshness: 324 checksums
  match, no unanalyzed files.
- Parser cross-check: 664/668 fields agree (99.4%) across 150 machine-readable
  single-period documents; 0 hard conflicts; all 8 disagreements confined to
  `PARSER_BLIND` files, and the two consequential ones verified visually in the readings'
  favour.
- `zero_is_real: true` is correct. There is no suppression scheme in this source, and
  Worth County's 196/0/0/0/0 (verified on the page) is a real "we made no LESC inquiries",
  not a blanked cell.
- **Not a finding, checked anyway**: declaring `metric_component` on the funnel counts
  would not unlock inferential analysis in Data Talk —
  `model_family('count', True, True)` returns `descriptive`, same as with no components.
  The current contract (one `key_metric`, no components) is right.
- **Not a finding, checked anyway**: Fulton's 2025 Q1-Q3 filings carry a footnote
  ("Previously reported records have been revised to reflect the total number of inmates
  booked for the entire quarter, rather than the total number of inmates with inquiries
  booked"). I checked for a definitional break in the series — there is none: gold
  carries the *revised* whole-quarter basis throughout (5821, 6001, 5984, 5496, 5532,
  5480).
- `limitations` says "roughly one filing in eight" publishes an impossible funnel; the
  manifest's `funnel_violations.share` is 0.1088, nearer one in nine, and it counts
  county-quarter rows rather than filings. Too small to bill as a fix, but worth a word
  change if Fix 2 is being applied to the same paragraph.
- The transcription record is the strongest artifact in this topic. `readings.csv` notes
  independently anticipate three of my findings (the Barrow combined row, the East Point
  label ambiguity, the Dade/Upson implausible booking counts) and explicitly hand each to
  a reviewer. Fixes 5 and 6 are the answers to those hand-offs, not disagreements with
  them.
