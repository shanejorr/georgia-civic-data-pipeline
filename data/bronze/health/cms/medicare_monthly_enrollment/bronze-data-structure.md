# medicare_monthly_enrollment — Bronze Data Structure

Shared bronze directory (`docs/health-data-sources.md`, "Shared sources"): feeds `health/cms/medicare_enrollment` and `health/cms/medicare_dual_eligibles` (C3), and possibly a Part D topic (see Measure-Family Assessment). Tracked as `approved: false, retired: true`.

## Overview

- Topic: medicare_monthly_enrollment
- Source: cms (Centers for Medicare & Medicaid Services, Medicare Monthly Enrollment, data.cms.gov)
- Files: 10 files — 6 county API pages (`enrollment_county_p001.json` … `p006.json`, 28,160 rows), 1 state API page (`enrollment_state_p001.json`, 176 rows), `dataset_meta.json` (the dataset's data-viewer metadata for the release), and CMS's data dictionary and methodology PDFs. Total 44 MB. Coverage: January 2013 – July 2026 (release `Medicare Monthly Enrollment Data_July 2026.csv`).
- Unreadable files: none
- Year representation: `YEAR` column ("2013" … "2026", string) and `MONTH` column (full month name "January" … "December", or "Year" for the annual row). Each year 2013–2025 has 12 monthly rows plus one "Year" row per geography; 2026 has January–July only, no "Year" row.
- Filename-to-data year offset: no year in the file names (page files are just the API pages of one release).
- Detail levels: state (`BENE_GEO_LVL` = State, `BENE_FIPS_CD` = "13", `BENE_COUNTY_DESC` = "Total") and county (`BENE_GEO_LVL` = County, `BENE_FIPS_CD` = 5-digit county FIPS; 160 codes = the 159 counties plus `13999` "Unknown").
- Percentage scale: no percentages; every metric is a beneficiary count.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/cms/download.py`):

- **Source URL**: https://data.cms.gov/data-api/v1/dataset/d7fabe1e-d19b-4333-9eff-e80e0643f2fd/data?filter[BENE_STATE_ABRVTN]=GA&filter[BENE_GEO_LVL]=County&size=5000&offset={0,5000,...} (county pages) and the same with `filter[BENE_GEO_LVL]=State` (state page); metadata https://data.cms.gov/data-api/v1/dataset/d7fabe1e-d19b-4333-9eff-e80e0643f2fd/data-viewer?size=0; dictionary https://data.cms.gov/sites/default/files/2025-12/Medicare%20Monthly%20Enrollment%20Data%20Dictionary.pdf; methodology https://data.cms.gov/sites/default/files/2024-06/b7a86e30-1e72-49aa-bf0f-68d6f1206467/MME_RY24_Methodology_20240627_508.pdf. Landing page https://data.cms.gov/summary-statistics-on-beneficiary-enrollment/medicare-and-medicaid-reports/medicare-monthly-enrollment
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, data.cms.gov data API with a Georgia filter; each page saved byte for byte as served. Release `Medicare Monthly Enrollment Data_July 2026.csv` (CSV modified 2026-10-07 12:01 UTC); row count checked against the API's `/data/stats` (`found_rows` 28,160 county, 176 state) and (YEAR, MONTH, FIPS) keys checked unique across pages.

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| MME_RY24_Methodology_20240627_508.pdf | 392cb32c748add97ebbf412eed0593a54cefa2adbf4ed04baf8fbb67c5571a2e |
| Medicare Monthly Enrollment Data Dictionary.pdf | e7f3f3f6f98c2c0f0b2bd74a20021d24f3e71900c71a9ba8c70348c21bc7e83c |
| dataset_meta.json | aedb5546e821232b7881deae4c31bd73579797b7f7172d36d66e2e017488bb12 |
| enrollment_county_p001.json | a4bd5f503d0c033aaf3b5f92ccec96eaeeeb555b17438a9b18a028eecbba33e7 |
| enrollment_county_p002.json | e9bcf5bc59127356163ba61b6925f8f63a57354011cbf3c4819cc1d1acdfe861 |
| enrollment_county_p003.json | 8664b4f0eeebafd0f208d3a4740fc94d33a97401c36675093de4d2941c5d80da |
| enrollment_county_p004.json | 198bc9e59a1cdfb1ce97eb31740d1f70f4d8b5640ef984ff9845ed57fdd29fd2 |
| enrollment_county_p005.json | 1b3c3a586c5d8e4a6bf7b2a588f8ab30eea4800b6ed2cead7dc00844611a82be |
| enrollment_county_p006.json | 8e4015c25f11f44e8cb4600984d2790a4b9a8d7d175288ae924f59dc05f283ff |
| enrollment_state_p001.json | 26bf8a3d7cdc8e49bf020b34b452a751ffe3cf08a689785efce6398df0547f73 |

## Excel Sheet Structure

Not applicable (JSON pages; no Excel files). File layout:

- Each `enrollment_*_p???.json` is a JSON array of row objects (5,000 per full page; county p006 has 3,160). Every value is a JSON string. All rows have the same 60 keys in the same order. Concatenate the county pages in order for the county table.
- `dataset_meta.json` is `{"meta": {...}, "data": [], "links": {...}}`; `meta` holds `headers` (60 column names), `data_file_name`, `data_file_url`, and `data_file_meta_data` (`csvColumnTypes`: TEXT for the 7 identifier columns, NUMERIC for the 53 counts; CSV size, modified time, SHA-1). Not data.
- The two PDFs are documentation (column definitions; methodology: annual counts are person-years, suppression rule).

## Summary

Monthly counts of Medicare beneficiaries living in each Georgia county: total, Original Medicare (fee-for-service) vs Medicare Advantage and other health plans, aged vs disabled (with/without ESRD), sex, race/ethnicity, age band, Medicare-Medicaid dual eligibility (full/partial and the Medicare Savings Program groups QMB, SLMB, QDWI/QI), Part A / Part B enrollment by delivery system, and Part D enrollment (stand-alone PDP vs MA-PD) with the low-income subsidy (LIS) categories. The headline derived measure is the Medicare Advantage share (`MA_AND_OTH_BENES / TOT_BENES`).

Annual rows ("Year") are person-years: total months enrolled divided by 12 (methodology PDF), which is average monthly enrollment, not December's count; a beneficiary's partial year can count in more than one category. Every annual row equals the mean of its year's 12 monthly rows within 0.5 (CMS rounds to whole numbers) wherever all 13 values are published, checked by both transforms on every run (corrected 2026-10-28: this paragraph said annual rows were "not December or average-of-month figures exactly").

## Measure-Family Assessment

- **Families found**: 3
- **Verdict**: SPLIT REQUIRED into 2 topics (the doc's) plus an optional third

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Medicare enrollment in the month, by delivery system | TOT_BENES, ORGNL_MDCR_BENES, MA_AND_OTH_BENES; entitlement (AGED_*, DSBLD_*), sex, race, age band counts (demographic partitions of TOT_BENES); Part A/B variants (A_B_*, A_*, B_*) | pct_medicare_advantage (MA_AND_OTH_BENES / TOT_BENES), with num_beneficiaries_ma (numerator) and num_beneficiaries (denominator) | `health/cms/medicare_enrollment` |
| 2 | Medicare-Medicaid dual eligibility in the month | DUAL_TOT_BENES, FULL_DUAL_TOT_BENES, PART_DUAL_TOT_BENES, NODUAL_TOT_BENES, QMB_ONLY, QMB_PLUS, SLMB_ONLY, SLMB_PLUS, QDWI_QI, OTHR_FULL_DUAL_MDCD (subset hierarchy: the six program groups sum to DUAL_TOT; full + partial = DUAL_TOT; DUAL + NODUAL = TOT) | pct_dual_eligible (DUAL_TOT_BENES / TOT_BENES) | `health/cms/medicare_dual_eligibles` |
| 3 | Part D (prescription drug) enrollment and low-income subsidy | PRSCRPTN_DRUG_TOT, _PDP, _MAPD (PDP + MAPD = TOT), the four LIS groups (sum to Part D total) | pct_part_d_lis or Part D count | optional `health/cms/medicare_part_d_enrollment` (not in the doc; propose or leave out) |

Reasoning: all three count beneficiaries in a month, but the headline measures differ (MA share vs dual share vs Part D/LIS); choosing one key metric across them is arbitrary (§2a key-metric test), and the doc already splits 1 and 2. The demographic counts (sex, race, age, entitlement) are partitions of TOT_BENES only: CMS does not cross them with MA/Original Medicare, so in family 1 the MA share exists only on the all-beneficiaries row and demographic rows carry only `num_beneficiaries` (coverage-test note for `/transform-topic`: either a `demographic` FK with the MA columns null on non-`all` rows, or leave the demographic counts out). Part A/B variants (A_B_*, A_*, B_*) are same-event variants of family 1 and can be left out of gold. Each topic runs its own pipeline against this shared bronze; sibling reports must cross-reference.

## Eras

### Era 1: January 2013 – July 2026 (one schema)

| Column | Description |
|--------|-------------|
| YEAR | Calendar year, string |
| MONTH | "January" … "December", or "Year" (annual person-year row) |
| BENE_GEO_LVL | "County" or "State" |
| BENE_STATE_ABRVTN | "GA" |
| BENE_STATE_DESC | "Georgia" |
| BENE_COUNTY_DESC | County name ("Appling County"), "Unknown" (code 13999), or "Total" on state rows |
| BENE_FIPS_CD | 5-digit county FIPS (county rows) or "13" (state rows) |
| TOT_BENES | All Medicare beneficiaries |
| ORGNL_MDCR_BENES / MA_AND_OTH_BENES | Original Medicare / Medicare Advantage and other health plans |
| AGED_TOT_BENES, AGED_ESRD_BENES, AGED_NO_ESRD_BENES | Aged, with / without ESRD |
| DSBLD_TOT_BENES, DSBLD_ESRD_AND_ESRD_ONLY_BENES, DSBLD_NO_ESRD_BENES | Disabled (incl. ESRD-only), with / without ESRD |
| MALE_TOT_BENES, FEMALE_TOT_BENES | Sex |
| WHITE_TOT_BENES, BLACK_TOT_BENES, API_TOT_BENES, HSPNC_TOT_BENES, NATIND_TOT_BENES, OTHR_TOT_BENES | Non-Hispanic White, non-Hispanic Black, Asian/Pacific Islander, Hispanic, American Indian/Alaska Native, race not elsewhere classified |
| AGE_LT_25_BENES … AGE_GT_94_BENES | 10 age bands: <25, 25–44, 45–64, 65–69, 70–74, 75–79, 80–84, 85–89, 90–94, >94 |
| DUAL_TOT_BENES, FULL_DUAL_TOT_BENES, PART_DUAL_TOT_BENES, NODUAL_TOT_BENES | Dual eligibles (full / partial) and Medicare-only |
| QMB_ONLY_BENES, QMB_PLUS_BENES, SLMB_ONLY_BENES, SLMB_PLUS_BENES, QDWI_QI_BENES, OTHR_FULL_DUAL_MDCD_BENES | Medicare Savings Program / Medicaid groups of dual eligibles |
| A_B_TOT_BENES, A_B_ORGNL_MDCR_BENES, A_B_MA_AND_OTH_BENES | Part A and B, by delivery system |
| A_TOT_BENES, A_ORGNL_MDCR_BENES, A_MA_AND_OTH_BENES | Part A |
| B_TOT_BENES, B_ORGNL_MDCR_BENES, B_MA_AND_OTH_BENES | Part B |
| PRSCRPTN_DRUG_TOT_BENES, PRSCRPTN_DRUG_PDP_BENES, PRSCRPTN_DRUG_MAPD_BENES | Part D, stand-alone PDP, MA-PD |
| PRSCRPTN_DRUG_DEEMED_ELIGIBLE_FULL_LIS_BENES, PRSCRPTN_DRUG_FULL_LIS_BENES, PRSCRPTN_DRUG_PARTIAL_LIS_BENES, PRSCRPTN_DRUG_NO_LIS_BENES | Part D low-income subsidy groups |

#### Sample Data

```
YEAR  MONTH     BENE_GEO_LVL  BENE_COUNTY_DESC  BENE_FIPS_CD  TOT_BENES  ORGNL_MDCR_BENES  MA_AND_OTH_BENES  AGED_TOT_BENES  AGED_ESRD_BENES
2023  December  County        Taylor County     13269         1906       713               1193              1550            14
2023  January   County        Irwin County      13155         1969       851               1118              1657            *
2014  April     County        Mitchell County   13205         4198       2966              1232              3266            42
2023  January   County        Evans County      13109         2255       946               1309              1899            14
```

State rows, 2026: January 2,022,102 total (900,288 Original, 1,121,814 MA) … July 2,033,942 (891,701 / 1,142,241).

#### Statistics

County rows, numeric after casting (`*` → null), first 12 metric columns:

```
statistic   TOT_BENES  ORGNL_MDCR  MA_AND_OTH  AGED_TOT  AGED_ESRD  AGED_NO_ESRD  DSBLD_TOT  DSBLD_ESRD  DSBLD_NO_ESRD  MALE    FEMALE  WHITE
count       27984      27984       27984       27984     24371      24371         27984      24135       24135          27984   27984   27984
null_count  176        176         176         176       3789       3789          176        4025        4025           176     176     176
mean        10857      6200        4657        9184      77         10289         1673       87          1805           4839    6018    7184
min         435        169         66          345       0          456           61         0          85             199     233     191
median      5102       2873        1970        4151      33         4728          848        33          924            2320    2770    3628
max         164581     79306       88826       149782    1364       148618        20009      1302        18721          71758   92823   80770
```

Identities (monthly rows): race bands, age bands and aged+disabled each sum exactly to TOT_BENES; the six dual program groups sum to DUAL_TOT_BENES; PDP + MAPD = Part D total; the four LIS groups sum to the Part D total. On annual (person-year) rows the sums differ by ±1 (rounding). TOT = Original + MA differs by at most 1 on 506 county rows (rounding/countersuppression). State minus the sum of the 159 counties (Unknown is fully suppressed, so excluded) is 0–3 for monthly rows and -1 to -13 on annual rows.

#### Null Counts

No JSON nulls: every value is a string. Suppressed cells are `*` (see below).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| YEAR | 2013 … 2025: 2,080 county rows each (160 × 13); 2026: 1,120 (160 × 7). State: 13 per year, 7 in 2026 |
| MONTH | January … July: 2,240 county rows each; August … December: 2,080 each; Year: 2,080 |
| BENE_GEO_LVL | County (county pages), State (state page) |
| BENE_STATE_ABRVTN / BENE_STATE_DESC | GA / Georgia |
| BENE_COUNTY_DESC | 159 "<Name> County" values + "Unknown"; "Total" on state rows |
| BENE_FIPS_CD | 159 county FIPS + 13999 (Unknown); "13" on state rows |

#### Suppression Markers

`*` = suppressed (counts of 1–10) or counter-suppressed (methodology PDF). 128,290 of 1,492,480 county metric cells. State rows: none.

| Column | `*` count (county rows) |
|--------|-------------------|
| TOT_BENES, ORGNL_MDCR_BENES, MA_AND_OTH_BENES and most total columns | 176 (= every row of the Unknown county 13999, which is fully suppressed) |
| AGED_ESRD_BENES / AGED_NO_ESRD_BENES | 3,789 |
| DSBLD_ESRD_AND_ESRD_ONLY_BENES / DSBLD_NO_ESRD_BENES | 4,025 |
| BLACK_TOT_BENES | 377 |
| API_TOT_BENES | 9,732 |
| HSPNC_TOT_BENES | 4,600 |
| NATIND_TOT_BENES | 16,838 |
| OTHR_TOT_BENES | 16,705 |
| AGE_LT_25_BENES / AGE_25_TO_44_BENES | 16,491 / 16,502 |
| AGE_45_TO_64_BENES / AGE_85_TO_89_BENES | 187 / 179 |
| AGE_90_TO_94_BENES / AGE_GT_94_BENES | 3,359 / 3,358 |
| QMB_PLUS_BENES / SLMB_PLUS_BENES | 7,187 / 7,065 |
| SLMB_ONLY_BENES, QDWI_QI_BENES | 208 each |
| OTHR_FULL_DUAL_MDCD_BENES | 298 |
| PRSCRPTN_DRUG_FULL_LIS_BENES / PARTIAL_LIS | 1,956 each |

Asian / Pacific Islander check: the race set has a single combined `API_TOT_BENES` (Asian or Pacific Islander) and no separate Pacific Islander bucket; race bands sum exactly to the total. Map it to `asian_pacific_islander`, never `asian`. Race groups are mutually exclusive (non-Hispanic White, non-Hispanic Black, Hispanic of any race, …), so Hispanic sits in the race set as an exclusive bucket.

## ETL Considerations

- **Read the pages as JSON strings**; cast counts with `strict=False` (`*` → null). Concatenate pages; the (YEAR, MONTH, BENE_FIPS_CD) key is unique.
- **Month**: map month names to `"01"`–`"12"`; the "Year" row is a person-year annual figure, a different statistic from any month: either a separate categorical value (e.g. `month = "annual"` / a `period_type`) or leave it out and let users pick a month. Do not label it December.
- **Partial current year**: 2026 has January–July and no annual row; the next release adds August.
- **Unknown county 13999** (all values suppressed): not a county; drop or keep as an unknown-geography row outside the counties FK.
- **State rows**: `BENE_FIPS_CD` "13" with `BENE_COUNTY_DESC` "Total"; geography-null state rows in gold.
- **Suppression with countersuppression**: `zero_is_real=True` is fine (zeros are real; suppressed values are `*`), but sums of counties will not reproduce state totals where cells are suppressed. Small-county demographic cells (AI/AN, other race, under-45) are mostly suppressed.
- **Rounding**: identities hold to ±1; derived shares should be computed from the published counts.
- **Release replacement**: dataset `d7fabe1e…` is a "latest" pointer; each monthly release restates the full history. Re-pull with `--force` to refresh; earlier months can be revised.
- County FIPS strings are zero-padded 5-digit; county names carry " County".

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| YEAR | fact_key | year | int |
| MONTH | fact_categorical | month | "01"–"12" (+ an annual value or drop "Year") |
| BENE_FIPS_CD | fact_key | county_fips | NULL on state rows; drop 13999 |
| BENE_GEO_LVL | not_in_gold | — | Detail level |
| BENE_STATE_ABRVTN, BENE_STATE_DESC, BENE_COUNTY_DESC | dimension_attribute / not_in_gold | — | Labels |
| TOT_BENES | fact_metric | num_beneficiaries | count; denominator (topics 1–3) |
| MA_AND_OTH_BENES | fact_metric | num_beneficiaries_ma | numerator of MA share (topic 1) |
| ORGNL_MDCR_BENES | fact_metric | num_beneficiaries_original_medicare | topic 1 |
| (derived) | fact_metric | pct_medicare_advantage | key metric topic 1, proportion |
| AGED_*, DSBLD_*, MALE/FEMALE, race, age band counts | fact_metric via `demographic` FK, or not_in_gold | num_beneficiaries | Partitions of TOT only (no MA split) |
| DUAL_TOT_BENES | fact_metric | num_dual_eligible | numerator topic 2 |
| FULL_DUAL_TOT_BENES, PART_DUAL_TOT_BENES | fact_metric | num_full_dual, num_partial_dual | subset hierarchy topic 2 |
| QMB_*, SLMB_*, QDWI_QI_BENES, OTHR_FULL_DUAL_MDCD_BENES | fact_metric or fact_categorical | dual_program groups | topic 2 (as a categorical `dual_group` with a count is cleaner) |
| NODUAL_TOT_BENES | not_in_gold | — | = TOT − DUAL |
| (derived) | fact_metric | pct_dual_eligible | key metric topic 2 |
| PRSCRPTN_DRUG_* | fact_metric | Part D counts | optional topic 3, else not_in_gold |
| A_B_*, A_*, B_* | not_in_gold | — | Part A/B variants of family 1 |
