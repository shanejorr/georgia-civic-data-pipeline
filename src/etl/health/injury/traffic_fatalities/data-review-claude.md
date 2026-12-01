# Data Review: traffic_fatalities

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are correct. A recount that shares no code with the transform (stdlib `zipfile` + `csv`, Latin-1 decode, all 25 national `accident.csv` members) reproduces all 4,000 gold rows exactly: 25 Georgia rows and 3,975 county rows, 0 mismatches. It also reproduces the per-year national row and death counts on the manifest and the 5 unknown-county crashes (6 deaths). The FARS county code to FIPS map checks out two ways. From 2016 on, every Georgia `COUNTYNAME` label names the counties-dimension county for its `13`+code FIPS (159 of 159). Before 2016, every code's median crash coordinate lies within 10 km of its median from 2016 on (all 159 codes). The one required fix is LOW and is prose only: the contract `limitations`, inside Data Talk's 500-character grounding prefix, says NHTSA "re-posted the whole 2000-2023 series on 2026-02-04". NHTSA's server dates 2021 at 2026-06-24 and 2022–2023 at 2026-04-01, and the bytes are identical to bronze. v1 parity: N/A (health domain, no v1 baseline).

## Manifest Verification

Preconditions: transform mtime 2026-10-28T06:07:03Z, manifest `generated_at` 06:07:12Z, `_validation.json` 06:08:03Z, so the artifacts are FRESH. `passed: true` (22 pass, 0 fail, 0 warning). No `read_loss` section, so 0 events (each file parsed as many records as it has data lines; the run hard-fails otherwise). `scripts/check_bronze_freshness.py health injury traffic_fatalities`: "PASS: all 25 bronze file checksums match; no unanalyzed files".

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|--------:|------------:|---------:|--------|
| county_fips | 161 | 161 (159 county codes + `0` + `999`) | 0 | PASS |
| file_status | 25 | 25 (the years 2000–2024) | 0 | PASS |

**county_fips map (161 entries), checked in full:**
- 159 entries `c → '13' + zfill(c, 3)` (`1→13001`, `121→13121`, `321→13321`, …). Correct: FARS `COUNTY` is the GSA geographic location code, which equals the county FIPS code for Georgia. Evidence:
  - From 2016 on, `COUNTYNAME` in bronze is "NAME (code)", and all 159 codes' labels match the counties dimension's `county_name` for the mapped FIPS: `APPLING (1)`, `FULTON (121)`, `DEKALB (89)`, `GWINNETT (135)`, `WORTH (321)`, … (0 mismatches).
  - Before 2016 there is no label, so the code-to-county mapping was checked by geography. Each code's median crash coordinate in 2001–2015 against its median in 2016–2024 differs by 1.9 km in the median case and 9.7 km at most (code 39, Camden). No code moved, so the mapping is stable across eras.
- `0 → NULL` and `999 → NULL`: correct per the orchestrator's design (Georgia row only). The FARS Analytic Reference Guide 1975–2009 defines the `COUNTY` codes as "000 - Not Applicable; 001 – 996 - Use GSA Geographical Codes; 997 - Other; 999 - Unknown".
- 2c: the 159 produced values equal the counties dimension (the validator reports "county_fips -> counties: all 159 keys resolve").

**file_status map (25 entries):** 2000–2023 → `final`, 2024 → `annual_report_file`. Correct:
- `_provenance.md`: "2024: Annual Report File (preliminary); earlier years: Final File". Catalog F2: "Current release (2026-04-01): 2023 Final File and the 2024 Annual Report File".
- Independent check: the 2023 file's national FATALS sum is 41,025, the Final figure (the 2023 ARF figure was 40,901), so 2023 is the Final File.
- `gold_values_produced` [`annual_report_file`, `final`] equals the contract enum.

**2e Asian/PI conflation:** N/A. There is no `demographic` column; the validator reports "No demographic column (skipped)".
**2f Demographic mutual exclusivity:** N/A, for the same reason.

**Row-count reconciliation** (`bronze` = national crash records; `filtered_explicit` = `state_not_georgia`; Georgia records = bronze − filtered_explicit; gold = 1 state + 159 county rows):

| Year | Bronze (national) | Filtered (not GA) | GA crash records | GA deaths | Unknown-county crashes / deaths | Counties with 0 | Gold rows |
|------|------:|------:|------:|------:|------|---:|---:|
| 2000 | 37,526 | 36,146 | 1,380 | 1,541 | 0 / 0 | 9 | 160 |
| 2001 | 37,862 | 36,391 | 1,471 | 1,647 | 1 / 1 | 11 | 160 |
| 2002 | 38,491 | 37,129 | 1,362 | 1,524 | 1 / 1 | 11 | 160 |
| 2003 | 38,477 | 37,014 | 1,463 | 1,603 | 0 / 0 | 4 | 160 |
| 2004 | 38,444 | 36,981 | 1,463 | 1,634 | 1 / 1 | 7 | 160 |
| 2005 | 39,252 | 37,670 | 1,582 | 1,729 | 1 / 1 | 4 | 160 |
| 2006 | 38,648 | 37,091 | 1,557 | 1,693 | 1 / 2 | 6 | 160 |
| 2007 | 37,435 | 35,943 | 1,492 | 1,641 | 0 / 0 | 4 | 160 |
| 2008 | 34,172 | 32,802 | 1,370 | 1,495 | 0 / 0 | 5 | 160 |
| 2009 | 30,862 | 29,682 | 1,180 | 1,292 | 0 / 0 | 11 | 160 |
| 2010 | 30,296 | 29,146 | 1,150 | 1,247 | 0 / 0 | 10 | 160 |
| 2011 | 29,867 | 28,748 | 1,119 | 1,226 | 0 / 0 | 9 | 160 |
| 2012 | 31,006 | 29,880 | 1,126 | 1,192 | 0 / 0 | 8 | 160 |
| 2013 | 30,202 | 29,117 | 1,085 | 1,180 | 0 / 0 | 12 | 160 |
| 2014 | 30,056 | 28,976 | 1,080 | 1,164 | 0 / 0 | 12 | 160 |
| 2015 | 32,538 | 31,209 | 1,329 | 1,432 | 0 / 0 | 8 | 160 |
| 2016 | 34,748 | 33,324 | 1,424 | 1,556 | 0 / 0 | 4 | 160 |
| 2017 | 34,560 | 33,120 | 1,440 | 1,540 | 0 / 0 | 13 | 160 |
| 2018 | 33,919 | 32,511 | 1,408 | 1,505 | 0 / 0 | 8 | 160 |
| 2019 | 33,487 | 32,109 | 1,378 | 1,492 | 0 / 0 | 5 | 160 |
| 2020 | 35,935 | 34,418 | 1,517 | 1,658 | 0 / 0 | 4 | 160 |
| 2021 | 39,785 | 38,104 | 1,681 | 1,809 | 0 / 0 | 8 | 160 |
| 2022 | 39,422 | 37,745 | 1,677 | 1,796 | 0 / 0 | 7 | 160 |
| 2023 | 37,769 | 36,283 | 1,486 | 1,610 | 0 / 0 | 10 | 160 |
| 2024 | 36,297 | 34,985 | 1,312 | 1,403 | 0 / 0 | 8 | 160 |

Assessment: PASS.
- Each year's Georgia crash records and deaths equal the independent recount and the structure doc's Summary table (all 25 rows identical).
- Gold is a fixed 160 rows a year.
- Totals: `total_bronze` 881,056, `total_filtered` 877,056, `total_gold` 4,000. The actual parquet row count is 4,000 (50 files: `states.parquet` + `counties.parquet` per year), equal to the manifest.
- Zero rows in gold: 198, equal to the sum of the "Counties with 0" column.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| YEAR | year | MAPPED (strict Int32 cast; asserted equal to the file year; the recount found one distinct YEAR per file) |
| COUNTY | county_fips | MAPPED (`'13'+zfill(3)`; 0/999 → state row only) |
| ST_CASE | num_fatal_crashes | MAPPED (count of records; asserted unique, and the recount found 0 duplicates in every year) |
| FATALS | num_deaths | MAPPED (sum; asserted ≥ 1) |
| (computed) | file_status | MAPPED (from downloader `ARF_YEARS`) |
| STATE | — | CORRECTLY EXCLUDED (filter `== 13`) |
| COUNTYNAME, STATENAME, CITYNAME, `*NAME` | — | CORRECTLY EXCLUDED (labels; county name is a dimension attribute) |
| MONTH, DAY, HOUR, MINUTE, DAY_WEEK | — | CORRECTLY EXCLUDED (annual grain) |
| PERSONS, PEDS, PERMVIT, PERNOTMVIT, VE_TOTAL, VE_FORMS, PVH_INVL, DRUNK_DR | — | CORRECTLY EXCLUDED (not deaths; separate families) |
| LATITUDE/LONGITUD, CITY, ROUTE, TWAY_ID(2), road/circumstance columns | — | CORRECTLY EXCLUDED (not used at county × year grain) |

No gold column lacks a bronze source (`tract_geoid` is the domain's always-NULL key, pinned by a quality check). Contract prose checked against `bronze-data-structure.md` (year range 2000–2024, no suppression, no percentages, no demographics, the `not_in_gold` claims): no contradiction with the bronze doc. The one factual error found in served prose is not contradicted by the bronze doc, which repeats it; it is contradicted by the source server and the zips' own metadata (Fix 1).

## Value-Level Spot Checks

Every check below is quoted from the independent `zipfile` + `csv` read of the bronze.

**Full independent reconciliation (all rows):** state rows 25/25 and county rows 3,975/3,975 match (`county rows checked 3975 mismatches 0`). Unknown codes found independently: `{(2001, 0): (1, 1), (2002, 999): (1, 1), (2004, 0): (1, 1), (2005, 0): (1, 1), (2006, 0): (1, 2)}`. These equal the manifest's `unknown_county_crashes` and the contract's quality check literals.

**4a Extreme rows:**

| Trace | Bronze (quoted) | Expected | Gold | Verdict |
|-------|-----------------|----------|------|---------|
| Global max state row, num_deaths | 2021 `accident.csv`: 1,681 GA records, sum FATALS 1,809 | 1,809 / 1,681 | (2021, NULL) 1,809 / 1,681 | MATCH |
| Global min state row | 2014 `ACCIDENT.csv`: 1,080 GA records, sum FATALS 1,164 | 1,164 / 1,080 | (2014, NULL) 1,164 / 1,080 | MATCH |
| Global max county row | 2022 `accident.csv`: "145 Georgia records with COUNTY=121; sum FATALS=160", e.g. `{'ST_CASE': '130037', 'COUNTY': '121', 'YEAR': '2022', 'FATALS': '1', 'COUNTYNAME': 'FULTON (121)'}` | 160 / 145 | (2022, 13121) 160 / 145 | MATCH |
| Global min county row (zero) | 2000 `ACCIDENT.CSV`: "0 Georgia records with COUNTY=37" | 0 / 0 | (2000, 13037) 0 / 0 | MATCH |
| Max FATALS crash (7), 2007 | `{'STATE': '13', 'ST_CASE': '130196', 'COUNTY': '121', 'YEAR': '2007', 'MONTH': '3', 'FATALS': '7'}`; Fulton 2007: 98 records, sum FATALS 109 | 109 / 98 | (2007, 13121) 109 / 98 | MATCH |
| Max FATALS crash (7), 2019 | `{'ST_CASE': '130710', 'COUNTY': '119', 'YEAR': '2019', 'FATALS': '7', 'COUNTYNAME': 'FRANKLIN (119)'}`; Franklin 2019: 8 records, sum 14 | 14 / 8 | (2019, 13119) 14 / 8 | MATCH |

**4b One ordinary entity per era:**

| Era (structure doc) | Bronze (quoted) | Gold | Verdict |
|---------------------|-----------------|------|---------|
| 1 (2000) | Appling (`COUNTY=1`): 6 records, sum FATALS 7 (`130193` FATALS 2) | (2000, 13001) 7 / 6 | MATCH |
| 4 (2005) | Gwinnett (`COUNTY=135`): 79 records, sum 83 (`130002` FATALS 1, …) | (2005, 13135) 83 / 79 | MATCH |
| 9 (2012) | Cobb (`COUNTY=67`): 45 records, sum 47 (`130128` FATALS 2) | (2012, 13067) 47 / 45 | MATCH |
| 13 (2024 ARF) | Bartow (`COUNTY=15`, `BARTOW (15)`): 19 records, sum 24 | (2024, 13015) 24 / 19, `annual_report_file` | MATCH |

All 13 column-set eras are covered by the full reconciliation above. The transform's single era signature (`STATE, ST_CASE, COUNTY, YEAR, FATALS`) matched all 25 files (`files_processed` era `accident_file` × 25).

**4c Sentinel year attribution:** N/A. There is no year parsing from strings: `year` comes from the `YEAR` column, asserted equal to the file year, and the recount found `ga_years == {file year}` in all 25 files. The literals in `transform.py` are the domain floor (2000) and docstring prose.

**4d Aggregate-row reconciliation:** The transform derives the state row by summing every Georgia record. For each year, state − Σ county equals exactly the unknown-county crashes and deaths: 2001 1/1, 2002 1/1, 2004 1/1, 2005 1/1, 2006 1/2, 0 otherwise. This is pinned by contract check `county_rows_sum_to_state_less_unknown_county` and independently re-derived above. The aggregation uses only `sum`/`len`, with no `.mean()` on any rate.

The unknown-county records quoted:
- 2001: `{'ST_CASE': '130695', 'COUNTY': '0', 'TWAY_ID': 'I-85 (SR 403)', 'FATALS': '1'}`
- 2002: `{'ST_CASE': '131372', 'COUNTY': '999', 'TWAY_ID': '99999999999999999999', 'FATALS': '1'}`
- 2004: `{'ST_CASE': '130342', 'COUNTY': '0', 'TWAY_ID': 'I-95', 'FATALS': '1'}`
- 2005: `{'ST_CASE': '131034', 'COUNTY': '0', 'TWAY_ID': 'I-75', 'FATALS': '1'}`
- 2006: `{'ST_CASE': '130917', 'COUNTY': '0', 'TWAY_ID': 'SR-1', 'FATALS': '2'}`

Gold state rows for 2001/2002/2004/2005/2006 are 1,647/1,524/1,634/1,729/1,693 deaths, which include them. PASS.

**4e Dedup tie-break:** N/A. There are no overlapping files (one zip per year), `ST_CASE` is unique within each year (independent dup count 0 in all 25 years), and the dedup is a documented no-op.

**4f Suppression semantics:** N/A. FARS suppresses nothing (structure doc: "None: FARS publishes every crash, no suppression"), and gold has 0 NULL metric cells (`metrics_never_null` passes). The zeros are real: they are county-years with no record, as traced above for (2000, 13037).

## Validation Cross-Read

- `_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema` ("All 50 parquet file(s) match the contract"), `contract_quality_sql` ("All 13 contract quality checks pass"), `grain_uniqueness` (grain `year, county_fips, tract_geoid`) and `foreign_keys` ("county_fips -> counties: all 159 keys resolve"; "tract_geoid -> tracts: no populated keys") all pass. No null-rate or tidy warnings to explain.
- `schema_hash`: `cc2e79e89f9decc59c534b64375bfb24574bb148b627f1d637d42c4e28d239b9`.
- **§4b masking audit:** PASS. The transform has no `_null_*` helpers and no `masked_values` section. Impossible values (FATALS < 1, non-Georgia ST_CASE prefix, YEAR ≠ file year, duplicate ST_CASE, empty cells, U+FFFD in a Georgia row) hard-fail in `_check_crashes` / `read_year` instead of being masked. The independent recount found the minimum FATALS is 1 in every year and no duplicate ST_CASE.
- **§15b coverage:** PASS. The authored checks cover the real invariants:
  - deaths ≥ crashes
  - zero deaths exactly when zero crashes
  - the complete 1 + 159 grid each year
  - state = Σ county + unknown-county, with exact per-year literals
  - metrics never NULL
  - `file_status` constant within a year, and ARF only after every final year
  - `tract_geoid` always NULL
  - year ≥ 2000

  No obvious invariant is missing.
- **Served-surface check of `file_status` (`has_total: false`, outside the grain):** No consumer forces a pick. Data Explorer builds controls only from `meta.grainContributors` (`deriveControls.ts`), and MCP `recommended_query` pins only `spec.grain_contributor_columns` (`src/mcp/planning.py` lines 213 and 396). This is the same shape as `ccrpi_flag` (also `has_total: false`, outside the grain), so no Data Explorer or Data Talk default query is split by status.
- **v1 parity:** `v1 entry: None`, so N/A (no v1 baseline for the health domain).

## Cross-Era Consistency

- Overlap years: none (one file per year).
- Cross-year NULL sweep (`year`/`county_fips`/`tract_geoid` excluded as keys): no FLAG or INVESTIGATE lines for `num_deaths`, `num_fatal_crashes` or `file_status`.
- State-level year-over-year: deaths ratio 0.871–1.230. The largest moves are 2014→2015 (1,164→1,432) and 2023→2024 (1,610→1,403 ARF), and both equal the bronze sums. There is no >10× jump and no single-year shift that reverts. Deaths per crash stays at 1.07–1.12.
- County-level: there are 24 single-year swings (≥1.8× or ≤0.45× the neighbors' mean) in counties averaging ≥15 deaths, e.g. Whitfield (`13313`) 2009–2011: 21 → 4 → 14. Every value equals the bronze sum, so these are small-count noise, not transform defects. `limitations` already says "Small counties have few deaths and swing from year to year".
- Era boundaries (member path and case changes; 2006, 2010, 2015, 2016, 2020 column-set changes; BOM 2021–2022; Latin-1 bytes 2019–2020): every year reconciles exactly with the independent reader. In 2019/2020 the `utf8-lossy` read touched 23 and 34 national rows, none of them Georgia rows.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | One era signature over the 5 required columns guards every file; a missing column raises. |
| Era routing | PASS | All 25 files matched `accident_file`; member found by case-insensitive basename (members listed per year in the manifest match the structure doc's archive table). |
| Filter logic logged + justified | PASS | Only `state_not_georgia`, recorded per year; bronze = GA records + filtered in every year. |
| Normalization map completeness | PASS | 161 bronze county codes seen = 159 counties + `0` + `999`, as documented; any other code missing from the dimension raises. |
| `strict=False` casts | PASS | None; all casts `strict=True`. |
| Dedup keys + tie-break | PASS | `ST_CASE` uniqueness asserted, so the tie-break is a no-op; the collision guard runs before dedup. |
| Year extraction | PASS | `YEAR` column, asserted equal to the file year. |
| §4b masks | PASS | None needed; impossible values hard-fail. |
| Encoding (lossy decode) | PASS | Asserted no U+FFFD in any Georgia row; the independent Latin-1 read gives identical Georgia values. |
| Served prose: release dates | LOW | `limitations` misstates when NHTSA last posted 2021–2023 (Fix 1). |

## Required Fixes

### Fix 1: Correct the FARS re-post date claim in `limitations` (inside Data Talk's grounding prefix)
- **Severity**: LOW
- **Issue**: The contract `limitations` says "Final files are revised too: NHTSA re-posted the whole 2000-2023 series on 2026-02-04". This is wrong for 2021–2023. The text sits at characters 359–480 of `limitations`, inside Data Talk's 500-character grounding prefix (`_LIMITATIONS_MAX_CHARS = 500` in `src/datatalk/answerer.py`), so Data Talk can repeat the wrong date as sourced fact. The same claim is in the downloader's provenance note (`src/etl/health/injury/download.py` line 82, copied into `_provenance.md`) and in `bronze-data-structure.md` (lines 20 and 237). No data value is affected: the files read are the right files, and their bytes match the server.
- **Evidence**:
  - `curl -I` on 2026-10-28 returned these `last-modified` headers, with every `content-length` byte-identical to the bronze zip:
    - 2000, 2005, 2010, 2015–2020: `Wed, 04 Feb 2026`
    - 2021: `Wed, 24 Jun 2026 21:45:34 GMT` (35,190,858 bytes)
    - 2022: `Wed, 01 Apr 2026 19:46:52 GMT` (34,689,724 bytes)
    - 2023: `Wed, 01 Apr 2026 19:46:54 GMT` (34,174,899 bytes)
    - 2024: `Wed, 01 Apr 2026 19:46:56 GMT`
  - The zips' own entry dates agree: the 2021 zip holds `person.csv`, `vehicle.csv`, … dated 2026-06-02 and a directory entry dated 2026-06-24, and the 2022 and 2023 zips have entries dated 2026-03-31.
  - The 2021 case is a Final File re-posted after its release, so it is better evidence for "Final files are revised too" than the sentence's current example, 40,901 → 41,025, which is the 2023 ARF → Final change.
- **Location**: `limitations_text()` in `transform.py` (plus the provenance note in `src/etl/health/injury/download.py` and `bronze-data-structure.md`, as documentation).
- **Suggested fix**: Replace the clause with dates true to the server, e.g.: "Final files are revised too: NHTSA re-posts past files (2000–2020 on 2026-02-04, 2021 on 2026-06-24, 2022–2024 on 2026-04-01), and the 2023 national total moved from 40,901 in the Annual Report File to 41,025 in the Final File." Keep it short enough that the 500-character prefix still carries crash location, the preliminary year and the real zeros. Correct the downloader's provenance line and the bronze doc to match; re-running the downloader without `--force` rewrites `_provenance.md` without refetching. This is prose outside `schema_hash`, so there is no version bump.

## Notes

- `schema_hash`: `cc2e79e89f9decc59c534b64375bfb24574bb148b627f1d637d42c4e28d239b9`.
- Validation: 22 pass, 0 fail, 0 warning; 13 contract quality checks pass.
- Served figures in `limitations` and `description` verified against the recount:
  - "4 to 13 counties a year had no fatal crash": min 4, max 13.
  - "5 crashes (6 deaths)".
  - "up to 7 in one crash": 2007 `130196`, 2019 `130710`.
  - "about 9 in 10 fatal crashes killed one person": 32,003 of 34,532 = 0.927.
  - Examples 1,403 and 1,312 are the 2024 state row.
  - 2023 national 41,025.
- Code `0` wording (no fix): the FARS 1975–2009 guide labels `COUNTY` 000 "Not Applicable" and 997 "Other" (999 "Unknown"). The transform docstring's "FARS documents 997-999 as unknown" is loose, but the served phrase "whose county FARS left unknown" is a fair plain reading, since FARS assigns these crashes no county.
  - Three of the four code-0 records carry an Interstate route and two carry coordinates (2001 I-85 at 33.7456, −84.3492; 2005 I-75 at 31.6658, −83.6070). The 2004 record pairs "I-95" with a northwest-Georgia coordinate (34.6487, −84.8420), which is inconsistent.
  - Re-geocoding them would replace FARS's coding with ours. Keeping them in the Georgia row only is the orchestrator's design, and it is applied correctly.
- Refresh caveat (no fix now): the `year` column description ("Every year is an NHTSA Final File except the latest, the preliminary Annual Report File") and the `file_status` description are static text. A refresh that leaves no ARF year (`ARF_YEARS = ()`) would make the `year` sentence false. `limitations` and `purpose` already adapt through `_release_text` / `arf_sentence`.
- County code stability before 2016 rests on the coordinate check (median shift 1.9 km, max 9.7 km). FARS has no county label before 2016, and Georgia's county set has not changed since 1932.
- Independent recount artifacts: `data/_scratch/review_traffic_fatalities/indep.json`, `cname.json`, `coords.json` (scratch only).
