# Data Review: ice_detention_stays

**Date**: 2026-09-22
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The 2.0.0 gold is numerically right. I rebuilt the Georgia slice independently from both
bronze files: stints `state == 'GA'`, `duplicate_drop_row` dropped, NULL `stay_ID`
dropped, linked by `stay_ID`, stays booked in from 2022-10-01 to 2026-08-06 (UTC date).
My own interval-union code handled Georgia days and county choice. The rebuild
reproduces **all 124,800 state rows and all 795 county rows**: counts are exact,
averages match to ≤ 1.6e-13, and NULL patterns are identical. Membership is exactly
78,248. No stay is counted in two counties (78,232 placed + 16 state-only = 78,248).
Every figure in the contract `limitations` reproduces.

v1 parity: N/A (no v1 baseline for the immigration domain).

There are three fixes. None changes a published count:
- **MEDIUM:** the contract states that `num_stays − num_stays_ended` is the still-open
  count, but no quality check enforces it.
- **LOW:** three Georgia facilities whose stints carry a NULL `state` (Whitfield County
  Jail, D. Ray James, DeKalb County Jail; 49 stints) fall outside the membership
  filter. Today this costs 60 Georgia days from `avg_days_in_georgia` (≤ 0.35 days in
  any published cell). A future release could drop such stays silently.
- **LOW:** the `release_reason` prose says four in five `transferred` stays are re-booked
  "within days". Four in five are re-booked at some point, but only 53% within a week.

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Status |
|--------|-------------|--------------------|----------|--------|
| `demographic` | 3 | 3 (`Female`, `Male`, `Unknown`) | 0 | PASS |
| `arresting_agency_group` | 2 (+ NULL → `unknown` branch) | 2 (`CBP`, `ICE`) | 0 | PASS |
| `release_reason` | 28 (+ NULL → `still_detained` branch) | 25 | 0 | PASS |
| `citizenship_country` | 170 (effective map) | 170 raw labels | 0 | PASS (the 1.x gold-to-gold recording bug is fixed: `bronze_values_seen` are raw ICE labels) |
| `detention_facility_county` | 17 | 17 facility codes | 0 | PASS (informational, not a gold column) |

**`demographic`**: `Male → male` and `Female → female` are correct. `Unknown → all` is
recorded as the effective route, per the domain rule that Unknown counts toward `all`
only. Verified: at each annual state row, `all − male − female` equals the bronze
`Unknown` count exactly (2022: 1, 2023: 11, 2024: 13, 2025: 18, 2026: 10; 53 total).

**`arresting_agency_group`**: `ICE → ice` and `CBP → cbp` are correct. In-window bronze
has ICE 51,930, CBP 22,166 and NULL 4,152. The NULLs go to `unknown` through an explicit
branch, so the partition is exhaustive.

**`release_reason`**: every entry reviewed.

| Bronze | Gold | Correct? |
|--------|------|----------|
| `Removed` | `removed` | Yes |
| `Transferred` | `transferred` | Yes as a label. The contract's gloss overstates its re-booking speed (Fix 3) |
| `Bonded Out - IJ`, `Bonded Out - Field Office` | `released_on_bond` | Yes |
| `Paroled`, `Paroled - Fear Found`, `- Humanitarian`, `- Public Benefit`, `- With Conditions` | `paroled` | Yes |
| `Order of recognizance`, `Order of Recognizance - Humanitarian`, `Order of supervision`, `Order of Supervision - Humanitarian`, `- No SLRRFF`, `- Re-Release` | `released_on_order` | Yes |
| `Voluntary departure`, `Voluntary Return`, `Title 42 Return`, `Relief Granted by IJ`, `Proceedings Terminated`, `Court Ordered`, `Withdrawal`, `Processing Disposition Changed Locally`, `U.S. Marshals or other agency (explain in Detention Comments)`, `ORR - Office of Refugee Resettlement`, `ORR-Runaway`, `Died`, `Escaped` | `other` | Yes (shared sub_topic vocabulary) |
| NULL (5,963 in-window stays) | `still_detained` | Yes. `stay_book_out_date_time`, `stay_release_reason` and `stay_length_days` are NULL on exactly the same 5,963 rows; 0 rows disagree in either direction |

Three shared-map labels do not occur in the Georgia window: `Paroled - With
Conditions`, `Title 42 Return` and `ORR - Office of Refugee Resettlement`. This is
expected, since they are sub_topic-wide entries.

**`citizenship_country`**: all 25 non-`other` entries are correct:
- `MEXICO`, `GUATEMALA`, `HONDURAS`, `VENEZUELA`, `COLOMBIA`, `EL SALVADOR →
  el_salvador`, `ECUADOR`, `NICARAGUA`, `INDIA`, `PERU`, `DOMINICAN REPUBLIC →
  dominican_republic`, `CHINA, PEOPLES REPUBLIC OF → china`, `BRAZIL`, `MAURITANIA`,
  `CUBA`, `RUSSIA`, `JAMAICA`, `SENEGAL`, `HAITI`, `VIETNAM`, `NIGERIA`.
- `SOUTH KOREA` and `KOREA` both map to `south_korea`. No `NORTH KOREA` label occurs.
- `STATELESS` and `UNKNOWN` map to `unknown`.

I scanned the 145 `other` labels for named-country tokens and found none that belongs
elsewhere:
- `DOMINICA` is not the Dominican Republic.
- `GEORGIA` is the country.
- `TAIWAN` and `HONG KONG` are correctly kept out of `china`.
- `USSR` and `YUGOSLAVIA` are correctly kept out of any successor state.

Named buckets cover 90.4% of in-window stays. No citizenship value is NULL in the window.

**`detention_facility_county`**: every code resolves to the right county:
- `STWRTGA` → Stewart
- `FIPCMGA`, `FIPCDGA`, `FIPCAGA` (Folkston) → Charlton
- `IRWINGA` → Irwin
- `RADDFGA` (Robert A. Deyton) → Clayton
- `ATLHOLD`, `BOPATL` (Atlanta U.S. Pen.), `ATLANGA` (Atlanta Pretrial Detn Ctr) → Fulton
- `FLOYDGA` → Floyd
- `COBBJGA` → Cobb (two facility names)
- `HALLJGA` → Hall
- `CHTHMGA` → Chatham
- `BRYANGA` → Bryan
- `BARTOGA` → Bartow
- `BOPRAE` (McRae) → Telfair
- `SAVHOLD` → state_only (NULL county in bronze)

**2c contract cross-check**: for all four categoricals, `gold_values_produced` equals
the contract `enum` minus `all` (sizes 3 / 4 / 8 / 25). PASS.

**2d unmapped**: 0 for every column. `replace_strict` without a default would raise on
an unmapped label, and it did not. PASS.

**2e Asian / Pacific Islander**: N/A. `demographic` carries only `all`, `female` and
`male` (ICE gender). There are no race buckets.

**2f mutual exclusivity**: PASS, single convention. Gender only; `Unknown` counts in
`all` only. The `state_gender_parts_within_total` check enforces this.

**Row-count reconciliation**

| Year | Bronze (Georgia stays, UTC book-in year) | Filtered (pre-window) | In-window stays = state `num_stays` | Gold rows | Expected gold rows |
|------|------|------|------|------|------|
| 2004 / 2020 / 2021 | 1 / 10 / 60 | 1 / 10 / 60 | 0 | 0 | 0 |
| 2022 | 5,061 | 1,890 (Jan–Sep) | 3,171 | 9,759 | 4 slots × 2,400 + 159 |
| 2023 | 15,057 | 0 | 15,057 | 31,359 | 13 × 2,400 + 159 |
| 2024 | 14,495 | 0 | 14,495 | 31,359 | 13 × 2,400 + 159 |
| 2025 | 23,553 | 0 | 23,553 | 31,359 | 13 × 2,400 + 159 |
| 2026 | 21,972 | 0 | 21,972 | 21,759 | 9 × 2,400 + 159 |
| Total | 80,209 | 1,961 | 78,248 | 125,595 | 124,800 state + 795 county |

I reproduced every per-year bronze count and the 1,961 pre-window drop (back to
2004-05-12) from my own scan. Gold is a fixed grid: 2,400 = 3 × 4 × 8 × 25 categorical
combinations per (year, month) slot, plus 159 county rows per year. The "expansion
factor" is therefore structural. The manifest's implicit `filtered: 213` for 2026 is
just bronze − gold on a grid smaller than the row count; `filtered_explicit` is 0.

The parquet row count, 125,595, equals the manifest `total_gold`. The membership note
reproduces exactly:
- 3,202,317 national stints; 134,281 Georgia stints.
- 749 dropped by `duplicate_drop_row`; 0 NULL flags.
- 53 NULL `stay_ID`.
- 133,479 linkable stints across 80,209 stays, all present in the stays file.
- National distinct `stay_ID` 1,264,756 equals stays rows (MATCH).

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| stays `stay_book_in_date_time` | `year`, `month` | MAPPED (UTC calendar date; see Judgment Call 1) |
| stays `stay_book_out_date_time` | `num_stays_ended` (is-not-null count) | MAPPED |
| stays `stay_length_days` | `avg_stay_length_days` | MAPPED (mean over ended stays) |
| stays `n_stints` | `avg_facilities_per_stay` | MAPPED (mean over all stays) |
| stays `gender` | `demographic` | MAPPED |
| stays `apprehension_final_program_group` | `arresting_agency_group` | MAPPED |
| stays `stay_release_reason` | `release_reason` | MAPPED |
| stays `citizenship_country` | `citizenship_country` | MAPPED |
| (row count) | `num_stays` | MAPPED (key metric) |
| stints `state` | (membership filter `== 'GA'`) | MAPPED, with one gap: NULL-state Georgia facilities (Fix 2) |
| stints `county` | `county_fips` (most Georgia days) | MAPPED via `add_county_fips`; 0 named counties unresolved; NULL only for `SAVHOLD` |
| stints `book_in_date_time` / `book_out_date_time` | `avg_days_in_georgia`, county weights | MAPPED (union of Georgia intervals; open stints end 2026-08-07T00:00Z) |
| stints `duplicate_drop_row` | (drop) | MAPPED (749 dropped, the stints topic's rule) |
| stints `stint_length_days` | none | Read only for a drift log (max abs difference from timestamps 1.1e-13 days) |
| stays `state_first` / `state_longest` / `state_last` | none | CORRECTLY EXCLUDED; read only for the `limitations` reconciliation |
| stays `stay_ID`, stints `stay_ID` | none | CORRECTLY EXCLUDED. Join key only; dropped before aggregation |
| stays `unique_identifier`, stints `unique_identifier`, `stint_ID` | none | CORRECTLY EXCLUDED. Never read by the transform |
| `detention_facility_codes_all`, `n_stays`, bond columns | none | CORRECTLY EXCLUDED (list-valued / re-identifying / second measure family) |
| `book_in_criminality`, `conviction`, `case_threat_level`, `birth_year`, `final_program` | none | CORRECTLY EXCLUDED. The categorical budget defers them, as the transform docstring says. The bronze doc's classification table still lists them as `fact_categorical` (see Notes) |
| remaining person, case and geography columns | none | CORRECTLY EXCLUDED per the bronze doc |

Gold has 12 columns: the 13 in `STANDARD_COLUMNS` minus `detail_level`. The longest
string value is 18 characters, so no hash-like key can have leaked. Every gold column
traces to a bronze source. Both readers raise on any missing projected column.

**Contract prose fidelity.** Every figure below was reproduced from bronze:
- 1,961 pre-window stays, back to 2004.
- In-window Georgia stays: 78,248 by any stint, 31,385 by first facility, 68,369 by
  longest and 44,679 by last. All three single-facility sets are strict subsets of the
  any-stint set: every in-window first-, longest- and last-Georgia stay has a Georgia
  stint.
- 9,879 stays added over 1.x. For 88.1% of them the longest facility was in AZ (3,248),
  MS (2,699), TX (1,499) or LA (1,258). Among the 9,498 that had ended: median 7.6125
  Georgia days, median share of the stay 26.0%, and 71.9% had their last facility in
  Georgia.
- 48.4% of first-Georgia stays ended in another state (15,190 of 31,385), led by LA
  7,378 and TX 6,223.
- First booked in Fulton: longest facility Stewart for 12,086 and Charlton for 3,493
  (of 18,579).
- 53 unlinkable stints.
- Mean Georgia days 47.4 against mean stay length 60.0 over 72,285 ended stays.
- 31,143 stays touched more than one Georgia location. Top pairs: Fulton+Stewart
  13,195 (13,164 of them via `ATLHOLD`) and Charlton+Stewart 5,297.
- 3 stays with overlapping Georgia stints.
- 99.98% placed in a county; 16 state-only.
- 7.6% of stays open; 24% of 2026 stays open.

I also verified these claims:
- **"Hall, Chatham and a few more … carry no stays."** 30 counted stays touched Hall, 22
  Chatham, 4 Bryan, 1 Bartow and 1 Telfair, and none was placed there.
- **"Floyd, and Cobb, whose small counts are withheld."** Floyd was touched by 693 stays
  and 27 were placed there. Cobb was touched by 276 and 2 were placed there (2023: 1,
  2024: 1), both withheld.

The contract does not contradict the bronze doc. The one prose defect is not a
bronze-doc contradiction but a claim the data refutes (Fix 3).

## Value-Level Spot Checks

Method: I wrote my own code from raw parquet. The Georgia stints slice was collected
lazily with projection, and the stays were filtered by `is_in` on the Georgia
`stay_ID`s. I computed Georgia days as the union of each stay's Georgia intervals with
a plain interval merge, not the transform's `cum_max` approach. County is the spec's
credit-to-earlier rule with the stated tie-break. Recodes use the shared maps, whose
semantics were verified above.

**Full-coverage recomputation**
- **All 124,800 state rows:** I built all 32 subset group-bys (month × 4 categoricals,
  each with `all`) and zero-filled the rest. Count mismatches: 0. NULL-pattern
  mismatches for the three averages (N < 5 withheld): 0. Max absolute difference:
  1.56e-13 (`avg_stay_length_days`), 1.28e-13 (`avg_days_in_georgia`) and 0.0
  (`avg_facilities_per_stay`). No non-zero bronze cell is missing from gold.
- **All 795 county rows** under rule 1 (count < 5, zero included → NULL) plus
  dependents: 0 NULL mismatches on all five metrics; max difference ≤ 8.5e-14.

**Annual state totals (bronze = gold)**

| Year | `num_stays` | `num_stays_ended` | `avg_stay_length_days` | `avg_days_in_georgia` | `avg_facilities_per_stay` |
|------|------|------|------|------|------|
| 2022 (Oct–Dec) | 3,171 | 3,170 | 59.038193 | 46.984368 | 2.727531 |
| 2023 | 15,057 | 15,051 | 70.724595 | 54.311321 | 3.175732 |
| 2024 | 14,495 | 14,428 | 76.893560 | 55.074447 | 3.206140 |
| 2025 | 23,553 | 23,025 | 60.563488 | 50.719694 | 3.413535 |
| 2026 (to Aug 6) | 21,972 | 16,611 | 34.994918 | 30.161250 | 3.206035 |

**Raw county placements (my code) → gold.** All published cells match. Withheld cells
are exactly the raw 0–4 cells.

| County | 2022 | 2023 | 2024 | 2025 | 2026 |
|--------|------|------|------|------|------|
| Stewart 13259 (stays / ended / avg GA days) | 1,761 / 1,761 / 60.45 | 7,936 / 7,933 / 68.29 | 8,406 / 8,371 / 59.26 | 12,469 / 12,241 / 53.75 | 9,237 / 6,977 / 29.75 |
| Charlton 13049 | 1,396 / 1,395 / 30.38 | 7,031 / 7,028 / 39.19 | 5,921 / 5,889 / 50.53 | 9,849 / 9,554 / 49.24 | 10,240 / 8,188 / 30.00 |
| Fulton 13121 | 5 / 5 / 4.86 | 72 / 72 / 2.73 | 141 / 141 / 6.61 | 984 / 981 / 32.92 | 879 / 677 / 26.13 |
| Irwin 13155 | 0 → NULL | 0 → NULL | 0 → NULL | 208 / 206 / 31.94 | 1,446 / 692 / 41.94 |
| Clayton 13063 | 6 / 6 / 13.37 | 13 / 13 / 8.14 | 25 / 25 / 1.70 | 30 / 30 / 12.98 | 148 / 64 / 15.92 |
| Floyd 13115 | 3 → all NULL | 4 → all NULL | 1 → all NULL | 7 / 7 / 14.27 | 12 published, ended 3 → NULL, both duration avgs NULL, `avg_facilities_per_stay` 1.0 published |
| Cobb 13067 | 0 | 1 → NULL | 1 → NULL | 0 | 0 |

**No double counting**: each stay has exactly one county or none. The sum of raw county
placements, 78,232, plus 16 state-only (6 in 2025, 10 in 2026) equals 78,248, the state
total. The gap between the state total and published county rows is 3 / 5 / 2 / 6 / 10
(`num_stays`) and 3 / 5 / 2 / 6 / 13 (`num_stays_ended`) for 2022–2026. Each gap equals
the withheld non-zero cells plus state-only stays exactly: Floyd 3; Cobb 1 + Floyd 4;
Cobb 1 + Floyd 1; 6 state-only; 10 state-only (+ Floyd's 3 ended).

**Extreme rows (4a)**, each traced through its bronze stays:

| Metric | Gold cell | Gold value | Bronze | Verdict |
|--------|-----------|------------|--------|---------|
| max `avg_days_in_georgia` and max `avg_stay_length_days` | 2024-06, male, all, `removed`, `russia`, state | 411.100208 / 541.763542 (N=10) | 10 ended stays booked 2024-06-01 to 06-06, `RUSSIA`, `Removed`; lengths 319.07–764.95 days; 7.2 stints on average; Georgia days 282.6–640.9. Example: Pinal AZ 1.70 d → Folkston Main 94.93 d → Stewart 150.95 d → Atlanta U.S. Pen. 18.75 d → Stewart 51.68 d → Atlanta hold room 0.06 d gives Georgia days 316.36 of a 319.07-day stay, most-days county Stewart | MATCH |
| min `avg_days_in_georgia` | 2026-05, female, `ice`, `other`, `venezuela`, state | 0.038194 (N=6) | 6 `Voluntary departure` stays, each with one Georgia stint, all Atlanta hold room: one of 35 minutes (0.024306 d) and five of 59 minutes (0.040972 d; raw `ATLHOLD` book-in 15:30, book-out 16:29). Stay lengths 2.55–6.17 days (the rest out of state); county Fulton | MATCH (mean = 0.038194) |
| min `avg_stay_length_days` | 2026-08, all, all, all, `colombia`, state | 0.298056 (N_ended=5 of 12) | 12 stays, 5 ended, mean length 0.298056, mean Georgia 0.298056 | MATCH |
| max `avg_facilities_per_stay` | 2025-08, all, all, `still_detained`, `cuba`, state | 12.2 (N=5) | 5 open stays, `n_stints` mean 12.2; `num_stays_ended` 0; both duration averages NULL | MATCH |
| min `avg_facilities_per_stay` | 2022-10, all, all, `paroled`, `china`, state | 1.0 (N=7) | 7 single-stint ended stays, mean length 60.397 = mean Georgia days (never moved) | MATCH |
| max `num_stays` / `num_stays_ended` | 2025 / 2026 annual state totals | 23,553 / 16,611 | reproduced (table above) | MATCH |

**Overlap handling**: 3 stays, reproduced by my interval merge. Trimmed overlap 26.05 +
117.51 + 8.44 = 151.997 days, matching the manifest's `overlap_days_trimmed`. All three
are nested stints at the same facility in the same county, so the credit-to-earlier
rule cannot shift a county. The 117.51-day case is a Folkston stint (174.83 d) that
contains a second Folkston stint of 117.51 d. Georgia days are 174.83, equal to the
stay length. The "overshot by up to 117 days" in the bronze doc is correct.

**Bounds**: ended stays have max (Georgia days − stay length) = 5.7e-14 (≤ the 1e-6
tolerance). No open Georgia stint sits inside an ended stay. 0 Georgia stints start
before their stay's book-in or end after its book-out. The maximum Georgia days is
1,201.4, within the 1,405-day guard. 12 stays have 0 Georgia days (zero-length
book-ins), 363 have under an hour, and 932 have under a day. They are counted under the
documented "however short" rule.

**Ordinary trace (4b)**: single era. The Russia and Venezuela cells above cover every
column at the stint level. Full-coverage recomputation covers every cell.

**4c sentinel year attribution**: N/A. Year literals in `transform.py` appear only in
prose. `year`/`month` come from the stay book-in datetime; the release date from the
filename is used only for `record_file` and the release-equality guard.

**4d aggregate reconciliation**: state and county rows are derived by aggregation from
stay rows. Averages are divided out after the grid fill from carried sums and non-null
counts, with no mean of means. Every cell matches (above). County rollup ≤ state holds
with the exact gaps shown.

**4e dedup tie-break**: N/A. One release, one era. Both grids are complete cross
products, and the collision guard runs first.

**4f suppression semantics**: the source has no markers. Rule 1 traced on Irwin
2022–2024 (raw 0 → all NULL), Floyd 2022 (3 → all NULL) and Cobb 2023 (1 → NULL).
Rule 3 (dependents) traced on Floyd 2026: 12 stays published, 3 ended withheld, both
duration averages NULL, `avg_facilities_per_stay` 1.0 published. The minimum published
county count is 5 (Fulton 2022). There are 0 complementary cells: every year has at
least 150 NULL county cells, so rule 5 never sees a single-NULL year.

## Validation Cross-Read

`_validation.json` (2026-09-23T03:06:16Z) **passed**: 22 pass / 0 fail / 0 warning.
`contract_parquet_schema`, `contract_quality_sql` (36/36), `grain_uniqueness`,
`foreign_keys` (159 counties, 3 demographics), `geography_nulling`,
`disclosure_control` (min cell 5, 2 count columns) and `star_schema_compliance` all
pass. The contract is version 2.0.0, `schema_hash`
`dd125f43f0dbcac17999bcd3dfe15c5b2b2909aa8447dcb4e0290381a3ce7fd7`, key metric
`num_stays`. No `metric_component` is set, which is correct now that the key metric is a
count (domain rule). Freshness: transform mtime 03:05:17Z ≤ manifest 03:05:18Z ≤
validation 03:06:16Z. There are no `read_loss` events. Bronze freshness gates pass for
both `ice_detention_stays` and `ice_detention_stints`.

**§4b masking audit**
- `_null_impossible_durations` fired 0 times: in-window `stay_length_days` spans
  0.00069–1,213.2, within [0, 1,405].
- `_null_impossible_stint_counts` fired 0 times: `n_stints` spans 1–31, with no NULLs.
- `_null_impossible_georgia_days` fired 0 times (bounds above).
- Absent manifest entries are therefore correct. All three masks are described in the
  column descriptions ("none occur"). Each has an authored range guard:
  `avg_stay_non_negative`, `avg_stay_within_coverage_window`,
  `avg_days_in_georgia_non_negative`, `avg_days_in_georgia_within_avg_stay_length`
  (1e-6 tolerance) and `avg_facilities_at_least_one`.
- The thin-average masks reconcile exactly: 17,816 = 17,810 state + 6 county cells with
  ended N in 1–4, and 19,591 = 19,586 + 5 with stays N in 1–4.
- The disclosure masks reconcile: `num_stays` withheld in 771 cells (795 − 24
  published), 10 of 78,232 stays; `num_stays_ended` in 772 cells, 13 of 72,269.

**§15b coverage judgment**: the set covers the following:
- grid completeness (52 slots × 2,400), the county grid of 159, county counts never
  zero, and county rollup ≤ state;
- ended ≤ stays, four partition families on both counts, and gender ≤ total;
- co-null rules for all three averages, including the new
  `avg_days_in_georgia_co_null_with_avg_stay_length` at every grain;
- `still_detained` ⇒ no ended stays and no duration average;
- county dependents, and range guards.

One obvious component invariant is missing: every non-`still_detained` release part has
`num_stays_ended = num_stays`, equivalently `num_stays − num_stays_ended` =
`still_detained` count (Fix 1). Gold satisfies it today (0 violations in both forms).

**v1 parity**: `entry present: False | any immigration entry: False` →
`N/A — no v1 baseline`.

## Cross-Era Consistency

There is one DDP release with one column set in each file, the two files share a
release date (enforced), and there are no overlap years.

Cross-year NULL sweep (3c): no column is flagged. The averages' 85–89% NULL rate is
uniform across years. It comes from the zero-filled cross product plus the N ≥ 5 rule,
not from an era rename.

Level continuity (3d): annual `num_stays` runs 3,171 (Oct–Dec) → 15,057 → 14,495 →
23,553 → 21,972 (Jan–Aug 6). The 2025 rise persists into 2026 rather than reverting,
and no adjacent-year jump exceeds 10x.

Monthly `avg_stay_length_days` and `avg_days_in_georgia` fall from about 54/46 days
(2025-12) to 15.7/13.4 (2026-07) and 0.92/0.88 (2026-08, 6 days). Meanwhile the open
count climbs, to 2,720 in 2026-07. This is the right-censoring artifact the contract
states in both column descriptions and in the CENSORING paragraph.

Against 1.x (from the prior review's verified figures), annual `num_stays` changed as
follows: 2022 2,687 → 3,171; 2023 11,309 → 15,057; 2024 11,393 → 14,495; 2025 21,926 →
23,553; 2026 21,054 → 21,972. The any-stint rule adds proportionally more in 2023–24,
when more stays passed through Georgia briefly.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Explicit projections (`SOURCE_COLUMNS`, `STINT_COLUMNS`); both readers raise on a missing column |
| Era routing | PASS | Single dated release per file; `stints_release != release` raises |
| Filter logic logged + justified | FLAG (LOW) | Duplicate drop, NULL `stay_ID` drop and the coverage drop are logged and on the manifest. The `state == 'GA'` filter misses 49 stints at three Georgia facilities with NULL `state` (Fix 2) |
| Membership join integrity | PASS | All 80,209 Georgia `stay_ID`s exist in the stays file (the code raises otherwise); `stay_ID` uniqueness is asserted |
| County rule | PASS | Reproduced independently: 0 ties, 16 state-only, 31,143 multi-location; the NULL county competes as a candidate as specified |
| Georgia-days arithmetic | PASS | The union of intervals and the credit-to-earlier split match my interval merge to 1e-13; open stints end 2026-08-07T00:00Z |
| Normalization maps vs structure doc | PASS | Shared maps cover every observed label; the citizenship manifest now records raw labels |
| `strict=False` casts | PASS | None in `transform.py` |
| Dedup keys + tie-break | PASS | A formality on complete grids; the collision guard runs first |
| Year extraction | PASS | UTC calendar date of the stay book-in (Judgment Call 1 on the timezone reading) |
| §4b masks recorded (Step 5b) | PASS | None fired; thin-average and disclosure tallies reconcile exactly |
| Person-level leakage | PASS | `unique_identifier` and `stint_ID` are never read; `stay_ID` is dropped in `attach_georgia_time`; `star_schema_compliance` passes |

## Required Fixes

### Fix 1: Author the "open count = still_detained" invariant the contract asserts
- **Severity**: MEDIUM
- **Issue**: The contract says `num_stays − num_stays_ended` "is the open count in each
  cell" and defines `still_detained` as "no book-out at extraction". Only one direction
  is enforced: `still_detained_has_no_ended`. No check requires every other release part
  to be fully ended. A future DDP release that fills `stay_release_reason` for an open
  stay, such as a "pending" label, would put open stays in `removed`/`other` with
  `num_stays_ended < num_stays`. Every current check would still pass, and the
  still-open series and the averages' N would silently diverge from `still_detained`.
  The partition sums plus `ended_within_stays` do not imply the per-part equality.
- **Evidence**: In bronze, NULL book-out, NULL release reason and NULL length coincide
  exactly (5,963 each in the window, 0 disagreements), so the invariant is a real
  structural fact. On current gold, state rows with `release_reason NOT IN ('all',
  'still_detained') AND num_stays_ended <> num_stays` number 0. Rows where
  `(num_stays − num_stays_ended)` at `release_reason = 'all'` differs from the
  `still_detained` count at the same other keys also number 0.
- **Location**: `QUALITY_CHECKS` in `transform.py`.
- **Suggested fix**: add one single-scan check (no self-join), e.g. name
  `closed_release_parts_fully_ended`, dimension `consistency`, query `SELECT COUNT(*)
  FROM {object} WHERE county_fips IS NULL AND release_reason NOT IN ('all',
  'still_detained') AND num_stays_ended <> num_stays`, mustBe 0. Its description should
  say that together with `still_detained_has_no_ended` and the release-reason partition
  checks, this makes `num_stays − num_stays_ended` equal the `still_detained` count.
  Quality checks sit outside `schema_hash`, so there is no version bump.

### Fix 2: Georgia facilities with a NULL `state` fall outside the membership rule and `avg_days_in_georgia`
- **Severity**: LOW
- **Issue**: Membership is `stints.state == 'GA'`. DDP's facility geocode left `state`,
  `county` and `city` NULL for three Georgia facilities, so their stints are invisible
  to the rule the contract states: "every stay with AT LEAST ONE stint (facility
  book-in) at a Georgia facility". In this release every affected in-window stay is
  already counted through another Georgia stint. No stay is missed and no county
  placement changes. Their Georgia time is omitted from `avg_days_in_georgia`, however.
  In a later release, a stay whose only Georgia stint is at one of these jails would be
  dropped silently. Whitfield (Dalton) is exactly the kind of place the domain doc says
  must stay visible.
- **Evidence**: NULL-`state` stints in the national file include:
  - `WHITFGA` "WHITFIELD COUNTY JAIL": 46 stints, book-ins 2022-09-29 to 2024-03-20.
  - `GADRYJM` "D. RAY JAMES PRISON" (Folkston, Charlton County): 2 stints.
  - `DEKABGA` "DEKALB COUNTY JAIL": 1 stint.

  All three have NULL `city`/`county`, 0 are duplicate-flagged and 0 have a NULL
  `stay_ID`. No other facility code in the NULL-state list is Georgian. 46 of the 49
  belong to in-window stays (43 Whitfield, 2 D. Ray James, 1 DeKalb), and all 46 stays
  are already members. Adding the stints, mapped to Whitfield 13313, Charlton 13049 and
  DeKalb 13089, flips 0 counties and adds 59.95 Georgia days in total. Annual
  `avg_days_in_georgia` moves 46.9844 → 46.9989 (2022), 54.3113 → 54.3115 (2023) and
  55.0744 → 55.0752 (2024). The largest published-cell shift is +0.354 days (2022-10,
  female, `ice`, `removed`, N=5). The sibling `ice_detention_stints` uses the same
  filter and misses the same 49 book-ins.
- **Location**: `read_georgia_stints` in `transform.py` (the `georgia_plan` filter).
  Optionally a shared constant in `deportation_data/_shared.py` so the stints topic
  agrees.
- **Suggested fix**: before the `state == 'GA'` filter, apply a small, explicit, logged
  facility-code override for NULL-state stints: `{"WHITFGA": "Whitfield", "GADRYJM":
  "Charlton", "DEKABGA": "DeKalb"}`, setting state to `GA` and county to the name so
  `add_county_fips` resolves it. Record it as a manifest note, and warn listing any
  other NULL-state stint whose facility code begins or ends with `GA`, so the next
  release's additions are seen. Make the same change in `ice_detention_stints` in the
  same pass. The minimum alternative, if the override is declined, is one sentence in
  `limitations` next to the 53-unlinkable-stints sentence. Re-running shifts
  `avg_days_in_georgia` only as quantified above and nudges the "31,143 stays touched
  more than one Georgia location" figure. There is no schema change.

### Fix 3: `release_reason` gloss says four in five `transferred` stays are re-booked "within days"; about half are
- **Severity**: LOW
- **Issue**: The served `release_reason` description reads "in Georgia four of five such
  stays are followed by another ICE stay for the same person within days". Four in five
  is the share followed by another ICE stay at any time. The share re-booked within a
  week is about half. The qualitative reading, a re-booking gap rather than a hand-off
  out of ICE custody, holds. The quantifier does not. Data Talk would quote "80% within
  days" with a citation.
- **Evidence**: I re-measured on the 2.0.0 membership. There are 360 in-window Georgia
  stays with `stay_release_reason = 'Transferred'`. Of these, 292 (81.1%) have a later
  stay for the same person in the national stays file. The next stay starts within 3
  days of the book-out for 2 (0.6%), within 7 days for 192 (53.3%), within 14 days for
  243 (67.5%) and within 30 days for 271 (75.3%). The 1.x review's own figures were the
  same: 81% any later stay, 54% within 7 days. The sentence merged the two.
- **Location**: `CONTRACT_COLUMNS` → `release_reason` → `description` in `transform.py`.
- **Suggested fix**: replace the clause with "in Georgia four in five such stays are
  followed by another ICE stay for the same person, about half of them beginning within
  a week, so it marks a re-booking gap, not a hand-off out of ICE custody". This is
  prose only, outside `schema_hash`.

## NEEDS_JUDGMENT

### Judgment Call 1: Calendar cell taken from the UTC date, not Eastern time (carried over from the 1.x review, still unstated in served text)
- **Severity if confirmed**: LOW
- **Suspicion**: `year`/`month` are the UTC date of `stay_book_in_date_time`. The
  transform comment states that no local-time shift is applied, but the contract never
  says "UTC". The codebook does not say whether the stamps are true UTC or local time
  labelled UTC.
- **Evidence available**: Converting to `America/New_York` would affect 154 of 78,248
  in-window stays (0.20%): they would move to a different month, 2 to a different year,
  and 9 out of the window (booked the evening of 2022-09-30 ET). No annual or county
  figure moves by more than a handful.
- **Why uncertain**: The source's timezone semantics are undocumented, and the effect is
  below any published precision. The 1.x fix loop left it as is.
- **Location**: `prepare_stays` (and `_limitations`) in `transform.py`.
- **If confirmed, suggested fix**: no data change. Add one clause to `limitations` saying
  calendar cells use the UTC date of the book-in as published by DDP.

## Notes

- **Contract**: version 2.0.0, `schema_hash`
  `dd125f43f0dbcac17999bcd3dfe15c5b2b2909aa8447dcb4e0290381a3ce7fd7`, key metric
  `num_stays` (an intentional change from `avg_stay_length_days`). Validation: 22 pass,
  0 fail, 0 warning; 36/36 quality checks pass.
- **Approval drift (expected)**: `topic-status.yaml` has this topic approved on
  2026-09-08 with baseline `f4992349…`. Current gold hashes to `49592b32…`, so
  `check_approved_topics.py` will report drift until re-approval (a user step, after
  fixes). This is an already-served topic, so pushing this gold to R2 is a production
  change.
- **Public-claim change**: headline Georgia detention-stay counts rise from 68,369 to
  78,248 (+14.4%), there is a new Georgia-days metric, and the key metric is now the
  count. Per the repo `CLAUDE.md`, flag this for the org-wiki positioning note.
- **Stale docstring (not served)**: the module docstring's disclosure paragraph quotes
  1.x figures for the rejected complement variant ("Stewart 2023, Charlton 2022-2023 and
  Fulton 2025 (13,001 ended stays, 20.7%)"). Under 2.0.0, the county-years whose
  still-open residual (`num_stays − num_stays_ended`) is 1–4 are Charlton 2022 (1),
  Charlton 2023 (3), Stewart 2023 (3), Fulton 2025 (3) and Irwin 2025 (2). The served
  `limitations` sentence covers the policy generically. Refreshing the docstring is
  optional.
- **Bronze doc (not served)**: the Gold Schema Classification table still lists
  `book_in_criminality`, `conviction`, `case_threat_level`, `birth_year` and
  `final_program` as `fact_categorical`, although the categorical budget defers them.
  This predates 2.0.0. Relabel them `not_in_gold (deferred)` whenever the doc is next
  edited.
- **Sibling topic**: Fix 2's NULL-state facilities affect `ice_detention_stints` the
  same way (49 Georgia book-ins outside its `state == 'GA'` filter).
- **Sibling reviews**: the committed `data-review-codex.md` reviewed the 1.x
  longest-facility gold. The `data-review-kimi.md` dated 2026-09-22 is BLOCKED on a
  stale transform. Neither covers this gold.
- **Float agreement**: my Python interval merge finds 1,415 ended stays with Georgia
  days above the stay length by ≤ 5.7e-14 days. The transform's comment says 231 under
  its own arithmetic. Both are far inside the 1e-6 tolerance, and nothing is served.
- **Person-level linkage**: the `unique_identifier` lookups behind Fix 3 were done only
  inside this review. The report quotes no person-level key or timestamp that
  identifies a stay. Nothing person-level is in gold.
