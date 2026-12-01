# food_access_sram — Bronze Data Structure

## Overview

- Topic: food_access_sram (shared bronze; tracked `approved: false, retired: true`). Feeds `health/usda/food_access` and `health/usda/low_income_low_access_tracts` (docs/health-data-sources.md G3).
- Source: usda (USDA Economic Research Service, Food Access Research Atlas, 2025 SNAP-authorized Retailer Access Map, SRAM)
- Files: 2 files. `2025-sram-fara-data.zip` (18.9 MB, kept zipped as served; 7 members dated 2026-07-23, 82 MB uncompressed) and `sram_reference_guide_2026-10-24.html` (249 KB, dated snapshot of the SRAM Reference Guide page). One release (2025); a single era.
- Zip members:
  - `SRAM General Tract Characteristics Data.csv` (11.5 MB; 84,119 rows x 27 columns)
  - `SRAM Straight Line Distance Data.csv` (34.0 MB; 84,119 rows x 135 columns)
  - `SRAM Driving Distance Data.csv` (36.4 MB; 84,119 rows x 135 columns)
  - `SRAM Variable Lookup General Tract Characteristics.csv` (27 fields), `SRAM Variable Lookup Straight Line Distance.csv` (135 fields), `SRAM Variable Lookup Driving Distance.csv` (135 fields): `Field, LongName, Description`
  - `SRAM Read Me.txt` (release notes; "Cells are intentionally left blank when data are unavailable or not applicable"; initial release July 2026)
- National file: 50 states + DC (51 `State` values), 84,119 2020 tracts. **Georgia: 2,791 tracts** in every one of the three data CSVs (matches the doc), 159 counties.
- Unreadable files: none, but the three **data CSVs are not UTF-8**: Latin-1/cp1252 (the only non-ASCII byte is `\xf1` in New Mexico's "Doña Ana County"; Georgia rows are pure ASCII). Lookup CSVs are UTF-8 (the General lookup has a BOM). CRLF line endings throughout.
- Year representation: none in the data. One snapshot: SNAP-authorized stores as of June 2025 (STARS), 2020 Census population/housing (POP2020, OHU2020), ACS 2020–2024 income/poverty/vehicle/SNAP fields, LandScan USA 2020 population grid. The file name's "2025" is the store-list year.
- Filename-to-data year offset: no year column; "2025" = store data as of June 2025, released July 2026.
- Detail levels: tract only (2020 tracts). No county or state rows; county figures must be summed from tracts.
- Percentage scale: 0–100 for every `*share`, `PovertyRate`, `PCTGQTRS` and `TractTribalArea` column (e.g. `SD_SRAM_lapop1share` 0–100.0; the share denominators are verified below). Flags are 0/1.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/usda/download.py`):

- **Source URL**: https://www.ers.usda.gov/media/29395/2025-snap-authorized-retailer-access-map-sram-data.zip?v=70104 (served as `2025-sram-fara-data.zip`), listed on https://www.ers.usda.gov/data-products/food-access-research-atlas/download-the-data ("Last Updated 7/27/2026"); reference guide https://www.ers.usda.gov/data-products/food-access-research-atlas/documentation/snap-authorized-retailer-access-map-reference-guide
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, saved as served (the 107 MB XLSX version of the same data was not pulled)

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| 2025-sram-fara-data.zip | 8e8ccda55aa478dd5907050249c28157d445568d242db8b5f85231b82c8afdbf |
| sram_reference_guide_2026-10-24.html | 4f068d1dfeff68ae0e69fc0057da6ebae692284ce60ca64ae0f049f573f59f4f |

## Excel Sheet Structure

Not applicable (CSVs inside a zip). Members:

| Member | Role | Notes |
|--------|------|-------|
| SRAM General Tract Characteristics Data.csv | Data | Tract attributes and denominators: POP2020, OHU2020, low-income tract flag, poverty, income, subgroup totals |
| SRAM Straight Line Distance Data.csv | Data | Every access field with prefix `SD_SRAM_` (Euclidean distance) |
| SRAM Driving Distance Data.csv | Data | The same fields with prefix `DD_SRAM_` (road-network distance); identical column list after the prefix |
| SRAM Variable Lookup *.csv (3) | Metadata | Field, LongName, Description for each data CSV |
| SRAM Read Me.txt | Metadata | Contents list, blank-cell meaning, release history |
| sram_reference_guide_2026-10-24.html (outside the zip) | Metadata | ERS page: definition and data source of every indicator (low-income tract = NMTC rule; "low income" people = family income at or below 200% of poverty; LILA thresholds ≥500 people or ≥33% beyond the distance), a summary table of the distance measures (1 table, 13 rows), and urban/rural rule (population-weighted centroid in a 2020 Urban Area) |

The transform must join the General file (denominators) to the SD or DD file on the tract id: **POP2020 is only in the General file**.

## Summary

For every 2020 census tract: how many people (and children, seniors, each race group, Hispanic people, veterans, low-income people) live more than ½, 1, 10 or 20 miles from the nearest SNAP-authorized store (any store accepting SNAP, including convenience and dollar stores), measured both straight-line and by road; how many households without a vehicle and SNAP households are that far; and USDA's tract flags: low access (LA), low-income-and-low-access (LILA, "food desert" in USDA's older usage) at ½/10, 1/10 and 1/20 miles and the vehicle variant. Georgia, straight-line 1 mile urban / 10 miles rural: 1,376,441 of 10,711,908 people (12.85%) low-access; driving distance: 28.18%.

## Measure-Family Assessment

- **Families found**: 2 (as the doc proposes), plus the LALOWI counts left out of gold
- **Verdict**: SPLIT REQUIRED into 2 topics against this shared bronze

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A resident living beyond distance X from the nearest SNAP-authorized store (people counts by threshold, method and subgroup) | `{SD,DD}_SRAM_LAPOP1_10`, `LAPOP05_10`, `LAPOP1_20`, `lapophalf`, `lapop1`, `lapop10`, `lapop20` (+ `*share`), subgroup counts `la{kids,seniors,white,black,asian,nhopi,aian,omultir,hisp,veteran}{half,1,10,20}`; denominators `POP2020` (and the `Tract*` subgroup totals, General file) | `pct_population_low_access` = `num_population_low_access` (`SD_SRAM_LAPOP1_10` / `DD_SRAM_LAPOP1_10`) / `num_population` (`POP2020`), both `metric_component` counts | `health/usda/food_access` |
| 2 | A resident living in a tract USDA flags as low-income and low-access | `{SD,DD}_SRAM_LILATracts_1And10`, `_halfAnd10`, `_1And20`, `_Vehicle` (tract flags) x `POP2020` | share of people living in a LILA tract = sum(POP2020 where flag = 1) / sum(POP2020) | `health/usda/low_income_low_access_tracts` |

- Within family 1, the distance thresholds (½/10, 1/10, 1/20 mixed urban/rural; ½, 1, 10, 20 single) are same-event variants that **nest** (verified for Georgia: `LAPOP05_10 ≥ LAPOP1_10 ≥ LAPOP1_20` and `lapophalf ≥ lapop1 ≥ lapop10 ≥ lapop20` on every tract) → a `distance_threshold` grain categorical declared `non_additive`; `distance_method` (straight_line / driving) is a second grain categorical. Subgroups are subsets of the population (subset hierarchy); the race groups are one-race-alone counts that sum exactly to POP2020 in Georgia (`TractWhite+Black+Asian+NHOPI+AIAN+OMultir` = POP2020), Hispanic is a separate ethnicity overlay (not mutually exclusive with race), kids/seniors/veterans are separate overlays.
- Housing-unit counts (`lahunv*`, `lasnap*`, denominators `OHU2020`) count households, not people: a different unit of the same event. Keep them out of the people topic or give them their own topic later; `HUNVFlag`/`LATracts_*`/`LA*` flags are tract classifications, not counts.
- Family 2 is a different measure (people in flagged tracts, not people beyond a distance) and does not use `TractLOWI` (it uses `LowIncomeTracts`, the NMTC tract rule; verified: `LILATracts_1And10 = LowIncomeTracts AND LA1and10` on all 2,791 Georgia tracts).
- **Leave out of gold:** every low-income-person count built on `TractLOWI`: `{SD,DD}_SRAM_LALOWI1_10`, `LALOWI05_10`, `LALOWI1_20`, `lalowi{half,1,10,20}` and their shares, and `TractLOWI` itself (doc decision; findings below).

## Eras

### Era 1: 2025 SRAM (single release)

#### General Tract Characteristics (27 columns)

| Column | Description |
|--------|-------------|
| CensusTract20 | 2020 tract GEOID **as an unpadded number**: 10 characters for states 01–09 (15,636 rows), 11 otherwise; Georgia always 11 ("13117130305") |
| State | State name ("Georgia") |
| County20, County24 | County name in 2020 / 2024 ("Forsyth County"); identical for all Georgia tracts |
| Urban | 1 = urban tract (population-weighted centroid in a 2020 Urban Area), 0 = rural |
| POP2020 | 2020 Census population (the key metric's denominator) |
| OHU2020 | 2020 Census occupied housing units (denominator of the housing-unit shares) |
| GroupQuartersFlag | 1 = ≥67% of the tract in group quarters; blank on zero-population tracts |
| NUMGQTRS, PCTGQTRS | Group-quarters population, count and percent (0–100) |
| LowIncomeTracts | 1 = low-income tract (NMTC rule: poverty ≥20%, or median family income ≤80% of the state or metro median) |
| PovertyRate | Percent of people below poverty (0–100), ACS 2020–24 |
| MedianFamilyIncome | Dollars, ACS 2020–24; top-coded 250001 |
| TractLOWI | "Tract low-income population, number" (suspect; see ETL Considerations) |
| TractKids, TractSeniors | People 0–17, 65+ |
| TractWhite, TractBlack, TractAsian, TractNHOPI, TractAIAN, TractOMultir | People by race (alone; "Other/Multiple race") |
| TractHispanic | Hispanic or Latino people |
| TractHUNV | Housing units without a vehicle |
| TractSNAP | Housing units receiving SNAP |
| TractVeteran | Veterans |
| TractTribalArea | Percent of the tract's area that is tribal land (0–100; 5 Georgia tracts > 0) |

#### Straight Line Distance / Driving Distance (135 columns each; `SD_SRAM_` or `DD_SRAM_` prefix)

| Column (after the prefix) | Description |
|--------|-------------|
| CensusTract20, State, County20, County24 | As above, but CensusTract20 is **zero-padded to 11 characters** here |
| LILATracts_1And10, LILATracts_halfAnd10, LILATracts_1And20 | Flag: low-income tract AND low access (≥500 people or ≥33% beyond 1 mi urban / 10 mi rural; ½/10; 1/20) |
| LILATracts_Vehicle | Flag: low-income tract and (vehicle low access or beyond 20 miles) |
| HUNVFlag | Flag: ≥100 households without a vehicle beyond ½ mile |
| LA1and10, LAhalfand10, LA1and20 | Low-access tract flags (no income test), mixed urban/rural thresholds |
| LATracts_half, LATracts1, LATracts10, LATracts20 | Low-access tract flags at a single distance |
| LATractsVehicle_20 | Flag: vehicle low access, or ≥500 people / ≥33% beyond 20 miles |
| **LAPOP1_10**, LAPOP05_10, LAPOP1_20 | People beyond 1 mi (urban) or 10 mi (rural); ½/10; 1/20. Verified: `LAPOP1_10 = lapop1` if Urban = 1 else `lapop10` |
| LALOWI1_10, LALOWI05_10, LALOWI1_20 | Low-income people beyond the same thresholds (built on the suspect TractLOWI) |
| lapop{half,1,10,20}, lapop{…}share | People beyond ½ / 1 / 10 / 20 miles (any tract), count and percent of POP2020 |
| lalowi{…}, lakids{…}, laseniors{…}, lawhite{…}, lablack{…}, laasian{…}, lanhopi{…}, laaian{…}, laomultir{…}, lahisp{…}, laveteran{…} (+ `share`) | Subgroup people beyond each distance; every share's denominator is **POP2020** (not the subgroup total) |
| lahunv{…}, lasnap{…} (+ `share`) | Housing units without a vehicle / receiving SNAP beyond each distance; share denominator **OHU2020** |

Full column list (both files, same order): CensusTract20, State, County20, County24, then with the prefix: LILATracts_1And10, LILATracts_halfAnd10, LILATracts_1And20, LILATracts_Vehicle, HUNVFlag, LA1and10, LAhalfand10, LA1and20, LATracts_half, LATracts1, LATracts10, LATracts20, LATractsVehicle_20, LAPOP1_10, LAPOP05_10, LAPOP1_20, LALOWI1_10, LALOWI05_10, LALOWI1_20, then for each distance suffix in (half, 1, 10, 20) the 14 pairs `la{pop,lowi,kids,seniors,white,black,asian,nhopi,aian,omultir,hisp,hunv,snap,veteran}{d}` + `…{d}share` (112 columns).

**Exact field names for the doc's key metric (confirmed):** numerator `SD_SRAM_LAPOP1_10` (Straight Line file) and `DD_SRAM_LAPOP1_10` (Driving file); denominator `POP2020` (General file only, no prefix). Lookup definitions: "Straight-line Distance, SNAP-authorized Retailer Access Map, Low access, population at 1 mile for urban areas and 10 miles for rural areas, number — Population count beyond 1 mile for urban areas or 10 miles for rural areas from SNAP-authorized foodstore, calculated using straight-line (Euclidean-based) distance" (the DD lookup is the same with driving/network-based distance); `POP2020` "Population, tract total — Population count from 2020 census".

#### Sample Data (Georgia)

General:

```
CensusTract20  County20          Urban  POP2020  OHU2020  LowIncomeTracts  PovertyRate  MedianFamilyIncome  TractLOWI  TractKids  TractSNAP
13215001000    Muscogee County   1      4937     1879     1                12.7         69231               2237       823        307
13163960300    Jefferson County  0      5808     2154     1                12.7         62056               2966       1274       467
13051003601    Chatham County    0      3350     1279     1                16.3         51794               2367       965        342
13163960200    Jefferson County  0      2004     776      1                20.0         72213               1377       428        109
13063040632    Clayton County    1      5140     2260     1                6.7          60360               2999       1332       116
```

Straight Line:

```
CensusTract20  County20          LILATracts_1And10  LA1and10  LAPOP1_10  LALOWI1_10  lapop1  lapop1share  lakids1  lasnap1share
13215001000    Muscogee County   0                  0         0          0           0       0.0          0        0.0
13163960300    Jefferson County  0                  0         0          0           3150    54.24        691      11.75
13051003601    Chatham County    0                  0         0          0           237     7.07         68       1.88
13163960200    Jefferson County  0                  0         0          0           1619    80.79        346      11.34
13063040632    Clayton County    0                  0         0          0           0       0.0          0        0.0
```

(Columns shown without the `SD_SRAM_` prefix. A rural tract with people beyond 1 mile still has `LAPOP1_10` = 0 because its threshold is 10 miles.)

#### Statistics (Georgia, General file, 2,791 tracts)

| Column | non-null | mean | min | max |
|--------|---------:|-----:|----:|----:|
| POP2020 | 2,791 | 3,838 | 0 | 12,356 (sum 10,711,908) |
| OHU2020 | 2,791 | 1,441 | 0 | 4,162 |
| PovertyRate | 2,783 | 14.6 | 0 | 83.1 |
| MedianFamilyIncome | 2,717 | 98,750 | 10,909 | 250,001 |
| TractLOWI | 2,791 | 2,658 | 0 | 12,038 (sum 7,418,086) |
| TractKids | 2,791 | 893 | 0 | 3,851 |
| TractSeniors | 2,791 | 566 | 0 | 2,537 |
| TractHUNV | 2,791 | 86 | 0 | 869 |
| TractSNAP | 2,791 | 179 | 0 | 1,182 |
| TractVeteran | 2,791 | 215 | 0 | 1,837 |

Georgia statewide sums of the access counts (share of POP2020):

| Field | Straight line (SD) | Driving (DD) |
|-------|-------------------:|-------------:|
| LAPOP1_10 | 1,376,441 (12.85%) | 3,018,574 (28.18%) |
| LAPOP05_10 | 3,795,255 (35.43%) | 5,297,800 (49.46%) |
| LAPOP1_20 | 1,375,259 (12.84%) | 2,998,512 (27.99%) |
| lapophalf | 6,421,368 (59.95%) | 8,157,044 (76.15%) |
| lapop1 | 3,379,986 (31.55%) | 5,510,285 (51.44%) |
| lapop10 | 1,182 (0.01%) | 21,827 (0.20%) |
| lapop20 | 0 | 1,567 (0.01%) |
| People in LILA 1/10 tracts | 5.72% (138 tracts) | 15.00% (379 tracts) |

Highest SD 1/10 county shares: Chattahoochee 56.1% (Fort Moore), Forsyth 37.0%, Fayette 35.5%, Paulding 28.4%, Columbia 26.7%, Cherokee 24.8% (doc's Forsyth 37% / Fayette 36% confirmed).

#### Null Counts (Georgia)

- General: `GroupQuartersFlag` 7, `PCTGQTRS` 7, `PovertyRate` 8, `MedianFamilyIncome` 74; everything else complete.
- SD and DD: the LA flags are blank on 3–7 tracts (`LA1and10`/`LAhalfand10`/`LA1and20` 7, `LATracts_half`/`LATracts1` 4, `LATracts10`/`20`/`Vehicle_20` 3); every `*share` column is blank on the 7 zero-population tracts (8 for `lahunv*share`/`lasnap*share`: one tract with people but 0 housing units). Counts and LILA flags are never blank.
- The 7 zero-population tracts are the `98xxxx` special-use tracts: 13029980000 (Bryan), 13051980000 (Chatham), 13063980000 (Clayton), 13089980000 (DeKalb), 13121980000 (Fulton), 13183980000 (Long), 13191980000 (McIntosh).

#### Categorical Columns (Georgia)

| Column | Distinct Values (tract counts) |
|--------|----------------|
| State | Georgia (2,791) |
| County20 / County24 | 159 Georgia county names ("Appling County" … "Worth County"), identical in both columns |
| Urban | 1: 1,893; 0: 898 |
| LowIncomeTracts | 1: 1,245; 0: 1,546 |
| GroupQuartersFlag | 0: 2,769; 1: 15; blank: 7 |
| SD LILATracts_1And10 / halfAnd10 / 1And20 / Vehicle | 1: 138 / 511 / 138 / 139 (rest 0) |
| DD LILATracts_1And10 / halfAnd10 / 1And20 / Vehicle | 1: 379 / 693 / 376 / 257 |
| SD HUNVFlag; DD HUNVFlag | 1: 220; 1: 401 |
| SD LA1and10 / LAhalfand10 / LA1and20 | 1: 684 / 1,462 / 684; blank 7 |
| SD LATracts_half / 1 / 10 / 20 / Vehicle_20 | 1: 1,462 / 684 / 0 / 0 / 220 |
| DD LA1and10 / LAhalfand10 / LA1and20 | 1: 1,252 / 1,719 / 1,249; blank 7 |
| DD LATracts_half / 1 / 10 / 20 / Vehicle_20 | 1: 1,716 / 1,249 / 3 / 0 / 401 |

Asian / Pacific Islander check: separate `TractAsian` and `TractNHOPI` buckets (and `laasian*` / `lanhopi*`); no combined bucket. The six race buckets sum exactly to POP2020 in Georgia, so "Asian" is Asian alone (map to `asian`, NHOPI to `pacific_islander`); `OMultir` combines "some other race" and multiracial.

#### Suppression Markers

None. All numeric fields parse as numbers; missing values are blank cells (Read Me: "Cells are intentionally left blank when data are unavailable or not applicable"). No small-cell suppression.

## ETL Considerations

- **Encoding:** decode the data CSVs as Latin-1 (cp1252); polars' default UTF-8 read fails on "Doña Ana County". Read from the zip in memory, all columns as strings first.
- **Tract id formats differ between members:** the General file writes `CensusTract20` unpadded (10 digits for states 01–09), the SD/DD files zero-pad to 11. Zero-pad before joining (Georgia ids are 11 digits in all three, but pad anyway). After padding the join is 1:1 (no unmatched Georgia tract).
- **Tract coverage vs the tracts dimension:** all 2,791 Georgia SRAM tracts are in `_dimensions/tracts` (2,796); the 5 dimension tracts missing from SRAM are the `99xxxx` water tracts (13039990000, 13051990000, 13127990000, 13179990000, 13191990000). SRAM keeps 7 zero-population `98xxxx` tracts with blank shares: publish counts 0 and NULL percent (0/0).
- **Key metric:** `SD_SRAM_LAPOP1_10` / `DD_SRAM_LAPOP1_10` over `POP2020` (General file). Do not use the `*share` columns as the metric; they are percent (0–100) with POP2020 as denominator (verified ±0.005 for people shares; housing-unit shares use OHU2020), rounded to 2 decimals. County and state figures: sum numerators and POP2020 over tracts, never average shares.
- **Threshold naming:** `LAPOP1_10` is the mixed rule (1 mi urban / 10 mi rural, decided by the tract's `Urban` flag), unlike `lapop1`/`lapop10` (single distance for every tract). The doc's "½/10, 1/10, 1/20" grain uses `LAPOP05_10`, `LAPOP1_10`, `LAPOP1_20`; subgroup counts exist **only at single distances** (`la*half/1/10/20`), not at the mixed thresholds. Decide whether the topic carries the mixed thresholds (key metric) and the single distances as further `distance_threshold` values; both nest.
- **`TractLOWI` is wrong (confirmed), so all LALOWI/lalowi counts are suspect.** Georgia: `TractLOWI` sums to 7,418,086 = **69.25%** of POP2020 (nationally 70.8%); LRAM 2019 had 36.8%. The reference guide defines low income as "annual family income at or below 200 percent of the Federal poverty threshold" and `TractLOWI` as "Number of low-income individuals living in a tract", so ~69% is implausible (Georgia's ACS share below 200% is roughly a third). Further evidence: across Georgia tracts the share `TractLOWI/POP2020` correlates **−0.73** with `PovertyRate` (LRAM 2019's correlates +0.76); 158 Georgia tracts have `TractLOWI > POP2020`; 93 tracts have `SD_SRAM_LALOWI1_10 > SD_SRAM_LAPOP1_10` and `lalowi1share` reaches 150%. Forsyth examples: 13117130304 (poverty 0.6%, median family income $183,563) has 6,981 "low-income" people and 6,811 residents; 13117130603 (poverty 1.2%) 8,607 vs 8,449. The pattern fits a count of people *above* 200% of poverty, possibly on a different population base (unverified). Leave `TractLOWI` and every `LALOWI*`/`lalowi*` column out of gold (doc decision; Shane chose not to report the error). The LILA tract flags do not depend on it (verified identity above).
- **Flags with blanks** (3–7 Georgia tracts, all zero-population or near): treat blank as NULL, not 0.
- `MedianFamilyIncome` is top-coded at 250001; `PovertyRate` blank on 8 tracts. These are context, not part of either topic.
- **Measure wording:** low access to *any SNAP-authorized store* (includes convenience and dollar stores), not "food desert"; rural low access nearly vanishes (SD `lapop10` 1,182 people statewide).
- `year`: a single snapshot. Choose the year (2025, the store-list date) and state in `year_meaning` that population is 2020 Census and income ACS 2020–2024.
- Straight-line and driving versions must not be mixed in one sum: `distance_method` is a grain column with no total.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| CensusTract20 | fact_key | tract_geoid | Zero-pad to 11 |
| State, County20, County24 | not_in_gold | — | Tract → county via the tracts dimension |
| (SD vs DD file) | fact_categorical | distance_method | straight_line / driving |
| (threshold in field name) | fact_categorical | distance_threshold | half_10, 1_10 (default pin), 1_20, (half, 1, 10, 20); non_additive |
| {SD,DD}_SRAM_LAPOP1_10, LAPOP05_10, LAPOP1_20, lapop{half,1,10,20} | fact_metric | num_population_low_access | numerator, `count` |
| POP2020 | fact_metric | num_population | denominator, `count` |
| (derived) | fact_metric | pct_population_low_access | key metric, `proportion` 0–1 |
| la{kids,seniors,white,black,asian,nhopi,aian,omultir,hisp,veteran}{d} | fact_metric (optional) | subgroup counts or a `demographic` split | Single distances only; denominators are Tract* totals |
| *share columns | not_in_gold | — | Recomputable, percent 0–100 |
| la{hunv,snap}{d} (+share), TractHUNV, TractSNAP, OHU2020 | not_in_gold (or a later housing-unit topic) | — | Households, different unit |
| {SD,DD}_SRAM_LILATracts_* | fact_categorical / flag (topic 2) | lila_tract | Feeds `low_income_low_access_tracts` (people in flagged tracts / POP2020) |
| LA*, LATracts*, HUNVFlag, LATractsVehicle_20 | not_in_gold (or tract flags in topic 2) | — | Tract classifications |
| {SD,DD}_SRAM_LALOWI*, lalowi*, TractLOWI | not_in_gold | — | Built on the erroneous TractLOWI (doc decision) |
| Urban | dimension_attribute / not_in_gold | — | Explains the mixed thresholds; tract attribute |
| LowIncomeTracts | not_in_gold (input to the LILA flags) | — | NMTC tract rule |
| PovertyRate, MedianFamilyIncome, GroupQuartersFlag, NUMGQTRS, PCTGQTRS, TractTribalArea | not_in_gold | — | Context; covered by census topics |
| TractKids, TractSeniors, TractWhite … TractHispanic, TractVeteran | fact_metric (denominators, only if subgroup counts are published) | — | |
