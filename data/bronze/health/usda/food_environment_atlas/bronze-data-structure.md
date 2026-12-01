# food_environment_atlas — Bronze Data Structure

## Overview

- Topic: food_environment_atlas (shared bronze; tracked `approved: false, retired: true`). Feeds one topic per measure family, chosen below (docs/health-data-sources.md G3).
- Source: usda (USDA Economic Research Service, Food Environment Atlas, July 2025 update)
- Files: 1 file, `2025-food-environment-atlas-data.zip` (6.5 MB, kept zipped as served; members dated 2025-07-30), holding:
  - `StateAndCountyData.csv` (39.8 MB; 957,753 rows x 5 columns, long format: one row per county x variable)
  - `VariableList.csv` (304 rows x 6 columns: the metadata for every variable)
  - `ReadMeFile2025.txt` (notes: `-9999` = not available / not applicable / suppressed; `-8888` = county did not exist that year; `*` in a variable name = state-level measure)
- National file: 50 states + DC, 3,157 distinct FIPS values (including the string "N/A" for 475 rows of Alaska's former "Aleutian Islands Area"). **Georgia: 48,336 rows = 159 counties x 304 variables**, every county has every variable.
- Unreadable files: none. UTF-8 with BOM on both CSVs (first header reads `﻿FIPS` / `﻿Variable_Name`), CRLF.
- Year representation: in the variable code and name, not a column: a 2- or 4-digit year suffix (`GROC16`, `GROC20`, "Grocery stores, 2020"), a span for pooled or change measures (`FOODINSEC_21_23`, `PCH_GROC_16_20`, `PERPOV17_21`). Every variable is one fixed year or span; years range 2012–2023 by category (table below).
- Filename-to-data year offset: "2025" is the atlas release (July 2025); the data are 2012–2023.
- Detail levels: county rows only (5-digit zero-padded `FIPS`, Georgia 13001–13321). 48 variables are state-level measures (`*`), repeated identically on every county of the state (e.g. Georgia `PCT_OBESE_ADULTS22` = 37.0 and `FOODINSEC_21_23` = 12.8 on all 159 counties); there are no state rows.
- Percentage scale: 0–100 for every `Percent` variable (`PCT_LACCESS_POP19` 0–97.65; `POVRATE21` 5.3–34.0). `% change` and `Percentage points` variables are signed.
- Checksums generated: 2026-10-24

## Source Provenance

From `_provenance.md` (written by `src/etl/health/usda/download.py`):

- **Source URL**: https://www.ers.usda.gov/media/5570/food-environment-atlas-csv-files.zip?v=17848 (served as `2025-food-environment-atlas-data.zip`), listed on https://www.ers.usda.gov/data-products/food-environment-atlas/data-access-and-documentation-downloads ("Last Updated 7/30/2025")
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, saved as served (the XLSX "Data Download", same data in wide sheets, was not pulled)

## File Checksums

Generated: 2026-10-24

| File | SHA-256 |
|------|---------|
| 2025-food-environment-atlas-data.zip | 99750f549a3dd84222934dae77767724968a86b36f2cf15b3985bb6f0e863b8d |

## Excel Sheet Structure

Not applicable (CSVs inside a zip).

| Member | Role | Notes |
|--------|------|-------|
| StateAndCountyData.csv | Data | Long format: FIPS, State, County, Variable_Code, Value |
| VariableList.csv | Metadata | Variable_Name (long name with year and `*` marker), Category_Name, Category_Code, Subcategory_Name, Variable_Code, Units |
| ReadMeFile2025.txt | Metadata | Marker codes, state-level `*` convention, citation |

## Summary

A county compendium of the food environment: counts and per-1,000 rates of grocery stores, supercenters, convenience stores, specialized food stores, dollar stores, SNAP- and WIC-authorized stores; fast-food and full-service restaurants; low access to stores (the LRAM 2015 and 2019 county roll-ups); food assistance participation and redemptions (SNAP, WIC, school meals, CACFP, food banks); local foods (farmers' markets, direct farm sales, vegetable/fruit acreage, CSAs, food hubs); state food insecurity; adult diabetes and obesity, recreation facilities; state food taxes (2014); and socioeconomic context (income, poverty, race, metro status).

## Measure-Family Assessment

- **Families found**: many (one per subject; the atlas is a compendium, not a table)
- **Verdict**: SPLIT REQUIRED. Each proposed topic runs its own pipeline against this shared bronze. Proposed (mapping the doc's "stores, assistance programs, prices"):

| Family | Event measured | Metric columns (Variable_Code) | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | A food store operating in the county (by store type) | GROC16/20, SUPERC16/20, CONVS16/20, SPECS16/20, DS20, SNAPS17/23, WICS16/22 and their `…PTH` per-1,000 rates | `grocery_stores_per_1000` (GROCPTH), with `store_type` categorical (grocery, supercenter, convenience, specialized, dollar, snap_authorized, wic_authorized; overlapping store universes → `non_additive`) | `health/usda/food_stores` |
| 2 | A restaurant operating in the county | FFR16/20, FSR16/20, FFRPTH, FSRPTH | `restaurants_per_1000` by `restaurant_type` (fast_food, full_service) | `health/usda/restaurants` |
| 3 | Participation in a food assistance program | PCT_SNAP17/22*, PC_SNAPBEN, SNAP_PART_RATE*, PCT_NSLP*, PCT_FREE_LUNCH15, PCT_REDUCED_LUNCH15, PCT_SBP*, PCT_SFSP*, PCT_WIC*, PCT_WICINFANTCHILD*, PCT_WICWOMEN*, PCT_CACFP*, FDPIR12/15, REDEMP_SNAPS, REDEMP_WICS, PC_WIC_REDEMP, FOOD_BANKS18/21 | Mostly state-level (`*`); the county-level ones are PC_SNAPBEN (dollars per capita), redemptions per store, FOOD_BANKS. Likely several topics or left out; SNAP policy flags (SNAP_OAPP, CAP, BBCE, REPORTSIMPLE) are state classifications, not measures | `health/usda/food_assistance` (county measures only), state measures left out |
| 4 | Local food outlets and farm production | FMRKT13/18, FMRKTPTH, FMRKT_* features (2018), DIRSALES*, PCT_LOCLFARM*, VEG/FRESHVEG/ORCHARD/BERRY farms and acres, GHVEG, SLHOUSE, FOODHUB23, CSA23, ONFARM_MARKET23, AGRITRSM* | `farmers_markets_per_1000` (FMRKTPTH) | `health/usda/farmers_markets` (others are agriculture, likely out of scope) |
| 5 | Low access to a store (LRAM county roll-ups 2015, 2019) | LACCESS_*15/19, PCT_LACCESS_*15/19 | — | not a new topic: duplicates `food_access_2019` (verified: Georgia `LACCESS_POP19` sums to 2,992,907 vs LRAM `LAPOP1_10` 2,992,914) |
| 6 | Adult health and recreation | PCT_DIABETES_ADULTS15/19, PCT_OBESE_ADULTS17/22*, PCT_HSPA21*, RECFAC16/20, RECFACPTH | — | not proposed (CDC PLACES covers diabetes and obesity; `RECFACPTH` could join family 1 as a separate topic) |
| 7 | State food insecurity, food taxes | FOODINSEC_*, VLFOODSEC_* (state, pooled 3-year), SODATAX/CHIPSTAX/FOOD_TAX14 (state) | — | not proposed (state constants on every county) |
| 8 | Socioeconomic context | MEDHHINC21, POVRATE21, DEEPPOVRATE21, CHILDPOVRATE21, DEEPCHILDPOVRATE21, PCT_NH*20, PCT_HISP20, PCT_65OLDER20, PCT_18YOUNGER20, METRO23, PERPOV17_21, POPLOSS15 | — | not in gold (census topics cover it; the three Legend flags are county attributes) |

Within family 1, counts and per-1,000 rates of the same store type are the numerator and the rate; the rate's population denominator is not published but is implied (`GROC20/GROCPTH20 × 1000` gives e.g. 18,325 for Appling, a Census population estimate). `PCH_*` (% change) and `CH_*` variables are derived and stay out of gold. Store types overlap (a supercenter is also SNAP- and WIC-authorized), so a sum across `store_type` is not a total.

## Eras

### Era 1: July 2025 atlas (single release)

`StateAndCountyData.csv`:

| Column | Description |
|--------|-------------|
| FIPS | 5-digit county FIPS, zero-padded string ("01001", "13121"); "N/A" for 475 Alaska rows |
| State | 2-letter postal code ("GA") |
| County | County name without "County" ("Autauga", "Bibb") |
| Variable_Code | One of 304 codes (`GROC20`) |
| Value | Number as text (floats with up to ~10 decimals); markers `-9999`, `-8888` |

`VariableList.csv`:

| Column | Description |
|--------|-------------|
| Variable_Name | Long name with year, `*` for state-level ("Grocery stores, 2020"; "SNAP participants (% pop), 2022*") |
| Category_Name, Category_Code | 9 categories (codes below); "Restaurant Availability" appears with and without a trailing space |
| Subcategory_Name | e.g. Grocery, Supercenters, Fast-food, WIC, Farmers' Markets |
| Variable_Code | Join key to the data |
| Units | Percent 87, Count 82, % change 59, # per 1,000 pop 19, Percentage points 10, Classification 9, Acres/1,000 pop 8, Acres 8, Dollars 5, Dollars/capita 4, Dollars/store 4, Legend 3, 1,000 dollars 2, Sq ft 2, Sq ft/1,000 pop 2 |

Categories (variables; years in the codes; Georgia `-9999` cells):

| Category_Code | Variables | Subcategories | Years | GA -9999 |
|---------------|----------:|---------------|-------|---------:|
| ACCESS | 65 | Overall, Demographics, Household Resources | 2015, 2019 | 76 |
| ASSISTANCE | 54 | SNAP, WIC, National School Lunch, School Breakfast, Summer Food Service, Child & Adult Care, FDPIR, Non-USDA (food banks) | 2012–2023 | 474 |
| HEALTH | 11 | Health, Physical Activity | 2015–2022 | 540 |
| INSECURITY | 6 | State Food Insecurity | 2018–2020, 2021–2023 | 0 |
| LOCAL | 95 | Direct Sales, Farmers' Markets, Farms & Crop Acreage, Other Local Food Outlets | 2012–2023 | 1,857 |
| PRICES_TAXES | 5 | Sales Tax | 2014 | 0 |
| RESTAURANTS | 12 | Fast-food, Full-service | 2016, 2020 | 228 |
| SOCIOECONOMIC | 18 | Income Level, Race & Age, Other | 2015–2023 | 0 |
| STORES | 38 | Grocery, Supercenters, Convenience, Specialized, SNAP-authorized, WIC-authorized | 2016–2023 | 1,672 |

The doc's "prices" family has only state food-tax rates for 2014 (no food prices in this version).

#### Sample Data (Georgia)

```
FIPS   State  County      Variable_Code       Value
13079  GA     Crawford    LACCESS_SNAP19      801.9937005
13209  GA     Montgomery  DIRSALES_FARMS17    9
13021  GA     Bibb        SNAPS17             213.8333333
13249  GA     Schley      PCT_NHWHITE20       73.82889817
13185  GA     Lowndes     FMRKT_CREDIT18      2
13167  GA     Johnson     PCT_LACCESS_HISP19  87.63440704
```

Fulton (13121), stores: GROC16 196, GROC20 176, GROCPTH20 0.1634; SUPERC20 24; CONVS20 452; SPECS20 75; DS20 93; SNAPS23 654; WICS22 141.

#### Statistics (Georgia, selected variables)

| Variable | min | max | -9999 counties | distinct |
|----------|----:|----:|---------------:|---------:|
| GROC16 | -9999 | 196 | 7 | 37 |
| GROC20 | -9999 | 176 | 57 | 33 |
| GROCPTH20 | -9999 | 1.047 | 57 | 103 |
| SUPERC20 | -9999 | 24 | 133 | 11 |
| SPECS20 | -9999 | 75 | 128 | 15 |
| FFR20 | -9999 | 1,220 | 18 | 70 |
| FSRPTH20 | -9999 | 1.853 | 31 | 129 |
| SNAPS23 | 2 | 654 | 0 | 85 |
| SNAPSPTH23 | 0.425 | 3.058 | 0 | 159 |
| LACCESS_POP19 | 0 | 312,921 | 0 | 155 |
| PCT_DIABETES_ADULTS19 | 6.5 | 14.0 | 0 | 48 |
| MEDHHINC21 | 34,883 | 120,919 | 0 | 159 |
| POVRATE21 | 5.3 | 34.0 | 0 | 120 |
| PCT_OBESE_ADULTS22* | 37.0 | 37.0 | 0 | 1 (state value) |

#### Null Counts

No empty cells in either CSV. Missing values are coded in `Value` (below).

#### Categorical Columns

| Column | Distinct Values |
|--------|----------------|
| State | 51 postal codes (AK … WY); Georgia "GA" 48,336 rows |
| County (Georgia) | 159 county names, one per FIPS |
| Variable_Code | 304 codes, identical sets in data and list (no orphans) |
| Category_Code | ACCESS, ASSISTANCE, HEALTH, INSECURITY, LOCAL, PRICES_TAXES, RESTAURANTS, SOCIOECONOMIC, STORES |
| Classification / Legend variables (Georgia values) | METRO23 0/1, PERPOV17_21 0/1, POPLOSS15 0/1, FARM_TO_SCHOOL19 0/1/-9999, SNAP_BBCE20 1 (state) and the other SNAP policy flags (state) |

Asian / Pacific Islander check: socioeconomic race shares split `PCT_NHASIAN20` and `PCT_NHPI20` (separate); ACCESS has `LACCESS_ASIAN` and `LACCESS_HOPI` (separate). No combined bucket.

#### Suppression Markers

| Column | Non-Numeric Values |
|--------|-------------------|
| Value | none non-numeric; numeric markers `-9999` (not available / not applicable / suppressed: 4,847 Georgia cells over 111 variables; 86,308 nationally) and `-8888` (county did not exist: 0 in Georgia, 3,951 nationally: AK 2,615, CT 1,064, SD 149, VA 123) |

Georgia `-9999` concentrates in the 2020 store counts (County Business Patterns suppression): SUPERC20 133 counties, SPECS20 128, RECFAC20 104, GROC20 57, versus 74 / 72 / 7 for the 2016 versions.

## ETL Considerations

- **Strip the BOM** from the first header (`FIPS`, `Variable_Name`) or read with `encoding="utf8-lossy"` and rename.
- **Pivot by variable family, not wide:** parse year from the code (2-digit suffix → 20YY; spans `_16_20` are change measures, skip). Use VariableList for units; map units to contract units (`Count` → count, `# per 1,000 pop` → `rate_per_population`, `Percent` → proportion after /100).
- **Units errors in VariableList:** `FSRPTH16`/`FSRPTH20` are labeled "Count" but are per 1,000 (Georgia max 1.85); `PCH_FDPIR_12_15` labeled "Count" is a change. Check every variable's unit against values.
- **Markers:** `-9999` → NULL with `null_meaning` ("not available or suppressed"); `-8888` → NULL ("county did not exist"); never let them into sums (Georgia GROC20 sums to −568,338 if read raw).
- **State-level `*` variables** repeat the state value on every county: never sum or average across counties; publish at state grain or leave out.
- **Fractional counts:** `SNAPS17` is an annual average of monthly counts (Bibb 213.83); FFR/FSR/GROC are whole numbers.
- **Mixed years:** each variable has its own year; topics will have 1–3 years each (stores 2016 and 2020, SNAP stores 2017 and 2023, WIC stores 2016 and 2022). All ≥ 2012, so the 2000 start is not binding.
- **2020 store counts are heavily suppressed in Georgia** (supercenters 133 of 159 counties): a store topic's 2020 values will be mostly NULL outside metro counties; prefer SNAP-authorized store counts (no suppression, 2017 and 2023) as the dependable store measure.
- `FIPS` is already zero-padded (5 characters) for Georgia; join to the counties dimension directly. The "N/A" FIPS rows are Alaska only.
- The ACCESS category duplicates the LRAM 2019 (and 2015) county roll-ups; do not publish it as a separate topic.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| FIPS | fact_key | county_fips | 5-digit; state-level `*` variables excluded or moved to state rows |
| State, County | not_in_gold | — | Counties dimension |
| Variable_Code (year part) | fact_key | year | Parsed from the code suffix; spans (`_21_23`) need `year_meaning` |
| Variable_Code (measure part) | fact_categorical / column choice | store_type, restaurant_type, … | Per family; codes map to columns or a categorical |
| Value (count variables) | fact_metric | num_grocery_stores, … | `count`; numerator of the per-1,000 rate |
| Value (`…PTH` variables) | fact_metric | grocery_stores_per_1000, … | key metric, `rate_per_population` |
| Value (`PCH_*`, `CH_*`) | not_in_gold | — | Derived change measures |
| Value (state `*` variables) | not_in_gold (or state rows) | — | Repeated state constant |
| Value (SOCIOECONOMIC) | not_in_gold | — | Covered by census topics |
| METRO23, PERPOV17_21, POPLOSS15 | dimension_attribute / not_in_gold | — | County classifications |
| VariableList columns | not_in_gold | — | Metadata for the transform (units, names) |
