# Data Review: ice_arrests

**Date**: 2026-09-22
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The 1.1.0 gold is value-correct: an independent recomputation of the full state cube from the
joined bronze (`ice_arrests_with_detention_stays_2026-08-06.parquet`, Georgia = 27,567 rows)
reproduces all 78,000 gold cells exactly on `num_arrests`, `num_arrests_detained` and
`detention_rate_after_arrest` (0 count mismatches, 0 rate mismatches, 0 co-null violations).
v1 parity: `N/A — no v1 baseline` (immigration postdates it). Against the local baselines:
the new gold is cell-for-cell identical to the retired `ice_arrests_with_detention_stays` gold
on all three metrics, and identical to 1.0.0 `ice_arrests` on every total / month /
criminality / apprehension_method_group cell; the 2,992 cells that differ from 1.0.0 are all
gender or citizenship breakdowns, fully explained by the documented switch to DDP's
detention-side gender (292 arrests) and citizenship (109 arrests), all of them detained
arrests. One required fix (MEDIUM): the detention match is right-censored at the end of
coverage, which depresses the August 2026 detention rate (0.817 against 0.950 in July), and
no served prose says so.

## Manifest Verification

Preconditions: FRESH (transform mtime `2026-09-23T02:46:23Z` < manifest `generated_at`
`2026-09-23T02:46:57.923Z` ≤ validation `2026-09-23T02:46:57.977Z`); `_validation.json`
`passed: true` (20 pass / 0 fail / 0 warning); `read_loss` absent (0 events). Bronze
freshness gate passes for both dirs (`check_bronze_freshness.py … ice_arrests_with_detention_stays`
and `… ice_arrests`: "PASS: all 2 bronze file checksums match; no unanalyzed files").

| Column | Map entries | Bronze values seen (GA) | Unmapped | gold_values_produced = contract enum | Status |
|--------|-------------|-------------------------|----------|--------------------------------------|--------|
| demographic | 3 | 3 (`Female`, `Male`, `Unknown`) | 0 | `all, female, male` = enum | PASS |
| criminality | 4 | 3 | 0 | `all` + 3 = enum | PASS |
| apprehension_method_group | 4 | 4 | 0 | `all` + 4 = enum | PASS |
| citizenship_country | 125 (effective map) | 125 | 0 | `all` + 22 named + `other` + `unknown` (25) = enum | PASS |

**2a completeness.** Every value the bronze docs enumerate for these fields appears in
`bronze_values_seen`: gender Male/Female/Unknown; criminality's three labels; the four
`apprehension_method_simple` labels. The map alias `"3 Other"` is not present in Georgia
bronze (harmless unused alias). Georgia bronze has 0 NULLs in all four source columns
(executed: `cit nulls 0 gender nulls 0 crim nulls 0 method nulls 0`).

**2b full map review.**

demographic:
| Bronze | Gold | Correct? |
|--------|------|----------|
| `Male` | `male` | Yes |
| `Female` | `female` | Yes |
| `Unknown` | counted in `all` only (manifest `→ all`; transform maps to NULL before the cube) | Yes — domain rule, no unknown-gender key in the demographics dim |

criminality:
| Bronze | Gold | Correct? |
|--------|------|----------|
| `1 Convicted Criminal` | `convicted_criminal` | Yes |
| `2 Pending Criminal Charges` | `pending_criminal_charges` | Yes |
| `3 Other Immigration Violator` | `other_immigration_violator` | Yes |
| `3 Other` (not seen in GA) | `other_immigration_violator` | Yes |

apprehension_method_group (DDP's own 4-way recode; Georgia crosstab confirms the grouping —
`At-Large Arrest` = Non-Custodial Arrest 14,196 + Located 513 + Probation and Parole 286;
`Custodial Arrest` = Custodial Arrest 4,638 + CAP Local 4,146 + CAP Federal 791 + CAP State
11; `287(g) Program` = 287(g) Program 2,796; `Other` = 10 long-tail methods, 190):
| Bronze | Gold | Correct? |
|--------|------|----------|
| `At-Large Arrest` | `at_large_arrest` | Yes |
| `Custodial Arrest` | `custodial_arrest` | Yes |
| `287(g) Program` | `287g_program` | Yes |
| `Other` | `other` | Yes |

citizenship_country (all 125 entries reviewed):
| Bronze | Gold | Correct? |
|--------|------|----------|
| `MEXICO`, `GUATEMALA`, `HONDURAS`, `VENEZUELA`, `EL SALVADOR`, `COLOMBIA`, `NICARAGUA`, `CUBA`, `HAITI`, `BRAZIL`, `PERU`, `INDIA`, `ECUADOR`, `DOMINICAN REPUBLIC`, `JAMAICA`, `NIGERIA`, `SENEGAL`, `RUSSIA`, `VIETNAM`, `MAURITANIA` | the same name, snake_cased | Yes (20) |
| `CHINA, PEOPLES REPUBLIC OF` | `china` | Yes |
| `SOUTH KOREA` | `south_korea` | Yes |
| `KOREA` (46 GA arrests) | `south_korea` | Yes — the same file carries a separate `NORTH KOREA` label (1 national row, 0 GA), so bare `KOREA` is not North Korea; gold `south_korea` total 325 = bronze `KOREA` + `SOUTH KOREA` 325 |
| `UNKNOWN` (4 GA) | `unknown` | Yes |
| `STATELESS` (1 GA, 2023) | `unknown` | Acceptable (shared-vocabulary decision; see Notes) |
| 100 other labels: AFGHANISTAN, ALBANIA, ANGOLA, ANTIGUA-BARBUDA, ARGENTINA, ARUBA, AUSTRALIA, BAHAMAS, BANGLADESH, BELIZE, BENIN, BERMUDA, BHUTAN, BOLIVIA, BOSNIA-HERZEGOVINA, BOTSWANA, BULGARIA, BURKINA FASO, BURMA, CAMBODIA, CAMEROON, CANADA, CHILE, CONGO, COSTA RICA, CROATIA, CZECH REPUBLIC, DEM REP OF THE CONGO, EGYPT, EQUATORIAL GUINEA, ERITREA, ESTONIA, ETHIOPIA, FRANCE, GAMBIA, GEORGIA, GERMANY, GHANA, GUINEA, GUINEA-BISSAU, GUYANA, HONG KONG, INDONESIA, IRAN, IRAQ, IRELAND, ISRAEL, ITALY, IVORY COAST, JAPAN, JORDAN, KAZAKHSTAN, KENYA, KOSOVO, LAOS, LATVIA, LEBANON, LIBERIA, MALI, "MICRONESIA, FEDERATED STATES OF", MOLDOVA, MONGOLIA, MONTENEGRO, MOROCCO, NEPAL, NIGER, OMAN, PAKISTAN, PALAU, PANAMA, PARAGUAY, PHILIPPINES, POLAND, ROMANIA, SERBIA, SIERRA LEONE, SOMALIA, SOUTH AFRICA, SPAIN, ST. VINCENT-GRENADINES, SURINAME, SWEDEN, SYRIA, TAIWAN, TAJIKISTAN, TANZANIA, THAILAND, TOGO, TRINIDAD AND TOBAGO, TURKIYE, TURKMENISTAN, TURKS AND CAICOS ISLANDS, UGANDA, UKRAINE, UNITED KINGDOM, URUGUAY, USSR, UZBEKISTAN, ZAMBIA, ZIMBABWE | `other` | Yes — none is a variant spelling of a named country. Near-miss labels checked: `GEORGIA` (the country, 6 GA) → `other` is right (the state filter is a different column); `NIGER` ≠ Nigeria; `GUINEA`/`GUINEA-BISSAU`/`EQUATORIAL GUINEA` distinct; `USSR` (1) → `other` is defensible; `HONG KONG`/`TAIWAN` distinct from `china` |

Named share: 97.09% of Georgia arrests (contract says "about 97%"); `other` = 797 arrests,
`unknown` = 5.

**2c** gold_values_produced equals the contract enum for all four columns. **2d**
unmapped_count = 0 everywhere.

**2e Asian/PI conflation (Risk 1): N/A.** `demographic` is gender only. Executed:
`NO_NHPI_LABEL_IN_BRONZE`; `Race buckets present: []`; gold demographic categories
`{'male': 'gender', 'all': 'aggregate', 'female': 'gender'}`.

**2f Mutual exclusivity (Risk 6): PASS — single convention** (`all`/`female`/`male`; no
rollup key; `Unknown` counted in `all` only, enforced by `gender_parts_within_total`).

**Row-count reconciliation.**

| Year | Bronze (GA rows) | Filtered | Gold rows | Grid (year-month slots × 1,500) | Expansion |
|------|------------------|----------|-----------|---------------------------------|-----------|
| 2022 | 623 | 0 | 6,000 | 4 × 1,500 (Oct–Dec + all) | 9.63 |
| 2023 | 2,413 | 0 | 19,500 | 13 × 1,500 | 8.08 |
| 2024 | 2,586 | 0 | 19,500 | 13 × 1,500 | 7.54 |
| 2025 | 11,163 | 0 | 19,500 | 13 × 1,500 | 1.75 |
| 2026 | 10,782 | 0 | 13,500 | 9 × 1,500 (Jan–Aug + all) | 1.25 |
| **Total** | **27,567** | **0** | **78,000** | 52 × 1,500 | |

1,500 = demographic 3 × criminality 4 × method 5 × citizenship 25. Gold row counts are fixed by
the complete grid, so expansion factors vary with bronze volume by design. Bronze per-year
counts equal the joined bronze doc's Georgia table exactly (623 / 2,413 / 2,586 / 11,163 /
10,782). Georgia dates 2022-10-02 → 2026-08-05, 0 NULL, so the coverage filter drops nothing.
**3b:** parquet total = 78,000 = manifest `total_gold`.

## Column Coverage

Against the joined bronze doc's Gold Schema Classification (the actual source; its banner says
to read `ice_arrests` for both counts and rate).

| Bronze column | Gold column | Verdict |
|---------------|-------------|---------|
| `apprehension_date` | `year`, `month` | MAPPED |
| `apprehension_state_filled_in` | Georgia filter; `county_fips` NULL | MAPPED |
| (row count) | `num_arrests` (key metric) | MAPPED |
| `has_detention_stay` | `num_arrests_detained` (doc's `arrests_leading_to_detention`, renamed post-merge) | MAPPED |
| (derived) | `detention_rate_after_arrest` (same-event variant after the merge) | MAPPED |
| `apprehension_method_simple` | `apprehension_method_group` | MAPPED |
| `apprehension_criminality` | `criminality` | MAPPED |
| `citizenship_country` | `citizenship_country` | MAPPED |
| `gender` | `demographic` | MAPPED |
| `apprehension_method`, `final_program`, `apprehension_aor`, `birth_year` | — | CORRECTLY EXCLUDED — deferred under the domain categorical budget (three topic categoricals + demographic, already used); `ice_field_office` / `age_group` are named as deferred in `src/etl/immigration/CLAUDE.md` |
| `detention_facility_state_longest` | — | CORRECTLY EXCLUDED — bronze doc: "Only for a transfer-focused topic" |
| stay detail, facility geography, bond trio, case/order/departure fields, free text, high-null fields, constants, provenance | — | CORRECTLY EXCLUDED (reasons hold as stated) |
| `unique_identifier`, `stay_ID` | — | CORRECTLY EXCLUDED — not even projected (`BRONZE_COLUMNS`) |
| `duplicate_drop_row` | — | CORRECTLY EXCLUDED — asserted uniformly false (0 true, 0 NULL of 886,369) |

Every gold column traces to bronze; no fabrication. The transform projects only the eight
columns it needs, with a missing-column guard that raises.

**Contract prose fidelity.** Checked against both bronze docs and executed bronze figures:
coverage window (2022-10-01 → 2026-08-06), no suppression, 0–1 proportion scale, gender-only
demographics, 28,220 / 653 / 27,567 (arrest file, verified), 942 back-filled (verified: 942
kept Georgia rows have NULL `apprehension_state_original`), 40,845 national no-state, 2,018
Atlanta-AOR no-state at 55% detained (1,101 / 2,018), 23,594 / 27,567 = 85.6%, 55 Unknown
gender, ~97% named share, and the 1.1.0 change paragraph (292 / 109 / 215→55 / +101 / 8 / 32
all verified — see Cross-Era Consistency). "That gap is proportionally largest before 2025":
Atlanta no-state arrests are 27% / 23% / 20% of Georgia's count in 2022–2024 against 6% /
1% in 2025–2026. No contradiction found. The one gap is an omission, not a contradiction
(Fix 1).

## Value-Level Spot Checks

Extreme rows first (bronze = joined parquet, Georgia filter):

| Trace | Bronze | Gold | Verdict |
|-------|--------|------|---------|
| Global max `num_arrests` (2025 all/all/all/all/all) | 2025 rows 11,163; `has_detention_stay` true 9,591 | 11163 / 9591 / 0.859178 | MATCH |
| Max `num_arrests_detained` (2026 total) | 2026 rows 10,782; detained 10,072 | 10782 / 10072 / 0.93415 | MATCH |
| Rate = 0 with most arrests (2023 all, other_immigration_violator, at_large_arrest, venezuela) | 158 rows `VENEZUELA` / `3 Other Immigration Violator` / `At-Large Arrest`, 0 detained, 0 non-null `stay_ID`; 126 are `Non-Detained Docket Control`, 20 `Alternatives to Detention` (plausible: a non-detained docket) | 158 / 0 / 0.0 | MATCH |
| Rate = 1 with most arrests (2026-07 all, at_large_arrest, honduras) | 140 rows, 140 detained | 140 / 140 / 1.0 | MATCH |
| Lowest rate with ≥ 50 arrests (2023 all, other_immigration_violator, cuba) | covered by the full recomputation | 79 / 0 / 0.0 | MATCH |
| Zero cell (2025-06, female, mauritania) | 0 bronze rows | 0 / 0 / NULL | MATCH |

Ordinary traces, one per year:

| Cell | Bronze (rows, detained) | Gold | Verdict |
|------|-------------------------|------|---------|
| 2022-11 male · `1 Convicted Criminal` · `Custodial Arrest` · `MEXICO` | 22, 10 | 22 / 10 / 0.4545 | MATCH |
| 2023-06 male · `2 Pending Criminal Charges` · `287(g) Program` · `GUATEMALA` | 4, 4 | 4 / 4 / 1.0 | MATCH |
| 2024-07 male · `1 Convicted Criminal` · `Custodial Arrest` · `MEXICO` | 36, 32 | 36 / 32 / 0.8889 | MATCH |
| 2025-09 female · `3 Other Immigration Violator` · `At-Large Arrest` · `VENEZUELA` | 17, 6 | 17 / 6 / 0.3529 | MATCH |
| 2026-03 male · `2 Pending Criminal Charges` · `At-Large Arrest` · `HONDURAS` | 29, 29 | 29 / 29 / 1.0 | MATCH |
| 2025 gender split | Female 1,190 / Male 9,950 / Unknown 23 | female 1190 (893 det.), male 9950 (8683 det.), all 11163 (gap 23 = Unknown) | MATCH |
| 2025 `other` bucket | 318 rows (non-named, non-unknown), 281 detained | 318 / 281 / 0.8836 | MATCH |
| `unknown` by year | 2023: 1 (`STATELESS`); 2026: 4 (`UNKNOWN`) | 0 / 1 / 0 / 0 / 4 | MATCH |

**Whole-cube recomputation** (independent maps, independent 2^5 group-by, compared on all
78,000 cells): `expected cells missing from gold: 0`, `cells with count mismatch: 0`,
`rate mismatches: 0 | rate null where arrests>0: 0 | rate non-null where arrests=0: 0`.

**4c Sentinel year-attribution (Risk 3): N/A.** `year`/`month` come only from
`apprehension_date` (Date); no year-bearing strings are parsed. The release year feeds only
`manifest.record_file`.
**4d Aggregate reconciliation (Risk 4): PASS.** State-only topic; the cube's marginals are
sums of counts, and the rate is computed after aggregation from the summed counts (no
`.mean()` on a rate — grep clean). Partition sums verified by the recomputation and the five
partition quality checks.
**4e Dedup tie-break (Risk 5): N/A.** No row-level dedup: the joined table is
DDP-deduplicated (`duplicate_drop_row` 0 true / 0 NULL of 886,369), one file, no overlap
years.
**4f Suppression: N/A / PASS.** No source suppression markers; none applied at state grain;
the rate is NULL exactly where `num_arrests` = 0 (verified above).

## Validation Cross-Read

- `_validation.json`: passed, 20 pass / 0 fail / 0 warning. `contract_parquet_schema`,
  `contract_quality_sql` (20 of 20), `grain_uniqueness`, `foreign_keys`
  ("demographic -> demographics: all 3 keys resolve"; county_fips has no populated keys) all
  pass; `null_rate_spikes` pass.
- `schema_hash`: `3f5e953567dc78a8babbdd795facc1a2fd921c697cba4f9def64d31b449c294b`
  (contract version 1.1.0; additive columns → minor bump is correct under the version policy).
- **§4b masking audit: PASS.** No `_null_*` helpers, no `masked_values` section. The
  impossible-valued bronze columns (`birth_year`, `entry_date`, `stay_length_days`, bond
  amounts) are not promoted.
- **§15b coverage: PASS.** Authored checks cover the grid (`state_grid_complete_for_coverage`),
  `county_fips_always_null`, subset (`detained_within_arrests`), `rate_reconciles`, the
  co-null rule, the gender bound, and exact partitions for criminality, method, citizenship
  and month, each on both counts. No obvious invariant is missing. (`month_in_vocabulary`
  duplicates the auto `month_in_allowed_values` but also catches NULL; harmless.)
- **v1 parity** (executed verbatim):
  ```
  DIFFERS from v1
    v1:  None
    now: 831ece7c08b3357f9a24beeca01edb6baf1d2dd35f3514cbe8ae4ce6476e88a4
  entry present: False
  ```
  → `N/A — no v1 baseline` (the baseline predates the immigration domain).

## Cross-Era Consistency

One file, one era (`ddp_release_2026-08-06`), no overlap years. Cross-year NULL sweep: no
flags (only `detention_rate_after_arrest` carries NULLs, 58–76% per year, all on zero-arrest
grid cells).

**Annual continuity:** 623 → 2,413 (×3.87, 2022 is 3 months) → 2,586 (×1.07) → 11,163 (×4.32)
→ 10,782 (partial 2026). The 2025 jump is the documented enforcement surge: the monthly series
ramps from 221 (Dec 2024) through 397, 634, 731 … to 1,366 (Sep 2025), with no
spike-and-revert. No >10× jump. August 2026 = 235 arrests for 1–5 August (partial month;
`limitations` names the end date). **Detention rate by year:** 0.530 / 0.632 / 0.802 / 0.859
/ 0.934, steady monthly rise. The exception is the terminal dip in the rate (July 0.950 →
August 0.817), which is Fix 1.

**Parity against the 1.0.0 snapshot** (`scratchpad/old_gold/ice_arrests`): same 78,000 keys.
Slices with gender and citizenship pinned to `all`: 0 differing cells (5 annual totals, 52
months, 20 criminality, 25 method, 1,040 month×criminality×method). Gender slice: 8 of 15
cells differ, max |Δ| 101 (2025 male 9,849 → 9,950). Citizenship slice: 35 of 125 differ,
max |Δ| 8 (2025 colombia 446 → 454). With gender and citizenship both broken out, the max
|Δ| is 32 (2025 male mexico 3,842 → 3,874); citizenship with gender = `all`, any other
breakdown: max |Δ| 8. Cause verified row for row: matching the arrest file (after
`duplicate_drop_row`) to the joined table on source-workbook keys gives
`matched 27567 | arrest-only 0 | joined-only 0`; date, criminality and method differ on 0
rows; gender differs on 292 (all detained: Unknown→Male 185, Female→Male 47, Male→Unknown
33, Male→Female 17, Unknown→Female 9, Female→Unknown 1); citizenship on 109 (all detained;
e.g. GUATEMALA→MEXICO 17, MEXICO→GUATEMALA 15, VENEZUELA→COLOMBIA 9); Unknown gender 215 →
55. The contract's 1.1.0 paragraph states exactly these figures.

**Parity against the retired topic's gold** (`scratchpad/old_gold/ice_arrests_with_detention_stays`):
`num_arrests diffs: 0`, `detained diffs: 0`, `rate diffs: 0` across all 78,000 cells.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Scan-time projection of `BRONZE_COLUMNS` + `AOR_COL` with a missing-column guard that raises |
| Era routing | N/A | One file (`BRONZE_FILE_RE` plus an exactly-one-release guard), one column set |
| Filter logic logged + justified | PASS | Georgia filter logged (27,567 of 886,369); coverage filter recorded per year (0); national/AOR no-state tallies logged and cited in `limitations` |
| Normalization map completeness | PASS | `replace_strict` raises on any unlisted gender/criminality/method label; citizenship recorded as a 125-entry effective map, 0 unmapped |
| `strict=False` casts | N/A | None in the transform (`apprehension_date` is already Date) |
| Dedup keys + tie-break | PASS | `duplicate_drop_row` asserted false on every row; no row-level dedup; the post-grid `deduplicate_by_levels` is a no-op on a unique grid (grain_uniqueness passes) |
| Year extraction | PASS | From `apprehension_date` (0 NULL) |
| §4b masks (5b) | PASS | None needed; none applied |
| Detention match right-censored at coverage end | MEDIUM | Undocumented terminal dip in `num_arrests_detained` / `detention_rate_after_arrest` (Fix 1) |

## Required Fixes

### Fix 1: Document the right-censoring of the detention match at the end of coverage
- **Severity**: MEDIUM
- **Issue**: DDP counts an arrest as detained when a stay's book-in falls up to ten days
  after the arrest, but the detention records stop at extraction: the latest
  `stay_book_in_date_time` in the file is `2026-08-06 00:48:00 UTC`. For arrests in roughly
  the last ten days of coverage, a stay booked in after extraction cannot be matched, so
  the arrest is counted as not detained. `num_arrests_detained` and
  `detention_rate_after_arrest` for August 2026 (and the last days of July 2026) are
  therefore biased low, and the served prose never says so. `limitations` explains
  end-of-series dips only as partial calendar years ("a trend line dips at each end for that
  reason alone"), which cannot move a rate. `num_arrests_detained`'s description says a 0
  "means none of the cell's arrests led to detention." Data Explorer and Data Talk would
  present the August 2026 rate (0.817, against 0.950 in July) as a real decline.
- **Evidence**: Gold monthly totals: 2026-07 2,256 arrests / 2,144 detained = 0.950;
  2026-08 235 / 192 = 0.817. Georgia daily rate from bronze: 2026-07-15 to 07-27 ranges
  0.931–0.982, then 07-29 0.857, 07-30 0.806, 08-02 0.829, 08-03 0.857, 08-04 0.774, 08-05
  0.754. The same shape appears nationally (08-05 0.751 against ~0.85 in late July). Of
  Georgia's 23,594 detained arrests, 10.3% had a book-in more than 1 day after the arrest,
  5.4% more than 2 days, 1.7% more than 5 days. Applying the Jan–Jun 2026 base rate (0.933)
  and lag distribution to each late arrest's hours-until-cutoff predicts
  `predicted_if_censoring_only` = 0.865 (08-04), 0.781 (08-05) and 0.861 for August overall.
  So censoring alone explains at least ~7 of the ~13-point August dip. The rest is likely
  late detention-record entry or noise (n = 235). The start of coverage is not affected: the
  earliest book-in is 2022-09-29, and Georgia's first arrest is 2022-10-02.
- **Location**: `build_limitations()` and the `COLUMNS` entries for `num_arrests_detained`
  and `detention_rate_after_arrest` in
  `src/etl/immigration/deportation_data/ice_arrests/transform.py`.
- **Suggested fix**: Add a sentence to `limitations` and to both detention-column
  descriptions, e.g. "DDP's match looks for a book-in up to ten days after the arrest, but
  the detention records stop at the release's coverage end, so arrests in about the last ten
  days of coverage (from {end − 10 days} to {end}) cannot yet be matched to a later book-in:
  num_arrests_detained and detention_rate_after_arrest for the final month are understated
  and may be revised upward in a later release." Derive the dates from `sh.ICE_COVERAGE`
  rather than hardcoding them. Prose only: no gold values change. Withholding the
  final-window rate outright is a separate option for the user. It would also require
  relaxing the `rate_null_only_when_zero_arrests` co-null check.

## Notes

- **schema_hash** `3f5e953567dc78a8babbdd795facc1a2fd921c697cba4f9def64d31b449c294b`;
  validation 20 pass / 0 fail / 0 warning; gold sha256 (approve_topic method)
  `831ece7c08b3357f9a24beeca01edb6baf1d2dd35f3514cbe8ae4ce6476e88a4`. `topic-status.yaml`
  still holds the 1.0.0 baseline `b182fb58…`, so drift detection will flag this topic until
  `/approve-topic` re-captures it.
- **Detention-side gender and citizenship (documented, not a defect).** Using the joined
  record resolves 194 Unknown genders but only on detained arrests. That slightly favors the
  detained side in the male/female cells. Measured effect on the rate is at most ~0.5 points:
  female 2024 0.5608 (joined) against 0.5659 (arrest-side), male 2025 0.8727 against 0.8714,
  colombia 2025 0.7269 against 0.7220. The contract's 1.1.0 paragraph covers the change.
- **Key-metric trade-off (by design, for awareness).** The retired topic's contract made
  `detention_rate_after_arrest` the key metric, with `num_arrests` flagged denominator and
  `num_arrests_detained` numerator. Data Talk's analysis dispatch (`catalog.topic_family`)
  models only the key metric. After the merge it tests arrest counts, and the detention rate
  no longer gets the count-weighted binomial comparison it had before. This follows from
  §4c ("a count key metric has no components") and the chosen key metric, not from a
  transform error.
- `STATELESS` → `unknown` (1 Georgia arrest, 2023) comes from the shared vocabulary
  (`CITIZENSHIP_UNKNOWN_LABELS` in `_shared.py`). The contract's "an unrecorded country is
  'unknown'" is loose for a recorded "stateless". The effect is negligible, and the rule is
  shared across topics.
- Freshness gate: `/full-pipeline`'s gate on `ice_arrests` checks the unread arrest-file
  directory. The file actually read is gated under `ice_arrests_with_detention_stays`, as
  both banners say. Both pass today.
- Local gold for the retired topic is gone (`data/gold/immigration/` has no
  `ice_arrests_with_detention_stays`), and no API/MCP/Data Talk/web code references the id.
  Removing any R2 copy is a separate deliberate act and was not checked here.
- Review scripts (independent cube recomputation, parity, censoring model) were run from the
  session scratchpad; no repo file other than this report was written.
