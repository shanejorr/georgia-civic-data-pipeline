# Data Review: eoir_case_outcomes

**Date**: 2026-09-06
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

> Re-review after the disclosure-rule changes (rule 3 now withholds the county
> `all` total; NULL-custody cases excluded from county rows; averages withheld
> below N = 5 at every grain). Split topic: bronze is the parent
> `data/bronze/immigration/deportation_data/eoir_cases/` (one 10,853,283-row
> parquet); there is no `eoir_case_outcomes/` bronze directory and none is
> expected. Non-education topic — v1 parity N/A.

## Summary

The gold reproduces from bronze exactly: an independent re-aggregation of the
384,027 Georgia cases (`state_fips_code == '13'`, all inside 1997-10-01 →
2026-08-01) matches every one of the 339,300 state rows on all three counts,
the rate, and the average under the new N ≥ 5 rule (0 mismatches), and matches
every published county value (3,670 / 3,251 / 1,879 counts, 1,689 rates, 3,251
averages; 0 mismatches). The three items the re-review was asked to confirm
all hold: (1) no county-year with a published `all` count has a residual in
1–4 (0 / 0 / 0 across the three counts), the parts are intact (`never_detained`
publishes in 1,650 county-years, `all` in 995), no county count of 0–4
survives anywhere, and rule 4 was never needed (every year has ≥ 96 NULL
county totals, every (year, custody) group ≥ 28 NULL counties); (2) Gwinnett
2024 `all` = 17 + 8,522 + 193 = 8,732 with the NULL-custody case counted at
state grain only; (3) `avg_days_to_decision` is NULL exactly where
`num_cases_decided` < 5 (56,261 state + 4,664 county = 60,925 cells) and
published averages recompute exactly from bronze, including the two months
that hold §4b-masked durations. The prior review's five fixes have all landed.

What the review found is one level up: the rules are implemented as specified,
but the *specification* leaks in three ways a reader who knows the documented
rules can exploit by subtraction — a rule-2-withheld removal count is
recovered exactly in 30 county-years (HIGH); a published total over two
withheld parts each ≤ 4 pins both parts to ≥ 1 in 103 county-years, and to
exactly 4 in Richmond 2025 (MEDIUM); and the rule-3 withholding of the total
is itself a signal that the withheld parts sum to 1–4 in 968 county-years
(NEEDS_JUDGMENT — the settled design, so routed to a decision). Plus a served
prose contradiction: the contract still says a NULL state average means "no
case decided", while 56,261 state cells with 1–4 decided cases are now NULL.

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Status |
|--------|-------------|--------------------|----------|--------|
| `demographic` (from `sex`) | 2 | 2 (`Female`, `Male`) | 0 | PASS |
| `custody` | 3 | 3 | 0 | PASS |
| `in_absentia` | 2 | 2 (`true`, `false`) | 0 | PASS |
| `citizenship_country` (from `nationality`) | 222 (effective map) | 222 | 0 | PASS |
| `case_outcome_class` (pseudo-categorical) | 27 | 27 | 0 | PASS |

**Map review (every entry):**

- `demographic`: `Male → male`, `Female → female` — correct. NULL `sex`
  (152,278 Georgia cases, 39.65%) maps to nothing and counts toward `all` only;
  the manifest records the gold series as `all` for those. Correct per the
  domain rule (no unknown-gender key in the demographics dimension).
- `custody`: `Never Detained → never_detained`, `Detained Throughout →
  detained_throughout`, `Released → released` — correct. The 3 NULL-custody
  Georgia cases (Tattnall 2023 ×2, Gwinnett 2024 ×1) count toward the state
  `all` only and are excluded from county rows (verified: county `all` −
  Σ county parts = 0 in every county-year pre-suppression; state annual total −
  Σ county pre-suppression totals − NULL-custody cases = 0 in all 30 years).
- `in_absentia`: Boolean `true → yes`, `false → no` — correct; bronze has no
  NULLs on the Georgia slice (asserted by the transform, confirmed: 0).
- `citizenship_country`: all 22 named countries map to themselves; the three
  EOIR unknown labels (`Stateless - Alien Unable To Name A Country`, `No
  Nationality`, `Unknown Nationality`) → `unknown` (prior Fix 4 landed; 159 NULL
  + 63 labelled = 222 cases). Everything else → `other`. Checked the `other`
  bucket for mis-routed named countries: `North Korea` (10 cases) → `other` is
  correct (`KOREA`/`SOUTH KOREA` → `south_korea`, 639 cases); `Soviet Union`,
  `Democratic Republic Of Congo`, `Dominica`, `Mauritius` → `other` all correct.
  Top `other` countries: Ghana 887, Turkey 830, Pakistan 799, Chile 641.
- `case_outcome_class`: the four `Remove*` labels → `removal_order`; all 23
  other observed labels → `other_completion`. Semantically right: `Grant-CAT
  Withholding` / `Grant-CAT Deferral` (relief granted without a removal order)
  and `Deny` (the Withholding-Only outcome) are correctly *not* removal orders;
  `Remove-INA Withholding Granted` etc. are removal orders whose execution is
  barred and correctly count. One label from the national bronze doc,
  `Haitian` (496 nationally), is not observed in Georgia — fine, the map is
  built from observed labels and `replace_strict` would raise on a new one.

**2e Asian/PI**: N/A — `demographic` is sex only (`all`/`female`/`male`); race
buckets present at the latest state row: `[]`.
**2f Mutual exclusivity**: PASS — single convention; `male + female ≤ all`
enforced by the three `state_demographic_parts_within_*` checks.

**Row-count reconciliation** (manifest `row_counts` vs actual): `total_gold`
358,380 = parquet rows 358,380 (339,300 state + 19,080 county). Per year the
gold row count is structural — 900 categorical combinations × (months in
window + 1) + 636 county rows: 1997 = 4 × 900 + 636 = 4,236; 1998–2025 =
13 × 900 + 636 = 12,336; 2026 = 9 × 900 + 636 = 8,736 — all match. Bronze per
year matches the bronze doc's Georgia table exactly (536 … 61,971 … 16,543).
The manifest's `total_filtered: 25,647` (and per-year `filtered` in 2011–12,
2017–19, 2021–26) is the generic manifest's *derived* `max(bronze − gold, 0)`,
not a real drop: `filtered_explicit` is 0 in every year and
`filter_to_coverage` dropped nothing (`0 Georgia case(s) fell outside the
window` in `limitations` is correct). For a cube-shaped topic the expansion
factor is not meaningful; the bronze → gold check is the exact recomputation
below.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| `nta_date` | `year`, `month` | MAPPED (calendar year/month of filing) |
| `state_fips_code` | — (filter `== '13'`) | MAPPED as filter; `county_fips` NULL on state rows |
| `county_fips_code` | `county_fips` | MAPPED (Utf8 throughout, 155 codes, all in the counties dim; the 4 counties with no case — Crawford, Glascock, Talbot, Webster — appear as all-NULL grid rows) |
| `sex` | `demographic` | MAPPED |
| `custody` | `custody` | MAPPED (doc proposed the name `custody_status`; `custody` is the shared sub_topic name) |
| `in_absentia` | `in_absentia` | MAPPED |
| `nationality` | `citizenship_country` | MAPPED (shared vocabulary; doc proposed `nationality`) |
| `case_outcome` | `num_cases_decided`, `num_removal_orders` | MAPPED as derived counts; the doc's `case_outcome` categorical is deferred under the domain's ≤ 3-categorical budget (documented in the module docstring) |
| `ij_or_bia_completion_date_last` | — | CORRECTLY EXCLUDED (used only to assert "decided" ⇔ non-null outcome; NULL sets identical: 100,403) |
| `nta_date_to_ij_or_bia_completion_date_last_days` | `avg_days_to_decision` | MAPPED (doc said `unit: ratio`; domain doc overrides to no unit — correct) |
| `case_type` | — | CORRECTLY EXCLUDED as a categorical (deferred); read only to count 1,482 Withholding-Only cases for `limitations` |
| `birth_year` → `age_group`, `case_priority` | — | CORRECTLY EXCLUDED (deferred under the categorical budget) |
| `represented`, `e28_date`, `bond_*`, `asylum_*` / relief decisions | — | CORRECTLY EXCLUDED (families 2–4) |
| `idncase`, `judge_*`, `court_*`, `hearing_location_*`, `place*`, `charge_section_*`, `detention_*`, `deported_*`, appeal fields, `entry_date`, `language`, `*_code` twins | — | CORRECTLY EXCLUDED (never materialised beyond the projected scan) |

No gold column lacks a bronze source. Contract prose fidelity: audited every
figure in `limitations` against bronze — sex missing 39.7% (39.65%); recorded
on 3% / 40% / 87% by era (2.9% / 40.1% / 86.9%); 26% of all and 58% of 2026
filings pending (26.1% / 58.3%); 68.0% removal rate (192,736 / 283,624);
1,482 Withholding-Only cases with **zero** `Remove*` outcomes (the "can never
produce a removal order" claim holds); 5.2% `other`; Stewart 99.3% / Charlton
98.6% / Irwin 98.3% detained-throughout; 995 of 4,770 and 1,650 publication
tallies; 3 NULL-custody cases; complete 159 × 30 × 4 grid. All agree. The
contradictions found are in **Fix 3** (average `null_meaning` and the missing
N ≥ 5 sentence).

## Value-Level Spot Checks

Independent recomputation (own recode + own cube, not the transform's helpers)
from the cached Georgia slice; gold compared cell by cell.

**Whole-file comparison**
- State (339,300 rows): `num_cases`, `num_cases_decided`, `num_removal_orders`
  — 0 mismatches each; `removal_order_rate` — 0; `avg_days_to_decision` under
  the rule "NULL iff decided < 5, else mean of non-negative durations" — 0
  mismatches. 56,261 state cells with 1–4 decided cases have a NULL average.
- County (19,080 rows): every published value equals the recomputed value (0
  mismatches on all five columns); minimum published count 5; published
  values in [0, 5): 0; recomputed 0–4 that survived: 0; rule 2 violations
  (`decided − removal` in 1–4 with both published): 0; rate published with a
  NULL component: 0; average published with decided NULL or < 5: 0; average
  NULL with decided ≥ 5 published: 0. County thin averages: 4,664 (+ 56,261
  state = 60,925 = manifest).
- Secondary-suppression reconciliation vs manifest: `num_cases` 968 (all
  `all`-row rule-3 withholdings, 0 part rows), `num_cases_decided` 868 (same),
  `num_removal_orders` 1,205 = 795 `all` rows (309 rule 2 on the `all` row
  itself + 486 rule 3) + 410 part rows (all 410 rule-2 explained). Rule 4
  fired zero times on any column.

**Extreme rows (4a)**
- Global max `avg_days_to_decision` = 7,969.875 — state 1998-07 / all /
  never_detained / no / el_salvador, decided 8. Bronze: 8 El Salvador cases
  filed July 1998, never detained, not in absentia; durations
  `[177, 8700, 8792, 8792, 8943, 9400, 9428, 9527]` (seven terminated /
  dismissed in 2022–2024), mean 7,969.875 — **MATCH**. Under the 10,531-day
  window; real, not a §4b case.
- Global min `avg_days_to_decision` = 2.333 — state 1999-02 / all / all / all
  / south_korea, decided 6. Bronze: six `South Korea` cases, all Detained
  Throughout, all `Remove`, durations `[0, 2, 2, 3, 3, 4]`, mean 2.333 —
  **MATCH**.
- Max `num_cases` (state) = 61,971 (2023 annual) — bronze 61,971 cases,
  31,082 decided, 20,105 removal orders, mean duration 557.507271 — gold
  61,971 / 31,082 / 20,105 / 0.646837 / 557.507271 — **MATCH**.
- Max county `num_cases` = Gwinnett 2023 `all` 14,068 (never_detained 13,679)
  — bronze 14,068 / 13,679 — **MATCH**. Max county removal count = Stewart
  2011 `all` 8,940 of 9,988 decided; Stewart 2009 bronze 6,076 cases / 5,736
  removal orders = gold — **MATCH**.
- Min count = 0 on state rows (e.g. 2025-06 / female / detained_throughout /
  no / venezuela: bronze 0 cases → gold 0 / 0 / 0 / NULL / NULL) — **MATCH**.

**§4b-masked months (4b)**
- State 2022-02 `all`: bronze 1,924 cases, 1,432 decided, 697 removal; the two
  Henry County (13151) cases with duration −70 (`idncase` 10116660, 10116662;
  decided 2021-12-14 before NTA 2022-02-22) are masked, so the mean is over
  1,430 durations = 647.868531 (raw mean incl. negatives would be 646.87). Gold
  1,924 / 1,432 / 697 / 0.486732 / 647.868531 — **MATCH**.
- State 2026-03 `all`: 1,415 decided, 1,414 timed (Charlton 15408204, −1 day)
  → 48.913013 — **MATCH**.

**Ordinary state cells (4b)**
- 2019 / all / male / never_detained / yes / guatemala: bronze 2,954 cases,
  2,954 decided, 2,949 removal, mean 817.214624 → gold identical (rate
  0.998307) — **MATCH**.
- 1998-11 / all / released / all / mexico: bronze 3 cases, 3 decided, 2
  removal → gold 3 / 3 / 2 / 0.666667 / **NULL** (average withheld, N = 3; rate
  kept — rates are not thinned, only averages) — **MATCH** with the rule.
- 2010 / all / all / all / unknown: bronze 19 cases with NULL / `Unknown
  Nationality` / `No Nationality` / `Stateless…` → gold 19 / 19 / 8 — **MATCH**.
- 2004 south_korea: 8 (North Korea's 10 cases stay in `other`) — **MATCH**;
  2016 china: 39 / 39 / 27 — **MATCH**.

**County grain points (4b / 4f)** — bronze by custody → gold:
- **Gwinnett 2024**: bronze Detained 17 / Never 8,522 / Released 193 / NULL 1.
  Gold `all` = **8,732 = 17 + 8,522 + 193** (NULL-custody case excluded), parts
  published; `all` removal NULL because detained removal = 1 (rule 1) leaves a
  residual of 1 (1,068 − 1,006 − 61) → rule 3 — **MATCH**. `all` average
  396.58658 = (17·40.353 + 1,754·399.270 + 77·414.104) / 1,848 — **MATCH**.
- **Stewart 2009**: Detained 6,047 / 6,046 / 5,715; Never 17 / 17 / 14;
  Released 12 / 12 / 7. Gold publishes all counts except never_detained's
  removal (rule 2: 17 − 14 = 3) — but `all` removal 5,736 and detained 5,715 +
  released 7 are published, so 5,736 − 5,722 = 14 is recoverable (Fix 1).
- **Stewart 2024**: Never 10 / 7 / 2, Released 9 / 8 / 4 → both removal counts
  NULL (rule 1), `all` removal 1,618 published (residual 6 over two withheld
  parts). For the removal column the reader cannot tell rule 1 from rule 2, so
  this one is ambiguous (not counted in Fix 2).
- **Irwin 2026**: Detained 769 / 499 / 279; Never 2 / 1 / 0; Released 1 / 1 /
  1. Gold: detained published, never and released NULL, `all` NULL (residual
  3 → rule 3) — **MATCH** with the new rule (previously the 769 was withheld).
- **Irwin 2019**: `all` num_cases NULL (819 − 807 − 11 = residual 1);
  released removal 3 → NULL; `all` removal NULL (residual 4) — **MATCH**.
- **Echols 2019** (small county): Never 7 / 7 / 7, Released 1, Detained 0 →
  gold never_detained 7 / 7 / 7 / 1.0 / 869.29, everything else NULL
  including `all` (residual 1) — **MATCH**.
- **Tattnall 2023**: Detained 6 / Never 208 / Released 1 / NULL-custody 2 →
  `all` NULL (215 − 214 = 1; the two NULL-custody cases no longer inflate the
  residual as they did in the prior review) — **MATCH**.
- **Dooly 2013** and **Richmond 2025**: see Fix 2.

**4c sentinel year-attribution**: N/A — `year` comes from `nta_date`; the only
year literals in `transform.py` are the `RUN_STATS` era boundaries (2012 /
2013–2015 / 2016) used for prose.
**4d aggregate reconciliation**: state annual `all` − Σ county `all`
(pre-suppression) − NULL-custody cases = 0 in all 30 years (2023: 61,971 −
61,969 − 2; 2024: 42,006 − 42,005 − 1). Published county `all` rollup is
21–95% of the state total by year (2021 lowest at 21%: many small never-
detained county cells) and never exceeds it (contract check passes).
**4e dedup tie-break**: N/A — one file, one era, complete grids.
**4f source suppression**: N/A — the source has no markers; the platform's own
suppression is traced above.

## Validation Cross-Read

`_validation.json` 2026-09-06T16:24:15Z: **22 pass / 0 fail / 0 warning**;
`contract_parquet_schema`, `contract_quality_sql` (45 checks),
`grain_uniqueness`, `foreign_keys` (159 counties, 3 demographics),
`disclosure_control` (counties, min cell 5, 3 count columns) all pass.
Contract `schema_hash`: `40d07515cd534e6c5a1f6563c36a7a41e1b39af4e3c3057effb473bc77cd2c4e`,
`version` 1.0.0.

**The three `county_custody_residual_not_disclosive_*` checks** are correctly
written: pivot per (year, county_fips), `MAX(all)` vs `SUM(parts)` (SUM
ignores NULL parts; `COALESCE(parts, 0)` handles the all-parts-NULL case, where
the residual equals the published total ≥ 5), `BETWEEN 1 AND 4`, `mustBe 0`.
Independently recomputed: 0 / 0 / 0 violations. **`avg_days_null_iff_decided_below_5`**
is state-scoped and correct; the county side is covered by
`county_avg_days_null_when_decided_withheld` plus rule 1 (a published decided
count is ≥ 5). Independently: 0 county averages published with decided < 5.

**§4b masking audit (5b)**
- `_null_impossible_durations`: manifest `masked_values` → `avg_days_to_decision`
  count 4, years [2022, 2026] — matches bronze exactly (three 2022 cases at
  −70, −70, −18; one 2026 case at −1; none above the window). Documented in
  the column description and `limitations`; guarded by `avg_days_non_negative`
  and `avg_days_within_coverage_window`. PASS.
- `null_thin_averages`: manifest count 60,925 "(all grains)" — matches 56,261
  state + 4,664 county. Documented **only** in the quality-check description —
  see Fix 3. Range guard n/a (no unit; non-negativity check present).
- `suppress_county_cells`: three mask entries (15,410 / 15,829 / 17,201 cells;
  15.31% / 16.10% / 18.17% of people) — the "complementary" sub-counts (968 /
  868 / 1,205) reconcile with the recomputation above. PASS.
- The county "belt-and-braces" thin-N guard in `build_county_rows` did not fire
  (0), as the transform expects.

**§15b coverage judgment (5c)**: the 45 checks cover grid completeness at both
grains, month/in_absentia/citizenship partition sums, demographic and custody
"≤ all", component ordering, rate reconciliation, both co-null rules, the
county residual band, and the county-vs-state rollup. Two invariants the
design now relies on are un-authored: (i) the contract's "every county `all`
total is exactly the sum of its custody parts" is only enforced within the
1–4 band — when all three parts are published the residual must be 0 and
nothing checks it (Fix 4); (ii) the rule-2 signature in Fix 1 (a published
`all` removal count beside exactly one withheld part whose decided count is
published) is unchecked.

**5d v1 parity**: N/A — no v1 baseline for non-education domains.

## Cross-Era Consistency

One file, one era. Cross-year NULL sweep (3c): no column is ~100% NULL in a
subset of years; the state average's NULL share falls from 94% (1997) to 61%
(2023) as cells fill in — the N ≥ 5 rule, not a rename. Year-over-year (3d)
state annual totals: 1997→1998 6.6× (1997 is October–December), 2020 0.34×
(court closures), 2023 2.95× — all documented in `limitations`; no > 10×
jump. `avg_days_to_decision` falls 0.24× 2024→2025 and 0.51× 2025→2026 —
right-censoring, documented. Removal rate drifts from 0.66–0.77 (1997–2019) to
0.38 (2026) — the pending-mix effect, documented.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Explicit 11-column projection pushed into the scan; missing columns raise |
| Era routing | N/A | Single file / era |
| Filter logic logged + justified | PASS | State filter logged (10,853,283 → 384,027); coverage filter logged (0 dropped); NULL-custody exclusion from county rows logged and recorded in `limitations` |
| Normalization completeness | PASS | `replace_strict` without default on custody / in_absentia raises on a new label; citizenship default bucket recorded as an effective per-value map (222 entries, 0 unmapped) |
| `strict=False` casts | PASS | None on the data path (`GENDER_MAP` `default=None` is the deliberate NULL route) |
| Dedup keys + tie-break | PASS | Formality on complete grids; collision guard runs first |
| Year extraction | PASS | `nta_date.dt.year()`; all Georgia dates inside the window |
| Rule 3 gate ignores *why* a part was withheld | FLAG | A rule-2 victim (≥ 5) under a published `all` is recovered exactly — Fix 1 |
| Rule 3 "residual ≥ 5 is safe" premise | FLAG | False when k ≥ 2 withheld parts are each bounded by 4 — Fix 2 |
| Rule 3 withholding is itself a signal | FLAG | `all` NULL beside a published part ⇔ withheld parts sum to 1–4 — Judgment Call 1 |
| §4b masks recorded / documented | PASS | See 5b; the N ≥ 5 average rule is under-documented — Fix 3 |

## Required Fixes

### Fix 1: A rule-2-withheld removal count is recovered exactly from the published county `all` row (30 county-years)
- **Severity**: HIGH
- **Issue**: Rule 2 withholds a custody part's `num_removal_orders` when
  `decided − removal` is 1–4 ("a published 98 of 100 reveals the two"). Rule 3
  then judges the `all` row only by the size of the residual, and a rule-2
  victim is ≥ 5, so the `all` removal count stays published. With the other
  two parts published, `all − Σ published parts` returns the withheld count
  exactly, and because the part's `num_cases_decided` is published, the 1–4
  non-removal remainder rule 2 exists to hide is recovered too. This is a
  deterministic defeat of the platform's own rule in 30 county-years
  (Cobb 1998–2009, DeKalb 2000–2017, Gwinnett 2002–2023, Hall, Chatham,
  Fulton 2019/2025, Stewart 2009–2019, Coffee 2023). A further 132
  county-years publish `all` removal beside two or three withheld parts of
  which one is a rule-2 victim; there the reader gets a width-4 interval on
  the remainder instead of the exact value.
- **Evidence**: recomputed from bronze — Hall 1998 detained_throughout: 8
  decided, 7 removal (rule 2 → NULL); gold `all` removal 8 − ... published
  with residual 7 → 8 − 7 = **1** non-removal outcome. Stewart 2009
  never_detained: 17 decided, 14 removal withheld; gold `all` 5,736 −
  (5,715 + 7) = **14** → 17 − 14 = 3. Cobb 1998 detained_throughout: 49
  decided, residual 45 → 4. Full list: 30 rows, `reader_infers_non_removal ==
  true_non_removal` in every one. Reverse direction (an `all`-row rule-2 victim
  recovered from three published parts) never occurs (0).
- **Location**: `src/etl/immigration/deportation_data/_shared.py` —
  `suppress_county_cells`, rule 3 block (`hide_total` gate) and the rule 2
  block that does not record which parts it blanked; `QUALITY_CHECKS` in
  `transform.py`.
- **Suggested fix**: In rule 2, keep a boolean mask of the parts it NULLed
  (per column). In rule 3, extend `hide_total` to fire whenever the
  (year, county) group contains a rule-2 victim in that column, regardless of
  residual size (or simply whenever any part of that column is withheld — see
  Judgment Call 1, which subsumes this). Author a check
  `county_removal_total_not_beside_single_rule2_part`: count county-years
  where `all` `num_removal_orders` is published, exactly one part has
  `num_removal_orders IS NULL`, and that part's `num_cases_decided IS NOT NULL`
  — `mustBe 0`. Expected effect: the `all` `num_removal_orders` mask count rises
  by 30 (narrow variant) or 162 (any rule-2 victim).

### Fix 2: A published total over k ≥ 2 withheld parts pins each part to ≥ 1 (and Richmond 2025 to exactly 4 and 4)
- **Severity**: MEDIUM
- **Issue**: Rule 3's docstring says "a residual at or above the threshold no
  longer says 'at least one person'". For `num_cases` and `num_cases_decided`
  the only reason a part is withheld is rule 1 (rule 4 never fired), so a
  reader knows every withheld part is in [0, 4] and can see how many parts k
  are withheld. A published total with residual r > 4·(k − 1) then forces
  every withheld part ≥ r − 4·(k − 1) ≥ 1, and r = 4k forces them all to
  exactly 4. This contradicts the served "a county NULL means fewer than five,
  possibly none" in 55 (`num_cases`) + 48 (`num_cases_decided`) county-years
  with k = 2 and r ∈ [5, 8] (34 / 28 distinct counties), and 4 + 1
  county-years with k = 3 and r = 9. For `num_removal_orders` the same pattern
  is ambiguous (a withheld part may be a rule-2 victim of any size), so it is
  not counted here.
- **Evidence**: Richmond 2025: gold `all` 54, never_detained 46, detained and
  released NULL → 8 across two parts each ≤ 4 → **both exactly 4**; bronze:
  Detained Throughout 4, Never Detained 46, Released 4. Dooly 2013: gold
  `all` 12, released 5, detained and never NULL → residual 7 → {3, 4} / {4, 3};
  bronze 4 and 3. Same on `num_cases_decided` for Richmond 2025 (22 − 16 = 6 →
  each in [2, 4]). Residual distribution for k = 2, `num_cases`: r = 5 ×36,
  6 ×12, 7 ×6, 8 ×1; pairs: detained+released 40, never+released 10,
  detained+never 5.
- **Location**: `_shared.suppress_county_cells`, rule 3 `hide_total` gate;
  `QUALITY_CHECKS`.
- **Suggested fix**: Change the gate from `1 ≤ residual < 5` to "the residual
  cannot be explained with every withheld part at zero", i.e. withhold the
  total unless `residual == 0` or `residual ≤ (min_cell_size − 1) · (k_withheld − 1)`
  (k = number of withheld parts in the group; for k = 2 that leaves only
  r = 0 publishable, for k = 3 r ∈ {0} ∪ [5, 8]). Cost: about 59 more `all`
  `num_cases` totals and 49 `num_cases_decided` totals withheld. Extend the
  three residual checks accordingly. Note this turns these cells into the
  Judgment Call 1 pattern (total withheld ⇒ withheld parts sum ≥ 1 combined);
  the option-(a) policy in Judgment Call 1 removes both at once.

### Fix 3: Served prose contradicts the new N ≥ 5 average rule
- **Severity**: MEDIUM
- **Issue**: `avg_days_to_decision.null_meaning` still reads "state rows: no
  case in the cell has been decided yet (num_cases_decided = 0)". After
  `null_thin_averages`, 56,261 state cells with 1–4 decided cases are NULL —
  the served explanation is wrong for the majority of NULL state averages.
  Neither the column `description` nor `limitations` states the rule
  ("Averages need N ≥ 5 at every grain … State the rule in every immigration
  contract's `limitations`" — domain doc); it appears only in the
  `avg_days_null_iff_decided_below_5` check description. Also the `custody`
  description's "At county grain the parts are subject to complementary
  suppression alongside the total" describes the old rule 3; under the new
  rule it is the total that is withheld and the parts stay.
- **Evidence**: state 1998-11 / all / released / all / mexico: gold
  `num_cases_decided` 3, `removal_order_rate` 0.666667 published,
  `avg_days_to_decision` NULL (bronze durations 299.67 mean). Count of state
  rows with `avg IS NULL AND num_cases_decided BETWEEN 1 AND 4`: 56,261.
  Contract text quoted from `contracts/immigration/eoir_case_outcomes.odcs.yaml`.
- **Location**: `CONTRACT_COLUMNS` (`avg_days_to_decision` `null_meaning` +
  `description`; `custody` `description`) and `_limitations()` in
  `transform.py`.
- **Suggested fix**: `null_meaning`: "state rows: fewer than 5 decided cases
  in the cell (0–4) — an average over one to four people is their own case
  durations and is withheld; county rows: withheld because num_cases_decided
  was withheld or is below 5". Add to the description and to `limitations`
  (next to the disclosure paragraph): "`avg_days_to_decision` is published
  only where at least 5 cases in the cell have been decided, at every grain;
  counts and the rate are complete on state rows regardless." Reword the
  custody sentence to "At county grain the `all` total is withheld when the
  withheld parts would otherwise be inferable; the parts themselves are
  withheld only below 5."

### Fix 4: Author the exactness invariant the contract asserts
- **Severity**: LOW
- **Issue**: `limitations` states "every county `all` total is exactly the sum
  of its custody parts". The residual checks enforce only the 1–4 band; a
  regression that let NULL-custody (or any unpartitioned) cases back into
  county rows with a residual of ≥ 5 — or a county-year with all three parts
  published and a non-zero residual — would pass every current check.
- **Evidence**: today `MAX(all) − SUM(parts)` where all three parts are
  published = 0 in every county-year (recomputed); nothing in the 45 checks
  asserts it.
- **Location**: `QUALITY_CHECKS` in `transform.py`.
- **Suggested fix**: one check per count column: pivot per (year,
  county_fips); where `all` and all three parts are non-NULL, `total − parts
  <> 0` → `mustBe 0`.

### Fix 5: `avg_days_to_decision` example is not from the row the other examples come from
- **Severity**: LOW
- **Issue**: The count / rate examples are the real 2023 state `all` row
  (61,971 / 31,082 / 20,105 / 0.6468) but the average example stays at 412.7;
  the 2023 row's average is 557.5. Leftover from the prior review's Fix 5.
- **Evidence**: contract `examples`: `avg_days_to_decision: [412.7]`; gold 2023
  state `all` `avg_days_to_decision` = 557.507271.
- **Location**: `CONTRACT_COLUMNS` `example` for `avg_days_to_decision`.
- **Suggested fix**: set to 557.5 (or derive all five from `RUN_STATS`).

## NEEDS_JUDGMENT

### Judgment Call 1: Withholding the county `all` total under rule 3 is itself the "at least one person" signal
- **Severity if confirmed**: HIGH
- **Suspicion**: Rule 3 withholds the total *because* the withheld parts sum
  to 1–4 and publishes it when they sum to 0. Since rule 1 cannot explain a
  NULL total beside a published part (the total is ≥ that part ≥ 5) and rule
  4 never fired (every year has 96–149 NULL county totals, which a reader can
  count in the file), a reader who knows the documented rule learns from a
  NULL total that the withheld categories hold **1–4 cases, not none** — and
  when exactly one part is withheld, that single category is pinned to 1–4.
  The contract's own sentence "A county NULL therefore means 'fewer than five,
  possibly none'" is therefore false for those parts. The domain doc NULLs
  zeros precisely so that NULL never means "one to four"; the new rule 3
  re-creates that meaning through the total instead of through a zero.
- **Evidence available**: `num_cases`: 968 county-years with `all` NULL and ≥ 1
  part published; true withheld sums 1 ×361, 2 ×264, 3 ×199, 4 ×144 (never
  0, never ≥ 5 — the inference is exact); 274 of them have exactly one
  withheld part (detained_throughout 240, released 27, never_detained 7), 694
  have two (detained+released 618). `num_cases_decided`: 868 / 226. Concrete
  cells: Echols 2019 (never_detained 7 published, `all` NULL ⇒ 1–4 detained or
  released cases exist — Echols is the domain doc's own example of a county
  where existence is the disclosure); Irwin 2026 (`all` NULL, detained 769 ⇒
  1–4 never-detained/released cases). The rule-4 guard against the state-total
  attack is confirmed unnecessary (min 96 NULL county totals per year; every
  (year, custody) group has ≥ 28 NULL counties), so the leak is the
  within-row pattern, not the state total.
- **Why uncertain**: This is the settled 2026-09-06 design, chosen with a
  measured trade-off (withholding a part instead blanked 39% of publishable
  `never_detained` county-years). Whether "1–4 in the withheld custody
  categories of county X in year Y" is an acceptable disclosure is a policy
  call, not a data error, and the only deterministic policy without the
  signal has a real coverage cost.
- **Location**: `_shared.suppress_county_cells` rule 3;
  `src/etl/immigration/CLAUDE.md` "Disclosure control" rule 4; `_limitations()`.
- **If confirmed, suggested fix**: Option (a) — withhold the `all` total
  whenever **any** part of that column is withheld, independent of the
  residual (published total ⇔ all three parts published ⇒ residual always 0
  and nothing to infer; a NULL total then says only "some part is 0–4"). This
  also subsumes Fixes 1 and 2 (no published total beside a withheld part of
  any kind). Measured cost: `all` `num_cases` survives in 143 of the 995
  county-years now published (17 counties; 1–11 per year), `num_cases_decided`
  127 of 905; `never_detained` (1,650 cells) and the other parts are
  untouched, so the residence-like reading is unaffected — but the Data
  Explorer's default `custody = all` county view shrinks from 21% to 3% of
  county-years. Option (b) — keep the rule, accept the signal, and amend the
  contract and domain doc to say that a NULL part beside a withheld total
  means "one to four (combined across the withheld categories)"; Fixes 1 and 2
  still apply under (b). Recommendation: (a) is the only choice consistent
  with the domain's stated "never 'at least one'" standard and the low
  information value of the county `all` row; if coverage wins, (b) must be
  documented honestly.

## Notes

- `schema_hash` `40d07515cd534e6c5a1f6563c36a7a41e1b39af4e3c3057effb473bc77cd2c4e`;
  validation 22 pass / 0 fail / 0 warning; 45 contract quality checks; gold
  358,380 rows (339,300 state, 19,080 county = 159 × 30 × 4).
- Bronze slice assertions re-verified independently: `idncase` unique
  (384,027), `county_fips_code` 155 codes / 0 NULL / all 5-char, `in_absentia`
  0 NULL, `case_outcome` and `ij_or_bia_completion_date_last` NULL sets
  identical (100,403), `custody` 3 NULL, `sex` 152,278 NULL, durations min
  −70 (4 negative) max 10,423 (< 10,531 window).
- The re-review request phrased the average mask as "60,925 state cells"; the
  manifest entry is all grains — 56,261 state + 4,664 county.
- Manifest `total_filtered: 25,647` is the generic manifest's derived
  `bronze − gold` on years where the cube has fewer rows than cases, not a
  real drop (`filtered_explicit` 0; coverage filter dropped 0). Cosmetic for
  aggregate topics; a shared-utility matter, not raised as a fix here.
- Interpretive caveat, no fix: the early filing years' averages are dominated
  by long-dormant cases closed in 2022–2024 (the 1998-07 El Salvador cell:
  seven of eight cases terminated/dismissed 24–26 years after filing), so
  1997–2005 look slow for a reason symmetrical to the recent years looking
  fast. `limitations` covers the recent-year censoring but not this end.
- Rule numbering differs between `src/etl/immigration/CLAUDE.md` (3 dependents
  / 4 partition / 5 geography) and the helper docstring (3 partition / 4
  geography / 5 dependents); the report uses the helper's numbering.
- Prior review fixes 1–5 verified as landed (residual invariant + checks,
  rule-3 prose, sex eras, `Stateless…` → `unknown`, count examples); prior
  Judgment Calls 1–3 are resolved by the new design / documentation, except
  that the pending-remainder decision (prior JC 2) is now stated in
  `limitations` as a deliberate choice.
- Files read only; no file other than this report was written.
