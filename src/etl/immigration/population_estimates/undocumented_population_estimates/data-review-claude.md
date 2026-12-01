# Data Review: undocumented_population_estimates

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold is accurate. An independent re-read of the bronze (openpyxl for the Pew and MPI workbooks, polars for the CMS CSV, raw `pdftotext -layout` for both DHS PDFs, and the counties dimension for FIPS) reproduces all **53 of 53** gold cells, value and MOE, with zero mismatches. The DHS tie-break matches Shane's guidance (2018 = 390,000; revised `*`/`**` columns win; the newer edition wins). The shape matches the settled design: 4 estimators, no cross-estimator grid, MPI-only county rows, Pew-only MOE, national rows excluded. The two required fixes are about **contract prose, not values**. (1) The limitations present DHS's revised columns as a consistent restated series, but DHS's own footnotes make 2010, 2015 and 2018 comparability breaks, which inflate or deflate the year-over-year changes at those years (MEDIUM). (2) The Pew and DHS rounding descriptions are wrong for some bands (LOW). v1 parity: **N/A — no v1 baseline** (immigration postdates the v1 rebuild).

## Manifest Verification

Preconditions: FRESH (transform mtime 2026-09-24T01:43:51Z < manifest `generated_at` 01:46:32Z < `_validation.json` 01:47:22Z). `passed: true`. `read_loss` section absent (0 events; the CMS CSV went through `read_bronze_file(return_loss=True)` and has 53 lines = header + 52 rows = manifest `bronze_rows` 52).

| Column | Entries | Bronze seen | Unmapped | Status |
|---|---|---|---|---|
| `estimator` | 4 | 4 (`cms_state_tool_csv`, `dhs_ohss_report_pdf`, `mpi_topline_xlsx`, `pew_state_trends_xlsx`) | 0 | PASS |
| `county_fips` | 10 | 10 MPI Georgia county labels | 0 | PASS |

**2b — every map entry, semantically:**

`estimator` (layout detected from file content → estimator):

| Bronze key | Gold | Correct? |
|---|---|---|
| `pew_state_trends_xlsx` (sheet `States 1990-2023`, title "Unauthorized immigrant population for states (and margins of error), 1990-2023") | `pew` | YES |
| `mpi_topline_xlsx` (sheets `U.S. and States` + `U.S. and Counties`, "…Mid-2023") | `mpi` | YES |
| `cms_state_tool_csv` (`cms_undoc_2024.csv`) | `cms` | YES |
| `dhs_ohss_report_pdf` (both OHSS PDFs, cover "January 2015–January 2018" / "January 2018–January 2022") | `dhs_ohss` | YES |

`county_fips` (MPI label → FIPS via `add_county_fips`; checked against `data/gold/_dimensions/counties.parquet` names):

| Bronze label | Gold FIPS | Dim `county_name` | Correct? |
|---|---|---|---|
| Gwinnett County, Georgia | 13135 | Gwinnett | YES |
| Cobb County, Georgia | 13067 | Cobb | YES |
| DeKalb County, Georgia | 13089 | DeKalb | YES |
| Fulton County, Georgia | 13121 | Fulton | YES |
| Hall County, Georgia | 13139 | Hall | YES |
| Clayton County, Georgia | 13063 | Clayton | YES |
| Cherokee County, Georgia | 13057 | Cherokee | YES |
| Whitfield County, Georgia | 13313 | Whitfield | YES |
| Forsyth County, Georgia | 13117 | Forsyth | YES |
| Chatham County, Georgia | 13051 | Chatham | YES |

Also verified: `PEW_YEAR_HEADERS` covers all 23 estimate headers in row 4 (`'23 '22 '21 '19 … '98 '95 '90`) and the MOE block (`'23 … '95`, 22 headers). The MOE block pairs with the estimates by label, and `'90` has no MOE column.

- **2a Completeness**: the bronze doc's 4 layouts (A–D) and its 10 Georgia counties are all in `bronze_values_seen`. PASS.
- **2c Contract cross-check**: `estimator` `gold_values_produced` = `[cms, dhs_ohss, mpi, pew]` = contract `enum`. PASS.
- **2d Unmapped**: 0 / 0. PASS.
- **2e Asian/PI conflation**: N/A. Gold has no `demographic` column (validator: "No demographic column (skipped)").
- **2f Mutual exclusivity**: N/A. There is no demographic column. `estimator` is a no-total categorical (`has_total: false`) whose values are alternatives, never parts, and the contract says so.

**Row-count reconciliation** (bronze = Georgia readings; filtered = DHS readings not selected):

| Estimator / source | Readings | Gold | Filtered |
|---|---|---|---|
| Pew (23 year columns) | 23 | 23 | 0 |
| MPI (state + 10 counties) | 11 | 11 | 0 |
| CMS (`yrsusa_tot`) | 1 | 1 | 0 |
| DHS April 2024 ed. (A2-1: 21 cols; Table 3: 4) | 25 | 18 | 7 |
| DHS January 2021 ed. (A2-1: 17 cols; Table 3: 4) | 21 | 0 | 21 |
| **Total** | **81** = manifest `total_bronze` | **53** = manifest `total_gold` | **28** = `total_filtered_explicit` |

The per-year counts fit the tie-break exactly. 2010 = 5 readings (Pew + `2010`/`2010*` × 2 editions) → 2 gold. 2015 = 6 (Pew + `2015`/`2015**` × 2 editions + the 2021 edition's Table 3) → 2. 2018 = 6 (Pew + 2024 ed. A2-1 `2018`/`2018**` + its Table 3 `2018*` + 2021 ed. A2-1 `2018` + its Table 3) → 2. 2023 = 12 (Pew + MPI state + 10 counties) → 12. Every filtered reading carries an explicit `record_filtered` reason.

**3b**: 26 parquet files, summed rows = 53 = manifest `total_gold`. PASS.

## Column Coverage

| Bronze column (structure doc) | Gold column | Status |
|---|---|---|
| Pew `State` / MPI `State` / CMS `statefips`+`statename` / DHS state label | state detail (`county_fips` NULL) | MAPPED (Georgia rows only) |
| MPI `County` | `county_fips` | MAPPED (10 counties) |
| Pew year headers / MPI "Mid-2023" / CMS filename year / DHS year headers | `year` | MAPPED |
| (source file) | `estimator` | MAPPED |
| Pew `'YY` / MPI `Number of Unauthorized Immigrants` / CMS `yrsusa_tot` / DHS state estimate | `estimated_population` (doc proposed `num_undocumented`; renamed per settled guidance) | MAPPED |
| Pew MOE `'YY` | `estimated_population_moe` | MAPPED |
| MPI share columns | — | CORRECTLY EXCLUDED (used only as a count cross-check; max \|count − share×US\| = 354.4) |
| CMS `*_catpN` breakdowns, `lim_*` | — | CORRECTLY EXCLUDED (deferred out of v1 per guidance) |
| CMS `entry_*`, `famsize`, `inctot16a` | — | CORRECTLY EXCLUDED |
| CMS `liminal` / `natz` files | — | CORRECTLY EXCLUDED (`file_accounting` role `excluded_population`) |
| DHS `Total`, `All other states` / `Other or Unknown`; Pew `U.S. total`; MPI `United States`; CMS `NATIONWIDE` | — | CORRECTLY EXCLUDED (cross-checks only) |
| DHS revised columns (`2010*`, `2015**`, `2018**`) | `estimated_population` (supersede) | MAPPED |

No fabricated columns: every gold column traces to bronze. All 11 bronze files are accounted for in `file_accounting` (5 data, 1 codebook, 4 excluded-population, 1 documentation).

**Contract prose fidelity.** I checked the served text against the bronze. All of these hold:

- The year range and coverage per estimator.
- "Pew publishes no 2020 estimate". Row 4 has no `'20` column.
- DHS "no January 2021 estimate (limitations of the 2020 ACS)". 2024 PDF footnote 1: "Estimates as of January 1, 2021 are not available due to limitations in the 2020 edition of the U.S. Census American Community Survey".
- MPI's liminal-status definition. Workbook row 57: "…individuals who hold a liminal (or 'twilight') status such as … DACA, humanitarian parole, or … TPS, as well as those with a pending asylum application".
- DHS's definition. 2024 PDF: "Persons who are beneficiaries of Temporary Protected Status (TPS), Deferred Action for Childhood Arrivals (DACA) … or who are residing in the United States while awaiting removal proceedings … are included"; "Individuals who were paroled … are considered to be unauthorized immigrants until they are admitted".
- The CMS method citation. About page: "Robert Warren, 2021 … DOI: https://journals.sagepub.com/doi/10.1177/2331502421993746".
- Pew's 1990 source ("decennial census 1990 from Warren and Warren (2013)").
- "287 county … estimates nationally (smallest 1,000)". Tompkins County, NY = 1,000.
- "Table 3 … agrees with its edition's appendix in every year".
- No suppression by this platform.

Two contradictions came out of this audit: the DHS series framing (Fix 1) and the rounding statements (Fix 2).

## Value-Level Spot Checks

**Full independent diff first.** A reader written for this review, sharing no code with the transform, re-parsed every bronze source. Result: `independent cells 53 gold cells 53 mismatches []`.

**Extreme rows (4a):**

| Trace | Bronze (quoted) | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max `estimated_population` (cms 2024) | `cms_undoc_2024.csv` line 12: `13,Georgia,130000,45000,36000,31000,15000,2000,502000,184000,102000,58000,40000,118000,502000,…`. Codebook: `yrsusa_tot` = "Total", `age_tot` = `sex_tot` = 502000, bands 184+102+58+40+118 = 502k | 502,000 (not `entry_tot` 130,000) | 502000 | MATCH |
| Global min (mpi 2023 Chatham) | `U.S. and Counties` row 235: `['Georgia', 'Chatham County, Georgia', 8000, 0.000580955955…]` | 8,000 @ 13051 | 8000 @ 13051 | MATCH |
| State-level min (pew 1990) | Pew row 18, `'90` column: `35000`. The MOE block ends at `'95` (row 4) | 35,000, MOE NULL | 35000 / NULL | MATCH |
| Max `estimated_population_moe` (pew 2000) | Pew row 18, MOE `'00`: `95000` | 95,000 | 95000 | MATCH |
| Min `estimated_population_moe` (pew 2005, one of several 20,000s) | Pew row 18, MOE `'05`: `20000` | 20,000 | 20000 | MATCH |
| 2023 per-year max (mpi state) | `U.S. and States` row 10: `['Georgia', 479000, 0.03484368706381762]`; 0.034844 × 13,738,000 = 478,683 | 479,000 | 479000 | MATCH |

**Ordinary traces (4b), one per estimator:**

| Estimator | Bronze (quoted) | Gold | Verdict |
|---|---|---|---|
| pew 2023 | row 18 `'23` = `450000`, MOE `'23` = `30000` | 450000 / 30000 | MATCH |
| mpi 2023 Gwinnett | counties row 24: `['Georgia', 'Gwinnett County, Georgia', 121000, 0.008803…]` | 121000 @ 13135 | MATCH |
| dhs_ohss 2019 | 2024 ed. A2-1 Georgia line `220 470 490 490 460 480 460 430 440 400 390 410 390 370 400 400 380 390 360 360 340`, col `2019` = 360 (thousands). Table 3: `Georgia 390,000 360,000 360,000 340,000` | 360000 | MATCH |
| dhs_ohss 2000 | both editions' A2-1 col `2000` = `220` | 220000 | MATCH |
| cms 2024 | (the only CMS cell; traced above) | 502000 | MATCH |

- **4c Sentinel year-attribution**: PASS. The year strings resolve correctly:
  - DHS `2018**` → 2018 and `2010*` → 2010 (`int(column[:4])`).
  - MPI title "National and State Estimates of the Unauthorized Immigrant Population, Mid-2023" → 2023. Both sheet titles agree.
  - CMS filename `cms_undoc_2024.csv` → 2024.
  - Pew `'90` → 1990 through the explicit `PEW_YEAR_HEADERS` (no century arithmetic).

  No year is taken from a file date.
- **4d Aggregate reconciliation**: PASS. There are no derived aggregates. The bronze-published aggregates reconcile:
  - MPI's 10 counties sum to 352,000 ≤ the state's 479,000 (73.5%). The remaining 127,000 is in the 149 unpublished counties.
  - Every MPI Georgia row satisfies \|count − share × 13,738,000\| ≤ 354.4.
  - DHS Table 3 equals its own edition's chosen appendix value in all 8 cells: 2021 edition `370,000 400,000 400,000 380,000` vs A2-1 `2015**`=370, 2016=400, 2017=400, 2018=380; 2024 edition `390,000 360,000 360,000 340,000` vs A2-1 `2018**`=390, 2019=360, 2020=360, 2022=340.
- **4e Dedup tie-break**: PASS. All three break years resolve to the documented winner:

  | Year | Winner | Bronze pair (unrevised / revised, both editions) | Gold |
  |---|---|---|---|
  | 2018 | 2024 edition `2018**` | 2024 ed. A2-1 `2018`=380 / `2018**`=390; 2021 ed. A2-1 `2018`=380, Table 3 `380,000` | 390,000 (guidance: 2018 = 390,000) |
  | 2010 | `2010*` | `460` / `430` in both editions | 430,000 |
  | 2015 | `2015**` | `390` / `370` in both editions | 370,000 |

  The safety-net `deduplicate_by_levels` removes 0 rows (asserted in `build_gold`).
- **4f Suppression semantics**: N/A. No Georgia cell carries a marker:
  - Pew's `<5,000` / `<10,000` markers (143 cells) are all on other states, and Georgia row 18 is fully numeric.
  - DHS `***` appears for Washington 2005 and for Venezuela, never on Georgia (manifest `georgia_not_available_cells: []` for both editions).
  - The CMS `--` marker is not in any Georgia cell (checked: `GA -- cells: []`).

## Validation Cross-Read

`_validation.json`: **21 pass / 0 fail / 1 warning**.

- `contract_parquet_schema`, `contract_quality_sql` (all 11 contract quality checks pass), `grain_uniqueness` (`['year','county_fips','estimator']`) and `foreign_keys` ("county_fips -> counties: all 10 keys resolve") all pass.
- The warning is `null_rate_spikes` on `estimated_population_moe`: 1990 100%, 2020 100%, 2023 91.7%, 2024 100%. Every one is structural:
  - Pew has no `'90` MOE column.
  - 2020 has only the DHS row.
  - 2023 has 11 MPI rows against 1 Pew row.
  - 2024 has only the CMS row.

  The `moe_only_pew` check, the `pew_moe_published_from_1995` check and the column's `null_meaning` document this. MOE NULL counts by estimator: cms 1/1, dhs_ohss 18/18, mpi 11/11, pew 1/23 (1990).

`schema_hash`: `83cce0bcdba222383b25ae547da811d78ae33ef5fd98284e1ac136390bf80f73`.

**§4b masking audit**: none needed. transform.py has no `_null_*` helper and no `strict=False` cast. The manifest has no `masked_values` section, which is correct: every value is a published count, pinned exactly by `EXPECTED_GEORGIA`.

**§15b coverage judgment**: the authored checks (`county_rows_only_mpi`, `moe_only_pew`, `pew_moe_published_from_1995`, `estimated_population_never_null`, `rounding_matches_estimator`, `mpi_counties_within_state_total`, `coverage_matches_publications`) cover the real invariants: structure, co-null, the MPI partial county set, and the exact published cell set with no grid filling. One gap: `rounding_matches_estimator` enforces a weaker grid than the bronze actually follows. Pew 100,000–249,999 is on a 10,000 grid, not 5,000, and DHS is on a 10,000 grid, not 1,000. Folded into Fix 2.

**v1 parity (5d)**, verbatim:

```
baseline entry present: False
DIFFERS from v1
  v1:  None
  now: a360d956216b52f6151c59b1f54343db924d5f3043ce1f3114ac8ebcad8cedd1
```

`v1: None` means `docs/rebuild/v1-baseline.yaml` has no entry for this key. The immigration domain postdates the v1 baseline. **N/A — no v1 baseline.**

## Cross-Era Consistency

- **Overlap years**: DHS only. The 2021 and 2024 editions overlap for 2000 and 2005–2018, with revised duplicates for 2010, 2015 and 2018. They agree in every year except 2018, where the 2021 edition's 380 is replaced by the 2024 edition's `2018**` 390. 21 non-selected readings "confirm" the chosen value and 7 are "superseded" (18 selected) (manifest `dhs_readings`). Pew, MPI and CMS have one reading per cell.
- **Level continuity (3d)**, within estimator (mixing estimators or detail levels in a per-year mean is meaningless here):
  - Pew: max adjacent ratio 2.18 (1995→1998, 55k→120k, a real 1990s growth period inside ±80–85k MOEs); min 0.93 (2018→2019).
  - DHS: max 2.14 (2000→2005, a 5-year gap; Pew shows 170k→375k over the same span); min 0.90 (2009→2010, partly a re-basing step, see Fix 1).
  - No >10x jump and no spike-and-revert pattern.
- **Cross-year NULL sweep (3c)**: `FLAG estimated_population_moe: ~100% NULL only in [1990, 2020, 2024]`. All three are structural (explained in Validation Cross-Read), not a rename bug. No column is NULL in every year.
- **Cross-estimator plausibility**: DHS/Pew ratio for shared years runs 1.29 (2000) → 0.85 (2022). The estimators diverge in method and reference date, which the limitations already say.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only the Georgia headline cells are read. Every non-read file and column has an accounting entry or a note (`file_accounting`, `cms.why_not_entry_tot`, `mpi.share_columns`). |
| Era/layout routing | PASS | Layout is detected from content (sheet names and title, CMS filename regex, PDF cover plus a `DHS_EDITIONS` registry). An unrecognized file raises. |
| Filter logic logged + justified | PASS | 28 DHS readings are dropped via `record_filtered`, each with a specific reason. Prose rows dropped: Pew 10 (listed), MPI 5 and 7. |
| Normalization map completeness | PASS | Estimator 4/4, county 10/10, Pew headers 23/23. `CMS_CODEBOOK_EXPECTED` asserts the 9 codebook labels used. |
| `strict=False` casts | PASS | None. `_to_int` returns None and the callers raise on a Georgia cell. |
| Dedup keys + tie-break | PASS | Explicit `resolve_dhs` (edition > appendix > revised) before the collision guard. The safety-net dedup removes 0 rows (asserted). |
| Year extraction | PASS | Explicit Pew map, MPI title regex (both sheets must agree), CMS filename regex, DHS `int(column[:4])`. |
| §4b masks (5b) | N/A | No masks. The design has no impossible values to NULL. |
| DHS series framing in `limitations` | MEDIUM | Fix 1 |
| Rounding prose / grid | LOW | Fix 2 |

## Required Fixes

### Fix 1: The limitations present DHS's revised columns as one consistent series, but 2010, 2015 and 2018 are comparability breaks
- **Severity**: MEDIUM
- **Issue**: The limitations say gold "carries the April 2024 edition's Appendix Table A2-1, which restates every year from 2000, using its revised columns", and they label the unrevised values "superseded". DHS's footnotes show the paired columns are **bridges across a basis change**, not an old value and a new value of the same series. The unrevised column continues the years before it; the revised column starts the new basis.
  - 2000–2009 stay on the 2000-Census basis. Only 2010* onward is re-based to the 2010 Census.
  - 2010–2014 stay on the old method. Only 2015** onward uses the updated methodology.
  - 2016–2017 stay on the 2021 edition's method. Only 2018** onward uses the 2024 edition's update.

  Gold's DHS series therefore changes basis between 2009→2010, 2014→2015 and 2017→2018. The year-over-year changes a user (or Data Talk's trend narration) reads there mix population change with re-basing:

  | Change | Gold shows | Like-for-like (unrevised break year) |
  |---|---|---|
  | 2009→2010 | 480k→430k = −50,000 | 480k→460k = −20,000 |
  | 2014→2015 | 410k→370k = −40,000 | 410k→390k = −20,000 |
  | 2017→2018 | 400k→390k = −10,000 | 400k→380k = −20,000 |

  No gold value is wrong. The served framing is what misleads.
- **Evidence**: 2024 PDF, Table A2-1 footnotes (the 2021 PDF is identical): "*Revised to be consistent with estimates derived from the 2010 Census (U.S. Census Bureau, 2011)." and "**Revised to show the impact of the updated methodology." Table 3: "* The estimate for 2018 has been updated compared to the previous edition of this report." Footnote 2: "the current report includes methodological updates that are discussed in the appendix." Georgia A2-1 row (2024 ed., thousands), with columns `2009 2010 2010* 2011 … 2014 2015 2015** 2016 2017 2018 2018** 2019`: `480 460 430 440 … 410 390 370 400 400 380 390 360`. The 2024 appendix note also records a basis change at 2018: "The revised 2018 estimate and the 2019–2020 and 2022 estimates for China include Hong Kong and Macau, whereas the earlier estimates did not."
- **Location**: `build_limitations()`, the "DHS revisions:" sentence. Optionally also `ESTIMATORS[DHS].reference`, which feeds the `estimator` column description.
- **Suggested fix**: Prose only. Keep the values, the tie-break and the manifest record exactly as they are (settled design). Replace "which restates every year from 2000" with wording that says the appendix republishes 2000–2022 on three successive bases. Add a sentence such as: "DHS's series changes basis three times, and DHS publishes each break year twice so changes can be read like-for-like: 2010 (460,000 on the 2000-Census basis of 2000–2009; 430,000 on the 2010-Census basis used here), 2015 (390,000 old method; 370,000 updated method used here), 2018 (380,000 January 2021 edition method; 390,000 April 2024 method used here). A change across 2009→2010, 2014→2015 or 2017→2018 therefore mixes population change with re-basing. Compare against the unrevised value for a like-for-like change." The numbers are already in `notes["dhs_superseded_values"]`, so the sentence can be generated from them.

### Fix 2: The Pew and DHS rounding descriptions do not match the bronze, and the rounding quality check is looser than the published grid
- **Severity**: LOW
- **Issue**: The served text says Pew is "rounded to the nearest 5,000 below 250,000 and to the nearest 25,000 from 250,000 up". It says DHS "Appendix Table A2-1 is published in thousands (to the nearest 1,000)". The `estimated_population` description says "(Pew to 5,000 or 25,000; … DHS in thousands)", which can also be misread as saying DHS gold values are in thousands; they are persons. The bronze shows:
  - **Pew** rounds to 5,000 below 100,000, **10,000 from 100,000 to 250,000**, 25,000 from 250,000 to 1 million, and 50,000 above. Georgia's Pew 1998 (120,000) and 2000 (170,000) fall in the 10,000 band.
  - **DHS** rounds to **10,000 in both tables**. The appendix only *displays* thousands.

  No value is wrong, but the stated precision is. The bronze doc's "DHS 10,000 in Table 3, 1,000 in the appendix" carries the same error.
- **Evidence**: Executed over the Pew workbook (all 1,030 numeric state estimate cells, rows 8–58):
  - The 100,000–249,999 band has 15 distinct values `[100000, 110000, 120000, …, 240000]`. The check `100k-250k not mult 10000: []` came back empty; under 5,000-rounding, about half would end in 5,000.
  - All 48 cells ≥ 1,000,000 are multiples of 50,000.
  - Below 100,000 the values do step by 5,000 (`5000, 10000, 15000, …, 95000`).

  Over the DHS Table A2-1 text: `dhs2021.txt appendix numeric cells 404 not multiple of 10 (thousands): []` and `dhs2024.txt appendix numeric cells 500 not multiple of 10 (thousands): []`. MPI really is on a 1,000 grid: only 19% of state values and 10% of county values are multiples of 10,000.
- **Location**: `ESTIMATORS[PEW].rounding`, `ESTIMATORS[DHS].rounding`, the `estimated_population` description in `contract_columns()`, and `QUALITY_CHECKS` → `rounding_matches_estimator` (query and description).
- **Suggested fix**:
  - Pew prose: "rounded to the nearest 5,000 below 100,000, 10,000 from 100,000 to 250,000, 25,000 from 250,000 to 1 million and 50,000 above".
  - DHS prose: "rounded to the nearest 10,000 in both Table 3 and Appendix Table A2-1 (the appendix displays thousands; gold stores persons)".
  - In the `estimated_population` description, replace "DHS in thousands" with "DHS to 10,000".
  - Tighten the check: Pew `estimated_population >= 100000 AND estimated_population < 250000 AND estimated_population % 10000 <> 0` fails; `estimator = 'dhs_ohss' AND estimated_population % 10000 <> 0` fails. All 53 gold cells already satisfy the tighter grid (Pew 120,000/170,000; every DHS value ends in 0,000).

  Prose and check only, with no data change. None of these fields is in `schema_hash`, so no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: Pew's series spans several estimation methods, and the CPS-era margins are wider than the estimates, but the contract gives no comparability caution for Pew
- **Severity if confirmed**: LOW
- **Suspicion**: The limitations list Pew's data sources by period, but never tell a user that changes across method boundaries are not like-for-like, and never say the early intervals are uninformative.
  - **Method eras**: 1990 decennial census (Warren and Warren 2013, no MOE); 1995–2003 CPS; 2005–2023 ACS.
  - **CPS-era margins**: Georgia's CPS-era MOEs are ±80,000–95,000. 1995's **±85,000 exceeds its 55,000 estimate**, so the 90% interval spans zero; 1998 is 120,000 ± 80,000. A narrated "55,000 ± 85,000" invites a negative lower bound.
  - **2022 revision**: the workbook says 2022 "differ[s] from previously published estimates. American Community Survey data has been supplemented to take into account additional immigrants added to Census Bureau population estimates". Pew's U.S. total jumps 10,500,000 (2021) → 11,800,000 (2022), and Georgia 350,000 → 400,000. That suggests the 2021→2022 change may include a method step.
- **Evidence available**: Pew row 18 MOE `'03 '00 '98 '95` = `90000 95000 80000 85000` against estimates `275000 170000 120000 55000`. Row 6 U.S. total `'21` = 10500000, `'22` = 11800000. Notes rows 62 and 64 are quoted above; the Source line reads "augmented U.S. Census Bureau data – American Community Survey, 2005-2023 (IPUMS); Current Population Survey, 1995-2003".
- **Why uncertain**: The workbook does not say whether Pew's 2021-and-earlier ACS estimates got the same supplementation as 2022. The Source line says "augmented … 2005-2023", which could mean all ACS years are on one basis and only the 2022 figure was revised. That would make 2021→2022 like-for-like. Pew's methodology page, not in bronze, would settle it. The CPS-era caveat is a presentation choice, not an error.
- **Location**: `build_limitations()`, the "Margin of error:" sentence, and/or `ESTIMATORS[PEW].reference`.
- **If confirmed, suggested fix**: Add: "Pew's series changes method at 2005 (CPS → ACS), and its CPS-era margins (±80,000–95,000 for Georgia, 1995–2003) are as large as the estimates, so the 1995 90% interval includes zero. Compare Pew years within one method era." If Pew confirms 2021 is not on the supplemented basis, also flag 2021→2022 as a method step.

## Notes

- `schema_hash` 83cce0bcdba222383b25ae547da811d78ae33ef5fd98284e1ac136390bf80f73. Validation 21 pass / 0 fail / 1 warning (structural MOE NULL spikes, explained above). Contract quality: 11/11 pass.
- Every settled design decision is reflected in the gold, and the bronze does not contradict any of them:
  - `estimator` ∈ {pew, mpi, cms, dhs_ohss} with no total.
  - No filled grid. The `coverage_matches_publications` check pins exactly 53 cells; Pew 2020 and DHS 2021 are absent.
  - State grain for all four estimators; county rows only under `mpi` (10 counties).
  - `year` = the estimator's reference year, and there is no `month`.
  - `estimated_population` (count, key metric) plus a Pew-only 90% MOE.
  - DHS: revised appendix values and the newer edition (2018 = 390,000).
  - National rows excluded; CMS headline `yrsusa_tot`; CMS liminal/natz files and breakdowns out of v1.
  - `zero_is_real=True`, `suppressed_to_null=False`, `default_detail=states`.
  - The disclosure exemption is present in `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`.
- Bronze-doc accuracy, with no effect on v1 gold (worth fixing before CMS breakdowns are added):
  - CMS `--` is **not** confined to the country columns. It also appears in all eight `bpl_cat_contp*` continent columns (`cols with --: 39 … non-country: ['bpl_cat_contp1', …, 'bpl_cat_contp8']`), though not on Georgia's row.
  - The doc describes `entry_tot` as "entered 1990+ only", but its codebook bands include `entry_catp5` = "Before 1990" (Georgia 2,000).

  The transform's own note about `entry_tot` is hedged correctly.
- If Fix 1 or Fix 2 is applied, the positioning note in the org wiki needs no update. Neither changes coverage or a surface claim.
