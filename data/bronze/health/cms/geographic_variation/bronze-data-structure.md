# geographic_variation — Bronze Data Structure

Shared bronze directory (`docs/health-data-sources.md`, "Shared sources"): feeds C4's four topics, `health/cms/medicare_spending_per_capita`, `health/cms/medicare_service_utilization`, `health/cms/medicare_readmissions` and `health/cms/medicare_er_visits`. Tracked as `approved: false, retired: true`.

> **Corrected 2026-10-28** (prose only; files and checksums unchanged). The PQI columns are not `NA` everywhere: they are `NA` on every county row, but Georgia's state rows carry 482 numeric PQI cells (2 `*`, 242 `NA`). On the "All" rows every PQI column is published; on the "<65" and ">=65" rows the age bands outside the row's age group are `NA`. The Population-Based Payment columns are `NA` on the state rows for 2014–2016 only, published 2017–2024, as on the county rows. The lines marked "(corrected 2026-10-28)" below changed.

## Overview

- Topic: geographic_variation
- Source: cms (Centers for Medicare & Medicaid Services, Medicare Geographic Variation - by National, State & County, data.cms.gov)
- Files: 5 files — `gv_county_ga.json` (Georgia county rows, 1,760 rows, 14.1 MB), `gv_state_ga.json` (Georgia state rows, 33 rows), `dataset_meta.json` (data-viewer metadata for the release), the CMS data dictionary PDF and the methods paper PDF. Coverage 2014–2024 (release `2014-2024 Original Medicare Geographic Variation Public Use File.csv`, published 2026-05-15).
- Unreadable files: none
- Year representation: `YEAR` column ("2014" … "2024", string), calendar year of service.
- Filename-to-data year offset: no year in the data file names.
- Detail levels: state (`BENE_GEO_LVL` = State, `BENE_GEO_DESC` = "GA", `BENE_GEO_CD` = "13") and county (`BENE_GEO_LVL` = County, `BENE_GEO_DESC` "GA-Appling", `BENE_GEO_CD` 5-digit county FIPS; 160 per year = 159 counties + "GA-UNKNOWN" `13000`). Age level `BENE_AGE_LVL`: county rows "All" only; state rows "All", "<65", ">=65".
- Percentage scale: 0–1 for every share column (`MA_PRTCPTN_RATE` max 0.7558, `BENE_FEML_PCT`, `BENE_DUAL_PCT`, `*_PCT` service shares, `ACUTE_HOSP_READMSN_PCT` max 0.4167). Per-1,000 and per-100,000 rates and dollar amounts otherwise.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/cms/download.py`):

- **Source URL**: https://data.cms.gov/data-api/v1/dataset/6219697b-8f6c-4164-bed4-cd9317c58ebc/data?filter[a][condition][path]=BENE_GEO_LVL&filter[a][condition][operator]==&filter[a][condition][value]=County&filter[b][condition][path]=BENE_GEO_DESC&filter[b][condition][operator]=STARTS_WITH&filter[b][condition][value]=GA-&size=5000 (county) and …/data?filter[BENE_GEO_LVL]=State&filter[BENE_GEO_DESC]=GA&size=5000 (state); metadata …/data-viewer?size=0; dictionary https://data.cms.gov/sites/default/files/2026-05/267755af-8e26-4bcd-a3ea-fef41c96b7fc/2014-2024%20Original%20Medicare%20Geographic%20Variation%20Data%20Dictionary.pdf; methods https://data.cms.gov/sites/default/files/2026-05/Original%20Medicare%20Geographic%20Variation%20Public%20Use%20File%20Methods%20Paper.pdf. Landing page https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, data.cms.gov data API with a Georgia filter; each response saved byte for byte. Row counts checked against `/data/stats` (1,760 county, 33 state).

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| 2014-2024 Original Medicare Geographic Variation Data Dictionary.pdf | 75a8d4bef07d1900a50732c78a2aec688ba3ca132dad1dc6cab1a9243d55109f |
| Original Medicare Geographic Variation Public Use File Methods Paper.pdf | e7c6ca8a3cb4cd761f44ee5d5e4ee78a379479a73cd93f69fb116c860a9944ca |
| dataset_meta.json | bb3b1a003ad4c21f0788d7db50a2ba78f28b7872c2150552dfd21b17a341306e |
| gv_county_ga.json | 533cdbc2bbc869d0cc3a9a13ae947edc41a1a5f35797ebe4f4f3217693441a26 |
| gv_state_ga.json | 5ed07d89974db769f8e1e6a16c93dfe05a3abda8c0a14af788fd9a28541c1fcf |

## Excel Sheet Structure

Not applicable (JSON). `gv_county_ga.json` and `gv_state_ga.json` are JSON arrays of row objects, every value a string, identical 246 keys in the same order. `dataset_meta.json` holds `meta.headers` and column types; the PDFs are documentation (dictionary: suppression rule "count of beneficiaries or users less than 11 → `*`"; Population-Based Payment reduction columns only for 2017–2024).

## Summary

Original Medicare (fee-for-service) use and spending per county per year: enrollment context (total, Original Medicare and MA beneficiaries, MA participation rate, average age, sex/race shares, dual share); total and per-capita actual and standardized (price-adjusted) Medicare payment; for 19 service categories (inpatient, outpatient, ambulatory surgery, SNF, inpatient rehab, long-term care hospital, home health, hospice, E&M, procedures, tests, imaging, DME, outpatient dialysis, FQHC/RHC, ambulance, Part B drugs/treatments, …) the actual and standardized payment (total, share of total, per capita, per user), the users and share of beneficiaries using it, and events/visits/stays/days per 1,000 beneficiaries; all-cause 30-day readmissions; ER visits per 1,000; and 22 PQI preventable-admission rates (all `NA` at county level; published on Georgia's state rows, corrected 2026-10-28).

## Measure-Family Assessment

- **Families found**: 5 (4 in the doc + enrollment context)
- **Verdict**: SPLIT REQUIRED into 4 topics (the doc's), with the enrollment/demographic block as context columns or left out

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Medicare payment for Original Medicare beneficiaries' care in the year | TOT_MDCR_PYMT_AMT, TOT_MDCR_STDZD_PYMT_AMT, TOT_MDCR_PYMT_PC, TOT_MDCR_STDZD_PYMT_PC (+ per-service `*_MDCR_PYMT_*` / `*_MDCR_STDZD_PYMT_*` amount, share, per capita, per user, as a `service` categorical), TOT_PBPMT_RDCTN_* | tot_mdcr_stdzd_pymt_pc (standardized per-capita spending) | `health/cms/medicare_spending_per_capita` |
| 2 | Use of each service type (users and volume) | BENES_<svc>_CNT, BENES_<svc>_PCT, <svc>_CVRD_STAYS / DAYS / EVNTS / VISITS / EPISODES_PER_1000_BENES | share of beneficiaries using the service, or events per 1,000, by `service` | `health/cms/medicare_service_utilization` |
| 3 | 30-day hospital readmission | ACUTE_HOSP_READMSN_CNT, ACUTE_HOSP_READMSN_PCT | acute_hosp_readmsn_pct | `health/cms/medicare_readmissions` |
| 4 | Emergency room visits | BENES_ER_VISITS_CNT, BENES_ER_VISITS_PCT, ER_VISITS_PER_1000_BENES | er_visits_per_1000_benes | `health/cms/medicare_er_visits` |
| 5 | Enrollment and beneficiary mix (context) | BENES_TOTAL_CNT, BENES_WTH_PTAPTB_CNT, BENES_OM_CNT, BENES_MA_CNT, MA_PRTCPTN_RATE, BENE_AVG_AGE, BENE_FEML_PCT, BENE_MALE_PCT, BENE_RACE_*_PCT, BENE_DUAL_PCT | — | Not a topic: `BENES_OM_CNT` is the denominator of every per-capita / per-1,000 figure (metric_component denominator in topics 1, 2 and 4); MA participation is better served by C3's `medicare_enrollment` |

Also: PQI03–PQI16 (22 columns) are `NA` on every county row but published on Georgia's state rows (482 numeric cells; corrected 2026-10-28): preventable admissions, a separate event family from the four topics, state-only; no topic planned. Payment and use for a service measure different events (dollars vs counts), and readmissions and ER visits are distinct events with their own headline rates (§2a key-metric test), matching the doc's four-way split. Within topics 1 and 2, model the 19 service categories as a `service` grain categorical rather than ~150 wide columns. Each topic runs its own pipeline against this shared bronze; sibling reports must cross-reference.

## Eras

### Era 1: 2014–2024 (one schema, 246 columns)

| Column (group) | Description |
|--------|-------------|
| YEAR | Calendar year |
| BENE_GEO_LVL | "County" / "State" |
| BENE_GEO_DESC | "GA-<County>" / "GA-UNKNOWN" / "GA" |
| BENE_GEO_CD | 5-digit county FIPS / "13000" (unknown) / "13" |
| BENE_AGE_LVL | "All" (county); "All", "<65", ">=65" (state) |
| BENES_TOTAL_CNT | All Medicare beneficiaries (incl. MA) |
| BENES_WTH_PTAPTB_CNT | Beneficiaries with Part A and Part B for all entitled months |
| BENES_OM_CNT | Original Medicare beneficiaries with A and B for all entitled months (the analytic population) |
| BENES_MA_CNT, MA_PRTCPTN_RATE | MA throughout the year; MA share (0–1) |
| BENE_AVG_AGE, BENE_FEML_PCT, BENE_MALE_PCT, BENE_RACE_WHT/BLACK/HSPNC/OTHR_PCT, BENE_DUAL_PCT | Original Medicare beneficiary mix (shares 0–1) |
| TOT_MDCR_PYMT_AMT / _PC, TOT_MDCR_STDZD_PYMT_AMT / _PC | Total actual and standardized payment; per capita |
| TOT_PBPMT_RDCTN_AMT / _PCC | Population-Based Payment reduction (2017–2024 only) |
| <SVC>_MDCR_PYMT_AMT / _PCT / _PC / _PER_USER | Actual payment for the service: amount, share of total (0–1), per capita, per user |
| <SVC>_MDCR_STDZD_PYMT_AMT / _PCT / _PC / _PER_USER | Standardized payment for the service (FQHC_RHC uses `_PU` for per user) |
| BENES_<SVC>_CNT / BENES_<SVC>_PCT | Users of the service; share of OM beneficiaries using it |
| <SVC>_CVRD_STAYS_PER_1000_BENES, _CVRD_DAYS_…, _EVNTS_…, _VISITS_…, HH_EPISODES_…, HH_VISITS_… | Volume per 1,000 OM beneficiaries |
| ACUTE_HOSP_READMSN_CNT / _PCT | 30-day all-cause readmissions; rate (0–1) |
| BENES_ER_VISITS_CNT / _PCT, ER_VISITS_PER_1000_BENES | ER visits |
| PTB_OTHR_SRVCS_MDCR_PYMT_AMT, PTB_OTHR_SRVCS_MDCR_STDZD_PYMT | Other Part B services payment |
| PQI03… PQI16 (22 columns) | Preventable admission rates per 100,000 by age band (`NA` on county rows; published on Georgia's state rows, corrected 2026-10-28) |

Service prefixes (<SVC>, column counts): IP 10, OP 18 (incl. OP_DLYS dialysis), ASC 9, SNF 10, IRF 10, LTCH 10, HH 10, HOSPC 10, EM 9, PRCDRS 8 + PRCDR_EVNTS 1, TESTS 9, IMGNG 9, DME 9, FQHC_RHC 9, AMBLNC 9, TRTMNTS 9; BENES_* user columns 40.

#### Sample Data

```
YEAR  BENE_GEO_LVL  BENE_GEO_DESC  BENE_GEO_CD  BENE_AGE_LVL  BENES_TOTAL_CNT  BENES_OM_CNT  BENES_MA_CNT  MA_PRTCPTN_RATE  BENE_AVG_AGE  BENE_FEML_PCT
2017  County        GA-Coffee      13069        All           7278             4466          2152          0.3252           69            0.5401
2020  County        GA-Polk        13233        All           9268             4651          3712          0.4439           71            0.5246
2015  County        GA-Brantley    13025        All           3324             2272          784           0.2565           68            0.5075
2014  County        GA-Morgan      13211        All           4076             2525          1209          0.3238           71            0.5267
```

Georgia state 2024: All 2,035,215 beneficiaries, MA rate 0.5958, standardized per capita $12,393.08; <65 251,056 / 0.6835 / $13,091.58; >=65 1,784,159 / 0.584 / $12,321.58.

#### Statistics

County rows excluding GA-UNKNOWN (1,749 rows), numeric after casting:

```
statistic   BENES_TOTAL  BENES_OM  BENES_MA  MA_RATE  AVG_AGE  FEML_PCT  DUAL_PCT  TOT_STDZD_PC  TOT_PYMT_PC  IP_PYMT_PCT  READMSN_PCT  ER_PER_1000
count       1749         1749      1749      1749     1749     1749      1749      1749          1749         1749         1711         1749
mean        11321        5444      4491      0.436    71.0     0.534     0.207     10689         10537        0.302        0.180        678.6
min         471          137       86        0.152    67       0.466     0.040     7253          6960         0.193        0.087        315.3
median      5338         2656      1937      0.422    71       0.535     0.203     10555         10367        0.301        0.177        667.3
max         164022       65809     82336     0.756    75       0.581     0.406     29853         29068        0.645        0.417        1394.4
```

`BENES_TOTAL_CNT` never equals `BENES_OM_CNT + BENES_MA_CNT` (1,749 of 1,749 rows): the total includes beneficiaries with mixed or partial-year coverage, who are in neither full-year group.

#### Null Counts

No JSON nulls; every value is a string. Missing values are the markers below.

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| YEAR | 2014 … 2024: 160 county rows and 3 state rows each |
| BENE_GEO_LVL | County 1,760; State 33 |
| BENE_AGE_LVL | All 1,760 (county); All 11, <65 11, >=65 11 (state) |
| BENE_GEO_DESC / BENE_GEO_CD | 159 "GA-<County>" / county FIPS + GA-UNKNOWN / 13000; state "GA" / "13" |

#### Suppression Markers

| Column(s) | Non-Numeric Values |
|--------|-------------------|
| 217 metric columns | `*` (suppressed: fewer than 11 beneficiaries or users). 29,059 county cells in all; the most-suppressed are the 12 LTCH columns (1,178 of 1,760 rows each), then the race shares (636 rows each) |
| PQI03–PQI16 (22 columns) | `NA` on every county row (not produced). State rows (corrected 2026-10-28): 482 numeric, 242 `NA` (on the "<65" / ">=65" rows, the age bands outside the row's age group), 2 `*` |
| TOT_PBPMT_RDCTN_AMT, TOT_PBPMT_RDCTN_PCC | `NA` 480 (2014–2016 county rows, before PBP existed), `*` 8; state rows `NA` 2014–2016, published 2017–2024 (corrected 2026-10-28) |
| PQI15_ASTHMA_AGE_LT_40 (state) | `NA` on the ">=65" rows; `*` on the 2021 "All" and "<65" rows |
| GA-UNKNOWN rows | `*` on 217 columns and `NA` on 24: fully suppressed |

## ETL Considerations

- **Read as strings**; cast with `strict=False` (`*`, `NA` → null). Record `*` (suppressed) and `NA` (not produced) separately in `null_meaning`.
- **Drop GA-UNKNOWN (13000)**, fully suppressed and not a county.
- **State rows**: `BENE_AGE_LVL = All` is the county-comparable state row; the <65 / >=65 state rows have no county equivalent. All four topics keep them as Georgia-only `age_bracket` rows (decision 9, Shane 2026-10-29); they add up to `All`.
- **Denominators**: per-capita and per-1,000 figures use Original Medicare beneficiaries (`BENES_OM_CNT`), not the total. With Georgia MA shares up to 76%, county figures describe a fee-for-service minority; carry `MA_PRTCPTN_RATE` into limitations.
- **Standardized vs actual**: two same-event variants of payment; standardized is the comparable one across counties (key metric), actual stays as a variant.
- **Shares are 0–1** (`*_PCT`), already proportions.
- **Wide to long**: service-specific columns have a regular pattern; pivot into `service` × measure. Exceptions: `FQHC_RHC_MDCR_STDZD_PYMT_PU` (not `_PER_USER`), `PRCDRS_` vs `PRCDR_EVNTS`, `OP_DLYS_` (dialysis within OP), `PTB_OTHR_SRVCS_` (two payment columns only), and the volume column name varies (STAYS/DAYS/EVNTS/VISITS/EPISODES).
- **PBP reduction** columns exist only 2017–2024.
- **Release**: the data API serves the current release (2014–2024); a new release (2025 data, likely spring 2027) may restate earlier years. Re-pull with `--force`.
- County key `BENE_GEO_CD` is already the 5-digit county FIPS.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| YEAR | fact_key | year | |
| BENE_GEO_CD | fact_key | county_fips | NULL on state rows; drop 13000 |
| BENE_GEO_LVL, BENE_GEO_DESC | not_in_gold | — | Detail level / label |
| BENE_AGE_LVL | fact_categorical | age_bracket | `all` (county and state), `under_65` / `65_plus` on Georgia's rows only; kept in all four topics (decision 9, Shane 2026-10-29) |
| TOT_MDCR_STDZD_PYMT_PC | fact_metric | stdzd_payment_per_capita | key metric, topic 1, currency |
| TOT_MDCR_PYMT_PC, TOT_MDCR_PYMT_AMT, TOT_MDCR_STDZD_PYMT_AMT | fact_metric | payment variants | topic 1 |
| <SVC>_MDCR_(STDZD_)PYMT_* | fact_metric × fact_categorical `service` | payment by service | topic 1 (long format) |
| BENES_<SVC>_CNT / _PCT, <SVC>_*_PER_1000_BENES | fact_metric × `service` | users, pct_using, events_per_1000 | topic 2 |
| ACUTE_HOSP_READMSN_PCT / _CNT | fact_metric | readmission_rate / num_readmissions | topic 3 |
| ER_VISITS_PER_1000_BENES, BENES_ER_VISITS_CNT / _PCT | fact_metric | er_visits_per_1000 etc. | topic 4 (BENES_ER_VISITS_CNT is a visit count per the dictionary) |
| BENES_OM_CNT | fact_metric | num_om_beneficiaries | denominator (metric_component) in topics 1, 2, 4 |
| BENES_TOTAL_CNT, BENES_WTH_PTAPTB_CNT, BENES_MA_CNT, MA_PRTCPTN_RATE | not_in_gold or context fact_metric | — | Enrollment context (C3 covers MA share) |
| BENE_AVG_AGE, BENE_*_PCT (sex, race, dual) | not_in_gold | — | Beneficiary mix of the OM population |
| TOT_PBPMT_RDCTN_AMT / _PCC, PTB_OTHR_SRVCS_* | not_in_gold (or topic 1 variants) | — | 2017+ only / residual |
| PQI03… PQI16 | not_in_gold | — | All NA at county level; state rows published (corrected 2026-10-28), a separate family |
