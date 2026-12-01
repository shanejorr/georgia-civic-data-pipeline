# Data Review: ice_detention_stays

**Date**: 2026-09-22
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS FIXES
**Claims**: 39 confirmed / 1 refuted / 0 unverifiable of 40 registered
**Must-fix count**: 1

## Summary

The gold data is accurate end to end: every quantitative claim in the manifest,
docstring, and contract survived independent recomputation from bronze —
membership (78,248 in-window Georgia stays), the per-year ledger, all category
maps, every published county and state cell, the overlap-trimmed Georgia-days
metric, and the disclosure-control tallies all matched exactly. One contract
prose claim is refuted: the `release_reason` description's "four of five such
stays are followed by another ICE stay for the same person within days" — the
~80% share holds only with no time bound (53.7% within 7 days, 66.6% within 14,
73.1% within 30). One Required Fix (MEDIUM, contract prose served downstream).

## Universal Probes

- **P1 grain uniqueness**: `['year','month','county_fips','demographic','arresting_agency_group','release_reason','citizenship_country']` — "UNIQUE — grain holds" (0 duplicates in 125,595 rows).
- **P2 vocabulary anti-joins**: gold distinct ⊆ contract enum and enum ⊆ gold for all five categoricals (`gold_not_in_enum=[]`, `enum_not_in_gold=[]`); manifest `bronze_values_seen` ⊆ `map_used` keys for all four recorded categoricals; my independent bronze distinct-value sets equal the manifest's `bronze_values_seen` exactly.
- **P3 marker/sentinel scan**: no `*`/`TFS`/`N/A`/`ALL`/`Statewide`/etc. survivors in any string column — "scan complete", zero hits (FOIA source has no markers; none fabricated).
- **P4 reverse column lineage**: all 12 gold columns trace — `year`/`month` ← `stay_book_in_date_time`; `county_fips` ← stints `county`; `demographic` ← `gender`; `arresting_agency_group` ← `apprehension_final_program_group`; `release_reason` ← `stay_release_reason`; `citizenship_country` ← same; `num_stays`/`num_stays_ended` ← documented derivations; `avg_stay_length_days` ← `stay_length_days`; `avg_days_in_georgia` ← stints timestamps; `avg_facilities_per_stay` ← `n_stints`. Every structure-doc `not_in_gold` column carries a standing reason (bond family, PII keys, `n_stays` re-identification risk, uncontrolled vocabularies).
- **P5 ledger anchors**: gold rows 125,595 == manifest `total_gold`; per-year rows == manifest `by_year.gold` (9,759 / 31,359×3 / 21,759 — itself exactly the grid arithmetic: 4/13/13/13/9 month slots × 2,400 + 159); years {2022..2026} == contract `available_years`, `year_gaps: []`.

## Shadow Recomputation

- **R1 row ledger** (from raw stints + stays, fresh code): 3,202,317 national stints; 134,281 Georgia stints; −749 `duplicate_drop_row`; −53 NULL `stay_ID`; 133,479 linkable across 80,209 stays — all exact. Per-year Georgia-member stays: 2004:1, 2020:10, 2021:60, 2022:5,061, 2023:15,057, 2024:14,495, 2025:23,553, 2026:21,972 — "matches manifest by_year.bronze: True". Pre-window 1,961 (1,890 of them in 2022) == `total_filtered_explicit`; post-window 0; in-window 78,248 == `any_ga`. **MATCH**.
- **R2 category tally** (bronze distinct straight from raw files): release_reason 25 non-null values + 5,963 NULLs, set == manifest `bronze_values_seen`, 0 unmapped; gender {Male 72,574 / Female 5,621 / Unknown 53}, 0 NULLs; agency {ICE 51,930 / CBP 22,166 / NULL 4,152}; citizenship 170 distinct, 0 NULLs, 0 unmapped. Gold `unknown` agency annual sums (219+421+561+1,903+1,048 = 4,152) equal the bronze NULL count exactly. **MATCH**.
- **R3 metric totals**: state all-cells vs recompute — 5/5 years MATCH on all five metrics (e.g. 2024 gold (14,495 / 14,428 / 76.8936 / 55.0744 / 3.2061) == recomputed). Month level: 47/47 cells match for `num_stays` and `num_stays_ended`. Categorical columns: 10 series (male, female, removed, transferred, still_detained, cbp, unknown-agency, mexico, unknown-citizenship, other) × 5 years — 0 mismatches. **MATCH**.
- **R4 extremes reachability**: bronze in-window `stay_length_days` [0.0007, 1,213.2] ⊂ [0, 1405] and `n_stints` ≥ 1 and per-stay `ga_days` ≤ stay length + 1e-6 — the §4b masks correctly never fire ("None fires in this release" confirmed). Gold per-year average ranges lie inside the bronze input ranges every year (e.g. 2024 gold avg [6.6156, 541.7635] within inputs [0.0007, 864.68]). **MATCH**.
- **R5 aggregate reconciliation**: independent county placement (per-stay overlap-trimmed Georgia days by facility county; winner = max days, tie → most recent book-in → lower FIPS, NULL last): 78,232 placed / 16 state-only / 0 exact ties — all exact. 24 published county cells match recompute exactly (counts AND all three averages: 0 mismatches); 0 NULLed cells with recomputed ≥ 5 (no suppression miss); 0 published zeros; nonzero withheld cells = 5 cells summing to 10 stays and 6 cells summing to 13 ended stays — exactly the manifest's "10 of 78,232" / "13 of 72,269". Overlap trim: 3 stays, 151.9972222222222 days — exact. Winner counties are only Stewart 39,809 / Charlton 34,437 / Fulton 2,081 / Irwin 1,654 / Clayton 222 / Floyd 27 / Cobb 2. **MATCH**.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring+manifest | Membership = any non-dup GA stint; 78,248 in-window vs 68,369 longest (strict subset) / 31,385 first / 44,679 last | R1 + national readings | CONFIRMED | all four figures exact; "longest GA is strict subset of any-GA: True" |
| C2 | docstring+manifest | 9,879 added stays; 88.1% longest in AZ/MS/TX/LA; median 7.6125 GA days / 26.0% of stay; 71.9% ended in GA | reconciliation recompute | CONFIRMED | "added stays: 9879"; share 0.881061; median 7.6125; 0.260042; ended-in-GA 0.718964 = 6,828/9,497 (NULL `state_last` excluded) |
| C3 | docstring | 53 NULL-stay_ID GA stints logged, not counted; every GA stay_ID exists in stays file | membership recompute | CONFIRMED | "dropped_null_stay_id: 53"; "GA stay_IDs missing from stays file: 0" |
| C4 | docstring+manifest | County = most Georgia stint days; open stint → 2026-08-07; NULL county a candidate → 16 state-only; 0 exact ties | R5 | CONFIRMED | "placed in county: 78232 (manifest: 78232)"; "state_only: 16"; "exact ties at top: 0" |
| C5 | docstring | Overlapping GA stints (3 stays) counted once; avg_days_in_georgia ≤ avg_stay_length_days | overlap trim + cell diff | CONFIRMED | "stays with overlapping GA stints: 3"; "total overlap days trimmed: 151.9972222222222" — both exact; co-null + inequality held cell-level |
| C6 | docstring | Whole-stay measures describe the whole stay; year/month from STAY book-in | R3 month/categorical cells | CONFIRMED | 47/47 month cells, 50/50 categorical year-cells match |
| C7 | docstring | Calendar year; coverage 2022-10-01 → 2026-08-06; pre-window dropped with reason | R1 | CONFIRMED | pre-window 1,961, reason `"_event_date before coverage start 2022-10-01"`; post-window 0 |
| C8 | docstring | stay_ID unique; stints↔stays cross-check 1,264,756 = 1,264,756 | distinct-count recompute | CONFIRMED | "distinct non-null stay_ID in stints: 1264756 (stays rows: 1264756)"; 0 NULLs, n_unique == rows |
| C9 | docstring | §4b masks defined (durations / stint counts / Georgia days); none fire | premise ranges | CONFIRMED | length [0.0007, 1213.2]; n_stints min 1; ga_days within length; no negatives |
| C10 | docstring | Dedup tie-break a formality on complete grids | P1 | CONFIRMED | grain unique |
| C11 | docstring | Disclosure design: averages as dependents; thin averages at every grain; complement variant rejected | masked tally recompute | CONFIRMED | masked 17,816 = 17,810 state + 6 county cells with ended ∈ [1,5); 19,591 = 19,586 + 5; min published county count 5; no zeros |
| C12 | manifest | files_processed shapes: stints 3,202,317×53; stays 1,264,756×71 | schema diff | CONFIRMED | "claimed: 53 actual: 53; diff []" and "stays claimed: 71 actual: 71; diff: []" |
| C13 | manifest | total_bronze 80,209; total_gold 125,595; years_processed 8 | P5 + R1 | CONFIRMED | both anchors exact; 8 distinct bronze years |
| C14 | manifest | by_year bronze/gold per year | R1 + grid arithmetic | CONFIRMED | bronze per-year exact; gold per-year == slots × 2,400 + 159 |
| C15 | manifest | total_filtered_explicit 1,961, all pre-window | R1 | CONFIRMED | 1,890 (2022) + 71 (2004/2020/2021) = 1,961 |
| C16 | manifest | agency map ICE→ice, CBP→cbp; NULL → unknown | R2 | CONFIRMED | 4,152 NULLs; gold unknown cells sum 4,152 |
| C17 | manifest | citizenship map: 170 seen, 0 unmapped, 24 produced | R2 | CONFIRMED | sets equal; "values not in map_used keys: []" |
| C18 | manifest | gender map; Unknown counts toward all only | R2 | CONFIRMED | 53 Unknowns; male+female 78,195 ≤ all 78,248 |
| C19 | manifest | facility→county map (17 codes; SAVHOLD → state_only) | R5 + facility scan | CONFIRMED | "facility codes with NULL county: ['SAVHOLD']"; 0 unresolved names; 0 multi-county codes |
| C20 | manifest | release_reason map: 25 seen, 0 unmapped; still_detained from NULL book-out | R2 | CONFIRMED | sets equal; 5,963 NULLs; still_detained gold cells match |
| C21 | manifest | metric_stats per year (min/max/mean/nulls) for 5 metrics | gold recompute diff | CONFIRMED | "metric_stats cells mismatched: 0 of 25" |
| C22 | manifest | masked_values tallies (771/772 county cells; 17,816/17,816/19,591 averages; 10/13 hidden stays) | suppression recompute | CONFIRMED | all figures exact, incl. hidden sums 10 and 13 |
| C23 | manifest notes | georgia_membership_stints figures (134,281/749/53/133,479/80,209; drift 1.14e-13) | membership recompute | CONFIRMED | all exact; drift 1.1368683772161603e-13 reproduced at ns resolution |
| C24 | manifest notes | county rule figures (78,248/78,232/16/0 ties/31,143 multi-location/3 overlaps) | R5 + location variants | CONFIRMED | all exact; 31,143 = distinct GA counties touched by in-window stays |
| C25 | manifest notes | membership_reconciliation block | reconciliation recompute | CONFIRMED | every figure exact (C2) |
| C26 | contract | limitations prose figures (window, 1,961 dropped, readings, 88%, 7.6 days/26%, 72%, 48% transfer-out, 47.4 of 60.0 days, 99.98% resolved, 7.6%/24% open) | targeted probes | CONFIRMED | 48% → 0.484 (top end states GA/LA/TX); 99.9796% resolved; open 7.62% overall, 24.4% for 2026; means 47.4486/59.9962 exact |
| C27 | contract+validation | 36 quality SQL checks; _validation 22 pass / 0 fail / 0 warn | _validation.json + independent re-derivation | CONFIRMED | validation passed; the underlying facts independently reproduced (grain, grid, partition sums, co-null, county rules) |
| C28 | contract | year_range 2022-2026; available_years; no gaps | P5 | CONFIRMED | distinct years {2022..2026} |
| C29 | contract | key_metric num_stays; zero_is_real (state zeros real; county never publishes 0) | gold scan | CONFIRMED | 87,466 state zero cells on the complete grid; "county cells publishing a zero: 0" |
| C30 | contract | enums (month 13, demographic 3, agency 4, reason 8, citizenship 25) | P2 | CONFIRMED | bidirectional match |
| C31 | contract | dataGranularityDescription (one row per 7-key tuple) | P1 | CONFIRMED | grain unique |
| C32 | contract | coverage window = 1,405 days | arithmetic | CONFIRMED | (2026-08-06 − 2022-10-01).days = 1405 |
| C33 | contract | "Hall, Chatham and a few more never hold a stay's most time… those counties carry no stays"; Floyd/Cobb short-period jails | R5 winner distribution | CONFIRMED | only 7 winner FIPS (Stewart/Charlton/Fulton/Irwin/Clayton/Floyd/Cobb); Floyd 27, Cobb 2 stays |
| C34 | contract | "in Georgia four of five [transferred] stays are followed by another ICE stay for the same person within days" | follow-up join on unique_identifier | **REFUTED** → Fix 1 | within 7d 53.7%; 14d 66.6%; 30d 73.1%; unbounded 80.6% (5,878 transferred stays) |
| C35 | contract | agency partition exhaustive (NULL → unknown sums to all) | partition probe | CONFIRMED | gold unknown sums == bronze NULLs (4,152) |
| C36 | contract | 22 named countries + other/unknown | P2 + enum count | CONFIRMED | 22 named values in gold and enum |
| C37 | contract | state rows complete; county counts < 5 (zero incl.) withheld | gold scan + R5 | CONFIRMED | 0 NULL state counts; 0 published county zeros; 0 suppression misses |
| C38 | contract | avg_days_in_georgia ≤ avg_stay_length_days (1e-6 tol) | recompute | CONFIRMED | held at state all-cells and all published county cells |
| C39 | contract | complete 159-county × 5-year grid | P5 | CONFIRMED | 795 county rows; 159 FIPS × 5 years |
| C40 | docstring+contract | multi-location stays "most often the Atlanta hold room and Stewart, or Folkston and Stewart" | pair tally | CONFIRMED | top combos ATLHOLD\|STWRTGA 12,429; FIPC*\|STWRTGA 3,329/1,507; county pairs Fulton\|Stewart, Charlton\|Stewart |

## Code Findings

- **Cause of the refuted claim (C34)**: `transform.py` ~L872-876, the
  `release_reason` column description — hardcoded authored prose ("in Georgia
  four of five such stays are followed by another ICE stay for the same person
  within days"); no code computes the figure. Probes: of 5,878 Georgia
  in-window transferred stays, 3,156 (53.7%) have another stay within 7 days,
  66.6% within 14, 73.1% within 30; only the unbounded share (any later stay,
  4,740 = 80.6%) matches "four of five". The number and the time qualifier
  cannot both hold; the substantive reading (re-booking gap, not custody
  hand-off) remains supported by the 80.6% eventual figure.
- **Silent-failure constructs audited**:
  - `read_georgia_stints` L1175 `duplicate_drop_row.fill_null(False)` — a NULL
    flag would be kept silently, but bronze has none (True 46,430 / False
    3,155,887, 0 NULLs nationally; 0 in the Georgia slice). Verified-safe;
    a NULL would also log a warning.
  - `recode_categoricals` L1381 `replace_strict(GENDER_MAP, default=None)` — an
    unexpected gender label would silently fold into `all`; bronze carries
    exactly {Male, Female, Unknown}, so the dangerous input is absent.
    Verified-safe for this release. `agency`/`reason` use `replace_strict`
    with NO default (L1385, L1391) — unmapped labels raise loudly. Safe.
  - `read_georgia_stays` L1270 `state_last.fill_null("")` in the 48% stat —
    NULL counts as "ended elsewhere"; measured impact 0.484 vs 0.4839 —
    immaterial. Verified-safe.
  - `_resolve_stint_counties` — named-but-unresolved counties RAISE (L1572-79);
    multi-county facility codes RAISE (L1589-94); join row-count guard
    (L1570-71). No silent path; my independent name→FIPS join had 0 unresolved.
  - `attach_georgia_time` joins (semi L1679, inner L1704, left L1706) — guarded
    by the L1707-10 raise if any counted stay loses its Georgia time; my
    recompute placed all 78,248 stays. Verified-safe.
  - `_with_averages` denominators are non-null counts (`_n_days`), which could
    differ from `num_stays_ended` if an ended stay had a NULL length — 0 such
    rows in this release ("ended with NULL stay_length: 0"). Verified-safe.
  - `_record_by_year` L1328 `dt.year().fill_null(0)` — bookkeeping only; no
    NULL event dates exist.
  - The masked-count attribution (C11/C22) is exact once the helper order in
    `main()` is read: `null_thin_averages` runs BEFORE `suppress_county_cells`,
    so its tally = state cells with N ∈ [1,5) plus county cells with N ∈ [1,5)
    (17,810 + 6 = 17,816; 19,586 + 5 = 19,591).

## Required Fixes

### Fix 1: `release_reason` description — "four of five … within days" is not supported
- **Severity**: MEDIUM
- **Issue**: The `release_reason` column description (served verbatim by the REST
  schema endpoint, MCP `describe_dataset`, and Data Talk grounding) claims that
  in Georgia "four of five such stays are followed by another ICE stay for the
  same person within days". Measured on bronze: 53.7% are followed within 7
  days, 66.6% within 14 days, 73.1% within 30 days; the ~80% share (80.6%)
  holds only with NO time bound. As written, the claim pairs an unbounded-share
  number with a short-window qualifier the data refutes.
- **Evidence**: of 5,878 Georgia in-window stays with `stay_release_reason ==
  'Transferred'` (matched to later stays on `unique_identifier`): "next stay
  within 7d: 3156 = 0.5369"; "within 14d: 3912 = 0.6655"; "within 30d: 4296 =
  0.7309"; "any later stay at all: 4740 = 0.8064". The ending-in-GA subset is
  worse (52.1% within 7d).
- **Location**: `transform.py`, `release_reason` column description (~L872-876).
- **Suggested fix**: Reword so the number and the window agree, e.g. "in
  Georgia four of five such stays are followed by another ICE stay for the same
  person (over half within a week), so it marks a re-booking gap, not a
  hand-off out of ICE custody" — or drop the window entirely. Contract prose
  only; no gold data change; no version bump (descriptions sit outside
  `schema_hash`).

## Notes

- **Independence**: `data-review-claude.md`, `data-review-codex.md`, and the
  prior `data-review-kimi.md` were not read before this register and probes
  were final; the report overwrites the prior kimi review per the skill. The
  prior review was a BLOCKED stub (stale transform at that time); the transform
  has since been re-run and Phase 0 freshness now passes.
- **schema_hash** `dd125f43…` was not independently re-derived; the contract↔
  parquet sync it guards was instead verified directly (grain, columns, enums,
  and every published cell recomputed from bronze).
- **Manifest bookkeeping artifact (not an error)**: `by_year.2026` shows
  `filtered: 213, filtered_explicit: 0` — the shared helper's max(0, bronze −
  gold) arithmetic (21,972 − 21,759 grid rows), not dropped stays; post-window
  stays are 0.
- **Contract prose nuance (not flagged)**: "(Floyd, and Cobb, whose small
  counts are withheld)" — defensible: Floyd's small 2022-2024 cells are
  withheld while its 2025-2026 cells (≥ 5) publish; Cobb (2 stays) is always
  withheld.
- **Measurement-resolution note**: `max |stint_length_days − timestamps|`
  reads 0.0 at microsecond resolution and exactly the manifest's
  1.1368683772161603e-13 at nanosecond resolution — the manifest figure is
  reproducible.
- **Coverage caveat**: the structure doc's all-years Georgia readings
  (32,988 / 70,116 / 46,097) are ground-truth context, not pipeline claims;
  only the in-window readings (which the contract quotes) were probed.
- Validation: `_validation.json` 22 pass / 0 fail / 0 warning, fresh
  (2026-09-23T03:18:49Z == manifest `generated_at`).
