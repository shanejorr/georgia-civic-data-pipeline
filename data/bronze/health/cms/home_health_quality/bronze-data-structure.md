# home_health_quality — Bronze Data Structure

## Overview

- Topic: home_health_quality (D6 in `docs/health-data-sources.md`)
- Source: cms (CMS Provider Data Catalog / Care Compare, dataset `6jpm-sxkc` "Home Health Care Agencies")
- Files: 1 data page (`home_health_care_agencies_ga_p001.json`, 105 rows), the dataset's metastore record (`home_health_care_agencies_metadata.json`) and CMS's data dictionary (`HHS_Data_Dictionary.pdf`). One release: modified 2026-09-21, released 2026-10-21 (CMS file `HH_Provider_Oct2026.csv`).
- Unreadable files: none
- Year representation: no year column. The file is a current snapshot; each measure covers a CMS reporting window that is not stated in this dataset (the separate "Home Health Care - Measure Date Range" dataset `c886-nwpj` gives the windows; not pulled). Release date only in the metadata (`modified` / `released`).
- Filename-to-data year offset: no year column to compare
- Detail levels: facility (home health agency, keyed by CCN) only. No county column (only address, city, ZIP).
- Percentage scale: 0–100 (`how_often_*`, `percent_of_*`, transfer-of-health-information, `dtc_*`/`ppr_*`/`pph_*` rates); star rating 1–5 in half steps; spending ratio around 1.0 (0.78–1.09).
- Checksums generated: see File Checksums

## Source Provenance

Copied from `_provenance.md`:

| File(s) | Source | URL | Retrieved (UTC) | Method |
|---------|--------|-----|-----------------|--------|
| home_health_care_agencies_ga_p???.json | Home Health Care Agencies (`6jpm-sxkc`), Georgia rows (`state` = GA), datastore query pages of up to 1500 rows in `record_number` order, as served | https://data.cms.gov/provider-data/api/1/datastore/query/6jpm-sxkc/0?conditions[0][property]=state&conditions[0][value]=GA&conditions[0][operator]==&sorts[0][property]=record_number&sorts[0][order]=asc&rowIds=true&limit=1500&offset={0,1500,...}&count=true&schema={true on the first page, false after} | 2026-10-24 | scripted fetch, Provider Data Catalog datastore API (Georgia filter) |
| home_health_care_agencies_metadata.json | Home Health Care Agencies: the dataset's metastore record (release dates, download URL, description), as served | https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/6jpm-sxkc | 2026-10-24 | scripted fetch |
| HHS_Data_Dictionary.pdf | CMS data dictionary named by the metastore record (`describedBy`) of `6jpm-sxkc` | https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/home_health/HHS_Data_Dictionary.pdf | 2026-10-24 | scripted fetch |

- **Listed on**: https://data.cms.gov/provider-data/dataset/6jpm-sxkc
- **Coverage**: Current release: Georgia rows
- **Re-runnable**: existing files are skipped; pass `--force` to re-download.
- **Citation**: Centers for Medicare & Medicaid Services, Provider Data Catalog (Care Compare), data.cms.gov/provider-data.
- `6jpm-sxkc` Home Health Care Agencies: modified 2026-09-21, released 2026-10-21; the full national CSV of this release is https://data.cms.gov/provider-data/sites/default/files/resources/92900270a41131976715718c15738673_1791237945/HH_Provider_Oct2026.csv
- Each dataset is a current snapshot (CMS replaces it at each refresh); a dataset is skipped when its `_metadata.json` (written last) exists, and `--force` replaces its pages with the then-current release. The page count was checked against the query's `count` and the distinct `record_number`s, and the release date before and after paging.

## File Checksums

Generated: 2026-10-24 (copied from `_provenance.md`, which hashes every data file)

| File | SHA-256 |
|------|---------|
| HHS_Data_Dictionary.pdf | 9e4b563df3c71c867aeab7c08e3c9a60c181c080bd9804a13f10650a0c7d0991 |
| home_health_care_agencies_ga_p001.json | 7abfab04efa7eced1f50358382ef9963ba39d784c078e14abc71194744e7f32d |
| home_health_care_agencies_metadata.json | f1d477ce3cdb5f53420e5c14c7d6a9a6a8d999879faf9b8021e72ff80305f844 |

## Summary

CMS Home Health Compare measures for each Medicare-certified home health agency located in Georgia (105 agencies): the overall "quality of patient care" star rating; OASIS-based process and outcome measures (timely start of care, flu-shot check, improvement in walking, bed transfer, bathing, breathing and oral medications, pressure ulcers, medication follow-up, falls with major injury, discharge function score, transfer of health information to provider/patient), each with its numerator, denominator and footnote; three claims-based outcome measures with observed and risk-standardized rates, confidence limits and a performance category (DTC discharge to community, PPR potentially preventable readmissions, PPH potentially preventable hospitalizations); and the Medicare spending per episode ratio with its episode count. Plus agency attributes (ownership type, services offered, certification date).

JSON shape: `{"results": [...], "count": 105, "schema": {...}, "query": {...}}`. Every value is a string. `schema` (first page only) maps each datastore column to the original CSV header (its `description`). Datastore column names are DKAN-generated snake case, truncated to 64 characters with a 4-hex hash suffix where long (e.g. `..._ada1`); use the schema descriptions (or the CSV headers) to map them, and guard against the names changing between releases.

## Measure-Family Assessment

- **Families found**: 4 (plus agency attributes)
- **Verdict**: SPLIT REQUIRED (recommended) — the doc proposes one table per provider type (`health/cms/home_health_quality`), but the columns measure different events with different denominators, units and windows.

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Overall star rating (composite of the OASIS measures) | quality_of_patient_care_star_rating | quality_of_patient_care_star_rating (rating 1–5) | `home_health_star_ratings` (or the rating as an attribute of the facility dimension) |
| 2 | OASIS episode-level process/outcome measures (share of a home health episode's patients meeting the measure) | 13 measures × {numerator, denominator, percent} | long form: `measure` categorical × percent (numerator/denominator as `metric_component`s) | `home_health_quality` |
| 3 | Claims-based outcomes after discharge (DTC, PPR, PPH) | dtc_/ppr_/pph_ numerator, denominator, observed rate, risk-standardized rate + limits, performance category | risk-standardized rate | `home_health_claims_outcomes` (or keep inside `home_health_quality` only if the measures are pivoted long and the risk-standardized rate is a same-event variant — it is not: DTC/PPR/PPH are a different event from the OASIS measures) |
| 4 | Medicare spending per episode relative to the nation | how_much_medicare_spends_..._56e6, no_of_episodes_..._4f4e | spending ratio (ratio) | `home_health_medicare_spending` (small; could be left out) |

Within family 2 the 13 measures are different events too; a long table (`measure` categorical, one row per agency × measure) keeps one family (share of episodes meeting a CMS quality measure), matching how the hospital topics will be shaped.

## Eras

### Era 1: current release (2026-10-21), 105 rows × 97 columns

| Column(s) | Description |
|--------|-------------|
| record_number | Datastore row number (not a CMS field; added by the API, `rowIds=true`) |
| state | Two-letter state ("GA" only) |
| cms_certification_number_ccn | CCN, 6 digits ("117000"–"117806"; Georgia HHA CCNs start `11` + `7xxx`) |
| provider_name, address, citytown, zip_code, telephone_number | Agency name, street address, city, 5-digit ZIP, facility phone (10 digits, no punctuation) |
| type_of_ownership | Ownership type |
| offers_nursing_care_services … offers_home_health_aide_services (6) | Services offered: Yes / No / "-" |
| certification_date | Medicare certification date, MM/DD/YYYY (1966–2025) |
| quality_of_patient_care_star_rating (+ footnote) | Star rating 1–5 in steps of 0.5 |
| numerator_for_* / denominator_for_* / {measure} / footnote_for_* (13 measures) | Per measure: numerator count, denominator count (both with thousands commas, e.g. "3,948"), percent 0–100, footnote text |
| dtc_*, ppr_*, pph_* (8 columns each) | Numerator, denominator, observed rate, risk-standardized rate, its lower/upper limit, performance categorization, footnote |
| how_much_medicare_spends_on_an_episode_of_care_at_this_agen_56e6 (+ footnote, + no_of_episodes_…_4f4e) | Medicare spending per episode ratio vs. national; episode count |

#### Sample Data

```
record_number=25961 | cms_certification_number_ccn=117152 | provider_name=ENHABIT HOME HEALTH | citytown=MACON | zip_code=31210 | type_of_ownership=PROPRIETARY | offers_nursing_care_services=Yes | certification_date=03/25/2009 | quality_of_patient_care_star_rating=3 | footnote_for_quality_of_patient_care_star_rating=- | numerator_for_how_often_the_home_health_team_began_their_pa_ada1=3,948 | denominator_...=3,994 | how_often_the_home_health_team_began_their_patients_care_in_d440=98.85
record_number=25931 | cms_certification_number_ccn=117145 | provider_name=GUARDIAN HOME CARE OF CENTRAL GEORGIA | citytown=WATKINSVILLE | type_of_ownership=PROPRIETARY | certification_date=10/01/2004 | quality_of_patient_care_star_rating=4 | numerator_...=766 | denominator_...=773 | how_often_..._d440=99.09
record_number=25596 | cms_certification_number_ccn=117026 | provider_name=CENTRAL HOME HEALTH CARE, AN AMEDISYS CO | citytown=TUCKER | certification_date=12/04/1975 | quality_of_patient_care_star_rating=4.5 | numerator_...=7,234 | denominator_...=7,362 | how_often_..._d440=98.26
```

#### Statistics

Numeric ranges (after removing thousands commas; "-" excluded):

| Column | Min | Max | "-" count |
|--------|-----|-----|-----------|
| quality_of_patient_care_star_rating | 1.5 | 5.0 | 7 |
| timely start of care (%) | 82.85 | 100.0 | 7 |
| flu shot determined (%) | 6.75 | 90.36 | 8 |
| walking / bed transfer / bathing / breathing / oral meds improved (%) | 51.97–69.12 | 100.0 | 7–8 |
| pressure ulcer/injury (%) | 0.0 | 3.49 | 7 |
| medication issues timely (%) | 64.63 | 100.0 | 7 |
| falls with major injury (%) | 0.0 | 3.57 | 7 |
| discharge_function_score | 24.0 | 87.69 | 7 |
| transfer of health information to provider / patient (%) | 0.0 | 100.0 | 7–8 |
| dtc_riskstandardized_rate | 18.83 | 96.93 | 7 |
| ppr_riskstandardized_rate | 3.53 | 5.64 | 8 |
| pph_riskstandardized_rate | 7.45 | 15.91 | 8 |
| Medicare spending ratio | 0.78 | 1.09 | 8 |

#### Null Counts

No JSON nulls or empty strings in any column. Missing values are the string "-" (see Suppression Markers).

#### Categorical Columns

| Column | Distinct Values (count) |
|--------|----------------|
| state | GA (105) |
| type_of_ownership | PROPRIETARY (87), NON-PROFIT (15), - (2), GOVERNMENT OPERATED (1) |
| offers_nursing_care_services | Yes (102), - (2), No (1) |
| offers_physical_therapy_services | Yes (100), No (3), - (2) |
| offers_occupational_therapy_services | Yes (94), No (9), - (2) |
| offers_speech_pathology_services | Yes (93), No (10), - (2) |
| offers_medical_social_services | Yes (89), No (14), - (2) |
| offers_home_health_aide_services | Yes (85), No (18), - (2) |
| dtc_performance_categorization | Better Than National Rate (68), Same As National Rate (24), Worse Than National Rate (6), - (5), Not Available (2) |
| ppr_performance_categorization | Same As National Rate (96), - (6), Not Available (2), Worse Than National Rate (1) |
| pph_performance_categorization | Same As National Rate (78), Worse Than National Rate (10), Better Than National Rate (9), - (6), Not Available (2) |
| footnote_for_* (all 17 footnote columns) | "-" (no footnote; 97–98 rows), "The number of patient episodes for this measure is too small to report." (1–6), "This measure currently does not have data or provider has been certified/recertified for less than 6 months." (1–7) |

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| every rating, percent, rate, numerator, denominator and spending column | "-" (5–8 rows each; the footnote column says why: too few episodes, or no data / certified under 6 months) |
| numerators, denominators, episode counts | thousands separators ("3,948") — not markers; strip commas before casting |

## ETL Considerations

- Strip thousands commas before casting counts; "-" → NULL with `null_meaning` taken from the footnote column (too few episodes vs. no data / new agency). Keep the footnote as a categorical (or map to a `null_reason`), never as a metric.
- Datastore column names differ from the CSV headers and carry hash suffixes; map by the `schema` descriptions. A future release can rename or add columns: require the expected columns explicitly.
- No county: the agency's county comes from the `health_facilities` dimension (CCN → POS `FIPS_CNTY_CD`; home health agencies are in the iQIES POS file, see `provider_of_services`). ZIP alone is not a county key.
- Home health agencies serve patients across counties; measures are for the agency's patients, not residents of its county.
- Snapshot only: the current release replaces the last one; history (2019+) is in the Care Compare annual archives for the "home health" theme (not pulled here; the hospital archives are in `hospital_care_compare`). Each measure has its own reporting window (dataset `c886-nwpj`).
- Facility phone numbers are business numbers (not decision-9 personal data); keep out of gold anyway (dimension attribute at most).
- Facility grain needs the deferred `health_facilities` dimension (docs D1).

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| record_number | not_in_gold | — | API row id |
| state | not_in_gold | — | constant GA |
| cms_certification_number_ccn | fact_key | ccn | FK to the future `health_facilities` dimension |
| provider_name, address, citytown, zip_code, telephone_number | dimension_attribute | — | facility dimension |
| type_of_ownership, offers_* (6), certification_date | dimension_attribute | — | facility dimension (ownership also in POS) |
| quality_of_patient_care_star_rating | fact_metric | star_rating | rating 1–5 (family 1) |
| measure names (from the 13 numerator/denominator/percent groups) | fact_categorical | measure | long form (family 2) |
| numerator_for_* / denominator_for_* | fact_metric | num_patients_meeting / num_patients_eligible | count, `metric_component` numerator/denominator |
| {measure percent} | fact_metric | pct_meeting | proportion (÷100), key metric of family 2 |
| footnote_for_* / footnote_* | fact_categorical | footnote / null_reason | or `null_meaning` |
| dtc_/ppr_/pph_* | fact_metric | observed_rate, risk_standardized_rate, _lower/_upper, num_*, performance_category | family 3 (separate topic) |
| how_much_medicare_spends_…, no_of_episodes_… | fact_metric | medicare_spending_ratio, num_episodes | family 4 |
