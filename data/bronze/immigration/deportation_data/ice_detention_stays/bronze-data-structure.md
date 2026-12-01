# ice_detention_stays — Bronze Data Structure

## Overview

- Topic: ice_detention_stays
- Source: deportation_data (Deportation Data Project, ICE detentions collapsed
  to the **stay** level)
- Files: 1 data file (`ice_detention_stays_2026-08-06.parquet`, 1,264,756 rows
  x 71 columns), plus the archived DDP ICE codebook
- Unreadable files: none
- Year representation: **no year column.** `stay_book_in_date_time` (Datetime,
  UTC) is the event date. Gold `year`/`month` derive from it.
- Filename-to-data year offset: n/a — `2026-08-06` is the coverage end date.
- Detail levels: **state and county**, but the geography is triplicated —
  `state_first` / `state_longest` / `state_last` (and the matching `county_*`,
  `city_*`) describe the first, longest, and last facility of the stay. Picking
  one is a required design decision (see ETL Considerations).
- Percentage scale: no percentage columns. `stay_length_days` is a duration and
  the two bond columns are dollars.
- Checksums generated: 2026-09-06
- **Sibling input (since gold contract 2.0.0, 2026-09-22):** the transform also
  reads the stint-level parquet of the same DDP extract,
  `../ice_detention_stints/ice_detention_stints_2026-08-06.parquet` (analyzed and
  checksummed in that topic's own `bronze-data-structure.md`, which is where its
  freshness is gated). It decides which stays are Georgia's and where in Georgia
  each is placed - see ETL Consideration 12.

## Source Provenance

- **Source URL**: https://deportationdata.org/data/processed/ice.html →
  https://github.com/deportationdata/ice/raw/refs/heads/main/data/detention-stays-latest.parquet
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download` (URL read
  from the DDP page at run time; see `_provenance.md`)
- **Citation**: government data provided by ICE in response to a FOIA request
  (*Hausman v. ICE*), processed by the Deportation Data Project, and analyzed
  by Georgia Civic Data.

DDP builds this table from the stint-level data by dropping duplicate stints,
keeping the last stint's values for most fields, and joining back the facility
and dates of the first, longest, and last stint. It is the **more heavily
processed** of the two detention tables, and DDP recommends it for
individual-level analysis (stints for facility-level analysis).

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| ice_detention_stays_2026-08-06.parquet | 7e10963614fdc3cf46ff266644c82f1838457e4fb705489e332bfda715585c55 |
| ddp_ice_codebook.html | eb6a14fc6ee8c31acbc9bb07b46862250def865e0533d13c1e5eb83cee3af252 |

## Summary

One row per **uninterrupted period in ICE detention** — 1,264,756 nationally.
This is the person-level view of detention: how long someone was held
(`stay_length_days`), how many facilities they passed through (`n_stints`, up
to 36), how the detention ended (`stay_release_reason`, dominated by
`Removed`), and whether they had been detained before (`n_stays`, up to 8).
Georgia appears three ways because a stay can move: **32,988 stays began** in a
Georgia facility, **70,116 spent the longest** in one, and **46,097 ended** in
one. The gap between them is the transfer story — people first booked in
Fulton County are largely moved on to Stewart and Folkston, and a substantial
number end their stay in Louisiana and Texas.

## Measure-Family Assessment

- **Families found**: 2
- **Verdict**: SPLIT REQUIRED into 2 topics *if both are published*

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One period in ICE detention | count of rows; `stay_length_days`; `n_stints` | `avg_stay_length_days` or `stays` (count) | ice_detention_stays |
| 2 | A bond decision on a detained person | `initial_bond_set_amount`, `bond_posted_amount`, `bond_posted_date` | `avg_bond_posted_amount` | ice_detention_bonds |

Same reasoning as the sibling `ice_detention_stints` topic: a bond is set by an
immigration judge, not produced by the act of being detained, and the columns
are 92.7–95.0% null. Publish family 1; leave bonds for a deliberate later
topic. `n_stints` and `n_stays` stay in family 1 — they are counts *of* the
same detention event, not a different event.

## Eras

One era — a single file with a single column set.

### Era 1: 2004-05-12 to 2026-08-06 (stay book-ins; effectively 2022-10-01 on)

**Stay identity and duration**

| Column | Type | Description |
|--------|------|-------------|
| `stay_ID` | String | One per row — 1,264,756 distinct. **Never reaches gold.** |
| `unique_identifier` | String | Anonymized A-number. **PII.** |
| `stay_book_in_date_time` | Datetime (UTC) | Start of the stay. The gold `year`/`month` source. |
| `stay_book_out_date_time` | Datetime (UTC) | End of the stay. 5.2% null = still detained at extraction. |
| `stay_length_days` | Float64 | 0.0 – 8,116.7. 5.2% null. |
| `stay_release_reason` | String | 29 values; `Removed` dominates. |
| `n_stints` | Int32 | Facilities in this stay: **1 – 36**. |
| `n_stays` | Int32 | Total stays for this person: **1 – 8**. |
| `detention_facility_codes_all` | String | Chronological list of DETLOCs. 129,883 distinct combinations. |

**Geography — triplicated (first / longest / last)**

For each of `first`, `longest`, `last`: `detention_facility_*`,
`detention_facility_code_*`, `book_in_date_time_*`, `book_out_date_time_*`,
`city_*`, `state_*`, `county_*`, `core_based_statistical_area_*`,
`core_based_statistical_area_code_*`, `core_based_statistical_area_type_*`,
`federal_court_district_of_confinement_*`,
`federal_court_circuit_of_confinement_*`.

Null rates differ sharply across the three — see Null Counts.

**Person and case**

`birth_year`, `gender`, `ethnicity`, `marital_status`, `religion`,
`citizenship_country`, `departure_country`, `departed_date`, `entry_status`,
`entry_date`, `book_in_criminality`, `case_threat_level`, `felon`,
`conviction`, `msc_charge`, `most_serious_conviction_code`, `final_charge`,
`case_category`, `case_status`, `final_order_yes_no`, `final_order_date`,
`final_program`, `apprehension_final_program_group` — same vocabularies as
`ice_detention_stints`; see that topic's report for the full value lists.

**Bond** — `initial_bond_set_amount` (Float64 here, String in stints),
`bond_posted_amount`, `bond_posted_date`.

#### Statistics

| Column | Min | Max |
|--------|-----|-----|
| `stay_book_in_date_time` | **2004-05-12 17:43 UTC** | 2026-08-06 00:48 UTC |
| `stay_book_out_date_time` | 2022-10-01 05:40 UTC | 2026-08-05 23:48 UTC |
| `stay_length_days` | 0.0 | **8,116.7** |
| `n_stints` | 1 | 36 |
| `n_stays` | 1 | 8 |
| `book_in_date_time_first` | 2021-10-01 14:47 UTC | 2026-08-06 00:48 UTC |
| `birth_year` | **1886** | **2026** |
| `entry_date` | **1916-12-26** | 2026-08-05 |
| `final_order_date` | **1919-07-12** | 2026-08-05 |
| `departed_date` | **1923-09-14** | 2026-08-05 |
| `bond_posted_amount` | 50.0 | 750,000.0 |
| `initial_bond_set_amount` | 1.0 | **246,924,998.0** |

Rows per calendar year of `stay_book_in_date_time` (national | Georgia by
`state_first`):

| Year | National | Georgia |
|------|----------|---------|
| 2004–2021 (145 rows total) | 145 | 65 |
| 2022 | 82,670 | 2,412 |
| 2023 | 273,907 | 3,644 |
| 2024 | 279,366 | 3,241 |
| 2025 | 369,426 | 12,464 |
| 2026 (through Aug 6) | 258,802 | 11,162 |

The pre-2022 rows are 145 in total, spread one to eighty-six per year across
2004, 2007, 2009, 2011–2021 — stays that opened long before the FOIA window
and were still open inside it.

#### Null Counts

Highest first, of 1,264,756 rows:

| Column | Nulls | % |
|--------|-------|---|
| `religion` | 1,242,045 | 98.2% |
| `bond_posted_date` | 1,201,242 | 95.0% |
| `initial_bond_set_amount` | 1,172,942 | 92.7% |
| `bond_posted_amount` | 1,172,426 | 92.7% |
| `msc_charge` / `most_serious_conviction_code` | ~901,000 | 71.2% |
| `final_order_date` | 699,283 | 55.3% |
| `ethnicity` | 691,755 | 54.7% |
| `felon` | 681,118 | 53.9% |
| `entry_date` | 464,761 | 36.7% |
| `departure_country` / `departed_date` | ~417,200 | 33.0% |
| `final_charge` | 393,550 | 31.1% |
| `core_based_statistical_area_first` (+ code, type) | 360,834 | 28.5% |
| `core_based_statistical_area_last` (+ code, type) | 348,427 | 27.5% |
| `core_based_statistical_area_longest` (+ code, type) | 338,394 | 26.8% |
| **`county_first` / `city_first`** | 238,078 | **18.8%** |
| `entry_status` | 99,143 | 7.8% |
| `stay_book_out_date_time` / `stay_release_reason` / `stay_length_days` | ~66,100 | 5.2% |
| **`county_last`** | 51,025 | **4.0%** |
| `final_program`, `apprehension_final_program_group` | 36,957 | 2.9% |
| **`county_longest`** | 39,404 | **3.1%** |
| `case_category` / `case_status` / `case_threat_level` / `final_order_yes_no` | 8,440 | 0.7% |
| `state_first` | 3,480 | 0.3% |
| `state_longest` | 3,167 | 0.3% |
| `state_last` | 1,748 | 0.1% |

#### Categorical Columns

Vocabularies are identical to `ice_detention_stints`; see that topic's report
for full value lists. Cardinalities here:

| Column | Distinct |
|--------|----------|
| `book_in_criminality`, `conviction`, `gender` | 3 |
| `ethnicity`, `felon`, `case_threat_level`, `apprehension_final_program_group` | 4–5 |
| `marital_status` | 7 |
| `case_status` | 17 |
| `stay_release_reason` | 29 |
| `final_program` | 31 |
| `case_category` | 34 |
| `entry_status` | 60 |
| `final_charge` | 190 |
| `citizenship_country` | 210 |
| `departure_country` | 220 |
| `religion` | 358 (uncontrolled free text) |
| `msc_charge` / `most_serious_conviction_code` | 430 / 425 |
| `detention_facility_codes_all` | 129,883 |

#### Georgia geography

Counties of the **first** facility, for the 32,988 stays whose `state_first` is
GA:

| County | Stays |
|--------|-------|
| Fulton | 18,579 |
| Stewart | 6,663 |
| Charlton | 4,896 |
| (null) | 994 |
| Clayton | 910 |
| Floyd | 579 |
| Cobb | 276 |
| Irwin | 35 |
| Hall | 30 |
| Chatham | 20 |
| Bryan | 4 |
| Telfair | 1 |
| Bartow | 1 |

Where those same stays spend the **longest**: Stewart (20,273), Charlton
(9,074), Fulton (1,648), Irwin (530), Clayton (219) — then **out of state**:
El Paso TX (189), Adams MS (143), Evangeline LA (135), Frio TX (109), Cameron
TX (64), and a long tail. Where they **end**: Stewart (8,788), Charlton
(5,955), then Rapides LA (4,348), El Paso TX (2,587), Cameron TX (2,378),
Fulton (2,186), Evangeline LA (1,613).

That movement is the single most important fact in this table: **a stay that
begins in Georgia frequently does not stay in Georgia**, so the three
geography sets answer three different questions.

#### Suppression Markers

**None** — FOIA record-level data. Meaningful nulls:

| Column | Meaning |
|--------|---------|
| `stay_book_out_date_time` NULL (5.2%) | Still in ICE detention at extraction — not missing data. `stay_length_days` and `stay_release_reason` are NULL for the same reason. |
| `case_threat_level = 'NA'` | ICE has no record of a criminal conviction. |
| `book_out_date_time_first` NULL (0.7%) | The stay is a single open stint. |

## ETL Considerations

1. **Choose ONE of first / longest / last, and say which in the metric name.**
   *(Resolved differently in gold 2.0.0, 2026-09-22: membership now comes from
   the stints file - any Georgia stint - and none of the three single-facility
   readings is published; see Consideration 12. Gold 1.x used `longest`. The
   text below is the original analysis.)*
   The three geography sets are not interchangeable: Georgia holds 32,988 stays
   by `state_first`, 70,116 by `state_longest`, and 46,097 by `state_last`.
   A metric labelled "detentions in Georgia" is ambiguous and will be wrong for
   two of the three readings. `longest` is the best single answer to "where was
   this person held", `first` to "where did this detention begin", `last` to
   "where did it end". Whichever is chosen, name it in `key_metric` and
   `limitations`, and do **not** publish all three as sibling metrics in one
   table — that is three measure families wearing one name.

2. **Null rates differ by a factor of six across the three.** `county_first` is
   18.8% null, `county_longest` 3.1%, `county_last` 4.0%. `longest` is both the
   most meaningful and the best populated.

3. **Georgia is 12 counties, and they are detention facilities.** Same caveat
   as `ice_detention_stints`: Stewart, Charlton, and Irwin counties are
   detention centers, not residences. Nothing here says where the detained
   person lived.

4. **Known-bad values to NULL (§4b).**
   - `initial_bond_set_amount` reaches **$246,924,998**. No immigration bond is
     a quarter of a billion dollars; this is a data-entry error. Note the type
     inconsistency with `ice_detention_stints`, where the same field is a
     String.
   - `stay_length_days` reaches **8,116.7 days** (22 years), a direct
     consequence of the 2004 `stay_book_in_date_time`.
   - `birth_year` 1886–2026, `entry_date` from 1916, `final_order_date` from
     1919, `departed_date` from 1923.
   Set a plausibility window per column, NULL outside it, keep the row, log it.

5. **Decide what to do with the pre-window stays.** The 145 pre-2022 stays
   make 2004, 2007, 2009 and 2011–2021 into one-to-eighty-six-row "years" that
   would render as real points on a chart — but the FOIA window opens on
   **2022-10-01**, so January–September 2022 book-ins are pre-window too:
   **25,219 stays nationally / 1,747 in Georgia by `longest`** (67 before 2022
   + 1,680 in Jan–Sep 2022; measured 2026-09-06 at transform time). Filter to
   the window and log the drop; the 8,116-day `stay_length_days` outlier
   leaves with them.

6. **A stay is not a person and not a book-in.** 1,264,756 stays cover fewer
   distinct people (`n_stays` reaches 8) and 3,202,317 stints (`n_stints`
   reaches 36). Three different counts, three different measure families. Say
   in `key_metric` which one the topic serves.

7. **`detention_facility_codes_all` is a delimited list**, not an atomic value —
   129,883 distinct combinations. It must not become a categorical. Use it only
   if a transfer-path analysis is ever built.

8. **The relationship to `ice_detention_stints` is one-to-many and exact.**
   `stay_ID` is unique here (1,264,756 = the row count) and appears in stints
   with the same cardinality. That makes a useful transform-time cross-check:
   the stays row count must equal the distinct non-null `stay_ID` count in
   stints.

9. **Same 287(g), `religion`, `entry_status` and unexplained-field caveats** as
   `ice_detention_stints` — see considerations 7, 8 and 10 in that report.

10. **The first and last calendar years are partial**, plus the pre-2022
    fragment. Name all of them in `limitations`.

11. **Small cells.** `Telfair` and `Bartow` have one Georgia stay each, `Bryan`
    four — so those counties are NULLed at every annual county cell.
    The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence.

12. **Membership, county and Georgia time come from the sibling stints file
    (gold 2.0.0, 2026-09-22).** The stays file's single-facility readings
    under-count Georgia: a stay that passed through Georgia but spent longer
    elsewhere is invisible to `state_longest`. The transform therefore:
    - reads the stints parquet lazily (columns `stay_ID`, `state`, `county`,
      `detention_facility_code`, `detention_facility`, `book_in_date_time`,
      `book_out_date_time`, `stint_length_days`, `duplicate_drop_row`), keeps
      `state == 'GA'`, and drops DDP's `duplicate_drop_row` stints (the stints
      topic's rule) and stints with a NULL `stay_ID` (53 Georgia stints,
      unlinkable);
    - counts a stay for Georgia if ANY remaining stint was at a Georgia facility
      (in the 2022-10-01 -> 2026-08-06 window: 78,248 stays, against 31,385 by
      `state_first`, 68,369 by `state_longest` - a strict subset - and 44,679 by
      `state_last`; the in-window figures differ from the all-years 32,988 /
      70,116 / 46,097 above). Every Georgia `stay_ID` must exist in this file
      (the transform raises otherwise);
    - places each stay in ONE Georgia county: the facility county (resolved with
      the shared `add_county_fips`, as in the stints topic) with the most
      Georgia stint days, an open stint running to the end of the coverage end
      date; a NULL county (Savannah hold room) is a candidate and, if it wins,
      leaves the stay state-only. Ties: most recent Georgia book-in, then lower
      FIPS (no exact tie in this release). 31,143 stays touched more than one
      Georgia location;
    - publishes **`avg_days_in_georgia`**: mean days at Georgia facilities over
      the ended stays `avg_stay_length_days` averages (so it cannot exceed it).
      Overlapping Georgia stints of one stay (3 stays, not flagged as duplicates
      by DDP; plain summing overshot the stay's own length by up to 117 days) are
      counted once. `stint_length_days` equals `book_out - book_in` to ~1e-13
      days on ended stints; the Georgia days are computed from the timestamps.
    - keeps `year` / `month` from the STAY's book-in, and the whole-stay fields
      (`stay_length_days`, `n_stints`, `stay_release_reason`, program group,
      citizenship, gender) describe the whole stay, including out-of-state time.
    The cardinality cross-check of Consideration 8 now runs on the same stints
    scan (1,264,756 = 1,264,756, MATCH).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `stay_book_in_date_time` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` month |
| `state_first` / `state_longest` / `state_last` | not_in_gold | — | Read only for the reconciliation figures in the contract `limitations` (gold 1.x filtered on `state_longest`; 2.0.0 uses the stints file, Consideration 12) |
| `county_first` / `county_longest` / `county_last` | not_in_gold | — | Superseded by the stints file's facility `county` (gold 1.x used `county_longest`) |
| stints `state` (sibling file) | filter | — | `== 'GA'` on any non-duplicate stint → the stay is counted (Consideration 12) |
| stints `county` (sibling file) | fact_key | `county_fips` | Name → 5-digit FIPS; the Georgia county with the most stint days; NULL at state detail |
| stints `book_in_date_time` / `book_out_date_time` (sibling file) | fact_metric input | `avg_days_in_georgia` | Georgia days per stay (overlap counted once); also the county weights |
| stints `stay_ID`, `duplicate_drop_row`, `detention_facility_code` (sibling file) | not_in_gold | — | Join key / DDP duplicate drop / facility-county audit on the manifest |
| `city_*`, `core_based_statistical_area_*`, `federal_court_*` | not_in_gold | — | Out of scope for a Georgia county/state product |
| `detention_facility_code_longest` | not_in_gold | — | Would be a categorical only if the topic reported by facility; not read since 2.0.0 |
| `detention_facility_longest` | dimension_attribute | — | Needs a facility dimension the domain does not have |
| `stay_release_reason` | fact_categorical | `release_reason` | 29 values; normalize to snake_case |
| `book_in_criminality` | not_in_gold (deferred) | `criminality` | Outside the categorical budget; strip the rank prefix if ever added |
| `conviction` | not_in_gold (deferred) | `conviction_type` | Outside the categorical budget |
| `case_threat_level` | not_in_gold (deferred) | `threat_level` | Outside the categorical budget; keep `NA` as an explicit value if ever added |
| `citizenship_country` | fact_categorical | `citizenship_country` | 210 values |
| `gender` | fact_key | `demographic` | Agency-assigned |
| `birth_year` | not_in_gold (deferred) | `age_group` | Outside the categorical budget; derive a band if ever added |
| `final_program` | not_in_gold (deferred) | `ice_program` | Outside the categorical budget |
| `apprehension_final_program_group` | fact_categorical | `arresting_agency_group` | `ICE` / `CBP` |
| `stay_length_days` | fact_metric | `avg_stay_length_days` | Whole-stay mean over ended stays; no `unit` (days); NULL while still detained |
| (derived from stints) | fact_metric | `avg_days_in_georgia` | Georgia-facility days, same ended stays; no `unit`; ≤ `avg_stay_length_days` |
| `n_stints` | fact_metric | `avg_facilities_per_stay` | Same-event variant of the stay |
| (derived) | fact_metric | `num_stays` | Count of stays, `unit: count` - the **key metric** |
| (derived) | fact_metric | `num_stays_ended` | Stays with a book-out, `unit: count`; the N of both duration averages |
| `initial_bond_set_amount`, `bond_posted_amount`, `bond_posted_date` | not_in_gold | — | **Second measure family** |
| `stay_ID`, `unique_identifier`, `detention_facility_codes_all` | not_in_gold | — | **PII / person keys / list-valued.** Transform-time only |
| `n_stays` | not_in_gold | — | A property of the person, not of this stay; publishing it re-identifies repeat detainees |
| `ethnicity`, `marital_status`, `religion`, `entry_status`, `entry_date`, `felon`, `msc_charge`, `most_serious_conviction_code`, `final_charge` | not_in_gold | — | High null rates, uncontrolled vocabularies, or meanings the codebook cannot state |
| `case_category`, `case_status`, `final_order_*`, `departed_date`, `departure_country` | not_in_gold | — | Case-lifecycle attributes, not properties of the stay |
| `book_in_date_time_*`, `book_out_date_time_*` | not_in_gold | — | Stint boundaries; the stay's own dates are the grain |
