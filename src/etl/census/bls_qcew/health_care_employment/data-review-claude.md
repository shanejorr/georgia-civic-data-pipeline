# Data Review: health_care_employment

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold matches bronze exactly. I re-derived the table from the 130 bronze CSVs without using `transform.py` (Georgia rows, 13999 dropped, `N` cells set to NULL, 2001-2003 `N` establishment counts set to NULL, published 0 pay set to NULL). It gives the same 33,211 rows with **0 mismatches in all five metric columns**. All 24 contract quality checks pass. The sector equals the sum of its subsectors from 2001 (employment and establishments within -2..+1; wages exact), which confirms the industry and ownership mappings. Suppression is inherited as NULL and never backed out of a total. The interpretive calls hold: the 2001-2003 `N`-row establishment zeros are proven placeholders, and the 2004+ ones are proven real. There is one LOW required fix, a phrase in the location quotient's served description that the data contradicts. v1 parity: N/A, since there is no v1 baseline for the census domain. There are two LOW judgment items: serving the reconstructed 2000 year, and naming the sector value.

## Manifest Verification

Preconditions: transform mtime 2026-10-28T04:38:28Z, manifest generated 04:38:37Z and validation 04:44:39Z, so the artifacts are **FRESH**. `_validation.json` has `passed: true` (21 pass, 0 fail, 1 warning). There are no `read_loss` events: the section is absent, which means zero. Bronze freshness: `PASS: all 130 bronze file checksums match; no unanalyzed files`.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| industry | 5 | 62, 621, 622, 623, 624 | 0 | PASS |
| ownership | 4 | 1, 2, 3, 5 | 0 | PASS |

**industry** (semantic check against NAICS 2017/2022 titles and the bulk-era `industry_title` labels, quoted from the 2013 members: `('62', 'Health care and social assistance')`, `('621', 'Ambulatory health care services')`, `('622', 'Hospitals')`, `('623', 'Nursing and residential care facilities')`, `('624', 'Social assistance')`):

| Bronze | Gold | Correct? |
|--------|------|----------|
| 62 | health_care_and_social_assistance | YES (NAICS sector 62) |
| 621 | ambulatory_health_care_services | YES |
| 622 | hospitals | YES |
| 623 | nursing_and_residential_care_facilities | YES |
| 624 | social_assistance | YES (not health care; the contract says so) |

**ownership** (bulk `own_title` pins quoted from the 2013 members: `('1', 'Federal Government'), ('2', 'State Government'), ('3', 'Local Government'), ('5', 'Private')`; for the API era there are no labels, but the sector = sum-of-subsectors identity and the structure doc's 2024 state sample confirm the codes):

| Bronze | Gold | Correct? |
|--------|------|----------|
| 1 | federal_government | YES |
| 2 | state_government | YES |
| 3 | local_government | YES |
| 5 | private | YES |

- 2a Completeness: every own_code (1, 2, 3, 5) and industry_code the structure doc lists was seen. 623 has no own 1, and 621 has no own 1 in 2000-2003. Gold coverage shows `ambulatory x federal_government first 2004` and no `nursing x federal` row, as documented.
- 2c Contract cross-check: `gold_values_produced` equals the contract enums (5 industries, 4 ownerships).
- 2d: `unmapped_count` is 0 for both.
- 2e Asian/PI conflation: **N/A**. The script printed `SKIP: no demographic column`.
- 2f Demographic mutual exclusivity: **N/A**. There is no demographic column. The only overlapping axis is `industry` (sector plus subsectors), which is declared `non_additive`.

**Row counts.** The manifest shows `total_bronze 33457 - total_filtered 246 = total_gold 33211`. All 246 filtered rows have the reason `area_13999_unknown_or_undefined_county`. Parquet rows sum to 33,211, matching `total_gold`. Per year, the expansion factor is 0.990-0.995 from 2001 to 2025 (only 13999 is dropped: 7-12 rows a year) and 1.0 in 2000 (376 rows, no 13999 row). 2000 is thin by construction: it is BLS's reconstructed history, which leaves withheld cells out. 2000 sector 62 has 90 county rows over 74 areas, against 379 rows over 159 areas in 2001, which matches the structure doc's "94 Georgia rows, 74 county areas" (90 county + 4 state). All 26 expected years are present.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| year | year | MAPPED (filename year asserted equal to the `year` cell) |
| area_fips | county_fips | MAPPED (13000 -> NULL state row; 13999 dropped and recorded) |
| own_code | ownership | MAPPED |
| industry_code | industry | MAPPED |
| annual_avg_emplvl | num_employees | MAPPED (key metric) |
| annual_avg_estabs / annual_avg_estabs_count | num_establishments | MAPPED (bulk rename) |
| total_annual_wages | total_wages | MAPPED |
| avg_annual_pay | avg_annual_pay | MAPPED |
| lq_annual_avg_emplvl | employment_location_quotient | MAPPED |
| annual_avg_wkly_wage | — | CORRECTLY EXCLUDED (= pay / 52; manifest: max deviation 0.5 over 14,997 disclosed rows) |
| disclosure_code, lq_disclosure_code | — | CORRECTLY EXCLUDED (drive the NULLing; lq flag asserted equal on every row) |
| agglvl_code, size_code, qtr | — | CORRECTLY EXCLUDED (asserted constant: 54/74, 55/75; 0; A) |
| taxable_annual_wages, annual_contributions, other lq_*, oty_* | — | CORRECTLY EXCLUDED (UI tax base, or derivable) |
| area/own/industry/agglvl/size_title (bulk era) | — | CORRECTLY EXCLUDED (labels, pinned before dropping) |

There is no fabricated column. Each era's column list is pinned in both directions and in order (`read_file`), so a rename typo would hard-fail.

## Value-Level Spot Checks

**Full re-derivation (all rows, all columns).** An independent script (no import of `transform.py`) read every bronze CSV, kept `13xxx` minus `13999`, set `N` cells to NULL (plus establishments in 2001-2003), and set published 0 pay to NULL. Output, verbatim:
```
expected rows 33211 gold rows 33211
anti exp-gold 0 anti gold-exp 0
num_employees mismatches 0 nulls exp 18406 nulls gold 18406
num_establishments mismatches 0 nulls exp 2763 nulls gold 2763
total_wages mismatches 0 nulls exp 18406 nulls gold 18406
avg_annual_pay mismatches 0 nulls exp 18480 nulls gold 18480
employment_location_quotient mismatches 0 nulls exp 18406 nulls gold 18406
disclosed pay==0 rows in bronze (excl 13999): 74
```

**4a Extreme-row traces** (bronze row quoted, then gold):

| Metric | Row | Bronze | Gold | Verdict |
|--------|-----|--------|------|---------|
| num_employees / num_establishments / total_wages MAX | 2025 state, 62, private (`qcew_api_2025_a_industry_62.csv`) | `annual_avg_estabs '37190', annual_avg_emplvl '613199', total_annual_wages '43000587838', avg_annual_pay '70125', lq '0.85'` | 613199 / 37190 / 43000587838 / 70125 / 0.85 | MATCH |
| num_employees MIN, LQ MIN | 2009 13055, 62, federal (`2009.annual 62 ...csv`) | `disclosure_code '', estabs '0', emplvl '0', wages '16145', pay '64580', lq '0.00'` | 0 / 0 / 16145 / 64580 / 0.0 | MATCH (pay over a fraction of a job, kept as documented) |
| num_establishments MIN | 2004 13005, 624, private | `disclosure_code 'N', estabs '0', emplvl '0', wages '0', pay '0'` | NULL / 0 / NULL / NULL / NULL | MATCH (2004+ N-row establishments served) |
| total_wages MIN | 2010 13039, 622, federal | `'' , estabs '1', emplvl '0', wages '0', pay '0', lq '0.00'` | 0 / 1 / 0 / NULL (masked) / 0.0 | MATCH |
| avg_annual_pay MAX | 2025 13019, 62, local gov | `estabs '1', emplvl '80', wages '20779521', pay '259474', wkly '4990', lq '3.25'` | 80 / 1 / 20779521 / 259474 / 3.25 | MATCH (extreme but real: 20779521/80 = 259,744) |
| avg_annual_pay MIN | 2017 13263, 624, private | `estabs '3', emplvl '9', wages '52241', pay '5805', lq '0.47'` | 9 / 3 / 52241 / 5805 / 0.47 | MATCH |
| LQ MAX | 2025 13099, 624, state gov | `estabs '1', emplvl '634', wages '30316765', pay '47818', lq '285.28'` | 634 / 1 / 30316765 / 47818 / 285.28 | MATCH |

**4b Ordinary traces (one per regime/era):**
- 2000 (bulk, reconstructed): 13121 hospitals private, bronze `estabs '31', emplvl '19049', wages '672780393', pay '35319', lq '0.83'`, gold identical. MATCH. 2000 state 623 state gov, bronze `'103', '4142', '98675346', '23824', '0.95'`, gold identical. MATCH.
- 2002 (bulk): 13059 621 private, bronze `'254', '2429', '130643926', '53787', '1.09'`, gold identical. MATCH.
- 2013 / 2014 era boundary: 13121 hospitals private, 2013 bulk `'66', '30282', '1740255332', '57468', '1.15'` and 2014 API `'37', '30970', '1723451330', '55648', '1.16'`; gold identical in both. MATCH. (The establishment drop from 66 to 37 is in bronze; employment is continuous.)
- 2020 (API): 13051 hospitals private, bronze `'14', '7202', '460772971', '63981', '1.31'`, gold identical. MATCH.
- 2024 state sector rows (the structure doc's sample): own 1 `44 / 19861 / 99034`, own 2 `591 / 20903 / 48675`, own 3 `62 / 17078 / 62065`, all identical in gold. MATCH.

**4c Sentinel year attribution: N/A.** No year is parsed from a string. Gold `year` is the pinned file year, and `check_identity` asserts it equals every row's bronze `year` cell.

**4d Aggregate feasibility (aggregates come from bronze).**
- State against the published counties (manifest note): max county excess over the state is 6 jobs, 13 establishments and 0 wages, with 0 cells where county wages exceed the state. No impossibly low state row.
- Sector against subsectors from 2001: `num_employees min_diff -2 max_diff 1; num_establishments -2..1; total_wages 0..0` over 1,776 / 8,389 / 1,776 fully published groups. No swap or garble.
- 2000 sector minus subsectors runs up to 3,857 jobs, because withheld subsector cells are absent there. The contract exempts 2000 from the identity and says why.

**4e Dedup tie-break: N/A.** There is one file per (year, industry) and no overlap year. The transform hard-fails if the no-op dedup removes a row.

**4f Suppression semantics:**
- 2001-2003 regime: 2002 13185 (Lowndes) private. Bronze 62 is disclosed with `estabs '260'`; 621 `'180'`; 623 `'31'`; 622 and 624 are `disclosure_code 'N'` with `annual_avg_estabs_count '0'`. Gold sets 622/624 to NULL for all metrics, establishments included. The 49 establishments missing from 260 - (180 + 31) prove the `N`-row 0 is a placeholder. Across 2002, all 138 sector-disclosed groups with a withheld subsector show a positive gap (1-49), so NULLing is correct.
- 2004+ regime: 2010 13245 62 local gov. Bronze `'N', estabs '1', emplvl '0', wages '0', pay '0', lq '0'`, gold `NULL / 1 / NULL / NULL / NULL`. MATCH. 2013 13121 62 local gov (the structure doc's sample): bronze `'N', '4', '0', '0', '0'`, gold `NULL / 4 / NULL / NULL / NULL`. MATCH.
- 2004+ `N` rows printing 0 establishments (95 rows): in every such group, sector minus sum of subsectors is -1..+1. A withheld nonzero count would leave a positive gap, so these zeros are real rounded averages and correctly served.
- 2000: no `N` row (asserted), and the `no_withheld_cells_in_2000` check passes.

## Validation Cross-Read

- `contract_parquet_schema` (52 files), `contract_quality_sql` ("All 24 contract quality checks pass"), `grain_uniqueness` and `foreign_keys` ("county_fips -> counties: all 159 keys resolve") all pass.
- The single warning is `null_rate_spikes` on `num_establishments` in 2001/2002/2003 (64.7% / 63.8% / 63.8%). It is explained: these are BLS's 2001-2003 withheld establishment counts, proven above, and they are documented in the column's `null_meaning`.
- `schema_hash`: `5e04cf0490a31ef4de818b3154eb7bfc36e18c0663da1a72645ea92a181de902`.
- **5b §4b masking audit.** The only mask is `_null_undefined_average_pay`. The manifest `masked_values` records `count 74`, a reason and years [2010-2016, 2022-2025]. Independently confirmed: 74 disclosed bronze rows (excluding 13999) print pay 0, and gold has exactly 74 rows with `num_employees = 0 AND avg_annual_pay IS NULL`. It is documented in the `avg_annual_pay` description and `null_meaning`. The range guard (`average_pay_positive`, pay > 0) keeps it enforceable. PASS. The withheld-cell NULLs are the publisher's suppression, recorded as a manifest note (`withheld_cells_by_year`), not as a mask. That is the right classification.
- **5c §15b coverage.** The authored checks cover sector = sum of subsectors, subsector <= sector, sector and subsector rows coexisting, county <= state for three metrics, a county row implying a state row, the wages/LQ co-NULL pattern, the pay NULL pattern, the establishment NULL pattern, no withheld cell in 2000, pay consistent with wages / rounded employment (the rounding bound is derived correctly: |pay x E - W| <= 0.5 pay + 0.5 E + 0.25), pay > 0, wages >= 0, and district/tract always NULL. No obvious invariant is missing. PASS.
- **Metric components and per-N rates** (orchestrator's watch item): there is no `metric_component` on any column. The key metric is a count. The one `pooled_rates` entry (`avg_annual_pay` = `total_wages` / `num_employees`) has published numerator and denominator, `currency` / `count`, and no per-N factor. No derived denominator sits beside a per-N rate. PASS.
- **5d v1 parity**, verbatim:
  ```
  DIFFERS from v1
    v1:  None
    now: e75292708d277c814970c2f457c39143bd80bf939c7c77a1eadb3ff68d562caa
  ```
  This is **N/A: no v1 baseline**. A census topic built 2026-10 has no v1 entry, so "DIFFERS" here is only `None != hash`.

## Cross-Era Consistency

- The cross-year NULL sweep printed no flags, so no column is about 100% NULL in only some years. `district_code` and `tract_geoid` are NULL by design and are key columns.
- The bulk-to-API boundary (2013 to 2014) is continuous at state level: private 62 jobs 425,213 to 432,921, establishments 22,775 to 23,208, pay 46,049 to 46,912. The full re-derivation covers both eras' column maps.
- State-level year-over-year screen (19 cells x 25 adjacent pairs): no jump above 10x and no reverting 1.5-2x level shift in sector totals. Flagged moves are all small-cell and bronze-published, for example 622 state gov 2,504 to 1,150 jobs (2022 to 2023) and 624 local gov 2021 to 2022. Two source-side signatures are worth knowing but are not ETL defects:
  - Local-government sector wages and pay spike in 2015 (wages 822.8M, 957.1M, 716.2M for 2014-2016; pay 44,218, 50,927, 42,258), entirely in 622 (735.7M, 868.7M, 624.5M). Bronze 2015 13000 own 3 62: `total_annual_wages '957082864', avg_annual_pay '50927'`. This is a 1.16x/0.75x move, below the cumulative-publication threshold.
  - In 2018 to 2019, private ambulatory rose by 16.8k and hospitals fell by 6.3k while the sector grew a normal 3.2%. This looks like a BLS reclassification between subsectors. Bronze and gold agree.
  - Federal 62 jumped from 6,350 to 7,971 jobs in 2004, when federal ambulatory first appears.
- 2000 at state level is continuous with 2001 (private 62: 296,375 to 301,411). At county level it covers 133 counties against 159 (`counties per year [(2000, 133), (2001, 159), ...]`). The contract's "26 counties have no 2000 row" is correct.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | Columns are pinned per era in both directions and in order; `require_columns` runs as well |
| Era routing | PASS | The column-signature era is cross-checked against the filename form, with a hard-fail |
| Filter logic logged + justified | PASS | The Georgia filter is the bronze input. The 13999 drop goes through `record_filtered` (246 rows) and is documented in `limitations` |
| Normalization map completeness | PASS | Every structure-doc code is mapped. `replace_strict` would raise on a new code, and `check_identity` rejects unpinned own codes |
| `strict=False` casts | PASS | None. Metric casts are `strict=True`, plus a no-empty-cell guard |
| Dedup keys + tie-break | PASS (no-op) | One file per (year, industry), one row per (area, ownership), and a height-change hard-fail |
| Year extraction | PASS | Filename year is pinned and asserted equal to the bronze `year` cell |
| §4b mask (5b) | PASS | Recorded (74), documented, guarded by `average_pay_positive` |
| Suppression inheritance | PASS | `N` becomes NULL and nothing is backed out of a total. The 2001-2003 establishment placeholder is proven, and the 2004+ zeros are proven real |
| Location quotient unit `ratio` | PASS (note) | `ratio` is defined as a rescaled 0-100 fraction near 1. The LQ is a true ratio near 1, the closest unit available. Consumers format it as `,.2f` (not %), and the MCP rate advisories (never sum/average) fit. Median 0.91, so it is safe from the validator's median > 1.5 check |

## Required Fixes

### Fix 1: Location quotient description misattributes the very high values to "tiny cells"
- **Severity**: LOW
- **Issue**: The served `employment_location_quotient` description says "tiny cells can run very high (up to about 285)". The data contradicts this. The very high quotients come from mid-sized cells of an industry-ownership pair that is rare nationally (state- or federal-government social assistance) in a small county, not from cells of a few jobs. Data Talk and MCP ground on this text, so a narrator would wrongly dismiss a real concentration (634 jobs) as small-cell noise.
- **Evidence**: The max row is bronze `qcew_api_2025_a_industry_624.csv`, 13099 own 2: `annual_avg_emplvl '634', lq_annual_avg_emplvl '285.28'`. The next is 2007 13179 federal 624 with 173 jobs and LQ 178.05. Executed over the gold: `LQ>100: 68 rows, median emp 196.0, min emp 28, share emp<20 0.0`; `LQ>50: 206 rows, median emp 198.5, share emp<20 0.053`; `LQ>10: 1507 rows, median emp 177.0, share emp<20 0.082`.
- **Location**: `COLUMNS` entry `employment_location_quotient` (`description`) in `transform.py`
- **Suggested fix**: Replace "tiny cells can run very high (up to about 285)" with wording like: "a small county with a facility in an industry-ownership pair that is rare nationally (e.g. a state-run social assistance facility) can run very high (up to about 285)". Re-run the transform to re-emit the contract. This is prose only, outside `schema_hash`, so no version bump.

## NEEDS_JUDGMENT

### Judgment Call 1: Serve 2000, BLS's reconstructed NAICS history
- **Severity if confirmed**: LOW
- **Suspicion**: In 2000, withheld cells are absent, not flagged. A missing 2000 row is ambiguous (withheld or no establishment), county coverage is 133 of 159 counties, and the sector = sum-of-subsectors identity does not hold (sector exceeds subsectors by up to 3,857 jobs). The structure doc suggested "consider starting gold at 2001, or document". The transform documents it and flags it for a decision.
- **Evidence available**: State rows are complete (18, the same as 2001-2003) and continuous with 2001 (private 62: 296,375 to 301,411). `docs/health-data-sources.md` line 14 says "Years: start at 2000 ... Where a source starts earlier, pull from 2000 on." The contract's `limitations`, the `year` description and every `null_meaning` say a missing 2000 row may be a withheld cell, and the quality checks exempt 2000 where they must.
- **Why uncertain**: This is a product call (catalog rule against county-level comparability), not a data error.
- **Location**: `YEARS` / `BULK_YEARS` (download.py), `RECONSTRUCTED_HISTORY_YEARS`
- **If confirmed, suggested fix**: My recommendation is to keep 2000 as built, since it follows the catalog rule and is fully documented. If Shane prefers 2001 on, drop 2000 with `record_filtered` and remove the 2000-specific prose and checks.

### Judgment Call 2: The sector value is not named `all`, so `industry` is a required single-select
- **Severity if confirmed**: LOW
- **Suspicion**: NAICS 62 is the total of 621-624. Naming it `all` (the platform's sentinel is name-based, `find_sentinel`) would give the Data Explorer a subsector breakdown toggle, but "all" would read as "all industries". The transform keeps the descriptive name, `has_total: false`, and flags this for a decision.
- **Evidence available**: Contract `industry` has `has_total: false` and enum order sector-first. MCP's `recommended_query` falls back to enum order, so it pins the sector. A related consequence: the `non_additive` declaration cannot express "the sector overlaps each subsector but the subsectors don't overlap each other" (`additivity._spans` treats all listed values as mutually overlapping). So a legitimate 621+622+623 "health care only" sum is flagged or split by MCP and Data Talk, and only the `usage` prose explains how to add it.
- **Why uncertain**: This is a naming and UX tradeoff with no data inaccuracy either way.
- **Location**: `INDUSTRY_MAP` / `INDUSTRY_VALUES`, `INDUSTRY_NON_ADDITIVE`
- **If confirmed, suggested fix**: My recommendation is to keep the current naming. If a subsector breakdown in the Explorer is wanted, renaming the sector value `all` is the only mechanism, and its description would then have to say "all of sector 62".

## Notes

- `schema_hash` `5e04cf0490a31ef4de818b3154eb7bfc36e18c0663da1a72645ea92a181de902`, contract version 1.0.0. Validation: 21 pass, 0 fail, 1 warning (explained above).
- The transform's module docstring (not served) says 2000 has "in 9 county-ownership cells a subsector without its sector row". The gold has **90** such (county, ownership) groups (`2000 groups subsector-without-sector 90`; 69 private, 21 state government), consistent with the 93-101 sector-withheld groups a year from 2001. This is probably a dropped digit. It is not in the contract, so no fix is required; correct it when the transform is next edited.
- The bronze-data-structure.md "Suppression Markers" row says "The establishment count is still published on N rows". That is true only from 2004: in 2001-2003 every `N` row prints establishments as 0 (manifest: 932/932, 913/913, 918/918), which the transform handles and the contract states correctly. The structure doc is slightly incomplete; the gold and contract are right.
- Contract prose claims I checked and found consistent with the data: 82% / 91% private share (computed 82.0% / 91.3%); "about three in five county rows in 2001-2021, one in four to three in ten from 2022" (computed 60.8-65.5% and 25.1-30.5%); "for 100 or more jobs they agree within 0.5%" (computed max 0.4996% over 9,613 rows); LQ base = all-industry, all-ownership employment (the 285.28 value is only arithmetically possible on that base: US state-gov 624 is 97,767 jobs); "no federal nursing; federal ambulatory from 2004"; "26 counties have no 2000 row".
- Edge case, no action needed: 15 served rows have `num_employees = 0` with a published pay above 0 (a real average over a fraction of a job). `pooled_rates` reads pay = wages / jobs, so a group made up only of such rows has a zero denominator; MCP's weighted_rate should return NULL there.
- No files were edited other than this report.
