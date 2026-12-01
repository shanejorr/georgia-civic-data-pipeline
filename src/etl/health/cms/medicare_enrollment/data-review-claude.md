# Data Review: medicare_enrollment

**Date**: 2026-10-28
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is accurate. A full join of all 28,336 bronze rows to all 28,160 gold rows gives 0 mismatches on the three counts and a maximum difference of 0.0 on the key metric. The only rows that fall out are the 176 Unknown-county (`13999`) rows, every cell of which is `*`. The person-year reading of `month = 'all'` holds on every place and year. v1 parity is N/A (health has no v1 baseline). There are no required fixes. Three LOW judgment calls remain:
- CMS's January re-assignment of beneficiaries between neighbouring counties (2019, 2024) is not documented.
- The person-year meaning of the default `'all'` row falls outside the slice of `limitations` that Data Talk reads.
- The demographic and Part D families have no gold home, an open scope decision the transform already flags.

## Manifest Verification

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| month | 13 | 13 (January…December, Year) | 0 | PASS |

Full map review (`month`, from `_medicare_enrollment.MONTH_MAP`):

| Bronze | Gold | Correct? |
|--------|------|----------|
| January … December | `01` … `12` | Yes. Calendar month, in order (`MONTH_TOKENS = f"{i:02d}"`). |
| Year | `all` | Yes. It is CMS's annual row, which the methodology PDF calls person-years: "summing the total number of months that each beneficiary is enrolled during the year and dividing by 12". Verified as the rounded mean of the 12 months (see Value-Level Spot Checks). It is labelled `all`, never `12`. |

- **2a Completeness:** the bronze doc's categorical table lists "January … December; Year". All 13 are in `bronze_values_seen`.
- **2c Contract:** `gold_values_produced` equals the contract `enum` (`all`, `01`–`12`).
- **2d Unmapped:** `unmapped_count` is 0 (`replace_strict`).
- **2e Asian/PI conflation: N/A.** Gold has no `demographic` column; the 2e script printed `SKIP: no demographic column`. `API_TOT_BENES` is in `NOT_IN_GOLD`.
- **2f Mutual exclusivity: N/A.** There is no demographic column.

Row-count reconciliation (manifest `row_counts`; actual parquet rows summed = 28,160 = `total_gold`):

| Year(s) | Bronze | Filtered (`unknown_county_13999`) | Gold | Check |
|---------|--------|-----------------------------------|------|-------|
| 2013–2025, each | 2,093 = 161 × 13 | 13 | 2,080 = (159 + state) × 13 | OK |
| 2026 | 1,127 = 161 × 7 | 7 | 1,120 = 160 × 7 (Jan–Jul, no `all`) | OK |
| Total | 28,336 | 176 | 28,160 | OK |

The expansion factor is a constant 0.99379 in every year. There are 28 parquet files (`states.parquet` and `counties.parquet` × 14 years). `read_loss` is absent, meaning zero events.

## Column Coverage

| Bronze column | Gold column | Status |
|---------------|-------------|--------|
| YEAR | year | MAPPED (strict Int32 cast) |
| MONTH | month | MAPPED (map above) |
| BENE_FIPS_CD | county_fips | MAPPED. NULL on the state row ("13", "Total"); 13999 dropped. Every FIPS–name pair is checked against the counties dimension (`_check_county_names`). |
| BENE_GEO_LVL | (detail_level → file split) | CORRECTLY EXCLUDED |
| BENE_STATE_ABRVTN, BENE_STATE_DESC, BENE_COUNTY_DESC | none | CORRECTLY EXCLUDED (labels; checked to be GA / Georgia / the dimension's name) |
| TOT_BENES | num_beneficiaries | MAPPED (denominator) |
| ORGNL_MDCR_BENES | num_beneficiaries_original_medicare | MAPPED |
| MA_AND_OTH_BENES | num_beneficiaries_ma | MAPPED (numerator) |
| (derived) | pct_medicare_advantage | MAPPED (MA / TOT; key metric) |
| AGED_*, DSBLD_*, sex, race, age bands (24) | none | CORRECTLY EXCLUDED: partitions of TOT only. The doc allows "via `demographic` FK, or not_in_gold". See Judgment Call 3. |
| DUAL/QMB/SLMB/QDWI/OTHR_FULL_DUAL/NODUAL (10) | none | CORRECTLY EXCLUDED (sibling `medicare_dual_eligibles`) |
| A_B_*, A_*, B_* (9) | none | CORRECTLY EXCLUDED (doc: "not_in_gold … Part A/B variants of family 1") |
| PRSCRPTN_DRUG_* (7) | none | CORRECTLY EXCLUDED (doc: "optional topic 3, else not_in_gold"). See Judgment Call 3. |

`check_source_columns()` checks that all 60 `dataset_meta.json` headers are either read or listed in `NOT_IN_GOLD`, so a new or renamed column stops the run. No gold column lacks a bronze source.

**Contract prose fidelity (contradictions only).** I checked these claims against bronze; each holds:
- Coverage "January 2013 to July 2026 … annual 2013-2025".
- 2026 is partial with no `all` row: no bronze 2026 "Year" row exists.
- The suppression wording matches the methodology PDF verbatim ("Enrollee counts of 1-10 are suppressed and additional counts are counter-suppressed").
- "No served row has a suppressed count": `suppressed_cells` is 0 for all three columns at both levels.
- "The total counts everyone with Medicare Part A, Part B or both, aged and disabled". Executed: `TOT − (A_TOT + B_TOT − A_B_TOT)` = 0 on every monthly state and county row, and aged + disabled = TOT exactly on monthly rows.
- "Original + MA = total exactly monthly, within 1 annual": manifest county monthly 25,917 rows off 0, annual 506 of 2,067 rows within ±1; state annual 1 of 13 at −1.
- State minus counties: 0 to 3 monthly and −13 to −1 annual.
- The description figures: 26.4% in 2013, 50.3% in 2022 (2021 was 47.3%), 55.4% in 2025.

No contradiction found. One note: the bronze doc (line 54) says annual rows are "not … average-of-month figures exactly". The data shows they are exactly the 12-month mean rounded half up, so the contract's "average monthly enrollment" is right and the bronze line is only imprecise.

## Value-Level Spot Checks

Extreme rows first. For each one the bronze row is quoted, then the gold row.

| Trace | Bronze (file, row: values) | Gold | Verdict |
|-------|----------------------------|------|---------|
| `pct_medicare_advantage` global max | `enrollment_county_p006.json` row 2843: 2026 June, Baker County 13007, TOT `677`, ORGNL `177`, MA `500` | 2026 / 13007 / `06`: 677 / 177 / 500, pct 0.738552 (= 500/677) | MATCH |
| `pct_medicare_advantage` global min | `enrollment_county_p001.json` row 794: 2013 April, Whitfield 13313, `15073` / `13182` / `1891` | 2013 / 13313 / `04`: 15073 / 13182 / 1891, pct 0.125456 | MATCH |
| `num_beneficiaries` max (state) | `enrollment_state_p001.json` row 175: 2026 July, State "Total" "13", `2033942` / `891701` / `1142241` | 2026 / NULL / `07`: 2033942 / 891701 / 1142241, pct 0.561590 | MATCH (also the contract example) |
| `num_beneficiaries` max (county) | `enrollment_county_p006.json` row 3059: 2026 July, Fulton 13121, `164581` / `75755` / `88826` | 13121 / `07`: 164581 / 75755 / 88826 | MATCH (also the bronze doc's county max 164581 and MA max 88826) |
| `num_beneficiaries` min | `enrollment_county_p001.json` row 290: 2013 January, Taliaferro 13265, `435` / `289` / `146` | 13265 / `01`: 435 / 289 / 146 | MATCH (docstring: "smallest county total is 435") |
| `num_beneficiaries_original_medicare` max | `enrollment_state_p001.json` row 51: 2016 December, State, `1593802` / `1060512` / `533290` | 2016 / NULL / `12`: 1593802 / 1060512 / 533290 | MATCH |
| `num_beneficiaries_original_medicare` min | `enrollment_county_p005.json` row 3810: 2024 May, Taliaferro, `501` / `169` / `332` | 13265 / `05`: 501 / 169 / 332 | MATCH |
| `num_beneficiaries_ma` min | `enrollment_county_p001.json` row 689: 2013 April, Echols 13101, `454` / `388` / `66` | 13101 / `04`: 454 / 388 / 66 | MATCH (bronze doc MA_AND_OTH min 66) |

Ordinary and annual traces (single era, January 2013 – July 2026):

| Trace | Bronze | Gold | Verdict |
|-------|--------|------|---------|
| State annual 2013 | `enrollment_state_p001.json` row 0: 2013 "Year", `1412936` / `1039767` / `373169` | 2013 / NULL / `all`: same; pct 0.264109 | MATCH |
| State annual 2025 | row 156: 2025 "Year", `1994391` / `890263` / `1104129` | pct 0.553617 ("55.4% in 2025") | MATCH |
| County annual: Clarke 2019 | `enrollment_county_p003.json` row 2508: 2019 "Year", Clarke 13059, `17078` / `10698` / `6380`. Its 12 monthly TOT values are 16889 … 17270, mean 17077.92; ORGNL mean 10698.33; MA mean 6379.58. | 2019 / 13059 / `all`: 17078 / 10698 / 6380. `12` row: 17270, `01` row: 16889. | MATCH. Annual = rounded month mean, not December. |
| Partial year: Chatham March 2026 | `enrollment_county_p006.json` row 2384: 2026 March, Chatham 13051, `57366` / `25990` / `31376` | 2026 / 13051 / `03`: 57366 / 25990 / 31376, pct 0.546944 | MATCH. Gold 2026 months are `01`–`07`, with no `all`. |

Full-table reconciliation (executed, every row):
- bronze-only rows: 176, all `13999`;
- gold-only rows: 0;
- mismatches: `num_beneficiaries` 0, `num_beneficiaries_original_medicare` 0, `num_beneficiaries_ma` 0;
- largest difference between `pct_medicare_advantage` and bronze MA/TOT: 0.0.

- **Annual = month mean, everywhere.** `annual_vs_month_average` checked 2,080 cells per column, with a largest gap of 0.5. Executed decomposition: the residual (annual − 12-month mean) ranges from −5/12 to +0.5, averages +0.0444 (≈ 1/24), and equals +0.5 on 8.7% of cells (≈ 1/12) and never −0.5. That is round-half-up of k/12. The state's annual shortfall versus its counties (−13 to −1) breaks down exactly as the monthly gap plus the state's rounding minus the sum of the counties' rounding (2013: 2.0 + 0.5 − 7.5 = −5; 2022: 1.0 + 0.33 − 11.33 = −10). So the contract's "from rounding each place's person-years on its own" is the correct explanation.
- **4c Sentinel year-attribution: N/A.** `year` comes only from the `YEAR` column (strict cast). The release year ("July 2026" in `dataset_meta.json` `data_file_name`) is used only to check the shape of the partial year, never to label rows.
- **4d Aggregate rows (from bronze):** the state rows are CMS's own. State minus the sum of 159 counties is 0 to 3 on monthly rows for `num_beneficiaries` (the fully suppressed Unknown county) and 0 to 0 for `num_beneficiaries_ma`. Annual rows run −13 to −1 for the total and −13 to −3 for MA, fully explained by rounding (above). No state cell is impossibly low. `cells_with_suppressed_county` is 0.
- **4e Dedup tie-break: N/A.** There is one era and no overlap; (YEAR, MONTH, BENE_FIPS_CD) is unique (asserted in `read_enrollment`, and the full join produced no fan-out).
- **4f Suppression:** the only `*` cells in this topic's three columns are the Unknown county's. Example: `enrollment_county_p001.json` row 159: 2013 "Year", "Unknown", 13999, TOT `*`, ORGNL `*`, MA `*`, AGED `*`, DUAL `*`. The row is dropped and recorded as filtered, and `add_keys` stops the run if 13999 ever carries a number. No served cell is NULL.

## Validation Cross-Read

- `_validation.json`: passed: true, 22 pass, 0 fail, 0 warning. `contract_parquet_schema` (28 files), `contract_quality_sql` (19 of 19), `grain_uniqueness` (year, county_fips, tract_geoid, month), `foreign_keys` (county_fips → counties: all 159 resolve; tract_geoid has none populated), `geography_nulling` (counties, states) and `null_rate_spikes` all pass.
- Freshness: transform mtime 10:16:42Z, helper 10:17:36Z, manifest 10:17:37Z, validation 10:21:21Z: FRESH. `check_bronze_freshness.py`: "PASS: all 10 bronze file checksums match; no unanalyzed files".
- `schema_hash`: `ae77c8f05bbab961343e3054bcc673fef45e82d5c6cfedbe925489e3b72e5831`.
- **§4b masking audit:** the transform has no masks and no `_null_*` helper, and the manifest has no `masked_values` section, which is consistent. Range guards are present: the `proportion` check is auto-emitted (`pct_medicare_advantage_within_unit_interval`) and each count has a non-negative check.
- **§15b coverage judgment:** adequate. Authored checks:
  - the delivery-system identity (exact monthly, ±1 annual);
  - key metric = numerator / denominator;
  - the key metric is NULL exactly when a component is;
  - the counts are never NULL;
  - the annual row is the month average, for each count;
  - year from 2013;
  - no tract rows;
  - one state row and 159 counties per year × month;
  - an `all` row only in complete years;
  - 13 month values in every complete year.

  Together these cover every cross-column and structural invariant I found. State minus counties is not an identity (rounding, Unknown county), so leaving it as a manifest note is right.
- **v1 parity:** `grep -c "health/" docs/rebuild/v1-baseline.yaml` → `0`. N/A, no v1 baseline.

## Cross-Era Consistency

- One era (one schema, January 2013 – July 2026), with no overlap years.
- Cross-year NULL sweep (3c): every column has 0% NULL in every year. `tract_geoid` is 100% NULL by design and covered by a quality check.
- Year-over-year (3d), state annual rows: total grows 2.0–4.1% a year; MA grows 3.4–13.7% (+3.4% in 2025); Original Medicare runs between −5.7% (2021) and +1.3% (2025). The share rises monotonically from 26.4% to 55.4%. There are no >10× jumps and no level shift that reverts the next year.
- Month-over-month, state: total ratio 0.9992–1.0107. MA steps up 3.6–8.0% each January from 2014 to 2024 (open-enrollment effective date), with a matching Original Medicare drop. This is real seasonality.
- Month-over-month, county: every county-total change of more than 4% falls in January (43 county-Januaries; 0 in any other month). January's summed |change| is 200,379 against 36,175–63,063 for other months, and the changes cluster in 2019 (12 counties) and 2024 (20). See Judgment Call 1. Gold reproduces bronze exactly here, so this is a source artifact, not a transform defect.

## Transform Logic Risks

| Risk | Severity | Details |
|------|----------|---------|
| Silent column drops | PASS | `check_source_columns` accounts for all 60 headers; `select_counts` raises on a missing source column. |
| Era routing | N/A | One schema. Every page row's keys are checked against `dataset_meta.json` headers (`_read_page`). |
| Filter logic logged and justified | PASS | Only 13999 is dropped: 176 rows recorded as `unknown_county_13999`, guarded by an "all cells `*`" check. |
| Normalization map completeness | PASS | `MONTH_MAP` has 13 of 13 labels; `replace_strict` stops the run on any new label. |
| `strict=False` casts | PASS | None. Counts are regex-checked (`^\d+$` or `*`) and then cast strictly, so a NULL in gold can only be CMS suppression. |
| Dedup keys and tie-break | PASS | A documented no-op: key uniqueness is asserted before `deduplicate_by_levels`; `assert_no_natural_key_collisions` also runs. |
| Year extraction | PASS | `YEAR` column, strict Int32. Years must be 2013 through the release year with no gaps (`_check_month_shape`). |
| §4b masks (Step 5b) | N/A | None needed: the identities hold, so the share is within [0, 1]. |
| Helper paths used (`read_enrollment`, `add_keys`, `select_counts`, `check_identity`, `check_annual_is_month_average`, `note_state_vs_counties`, contract pieces) | PASS | Each hard-fails on drift. Minor and harmless: `add_keys` calls `read_release()` with the default `BRONZE_DIR`, not a passed directory (the same directory in practice). |

## NEEDS_JUDGMENT

### Judgment Call 1: County totals shift in January when CMS re-assigns beneficiaries between counties
- **Severity if confirmed**: LOW
- **Suspicion**: In some Januaries, mostly 2019 and 2024, CMS moves beneficiaries between neighbouring counties. A county's December-to-January change, or its 2023-to-2024 annual change, is then partly a re-assignment of residence rather than real enrollment change. `limitations` does not say so.
- **Evidence available**: Executed, December 2023 → January 2024:
  - Catoosa −739 (14,420 → 13,681), Walker +709, Dade −51.
  - Bibb +966, set against Jones −458, Monroe −160, Crawford −193 and Twiggs −123 (those four sum to −934). Peach +454.
  - Typical months for these counties change by −7 to +64.
  - Every county change of more than 4% in the series falls in January: 43 cases, 0 in other months. 2019 has 12 (Forsyth +8.2%, Brooks +10.4%, Banks −6.6%) and 2024 has 20.
  - Echols: −15% in January 2024 (551 → 469) and +20.8% in January 2026 (461 → 557).
  - The state total moves smoothly (largest month-over-month ratio 1.0107). The MA share moves little on these rows: of the 2024 counties with a total jump over 4%, the largest share change is 3.2 points (Peach +3.2, Lanier +3.1).
  - Gold equals bronze on all of these rows.
- **Why uncertain**: The offsetting neighbour pattern points to a re-geocoding of residence (for example, a ZIP-to-county assignment refreshed in January). CMS's methodology PDF does not mention it, so the cause is inferred.
- **Location**: `build_limitations()` in `transform.py` (prose only; the data is right).
- **If confirmed, suggested fix**: Add one sentence to `limitations` (and optionally the `num_beneficiaries` description). For example: "County counts can step up or down in January when CMS updates beneficiaries' county of residence (most in 2019 and 2024; for example Catoosa −739 and Walker +709 from December 2023 to January 2024), so a county's January change is not all enrollment change. The Medicare Advantage share is little affected."

### Judgment Call 2: The person-year meaning of the default `month = 'all'` row is outside Data Talk's slice of `limitations`
- **Severity if confirmed**: LOW
- **Suspicion**: Every serving surface pins `month = 'all'` by default. Data Talk's narrator sees `limitations` only up to `_truncate_at_sentence(limitations, 500)`, and gets no column descriptions (only labels). So it never learns that an annual count is average monthly enrollment (person-years), not the number of people enrolled at any point in the year. It would write "Fulton County had N Medicare beneficiaries in 2025".
- **Evidence available**: Executed, `_truncate_at_sentence(limitations, 500)` returns 348 characters ending "…never treat its latest month or an average of its months as the year's figure." The person-year sentence starts after that. `src/etl/health/CLAUDE.md`: "A caveat it must see … belongs in a complete sentence that ends before then." The code comment in `build_limitations` ("coverage first") shows the ordering was deliberate, and the partial-2026 caveat does make the cut.
- **Why uncertain**: Average monthly enrollment is a natural reading of "beneficiaries in 2025", and the key metric (a share) is barely affected. Whether this caveat is a must-see is a judgment.
- **Location**: `build_limitations()` in `transform.py`. A transform-local change avoids touching the shared `person_year_sentence()`.
- **If confirmed, suggested fix**: Fold a short clause into the first sentence, keeping the prefix under 500 characters. For example: "…plus CMS's annual figure for 2013-2025 (month = 'all': person-years, i.e. average monthly enrollment, not everyone enrolled during the year)." Re-check the cut with `_truncate_at_sentence`.

### Judgment Call 3: The demographic partitions and the Part D / low-income-subsidy family have no gold topic
- **Severity if confirmed**: LOW
- **Suspicion**: 24 demographic count columns (sex, race, age bands, aged/disabled and ESRD) and 7 Part D columns stay in bronze. The transform docstring calls a share-of-beneficiaries sibling "a judgment item for Shane", and the bronze doc lists a Part D topic as "optional … propose or leave out".
- **Evidence available**: Leaving them out of this topic is correct, because CMS never crosses them with Original Medicare / MA. That leaves `num_beneficiaries` as the only populated metric on demographic rows. The manifest note `source_columns_not_in_gold` records all 50 columns. Neither family has a `topic-status.yaml` entry yet.
- **Why uncertain**: This is a scope decision, not an accuracy defect in this topic.
- **Location**: `topic-status.yaml` and `docs/health-data-sources.md` C3 (no change to this transform).
- **If confirmed, suggested fix**: If Shane wants them, add a `health/cms/medicare_enrollment_by_group` topic: key metric = each group's share of TOT_BENES, race on `demographic` with API → `asian_pacific_islander` (combined; the bronze doc's own check), age band and entitlement as their own categoricals. Optionally add `health/cms/medicare_part_d_enrollment`. Both read the same shared bronze.

## Notes

- `schema_hash` `ae77c8f05bbab961343e3054bcc673fef45e82d5c6cfedbe925489e3b72e5831`, version 1.0.0. Validation: 22 pass, 0 fail, 0 warning; all 19 contract quality checks pass.
- MA_AND_OTH_BENES exceeds A_B_MA_AND_OTH_BENES by up to 1,411 statewide (Part-B-only plan enrollees). This is consistent with "and other health plans" including plans beyond MA (for example cost plans), so the contract's caveat that the share "is not Medicare Advantage alone" is warranted.
- `month = 'all'` here is an average of stock counts, while immigration's `'all'` is a sum of event months. The contract covers this (`non_additive` on `month` with that reason; `has_total` / `total_row_years` keep 2026 unpinned). The MCP server instructions mention `month` only for immigration, so an agent learns the health meaning from `describe_dataset`. This is a serving-surface wording follow-up before the topic is served, not a topic defect.
- `bronze-data-structure.md` line 54 ("not December or average-of-month figures exactly") understates the match: annual rows are exactly the 12-month mean rounded half up. This is not a contract issue; the contract is correct.
- Data Explorer: with `month` pinned to `all`, the trend line ends at 2025. A single month (for example `07`) runs to 2026. Both are as designed.
