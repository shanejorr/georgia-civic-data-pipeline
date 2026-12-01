# ice_arrests_with_detention_stays — Bronze Data Structure

> **TOPIC ID RETIRED (§2a merge, 2026-09-22).** Detained arrests are a strict
> subset of arrests (§2a criterion 3), so this topic and `ice_arrests` were one
> measure family split in two. The id is retired: `topic-status.yaml` marks it
> `approved: false, retired: true`, and it has no transform, contract, or gold.
> Its columns (`num_arrests_detained`, `detention_rate_after_arrest`) moved into
> the successor topic **`ice_arrests`** (contract 1.1.0, key metric
> `num_arrests`), whose transform
> (`src/etl/immigration/deportation_data/ice_arrests/transform.py`) reads this
> directory's parquet as its only source. The bronze stays here under the old
> name. Do NOT author a transform under the id
> `ice_arrests_with_detention_stays`, and never delete its tracker entry (its
> presence stops `sync_topic_status.py` re-adding the id). The freshness gate
> for this file runs against this id: `uv run python
> scripts/check_bronze_freshness.py immigration deportation_data
> ice_arrests_with_detention_stays`. The report below predates the merge; where
> it says this topic serves the rate and `ice_arrests` serves counts, read
> `ice_arrests` for both.

## Overview

- Topic: ice_arrests_with_detention_stays
- Source: deportation_data (Deportation Data Project, ICE arrests joined to the
  detention stay each one led to)
- Files: 1 data file
  (`ice_arrests_with_detention_stays_2026-08-06.parquet`, 886,369 rows x 86
  columns), plus the archived DDP ICE codebook
- Unreadable files: none
- Year representation: **no year column.** `apprehension_date` (Date) is the
  event date; `apprehension_date_time` carries the time. Gold `year`/`month`
  derive from `apprehension_date`.
- Filename-to-data year offset: n/a — `2026-08-06` is the coverage end date.
- Detail levels: **state**, from `apprehension_state_filled_in`. The detention
  side adds facility state/county (first / longest / last), but those describe
  where the person was *taken*, not where the arrest happened.
- Percentage scale: no percentage columns. Bronze is one row per arrest; gold
  metrics are counts and rates over those rows.
- Checksums generated: 2026-09-06

## Source Provenance

- **Source URL**: https://deportationdata.org/data/processed/ice.html →
  https://github.com/deportationdata/ice/raw/refs/heads/main/data/joined-arrests-detention-stays-latest.parquet
- **Retrieved**: 2026-09-06
- **Method**: scripted fetch —
  `uv run python -m src.etl.immigration.deportation_data.download` (URL read
  from the DDP page at run time; see `_provenance.md`)
- **Citation**: government data provided by ICE in response to a FOIA request
  (*Hausman v. ICE*), processed by the Deportation Data Project, and analyzed
  by Georgia Civic Data.

DDP builds this by deduplicating arrests to one per 24-hour episode, then
matching each to a detention stay whose book-in falls between five days before
and ten days after the arrest, keeping the closest match. Arrests with no
matching stay are kept, flagged `has_detention_stay = false`.

## File Checksums

Generated: 2026-09-06

| File | SHA-256 |
|------|---------|
| ice_arrests_with_detention_stays_2026-08-06.parquet | 7019ec190dbfd6668fd3081936e6e14a468ae42efabcbf2a08c3f546e6bac871 |
| ddp_ice_codebook.html | eb6a14fc6ee8c31acbc9bb07b46862250def865e0533d13c1e5eb83cee3af252 |

## Summary

The **consequence** table: 886,369 deduplicated ICE arrests, each carrying
whether it led to detention and, if so, that whole detention stay. The measure
this source uniquely supports is the **detention rate after arrest** —
nationally 702,661 of 886,369 arrests (79.3%) led to a detention stay; in
Georgia, **23,594 of 27,567 (85.6%)**. It also traces where Georgia arrests
end up: of the 23,594 detained, 22,586 (95.7%) spent the longest in a Georgia
facility, and the rest were moved to Texas (430), Louisiana (259), Mississippi
(113), California (70) and 20 other states.

DDP's own caveat matters: **this table excludes detention stays that did not
begin with an ICE arrest** — most notably CBP border arrests. It answers
questions about interior enforcement, not about detention as a whole.

## Measure-Family Assessment

- **Families found**: 1 (with a second lurking; see below)
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One ICE arrest and its immediate detention outcome | count of rows; `has_detention_stay`; `stay_length_days` | `detention_rate_after_arrest` (proportion) | ice_arrests_with_detention_stays |

`has_detention_stay` is a same-event variant of the arrest — it describes what
happened to *that* arrest — so it is one family with the arrest count. The
count of arrests becomes the `metric_component: denominator` and the count of
detained arrests the `numerator`.

**The bond columns are a second family** (`initial_bond_set_amount`,
`bond_posted_amount`, `bond_posted_date`, 93%+ null), exactly as in the two
detention topics. Exclude them here; they belong to a single deliberate
`ice_detention_bonds` topic if one is ever built.

**Relationship to `ice_arrests`.** These two topics measure the same event
(an ICE arrest) at the same grain, and must not both publish an arrest count as
their key metric — that would serve two different numbers for the same
question. `ice_arrests` is the complete, undeduplicated arrest record (896,393
rows); this table is deduplicated to 886,369 and adds the detention outcome.
Recommendation: `ice_arrests` serves counts of arrests; this topic serves the
**rate at which arrests led to detention** and nothing that duplicates the
other's counts.

## Eras

One era — a single file with a single column set.

### Era 1: 2022-10-01 to 2026-08-06

**Arrest side** (columns before `has_detention_stay`)

`unique_identifier`, `apprehension_aor`, `apprehension_criminality`,
`apprehension_date`, `event_landmark`, `apprehension_method`,
`apprehension_state_filled_in`, `apprehension_city`, `final_program_group`,
`apprehension_date_time`, `apprehension_method_simple`, `duplicate_drop_row`,
`file_original_arrest`, `sheet_original_arrest`, `row_original_arrest`.

Same vocabularies as `ice_arrests`; see that topic's report for full value
lists. **Note there is no `apprehension_state_original` here** — only the
filled-in state.

**The join flag**

| Column | Type | Description |
|--------|------|-------------|
| `has_detention_stay` | Boolean | `true` 702,661 (79.3%) / `false` 183,708 (20.7%). The stay-level columns (`stay_ID`, `n_stints`, `book_in_criminality`, the facility geography, …) are NULL when `false`; **`citizenship_country`, `gender` and `birth_year` are populated on both sides** (0 NULLs among Georgia arrests either way — corrected 2026-09-06). |

**Detention side** — `stay_ID`, `n_stints`, `n_stays`,
`detention_facility_codes_all`, `stay_book_in_date_time`,
`stay_book_out_date_time`, `stay_length_days`, `stay_release_reason`,
`book_in_criminality`, `case_*`, `citizenship_country`, `departure_country`,
`departed_date`, `entry_*`, `ethnicity`, `felon`, `conviction`,
`final_charge`, `final_order_*`, `final_program`,
`apprehension_final_program_group`, `gender`, `birth_year`, `marital_status`,
`msc_charge`, `most_serious_conviction_code`, `religion`, and the bond trio.

**Detention geography — triplicated (first / longest / last)**, and named
differently from `ice_detention_stays`: here they are
`detention_facility_city_*`, `detention_facility_state_*`,
`detention_facility_county_*`, plus
`detention_facility_core_based_statistical_area*` and
`detention_facility_federal_court_*_of_confinement_*`.

#### Statistics

Rows per calendar year of `apprehension_date` (national | Georgia):

| Year | National | Georgia |
|------|----------|---------|
| 2022 (Oct–Dec only) | 48,248 | 623 |
| 2023 | 151,884 | 2,413 |
| 2024 | 109,936 | 2,586 |
| 2025 | 316,304 | 11,163 |
| 2026 (through Aug 6) | 259,997 | 10,782 |

Georgia arrest outcomes: 23,594 detained (85.6%), 3,973 not detained (14.4%).

Where Georgia arrests were held longest (of the 23,594 detained):

| State | Arrests |
|-------|---------|
| GA | 22,586 |
| TX | 430 |
| LA | 259 |
| MS | 113 |
| CA | 70 |
| PA | 16 |
| IN | 15 |
| FL | 12 |
| AL | 12 |
| VA | 9 |
| (15 more states) | small counts |

Counties of the **first** facility, for arrests made in Georgia:
Fulton (16,219), (null) (5,008), Stewart (3,069), Charlton (1,878), Floyd
(528), Clayton (440), Cobb (276), Hall (29), Frio TX (21), Chatham (14),
Richland SC (13), Lexington SC (13), then a tail of 1–7.

Counties of the **last** facility, for the same arrests: Stewart (5,445),
Charlton (4,217), (null) (4,081), Rapides LA (3,001), El Paso TX (2,209),
Cameron TX (1,971), Fulton (1,531), Evangeline LA (1,221), Pinal AZ (466),
Jackson (408), Winn LA (369), LaSalle LA (368), …

#### Null Counts

Of 886,369 rows. The 183,708-null block (20.7%) is exactly the
`has_detention_stay = false` set:

| Column | Nulls | % |
|--------|-------|---|
| `religion` | 871,222 | 98.3% |
| `bond_posted_date` | 849,166 | 95.8% |
| `initial_bond_set_amount` | 825,015 | 93.1% |
| `bond_posted_amount` | 824,562 | 93.0% |
| `entry_date` | 596,751 | 67.3% |
| `msc_charge` / `most_serious_conviction_code` | ~598,000 | 67.5% |
| `final_order_date` | 572,077 | 64.5% |
| `felon` | 420,987 | 47.5% |
| **`detention_facility_city_first` / `detention_facility_county_first`** | 399,139 | **45.0%** |
| `ethnicity` | 357,274 | 40.3% |
| `final_charge` | 334,864 | 37.8% |
| `departed_date` / `departure_country` | ~307,500 | 34.7% |
| `entry_status` | 266,375 | 30.1% |
| `stay_book_out_date_time` / `stay_release_reason` / `stay_length_days` | 241,705 | 27.3% |
| **`detention_facility_county_longest`** | 212,933 | **24.0%** |
| `event_landmark` | 198,234 | 22.4% |
| `apprehension_final_program_group` | 197,054 | 22.2% |
| `marital_status` | 187,876 | 21.2% |
| `detention_facility_state_first` | 186,677 | 21.1% |
| **the `has_detention_stay = false` block** (`stay_ID`, `n_stints`, `n_stays`, `book_in_criminality`, `conviction`, `detention_facility_*`, `stay_book_in_date_time`, …) | 183,708 | 20.7% |
| `apprehension_state_filled_in` | 40,845 | 4.6% |
| `case_category` / `case_status` / `case_threat_level` / `final_order_yes_no` | 23,819 | 2.7% |
| `unique_identifier` | 19,719 | 2.2% |
| `final_program` | 13,346 | 1.5% |
| `apprehension_aor` | 8,193 | 0.9% |

#### Categorical Columns

Identical vocabularies to `ice_arrests` (arrest side) and
`ice_detention_stays` (detention side). See those two reports for full value
lists.

#### Suppression Markers

**None** — FOIA record-level data. Meaningful nulls:

| Column | Meaning |
|--------|---------|
| The 20.7% detention-side NULL block | The arrest did **not** lead to detention (`has_detention_stay = false`). This is a real outcome, not missing data, and must never be dropped — dropping it turns a detention *rate* into a tautological 100%. |
| `stay_book_out_date_time` NULL beyond that block | Still detained at extraction. |
| `case_threat_level = 'NA'` | ICE has no record of a criminal conviction. |

## ETL Considerations

1. **This table's reason to exist is the detention rate.** It is the only DDP
   source that pairs an arrest with its outcome. Build the key metric as a
   proportion with explicit components: `arrests` (denominator, count of rows)
   and `arrests_leading_to_detention` (numerator, count where
   `has_detention_stay`). Do not publish a bare arrest count here — that is
   `ice_arrests`'s job, and the two row counts differ (886,369 vs 896,393)
   because DDP deduplicated this one.

2. **`duplicate_drop_row` is `false` for all 886,369 rows.** Deduplication has
   already been applied upstream. Do **not** apply the `ice_arrests`
   deduplication logic again here; assert the column is uniformly false as a
   guard and log it.

3. **Never drop the `has_detention_stay = false` rows.** They are 20.7% of the
   table and the whole denominator of the rate.

4. **The detention geography answers a different question from the arrest
   geography.** `apprehension_state_filled_in` says where the arrest happened;
   `detention_facility_state_*` says where the person was taken. For a Georgia
   product the arrest state is the subject; the detention state is a
   *finding* (where Georgia's arrestees end up), and worth publishing as a
   categorical only if the topic is explicitly about transfers. Do not let the
   two share a `county_fips` column.

5. **Facility geography is much sparser here than in `ice_detention_stays`.**
   `detention_facility_county_first` is 45.0% null (against 18.8% for the same
   field in the stays table) and `detention_facility_county_longest` is 24.0%
   null (against 3.1%). If facility geography matters, use
   `ice_detention_stays`; this table's copy is degraded.

6. **Column names differ from the sibling topics for the same fields.**
   `detention_facility_state_first` here is `state_first` in
   `ice_detention_stays`; `has_detention_stay` here is `has_detention` in the
   codebook. Do not share a column-mapping table between the two transforms
   without checking each name.

7. **Known-bad values to NULL (§4b)** — the same families as the sibling
   topics: `birth_year` up to 2026, `entry_date` from 1916, `final_order_date`
   from 1919, `departed_date` from 1923, `stay_length_days` up to 8,116, and
   an `initial_bond_set_amount` reaching hundreds of millions. Set a
   plausibility window per column, NULL outside it, keep the row, log it.

8. **Scope caveat for `limitations`, verbatim from DDP**: "there are many
   detention stays that start without an ICE arrest (most often at the border,
   with a CBP arrest), and those detention stays are not included here."
   A reader who takes this table for "detention in Georgia" will undercount.

9. **The match is approximate.** DDP pairs an arrest to a stay whose book-in is
   within a 15-day window, picking the closest when several fit. DDP calls this
   "an imperfect way to identify which detention stay is associated with an
   arrest" that "works most of the time". The detention rate is therefore an
   estimate, and `limitations` must say so.

10. **The first and last calendar years are partial** (2022 is October–December
    only; 2026 stops on August 6).

11. **Small cells.** Georgia's out-of-state transfer tail is single-digit for
    most states, and county-level first-facility counts fall to 1.
    The domain's disclosure-control rule (settled 2026-09-06; `src/etl/immigration/CLAUDE.md`, enforced by `check_disclosure_control`) applies: **`month` at state level only, county counts below 5 NULLed, county never crossed with nationality or citizenship country**, plus complementary suppression and a complete county grid so a blanked cell is not recoverable by subtraction or by the row's mere existence. Note this topic publishes no county geography of its own, so the
    binding clause here is the `month` restriction and the ban on crossing
    with `citizenship_country`.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| `apprehension_date` | fact_key | `year`, `month` | Calendar year (Int32) + `"01"`–`"12"` month |
| `apprehension_state_filled_in` | fact_key | `county_fips` | Filter to Georgia; NULL at state detail (no county in this source) |
| `has_detention_stay` | fact_metric | `arrests_leading_to_detention` | `metric_component: numerator`, `unit: count` |
| (derived) | fact_metric | `arrests` | `metric_component: denominator`, `unit: count` |
| (derived) | fact_metric | `detention_rate_after_arrest` | **Key metric**, `unit: proportion`, `[0,1]` |
| `apprehension_method_simple` | fact_categorical | `apprehension_method_group` | Primary breakdown |
| `apprehension_method` | fact_categorical | `apprehension_method` | 28 values |
| `apprehension_criminality` | fact_categorical | `criminality` | Strip the rank prefix |
| `final_program` | fact_categorical | `ice_program` | 1.5% null here vs 3.3% in stints |
| `apprehension_aor` | fact_categorical | `ice_field_office` | Multi-state; never a Georgia filter |
| `citizenship_country` | fact_categorical | `citizenship_country` | |
| `gender` | fact_key | `demographic` | Agency-assigned |
| `birth_year` | fact_categorical | `age_group` | Derive a band |
| `detention_facility_state_longest` | fact_categorical | `detention_state` | Only for a transfer-focused topic; never `county_fips` |
| `stay_length_days` | not_in_gold | — | Belongs to `ice_detention_stays`, which has better coverage |
| `stay_release_reason`, `n_stints`, `n_stays`, `detention_facility_codes_all` | not_in_gold | — | Detention-side detail; use `ice_detention_stays` |
| `detention_facility_county_*`, `detention_facility_city_*`, `*_core_based_statistical_area*`, `*_federal_court_*` | not_in_gold | — | 24–45% null here; degraded copies of the stays table |
| `initial_bond_set_amount`, `bond_posted_amount`, `bond_posted_date` | not_in_gold | — | **Second measure family** |
| `unique_identifier`, `stay_ID` | not_in_gold | — | **PII / person keys.** Transform-time only |
| `event_landmark`, `apprehension_city` | not_in_gold | — | Free text, 22.4% / 12.0% null |
| `ethnicity`, `marital_status`, `religion`, `entry_status`, `entry_date`, `felon`, `msc_charge`, `most_serious_conviction_code`, `final_charge` | not_in_gold | — | High null rates or meanings the codebook cannot state |
| `case_category`, `case_status`, `case_threat_level`, `final_order_*`, `departed_date`, `departure_country` | not_in_gold | — | Case-lifecycle attributes, not properties of the arrest |
| `final_program_group` | not_in_gold | — | Constant `ICE` |
| `duplicate_drop_row` | not_in_gold | — | Uniformly false; assert as a guard |
| `file_original_arrest`, `sheet_original_arrest`, `row_original_arrest` | not_in_gold | — | Source-workbook provenance |
