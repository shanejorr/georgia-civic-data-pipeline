# food_access_2019 — Bronze Data Structure

## Overview

- Topic: food_access_2019 (own directory; feeds `health/usda/food_access_2019`, the legacy topic, docs/health-data-sources.md G3)
- Source: usda (USDA Economic Research Service, Food Access Research Atlas, 2019 Large Retailer Access Map, LRAM; formerly "the Food Access Research Atlas")
- Files: 2 files. `2019_Food_Access_Research_Atlas_Data.zip` (9.1 MB, kept zipped as served; members dated 2021-04-21) and `lram_reference_guide_2026-10-24.html` (219 KB, dated snapshot of the LRAM Reference Guide page). One release; a single era.
- Zip members: `Food Access Research Atlas.csv` (47.1 MB; 72,531 rows x 147 columns), `VariableLookup.csv` (147 fields: `Field, LongName, Description`), `ReadMe.csv` (a short note, not a table: contents list and "Initial release: April 2021").
- National file: 50 states + DC, 72,531 2010 tracts. **Georgia: 1,957 tracts** (2010 tracts), 159 counties. (Georgia had 1,969 tracts in 2010; the 12 absent are presumably zero-population tracts, since the smallest Georgia `Pop2010` is 2; unverified.)
- Unreadable files: none. UTF-8 (no BOM), CRLF.
- Year representation: none in the data. Supermarket list as of 2019; population and housing from the 2010 Census (`Pop2010`, `OHU2010`); income, poverty, vehicle and SNAP from ACS 2014–2018 (per the reference guide).
- Filename-to-data year offset: no year column; "2019" in the file name is the store-list year (released April 2021).
- Detail levels: tract only (**2010 tracts**). No county or state rows.
- Percentage scale: 0–100 for `*share`, `PovertyRate`, `PCTGQTRS` (verified `lapop1share = lapop1/Pop2010 × 100`, ±0.05). Flags 0/1.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/usda/download.py`):

- **Source URL**: https://www.ers.usda.gov/media/5627/2019-large-retailer-access-map-lram-formerly-known-as-the-food-access-research-atlas-fara-data.zip?v=91309 (served as `2019_Food_Access_Research_Atlas_Data.zip`), listed on https://www.ers.usda.gov/data-products/food-access-research-atlas/download-the-data ("Last Updated 4/27/2021"); reference guide https://www.ers.usda.gov/data-products/food-access-research-atlas/documentation/large-retailer-access-map-reference-guide
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, saved as served (the 82 MB XLSX version was not pulled)

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| 2019_Food_Access_Research_Atlas_Data.zip | 6a56bb6ab1f35874b850257f0d3f3657e335af1d2d12bf6a64b4868e5e54465d |
| lram_reference_guide_2026-10-24.html | 398d9061dad55e6a0b7907c7a54f5a890662bdd4ef073fac781bf7db71bb21c8 |

## Excel Sheet Structure

Not applicable (CSVs inside a zip).

| Member | Role | Notes |
|--------|------|-------|
| Food Access Research Atlas.csv | Data | One wide table: tract attributes, flags, low-access counts and shares (straight-line distance only) |
| VariableLookup.csv | Metadata | Field and long name per column (lists `POP2010`, the data header is `Pop2010`) |
| ReadMe.csv | Metadata | Prose in a .csv; not a data table |
| lram_reference_guide_2026-10-24.html (outside the zip) | Metadata | ERS page (updated 7/27/2026): definitions of every indicator, low-income tract (NMTC rule), low-income people (≤200% of poverty), the three LILA measures and national totals, store sources, and a comparison of 2015 and 2019 LILA estimates |

## Summary

USDA's classic "food desert" map: for each 2010 tract, the number and share of people (and low-income people, children, seniors, race groups, Hispanic people, households without a vehicle, SNAP households) living more than ½, 1, 10 or 20 miles (straight line) from the nearest supermarket, supercenter or large grocery store, plus the low-access and low-income-and-low-access tract flags. Georgia, 1 mile urban / 10 miles rural: 2,992,914 of 9,687,653 people (30.89%) low-access; 22.3% of people live in a LILA 1/10 tract.

## Measure-Family Assessment

- **Families found**: 1 for this topic (the LILA tract-flag share is the same split as SRAM's second topic, but the doc proposes only one legacy topic)
- **Verdict**: SINGLE TOPIC (`health/usda/food_access_2019`); a LILA-tract share for 2019 would be a separate topic if ever wanted

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A resident living beyond distance X from the nearest supermarket / large grocery store | LAPOP1_10, LAPOP05_10, LAPOP1_20, lapop{half,1,10,20} (+share), subgroup counts la{lowi,kids,seniors,white,black,asian,nhopi,aian,omultir,hisp}{d}; denominator Pop2010 | `pct_population_low_access` = LAPOP1_10 / Pop2010 (same definition as SRAM, supermarkets instead of SNAP stores) | `health/usda/food_access_2019` |

Thresholds nest (same-event variants, `non_additive`); subgroups are subsets (race groups one-race-alone; Hispanic an overlay). Housing-unit counts (`lahunv*`, `lasnap*`) are a different unit; leave out or treat separately. Never splice with SRAM (different store universe, tract vintage and population year). The LALOWI counts here are built on a plausible `TractLOWI` (36.8% of Georgia's population, correlation +0.76 with poverty), unlike SRAM's.

## Eras

### Era 1: 2019 LRAM (single release)

`Food Access Research Atlas.csv`, 147 columns:

| Column(s) | Description |
|--------|-------------|
| CensusTract | 2010 tract GEOID, unpadded number (10 characters for states 01–09: 13,645 rows; Georgia always 11) |
| State, County | State name, county name ("Fulton County") |
| Urban | 1 urban / 0 rural tract |
| Pop2010, OHU2010 | 2010 Census population, occupied housing units |
| GroupQuartersFlag, NUMGQTRS, PCTGQTRS | Group quarters flag (≥67%), count, percent |
| LILATracts_1And10, LILATracts_halfAnd10, LILATracts_1And20, LILATracts_Vehicle | Low-income and low-access tract flags |
| HUNVFlag | Low vehicle access flag |
| LowIncomeTracts, PovertyRate, MedianFamilyIncome | NMTC low-income tract flag; percent in poverty; dollars |
| LA1and10, LAhalfand10, LA1and20, LATracts_half, LATracts1, LATracts10, LATracts20, LATractsVehicle_20 | Low-access tract flags |
| LAPOP1_10, LAPOP05_10, LAPOP1_20 | People beyond 1 mi urban / 10 mi rural; ½/10; 1/20 (verified `LAPOP1_10 = lapop1` if Urban else `lapop10`) |
| LALOWI1_10, LALOWI05_10, LALOWI1_20 | Low-income people beyond the same thresholds |
| la{pop,lowi,kids,seniors,white,black,asian,nhopi,aian,omultir,hisp,hunv,snap}{half,1,10,20} + `…share` | Counts and percent (of Pop2010; housing units of OHU2010) beyond each single distance (104 columns) |
| TractLOWI, TractKids, TractSeniors, TractWhite, TractBlack, TractAsian, TractNHOPI, TractAIAN, TractOMultir, TractHispanic, TractHUNV, TractSNAP | Tract totals |

Same field names as SRAM without the `SD_SRAM_` prefix, except: `Pop2010`/`OHU2010` (not POP2020/OHU2020), `CensusTract` (not CensusTract20), one `County` column, no veteran fields, no `TractTribalArea`, and no driving-distance version.

#### Sample Data (Georgia)

```
CensusTract  County           Urban  Pop2010  LILATracts_1And10  LA1and10  LAPOP1_10  lapop1  lapop1share  TractLOWI
13189950300  McDuffie County  0      3175     0                  0         NULL       1542    48.57        1346
13121010209  Fulton County    1      5007     0                  1         714        714     14.26        1527
13135050728  Gwinnett County  1      14110    0                  1         13194      13194   93.51        2485
13081010201  Crisp County     0      5483     0                  0         NULL       2839    51.77        2514
```

#### Statistics (Georgia, 1,957 tracts)

| Column | non-null | mean | min | max |
|--------|---------:|-----:|----:|----:|
| Pop2010 | 1,957 | 4,950 | 2 | 20,655 (sum 9,687,653) |
| OHU2010 | 1,957 | 1,832 | 0 | 6,900 |
| PovertyRate | 1,957 | 18.3 | 0 | 100.0 |
| MedianFamilyIncome | 1,945 | 68,389 | 9,779 | 250,001 |
| LAPOP1_10 | 1,387 | 2,158 | 0 | 15,229 (sum 2,992,914) |
| lapop1 | 1,762 | 3,011 | 0 | 16,900 |
| TractLOWI | 1,957 | 1,823 | 0 | 6,789 (sum 3,568,179 = 36.8% of Pop2010) |

Statewide shares of Pop2010: LAPOP1_10 30.89%; LAPOP05_10 55.78%; LAPOP1_20 29.82%; lapophalf 82.60%; lapop1 54.77%; lapop10 1.09%; lapop20 452 people; LALOWI1_10 10.02%; people in LILA 1/10 tracts 22.28% (doc's "31%" for LRAM confirmed as 30.9%, NULL counted as 0).

#### Null Counts (Georgia)

No blank cells; missing values are the literal string **`NULL`** (4.33 million cells nationally). 36 Georgia columns are never NULL (ids, populations, all flags, poverty, the `Tract*` totals); the 111 count/share columns are NULL on 9 to 1,953 tracts: `lapophalf` 9, `lapop1`/`lapop1share` 195, `LAPOP05_10` 384, `LAPOP1_10` 570, `LAPOP1_20` 829, `lapop10` 1,674, `lapop20` 1,953, `MedianFamilyIncome` 12.

#### Categorical Columns (Georgia)

| Column | Distinct Values (tract counts) |
|--------|----------------|
| State | Georgia (1,957) |
| County | 159 Georgia county names |
| Urban | 1: 1,319; 0: 638 |
| LowIncomeTracts | 1: 992; 0: 965 |
| GroupQuartersFlag | 0: 1,947; 1: 10 |
| LILATracts_1And10 / halfAnd10 / 1And20 / Vehicle | 1: 441 / 665 / 392 / 501 |
| HUNVFlag | 1: 632 |
| LA1and10 | 1: 978; 0: 979 |
| LATracts1 / LATracts10 | 1: 912 / 66 |

Asian / Pacific Islander check: separate `TractAsian` and `TractNHOPI` (and `laasian*`/`lanhopi*`) buckets; no combined bucket.

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| All 111 count/share columns, MedianFamilyIncome | `NULL` |

`NULL` in a distance count appears where nobody is beyond that distance (all 195 `lapop1` NULLs are urban tracts with `LATracts1` = 0; all 1,674 `lapop10` NULLs have `LATracts10` = 0), but explicit 0s also occur (17 in `lapop1`, 18 in `lapop10`), so NULL is "not computed / none beyond", most likely zero. In `LAPOP1_10` the NULLs are rural tracts with nobody beyond 10 miles.

## ETL Considerations

- **2010 tracts do not join the 2020 tracts dimension.** Publish at county level (sum tract numerators and `Pop2010` per county; counties are stable 2010–2020 in Georgia, 159 both years) or crosswalk to 2020 tracts (doc's choice to make). County FIPS = first 5 digits of the zero-padded `CensusTract`.
- **`NULL` literal:** read all as strings, map `NULL` → null; decide (and document in `null_meaning`) whether a NULL distance count is 0 for sums. The doc's 31% treats it as 0; treating it as missing would drop 570 tracts from the denominator.
- Zero-pad `CensusTract` to 11 characters.
- Lookup lists `POP2010`; the header is `Pop2010` (case mismatch): map by the header.
- Shares are 0–100 and rounded: recompute proportions from counts.
- Do not compare with or splice into SRAM: different stores (supermarkets vs any SNAP store), tracts (2010 vs 2020) and population year. `year_meaning`: store list 2019, population 2010 Census, ACS 2014–2018.
- ERS expects an LRAM update in winter 2026–27; that will be a new file and probably a new topic/version.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| CensusTract | fact_key (via county) | county_fips | 2010 tract → county; tract_geoid only with a 2010→2020 crosswalk |
| State, County | not_in_gold | — | |
| (threshold in field name) | fact_categorical | distance_threshold | non_additive; default 1_10 |
| LAPOP1_10, LAPOP05_10, LAPOP1_20, lapop{half,1,10,20} | fact_metric | num_population_low_access | numerator |
| Pop2010 | fact_metric | num_population | denominator |
| (derived) | fact_metric | pct_population_low_access | key metric, `proportion` |
| la{lowi,kids,seniors,white,black,asian,nhopi,aian,omultir,hisp}{d}, LALOWI* | fact_metric (optional) | subgroup counts | Plausible here (TractLOWI 36.8%) |
| *share | not_in_gold | — | Recomputable |
| la{hunv,snap}{d}, TractHUNV, TractSNAP, OHU2010 | not_in_gold | — | Households |
| LILATracts_*, LA*, LATracts*, HUNVFlag, LowIncomeTracts | not_in_gold (or a later LILA-share topic) | — | Tract flags |
| Urban, PovertyRate, MedianFamilyIncome, GroupQuartersFlag, NUMGQTRS, PCTGQTRS | not_in_gold | — | Context |
| Tract* subgroup totals | fact_metric (denominators, only with subgroup counts) | — | |
