# Data Review: ice_detention_stints

**Date**: 2026-09-06
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

Every number in gold reproduces from the bronze: an independent DuckDB `CUBE` recompute of
all 124,800 state cells matches `num_stints`, `num_stints_ended`, and `avg_stint_length_days`
exactly (max average difference 2e-13), all 34 published county cells match the raw
county-year recompute, and the ten people withheld by disclosure control are exactly the
six raw county-year cells below 5. The pre-window drop of 1,597 is correct (31 in calendar
2021 + 1,566 in January–September 2022); the bronze doc's "31" counted only 2021. Every
categorical recode is semantically right, `still_detained` is exactly the NULL-book-out set
(co-null verified on 131,935 events), and `COBBJGA`'s two names group on the code. v1
parity: N/A — no v1 baseline exists for the immigration domain. Two LOW required fixes are
contract-prose/quality-check items, not data errors; two judgment calls concern disclosure
policy at the edges of the settled rule (a derived county cell of 1 and 3, and state-grain
averages over one person), both of which the sibling `ice_detention_stays` transform has
already faced and documented a decision on — this transform should make the same decision
explicitly.

## Manifest Verification

### Categorical map table

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| `demographic` | 3 (`Male`, `Female`, `Unknown`→`all`) | 3 | 0 | PASS |
| `arresting_agency_group` | 3 (`ICE`, `CBP`, NULL→`unknown`) | 2 (+NULL) | 0 | PASS |
| `release_reason` | 25 (24 labels + NULL→`still_detained`) | 24 (+NULL) | 0 | PASS |
| `citizenship_country` | 176 effective entries (22 named + `other` + `unknown`) | 176 | 0 | PASS |
| `detention_facility_code_county` | 17 codes → 12 counties + `state_only` | 17 | 0 | PASS |
| `detention_facility_county` | 18 names → 12 counties + `state_only` | 18 | 0 | PASS |

Contract cross-check (2c): `gold_values_produced` equals the contract `enum` for all four
served categoricals (`demographic` 3, `arresting_agency_group` 4, `release_reason` 8,
`citizenship_country` 25 — the 22 named countries all appear in Georgia gold). Unmapped (2d):
0 everywhere.

### Full map review

**`demographic`** — `Male`→`male` correct; `Female`→`female` correct; `Unknown`→(NULL, counts
toward `all` only) correct per the domain doc (no unknown-gender key in the demographics
dimension). Verified: 99 `Unknown` stints (3/21/28/31/16 by year) appear in `all` but in no
`male`/`female` row; `male + female + 99 = all` in every year. Latest year:
all 43,442 = male 40,568 + female 2,858 + 16 unknown.

**`arresting_agency_group`** — `ICE`→`ice`, `CBP`→`cbp`, NULL→`unknown` (8,721 = 6.6%).
Semantics verified against `final_program` on the counted Georgia rows: the group is a
deterministic function of the program — `ERO Criminal Alien Program`, `Fugitive Operations`,
`287G Program`, `287g Task Force`, `Homeland Security Investigations`, docket control, ATD
etc. are all `ICE`; `Border Patrol` (28,010), `Inspections - Land/Air/Sea` (1,785/662/6) are
all `CBP`; NULL program ⇔ NULL group. The contract's "'cbp' (a Border Patrol or port-of-entry
arrest…)" is exactly right.

**`release_reason`** (every entry, Georgia counted rows in parentheses):

| Bronze | Gold | Correct? |
|--------|------|----------|
| `Transferred` (86,779) | `transferred` | Yes — moved to another facility |
| `Removed` (18,863) | `removed` | Yes |
| `Bonded Out - IJ` (3,960) | `released_on_bond` | Yes — bond set by an immigration judge |
| `Bonded Out - Field Office` (41) | `released_on_bond` | Yes — bond set by ICE |
| `Paroled` (4,676), `Paroled - Fear Found` (3,075), `Paroled - Humanitarian` (27), `Paroled - Public Benefit` (1) | `paroled` | Yes |
| `Order of recognizance` (6,483), `Order of Recognizance - Humanitarian` (79) | `released_on_order` | Yes |
| `Order of supervision` (458), `Order of Supervision - Humanitarian` (30), `- No SLRRFF` (15), `- Re-Release` (15) | `released_on_order` | Yes |
| `U.S. Marshals or other agency (explain in Detention Comments)` (1,052) | `other` | Yes — custody transfer to another agency, not an ICE release |
| `Processing Disposition Changed Locally` (576) | `other` | Defensible — an administrative re-booking, not a release; see Fix 1 (the contract's `other` description omits it) |
| `Voluntary departure` (413), `Voluntary Return` (10) | `other` | Yes — legally distinct from removal |
| `Relief Granted by IJ` (199) | `other` | Yes (rare); see Fix 1 |
| `Proceedings Terminated` (108), `Court Ordered` (11), `Withdrawal` (6) | `other` | Yes |
| `Died` (7), `Escaped` (2) | `other` | Yes |
| NULL (5,049) | `still_detained` | Yes — `book_out_date_time` NULL ⇔ reason NULL ⇔ length NULL on all 131,935 counted rows (0 mismatches) |

`Title 42 Return`, `ORR - Office of Refugee Resettlement`, `ORR-Runaway` are in the shared map
but never occur in Georgia (national-only labels) — correctly absent from `bronze_values_seen`.

**`citizenship_country`** — all 22 named countries map to themselves; `CHINA, PEOPLES REPUBLIC
OF`→`china` (correct; `TAIWAN` and `HONG KONG`→`other`, correct); `SOUTH KOREA` (381) and bare
`KOREA` (56)→`south_korea` (a shared-vocabulary decision; no `NORTH KOREA` label occurs in
Georgia, so no conflation is possible in this release); `UNKNOWN` (1), `STATELESS` (10) and
3 NULLs→`unknown` (gold `unknown` = 14 per year sum, matches); `GEORGIA` (the country)→`other`,
correct. Every other label is a real country name routed to `other`; none of the 152 `other`
entries is a misspelling of a named country.

**Facility → county** — 17 DETLOC codes; `COBBJGA` carries both `COBB CO SHERIFFS OFC ADULT
DET CTR` and `COBB COUNTY JAIL` and resolves once to Cobb (276 stints); `SAVHOLD` (Savannah
hold room, 996 stints) has a NULL county and is `state_only`. No code maps to two counties.
All 12 named counties resolve to FIPS (0 unresolved named counties).

### Row-count reconciliation

Gold is an aggregate of person-level bronze, so bronze→gold rows are not 1:1; the
reconciliation is event counts → cell values.

| Year | GA bronze rows | Pre-window | DDP dup drop | Counted stints | Gold `num_stints` (annual all) | Gold rows | Match |
|------|---------------|-----------|--------------|----------------|-------------------------------|-----------|-------|
| 2021 | 31 | 31 | 0 | 0 | — (no partition) | 0 | ✓ |
| 2022 | 6,021 | 1,566 | 3 | 4,452 | 4,452 | 9,759 (9,600 state + 159 county) | ✓ |
| 2023 | 20,976 | 0 | 47 | 20,929 | 20,929 | 31,359 | ✓ |
| 2024 | 21,151 | 0 | 41 | 21,110 | 21,110 | 31,359 | ✓ |
| 2025 | 42,134 | 0 | 132 | 42,002 | 42,002 | 31,359 | ✓ |
| 2026 | 43,968 | 0 | 526 | 43,442 | 43,442 | 21,759 (21,600 + 159) | ✓ |
| Total | 134,281 | 1,597 | 749 | 131,935 | | 125,595 | ✓ |

Independently recomputed from the bronze (`state == 'GA'`, `book_in_date_time.date()`,
window `[2022-10-01, 2026-08-06]`, `duplicate_drop_row` dropped): identical in every cell.
Manifest `total_gold` 125,595 = parquet row count. State rows per year = slots × 2,400 grid
cells (4/13/13/13/9 slots × 3×4×8×25) and 159 county rows per year — matches. The manifest's
`by_year.filtered` figures (10,775 for 2025, 22,209 for 2026) are the tracker's
`bronze − gold` heuristic and are meaningless for an aggregate topic; `filtered_explicit`
(1,597 + 749 = 2,346) is the authoritative drop count.

**Pre-window filter (question b):** the transform's 1,597 is right. The bronze doc's "31 in
Georgia" and "189 rows" nationally count calendar 2021 only; book-ins from 2022-01-01 to
2022-09-30 are equally pre-window (Georgia 1,566, rising 14 in January to 822 in September —
the still-open-residue signature). National pre-window count is 24,974.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| `book_in_date_time` | `year`, `month` | MAPPED (calendar date, face value) |
| `state` | filter `GA` | MAPPED |
| `county` (facility's) | `county_fips` | MAPPED via `add_county_fips`; NULL (Savannah) → state-only |
| `detention_facility_code` | — (grouping key only) | CORRECTLY EXCLUDED — no facility geography in the domain; used to key county resolution |
| `detention_facility` | — | CORRECTLY EXCLUDED (name; recorded on manifest) |
| `detention_release_reason` | `release_reason` | MAPPED |
| `gender` | `demographic` | MAPPED |
| `apprehension_final_program_group` | `arresting_agency_group` | MAPPED |
| `citizenship_country` | `citizenship_country` | MAPPED |
| `book_out_date_time` | `num_stints_ended` (is-not-null) | MAPPED |
| `stint_length_days` | `avg_stint_length_days` | MAPPED (exact mean over ended stints; no `unit` per domain doc, superseding the bronze doc's `unit: ratio` suggestion) |
| (row count) | `num_stints` | MAPPED (key metric) |
| `book_in_criminality`, `conviction`, `case_threat_level`, `birth_year`→age band, `final_program` | — | CORRECTLY EXCLUDED — categorical budget (≤3 topic categoricals); `criminality`/`ice_program` served by `ice_arrests`/`ice_detainers`/`ice_removals`; documented as deferred, not lost |
| `initial_bond_set_amount`, `bond_posted_amount`, `bond_posted_date` | — | CORRECTLY EXCLUDED — second measure family (§2a) |
| `stay_*`, `stay_ID`, `stint_ID`, `unique_identifier` | — | CORRECTLY EXCLUDED — stay attributes / person keys (never read; `forbidden_fact_columns`) |
| `duplicate_drop_row` (+ `duplicate_likely*`) | — | CORRECTLY EXCLUDED — dedup control (used; siblings logged only) |
| `city`, CBSA, court district/circuit, `ethnicity`, `marital_status`, `religion`, `entry_*`, `felon`, `msc_charge`, `final_charge`, case lifecycle, `file/sheet/row_original` | — | CORRECTLY EXCLUDED per structure doc |

No gold column lacks a bronze source. The bronze doc's Gold Schema Classification proposed
`detention_facility_code` "only if the topic reports by facility" — it does not.

## Value-Level Spot Checks

**Extreme rows (4a)** — every per-year max/min `avg_stint_length_days` state cell traced to
its bronze rows; all MATCH:

| Cell | Gold | Bronze evidence |
|------|------|-----------------|
| 2022-12, all, cbp, released_on_order, el_salvador | n=3, avg 476.2368 | 3 STWRTGA rows booked 2022-12-21 (13:35/14:04/14:05), lengths 398.902 / 576.820 / 452.988, reasons `Order of Supervision - Humanitarian`, `Order of supervision` ×2, all `EL SALVADOR` — mean 476.2368 |
| 2022-10, all, all, other, el_salvador (global min) | n=1, avg 0.000694 | ATLHOLD row booked 2022-10-05 14:00, out 14:01, `U.S. Marshals or other agency…`, length 0.000694 (one minute) |
| 2023-02, all, all, other, jamaica (global max) | n=1, avg 717.0 | STWRTGA row 2023-02-06 18:00 → 2025-01-23 18:00, `Relief Granted by IJ`, length 717.0 |
| 2023-05, all, all, removed, nicaragua | n=1, avg 0.0 | ATLHOLD 2023-05-03 06:22 → 06:22, `Removed`, length 0.0 |
| 2024-09, all, unknown, transferred, jamaica | n=1, avg 609.2139 | STWRTGA 2024-09-09 → 2026-05-11, `Transferred`, NULL program group |
| 2024-03, all, all, removed, china | n=1, avg 0.0 | ATLHOLD 2024-03-25 05:10 → 05:10, `CHINA, PEOPLES REPUBLIC OF` |
| 2025-01, all, all, released_on_order, china | n=1, avg 527.7771 | STWRTGA 2025-01-27 → 2026-07-09, `Order of supervision` |
| 2025-02, all, all, removed, vietnam | n=1, avg 0.0 | ATLHOLD 2025-02-24 09:22 → 09:22 |
| 2026-01, all, all, released_on_bond, nigeria | n=1, avg 169.7403 | STWRTGA 2026-01-13 23:14 → 2026-07-02 17:00, `Bonded Out - IJ`, `Female` |
| 2026-01, all, ice, removed, india | n=1, avg 0.0 | ATLHOLD 2026-01-26 08:55 → 08:55 |

`num_stints` per-year max = the annual all-`all` row (4,452 / 20,929 / 21,110 / 42,002 /
43,442) = counted stints per year; min 0 = zero-filled cells. Georgia max stint length
1,097.875 days; 0 negative, 0 over the 1,406-day window (so the §4b guard masked nothing —
consistent with the manifest having no `stint_length_days` mask entry).

**Ordinary traces (4b)**:
- 2025-07, male, ice, transferred, mexico: gold 768 / 768 / 15.000194; bronze filter
  (July 2025 book-in, `Male`, `ICE`, `Transferred`, `MEXICO`) n=768, ended 768, mean
  15.000194 — MATCH.
- 2026-03, female, cbp, still_detained, venezuela: gold 0 / 0 / NULL; bronze n=0 — MATCH
  (a correctly zero-filled leaf cell).
- 2024, all months, all, unknown agency, other release, other citizenship: gold 5 / 5 /
  96.3808; bronze n=5 (`TRINIDAD AND TOBAGO` ×3, `GEORGIA`, `KENYA`), ended 5, mean
  96.3808 — MATCH.
- Annual `month='all'` rows, all five years, all three metrics — MATCH (table above; avg
  34.2539 / 37.4030 / 39.8754 / 29.4347 / 15.3016).
- `still_detained` annual rows: 2025 gold 256 / 0 / NULL = bronze 256 NULL-book-out stints
  booked in 2025 — MATCH (all 35 year × release_reason cells match).
- County rows for Stewart (13259) and Charlton (13049), every year — MATCH exactly (e.g.
  Stewart 2025: 14,198 / 14,130 / 48.0517; Charlton 2026: 12,941 / 10,561 / 25.3150). All 34
  published county cells match; 0 over-suppressed (raw ≥5 but NULL), 0 under-suppressed.

**Full-cube recompute** — DuckDB `GROUP BY year, CUBE(month, demographic, agency, reason,
country)` over the 131,935 events (with NULL-gender rows contributing only where gender is
rolled up), joined to all 124,800 state gold rows: 0 `num_stints` mismatches, 0
`num_stints_ended` mismatches, 0 avg-null-pattern mismatches, max |Δavg| 2.1e-13;
83,238 rows are zero-filled; 0 cube cells fall outside the gold grid.

**Sentinel year-attribution (4c)** — N/A: `year`/`month` come from the `book_in_date_time`
Date; the only year literals in transform.py are the coverage constants. Timezone evidence
(the transform takes the "UTC"-labelled timestamps at face value): the hour-of-day
distribution of Georgia book-ins peaks at 10–13 and troughs at 03, which is a wall-clock
pattern, not a UTC one; only 40 book-ins fall in 00:00–04:59 on a first-of-month day, so even
the alternative reading would move ≤40 stints across a month boundary. Face value is the
better-supported choice.

**Aggregate-row reconciliation (4d)** — state rollup vs county sum per year (`num_stints`):
2022 4,452 vs 4,452; 2023 20,929 vs 20,927; 2024 21,110 vs 21,110; 2025 42,002 vs 41,929
(Savannah 66 + withheld 7); 2026 43,442 vs 42,511 (Savannah 930 + withheld 1). County sum
never exceeds state; residual is fully explained by Savannah + withheld cells. No `.mean()`
of a rate during aggregation — the average is `sum_days / n_days` after the grid fill.

**Dedup (4e)** — single file, single era: no overlap years. DDP's `duplicate_drop_row`
(749 Georgia rows in window, 0 pre-window) verified to mean what the transform assumes: each
flagged row is a minutes-to-hours administrative stint (`Processing Disposition Changed
Locally`, or a zero-length `Transferred`) immediately followed by the real stint for the same
person at the same facility on the same day — e.g. STWRTGA 2022-10-31 12:24→14:41 (flagged)
then 14:41→2022-12-07 `Removed` (kept). 733 of 733 flagged (person, facility) pairs have an
unflagged twin. `duplicate_likely` (748) and `duplicate_likely_sameday` (748) are subsets of
the drop flag, as the transform logs.

**Suppression (4f)** — Hall 2023: bronze 2 → gold NULL/NULL/NULL; Bryan 2025: 3 → NULL;
Telfair 2025: 1 → NULL; Echols 2024 (no facility): 0 → NULL (row present on the grid);
Hall 2026: 26 → 26 / 26 / 0.00569 published. Manifest mask: 761 cells per count column
(= 795 county rows − 34 published), 10 of 130,939 people (0.01%) withheld, 0 complementary
(rules 3–4 never fire: no partition column, and ≥151 NULL counties per year).

## Validation Cross-Read

`_validation.json` 2026-09-06T13:33:21Z: passed, 22 pass / 0 fail / 0 warning.
`contract_parquet_schema`, `contract_quality_sql` (32 checks), `grain_uniqueness`,
`foreign_keys` (159 counties, 3 demographics), `geography_nulling`, `disclosure_control`
(counties, min cell 5, 2 count columns) all pass. Contract `schema_hash`
`2d017dbfddc76a63057bc992f414812ce2789113193b0f4e093ced17a49cf237`, `version 1.0.0`.

**§4b masking audit (5b)** — one `_null_*` helper, `_null_implausible_stint_lengths`
(`[0, 1406]` days at event level): masked 0 in this release, so no manifest entry (correct —
an absent section means zero events); handling documented in the `avg_stint_length_days`
description; range guarded by the authored `avg_non_negative` and `avg_within_coverage_window`
checks. The disclosure mask is recorded (`num_stints` 761, `num_stints_ended` 761, with
count + reason + people share) — `years` is omitted, which the per-year `null_count` in
`metric_stats` compensates for. PASS.

**§15b coverage (5c)** — the 32 checks cover the state grid's completeness, all five
partitions for both counts, `ended ≤ stints`, `still_detained ⇒ ended = 0`, avg null
semantics on both grains, the county grid, no county zero, and the county rollup bound.
Missing: the mirror of `still_detained_has_no_ended` — for any *ended* release reason,
`num_stints_ended = num_stints` (holds today: 0 violations; enforced at event level by the
transform's co-null `RuntimeError`, but not on the served contract). See Fix 2.

**v1 parity (5d)** — N/A — no v1 baseline (`docs/rebuild/v1-baseline.yaml` has no
immigration entries; the baseline predates every non-education domain).

## Cross-Era Consistency

One era, one file. Year-boundary continuity of the monthly state series is smooth
(Dec 2022 1,563 → Jan 2023 1,390; Dec 2023 1,538 → Jan 2024 1,451; Dec 2024 1,874 → Jan
2025 2,259; Dec 2025 4,819 → Jan 2026 4,824). The 4.7x 2022→2023 annual ratio is the
October–December partial year; the 2.0x 2024→2025 ratio is a genuine month-by-month climb
(2,259 in January 2025 to 8,726 in July 2026), not a cumulative-publication artifact; 2026-08
= 870 (six days). Cross-year NULL sweep: no column is ~100% NULL in any year; count NULL
share 0.5–1.6% (county rows only); `avg_stint_length_days` NULL share 67–71% every year
(zero-filled state cells + county). Average falls from 39.9 (2024) to 15.3 (2026) — the
documented right-censoring of still-open stints, stated in `limitations`.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Projection is explicit (`BRONZE_COLUMNS`); missing columns raise |
| Era routing | N/A | Single dated release; filename regex enforces exactly one |
| Filter logic logged + justified | PASS | Pre-window (1,597) and dedup (749) on the manifest per year with reasons; post-window 0; null book-in 0 |
| Normalization map completeness | PASS | Every recode is `replace_strict` (raises on a new label); citizenship `other` is an explicit default recorded as the effective map |
| `strict=False` casts | PASS | None on data paths (parquet-native datetimes; `parse_datetime` unused here) |
| Dedup keys + tie-break | PASS | DDP flag verified; gold dedup is a formality on complete grids (collision guard runs first) |
| Year extraction | PASS | Calendar date of `book_in_date_time`, face value (see 4c evidence) |
| Facility county keyed on code | PASS | `_facility_lookup` groups on DETLOC; raises on code→multi-county |
| §4b mask recorded/documented (5b) | PASS | Zero masks this release; guard + description + range checks in place |
| County derived small cell | JUDGMENT | `num_stints − num_stints_ended` = 1 (Stewart 2023) and 3 (Charlton 2024) on published county rows — see Judgment Call 1 |
| `avg_null_iff_no_ended` assumes no §4b mask | LOW (latent) | If the length guard ever masks a value, `NUM_DAYS` can be 0 while `num_stints_ended ≥ 1`, and this state-grain check would fail the transform — desirable as a halt, but the check's description should say so |

## Required Fixes

### Fix 1: `release_reason` description under-describes the `other` bucket
- **Severity**: LOW
- **Issue**: The served column description enumerates `other` as "voluntary departure/return,
  transfer to the U.S. Marshals or another agency, court-ordered or prosecutorial release,
  death, escape". In Georgia gold, `other` (2,384 stints) is 44% `U.S. Marshals or other
  agency` (1,052), **24% `Processing Disposition Changed Locally` (576)**, 17% `Voluntary
  departure` (413), 8% `Relief Granted by IJ` (199), 5% `Proceedings Terminated` (108). The
  second-largest component — an administrative re-booking, not a release — is not named, and
  "relief granted by an immigration judge" is only implicitly covered. Data Talk narrating
  `other` from this text would describe it as releases.
- **Evidence**: Bronze `detention_release_reason` value counts on the 131,935 counted Georgia
  rows (above); `sh.RELEASE_REASON_MAP` routes both labels to `other`; the bronze doc lists
  `Processing Disposition Changed Locally` (12,273) and `Relief Granted by IJ` (6,686) as
  distinct release reasons.
- **Location**: `CONTRACT_COLUMNS` → `release_reason` `description` (and the matching clause
  in `_limitations`) in `transform.py`
- **Suggested fix**: Extend the parenthetical to name the actual components in size order:
  "transfer to the U.S. Marshals or another agency, an administrative re-booking recorded as
  'Processing Disposition Changed Locally', voluntary departure/return, relief granted by an
  immigration judge, proceedings terminated, court-ordered release, withdrawal, death,
  escape". Prose only — no `schema_hash`/`version` change.

### Fix 2: Author the complement of `still_detained_has_no_ended`
- **Severity**: LOW
- **Issue**: §15b — the topic's strongest co-null invariant is only half-authored. A stint
  with any recorded release reason has a book-out by construction, so on state rows with
  `release_reason NOT IN ('all','still_detained')`, `num_stints_ended` must equal
  `num_stints`. It holds today (0 violations) and the transform asserts co-null at event
  level, but the served contract (and the nightly `--s3-test` against R2) cannot see it.
- **Evidence**: `SELECT COUNT(*) … WHERE county_fips IS NULL AND release_reason NOT IN
  ('all','still_detained') AND num_stints_ended <> num_stints` → 0 on current gold; the
  `prepare_stints` `RuntimeError` guard is the only enforcement.
- **Location**: `QUALITY_CHECKS` in `transform.py`
- **Suggested fix**: Add `ended_reasons_fully_ended` (dimension `consistency`, `mustBe: 0`)
  with the query above. Authored quality checks sit outside `schema_hash` — no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: Derived county small cell — `num_stints − num_stints_ended` of 1 and 3
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The contract tells the reader "num_stints − num_stints_ended is the number
  still held at extraction". On published county rows that difference is **1** for Stewart
  2023 (9,405 − 9,404) and **3** for Charlton 2024 (6,735 − 6,732) — a county-grain count
  below 5, published by subtraction. The domain rule 2 ("a published 98 of 100 reveals the
  two") targets exactly this shape, but the helper only applies it to `derived` rate
  numerators, and this transform registers only the average (`(None, "num_stints_ended")`),
  so the ended-within-stints pair is never checked.
- **Evidence available**: county query above → 2 rows; sibling `ice_detention_stays` has
  four such rows (Charlton 2022/2023, Stewart 2023, Fulton 2025) and its module docstring
  records that the complement variant was **measured and rejected** because it would blank
  13,001 ended stays (20.7% of the county total) to hide remainders of one or two people
  that are "counts of a category at a 1,000+-bed facility, not identities, and already
  published in the state `release_reason = still_detained` series". The stints transform
  makes no such statement — the decision is silent here.
- **Why uncertain**: The sibling's rationale is sound (over-suppression is also a failure
  per the domain doc; the still-open count at a large facility identifies no person; the
  state `still_detained` series already publishes finer cells), but it is a domain-policy
  call that the domain doc has not settled for count-within-count pairs, and the two
  detention topics should decide it the same way, explicitly.
- **Location**: `main()` step 4 `suppress_county_cells(..., derived=…)` in `transform.py`;
  `src/etl/immigration/CLAUDE.md` "Disclosure control" rule 2
- **If confirmed, suggested fix**: Either (a) adopt the sibling's decision and say so — add
  the same "complement variant measured and rejected" paragraph to this module's docstring
  and a clause to `limitations` ("on county rows `num_stints − num_stints_ended` may be a
  small number; it counts still-open stints at a large facility"), and record the rule for
  nested counts once in the domain doc; or (b) register the pair (a `nested_counts`
  parameter on the helper, since `derived` requires a rate column) at the cost of blanking
  `num_stints_ended` and the average for Stewart 2023 and Charlton 2024. Recommendation: (a).

### Judgment Call 2: State-grain averages over one person
- **Severity if confirmed**: LOW
- **Suspicion**: State rows are complete by the settled rule, so `avg_stint_length_days` is
  published wherever `num_stints_ended ≥ 1`. 8,969 state cells (23% of the 39,375 with an
  average) average exactly **one** ended stint, and 2,491 of those are fully-crossed leaf
  cells (month × gender × agency × release reason × country) — e.g. 2026-01, female, Nigeria,
  bonded out: 169.74 days. Each is one person's exact detention length alongside five
  attributes. The domain doc's own dependents rule says "an average over one person is that
  person's value", but scopes it to county rows.
- **Evidence available**: counts above; `check_disclosure_control` has no rule for the
  `states` detail level (validation: "No disclosure-control rule for detail level
  'states'"); the 2e-13 recompute confirms the values are exact.
- **Why uncertain**: The settled rule (2026-09-06) deliberately publishes state cells in full
  because Georgia is not a geographically identifying unit and the source is public
  person-level data; small-cell state counts (19,260 cells with 1–4 stints) are part of the
  design. Whether an *exact duration* over N=1 crosses a line the counts do not is a policy
  judgment, and a purely statistical case (an N=1 mean is noise the Data Explorer will plot)
  exists independently of disclosure.
- **Location**: `_with_average` in `transform.py`; `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]`
- **If confirmed, suggested fix**: NULL `avg_stint_length_days` at state grain where
  `num_stints_ended < 5` (counts untouched; `avg_null_iff_no_ended` becomes
  `avg_null_iff_ended_below_5`), applied identically in `ice_detention_stays`, and stated in
  the domain doc. If the settled rule stands as written, no change — record the decision in
  the domain doc so the next detention topic does not re-ask it.

## Notes

- `schema_hash` `2d017dbfddc76a63057bc992f414812ce2789113193b0f4e093ced17a49cf237`; validation
  22/0/0; 32 contract quality checks; gold 125,595 rows (124,800 state + 795 county).
- **Bronze doc correction (not a gold defect):** `bronze-data-structure.md` ETL consideration
  4 says the pre-window residue is "189 rows" nationally / "31" in Georgia; those are calendar
  2021 only. Pre-2022-10-01 book-ins are 24,974 nationally and 1,597 in Georgia (the
  January–September 2022 rows are pre-window too). The contract `limitations` states the
  correct 1,597.
- **Residual of withheld cells.** Savannah (state-only) has 0 stints in 2022–2024, so
  `state total − Σ published counties` equals the withheld sum exactly in those years (0, 2,
  0). A reader can learn that the 153 withheld counties held two stints in total in 2023 —
  not which county. Rule 5 (geography) fires only when exactly one county is NULL, so this is
  within the settled design; noted because it slightly weakens "possibly none" for 2023.
- `KOREA` (56) and `SOUTH KOREA` (381) both → `south_korea` (shared vocabulary); no
  `NORTH KOREA` label occurs in Georgia.
- The manifest's `files_processed.year = 2026` is the release's coverage-end year and
  `bronze_rows` is the national count; per-year `bronze` figures are Georgia rows — as the
  transform documents.
- Latent: `avg_null_iff_no_ended` would fail the transform if the §4b length guard ever
  masks a value (NUM_DAYS 0 with ended ≥ 1). That halt is the right outcome; the check's
  description could say it doubles as the mask sentinel.
- Review method: Georgia slice materialized once via `scan_parquet` with the `state == 'GA'`
  filter and a 17-column projection (0.3 s); all recomputes independent of the transform's
  code paths except the shared vocabulary maps themselves, which are the objects under
  review.
