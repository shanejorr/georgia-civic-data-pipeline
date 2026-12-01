# Data Review: premature_death_ypll_georgia_rankable

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 2,608,320 gold rows from the current raw mortality and population responses found no key or metric discrepancies, including suppression, residuals and the death-based race mask.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze directories passed the checksum/inventory gate; transform and shared helpers predate the manifest; current gold and contract match the runtime artifacts.
- Coverage: all 26 years, 2000–2025; all 364 primary mortality responses, 52 population age responses, 26 NCHS check-only responses, and 52 gold Parquet files.
- Method: raw gzip JSON was decoded independently of the transform's row-building functions, one response and year at a time. Gold comparisons used projected lazy Parquet scans and year-specific paths; targeted queries pushed filters into scans. Compressed JSON is not a scan-capable table, so only the needed measures and demographic cells were retained after reading each response.

## Files Reviewed

- Transform: `src/etl/health/oasis/premature_death_ypll_georgia_rankable/transform.py`
- Shared implementation: `src/etl/health/oasis/_ypll.py`, `_rate_topic.py`, `_dtt.py`; cause map in `src/etl/health/oasis/deaths_by_cause_georgia_rankable/transform.py`.
- Contract: `contracts/health/premature_death_ypll_georgia_rankable.odcs.yaml`
- Bronze files: `data/bronze/health/oasis/dtt_mortality/{2000..2025}/mortality_{year}_garank_c*_none.json.gz`, `*_race-eth.json.gz`, `*_sex.json.gz`, and their request bodies; `mortality_{year}_nchs_c01_none.json.gz` and requests for check-only totals.
- Population inputs: `data/bronze/health/oasis/dtt_population/{2000..2025}/population_{year}_age-sex.json.gz`, `population_{year}_age-race-eth.json.gz`, and requests. Saved page configuration supplies source geography and dimension conventions.
- Gold files: `data/gold/health/premature_death_ypll_georgia_rankable/year={2000..2025}/{states,counties}.parquet`.
- Manifest: `data/gold/health/premature_death_ypll_georgia_rankable/_transform_manifest.json`
- Validation report: `data/gold/health/premature_death_ypll_georgia_rankable/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet`, `demographics.parquet`; contract FK descriptors also declare the unused tract key.
- Supporting docs: both shared `bronze-data-structure.md` files; `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md` OASIS/A1 sections; root and ETL instructions, health domain conventions, cleaning standards/checklist, and bronze/transform/review/fix/pipeline workflow guidance.
- Independence: no previous Claude or Codex review was read before these findings.

## Contract Verification

- Schema/parquet column match: PASS — every file has, in order, `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `ypll_rate_per_100k`, `num_ypll_75`, `num_population_under_75`. The transform's column declaration has the same order.
- Column roles and grain: PASS — natural key is year + county FIPS + nullable tract GEOID + demographic + cause. There are no duplicate gold keys. Each year/demographic/cause has exactly 160 places.
- Metric units and derived quality checks: PASS — YPLL rate is `rate_per_population`, per 100,000 residents under 75; YPLL years and population are `count`. YPLL deliberately uses Float64 to retain published half-years, as the health domain requires; population is Int64. No YPLL metric is incorrectly tagged as a Poisson event component.
- Categorical enums: PASS — 11 demographic codes and 57 causes match actual gold. The manifest records 56 source cause codes before the explicitly derived `all_other_causes`; this explains its smaller recorded produced-value set.
- Detail levels and layout metadata: PASS — states/counties, default counties, calendar-year partitions, path template and 2000–2025 available years match disk. Each state file has 627 rows and each county file 99,693; no empty or unexpected Parquet files.
- Foreign-key descriptors: PASS — county, tract and demographic descriptors target the global dimensions. All 159 populated county keys and all 11 demographic keys resolve; tract GEOID is always NULL.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the emitted schema hash gives `96e521cfd729e2ecedd68972e250f5a554019f959e9811d858d08c04890060c6`, matching the contract.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T06:03:10.328135+00:00`; validation timestamp `2026-10-30T06:03:11.267591+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing checks, zero failures and zero warnings. Separately executed all 28 contract SQL assertions against current Parquet, respecting each assertion's comparison operator; all passed.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — rate formula, undefined-denominator nulling, half-years, zero-years/rate relationship, population presence/constancy, cause/race/sex/county reconciliations, race masking in both directions, bounded county race totals, full grid, geography and year restrictions, and pre-2020 COVID zeros are covered. Death-based withholding is checked during transformation because deaths intentionally are not in this fact table.

## Manifest Verification

- Files processed coverage: PASS — all 364 Georgia-rankable primary responses agree with their manifest year and decoded row counts. All 26 NCHS check-only files are separately named in manifest notes. Population reads are recorded as 173,558 decoded rows per year in derived-row notes; the independent audit verified the actual 52 input files.
- Categorical and recode coverage: PASS — actual primary bronze cause labels equal all 56 map keys in every year; all observed source labels have explicit semantic dispositions. Both manifest categoricals have `unmapped_count: 0`. Separate Asian and Pacific Islander inputs are preserved separately.
- Row-count reconciliation: PASS — 13,813,800 primary decoded rows minus 11,484,200 explicitly excluded rows plus 278,720 derived rows equals 2,608,320 gold rows. Manifest `total_filtered` of 11,205,480 is net bronze minus gold, not gross explicit exclusions; derived rows explain the difference exactly.
- Metric stats sanity: PASS — all per-year metric null counts, minima, maxima and means match current gold (means within stored four-decimal rounding). Final null totals are 750,737 rates, 20,748 YPLL values, and 237,120 population values. No negative years/population or impossible half-year values were retained. High rates from small populations remain source-backed values.
- Read loss: PASS — no read-loss events. Every inspected response's value-array length equals row-header count times request measure count.

## Row and Join Accounting

The following ledger holds independently for **each** year 2000–2025, with identical row counts across years:

| Stage | Rows per year | Disposition |
|---|---:|---|
| Read 14 primary mortality responses | 531,300 | One none, twelve race × ethnicity batches, one sex |
| Remove OASIS summary rows | -208,740 | County Summary and Selected … Total are check-only aggregates |
| Remove non-platform race × ethnicity cells | -215,040 | Race-only/ethnicity-only and unknown source cells; seven disjoint race groups retained |
| Remove duplicate all-group totals | -17,920 | Race/sex all rows exactly equal the none-request values and deaths |
| Direct observations retained | 89,600 | 160 places × 10 groups × 56 source causes |
| Add unknown-race YPLL residual | +8,960 | 160 places × 56 causes |
| Add residual-cause YPLL | +1,760 | 160 places × 11 groups |
| Final gold | 100,320 | 160 × 11 × 57; 627 state + 99,693 county |

- Bronze file/year disposition: PASS — every primary file was decoded and reconciled. Shared-directory SES, detailed-cause and other mortality families are outside this topic; population total-only and other breakdowns are not the under-75 input. Request files describe response rows; saved configs and provenance are not additional observations.
- Filter accounting: PASS — totals across 26 years are 5,427,240 summary rows, 5,591,040 non-platform race cells and 465,920 duplicate totals. No geography was lost: primary non-summary places are exactly Georgia and 159 counties.
- Join accounting: PASS — the race-pair lookup has eight unique pairs including the all-group check row, preventing multiplication; seven mutually exclusive groups survive after removing that total. Independent age aggregation produces 1,600 unique population lookup keys per year after dropping its duplicate all-group check lane. Population joins have 91,200 matched gold rows per year and 9,120 intentionally unmatched `race_unknown` rows. County mapping is one-to-one across 159 unique dimension keys. Independent death-based mask reconstruction agrees for all 52 county-years and changes values without changing keys or row counts.
- Deduplication accounting: PASS — 17,920 overlapping all-group source rows per year were explicitly compared before removal. The retained 89,600 direct keys are unique; generated residual keys are distinct, and final gold has no duplicates. Final helper deduplication therefore removes zero additional rows.
- Aggregation/unpivot accounting: PASS — population reads total 4,512,508 decoded rows across 52 responses. Each retained place/group sum uses exactly 17 age cells under 75; race/sex totals agree with all-group population. No measure unpivot is needed. Both residual calculations were independently recomputed for every place/group/cause/year; concrete examples follow.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate matched all 3,027 mortality and 271 population data/config files, with no unanalyzed files. Topic transform mtime is `2026-10-30T05:31:15.558054+00:00`; shared YPLL/rate helpers also predate the manifest. Newest gold mtime is `06:03:10.325550+00:00`.
- Contract freshness: PASS — emitted at `06:03:11.153546+00:00`, after current gold/manifest and before validation. Its schema hash, authored columns and actual files agree; no legacy metadata artifact was used.
- Year coverage: PASS — all 26 years from 2000 through 2025, without gaps or extra years.
- Row preservation: PASS — full outer comparisons at the natural grain found zero missing, extra or metric-mismatched rows across all 2,608,320 observations.
- Column coverage: PASS — lineage is request `Times` -> year; source Geography -> county FIPS/state NULL; documented no-tract constant -> NULL tract key; race × ethnicity/sex -> demographic; source Cause -> cause; YPLL 75 -> YPLL years; published YPLL Rate -> rate; Population's under-75 ages -> denominator. Deaths are check-only; death rates belong to the death family. Significance flags and redundant percentage measures are valid exclusions under the health rules.
- Recode accuracy: PASS — all source cause mappings were checked against their labels, including `Covid-19`, system-specific other-cause categories and the distinct computed residual. No default category swallows observations.
- Asian-family demographic recodes (§5b): PASS — actual bronze explicitly contains Asian and Native Hawaiian or Other Pacific Islander separately throughout the audited span.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic race groups and their unknown residual form the race lane; male/female form the separate gender lane. No combined Asian/Pacific Islander rollup is synthesized.
- Demographic collision aggregation before dedup (§5): N/A — independent retained-key checks found no subgroup alias collisions requiring aggregation.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order matches the domain and contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no labels or dimension attributes are stored in facts; the required tract FK is NULL.
- Canonical column vocabulary (§16): PASS — descriptive snake_case names, count prefixes and explicit population-rate scale; education-specific vocabulary does not apply.
- Shared categorical utilities applied (§10a): N/A — no grade or subject. Demographics use the shared normalizer.
- Tidy long format (§9): PASS — years, places, demographics and causes are rows.
- FK keys present in dimension tables (§13): PASS — independent anti-joins found zero unmatched county or demographic keys; dimension lookup keys are unique; tract keys are unpopulated.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — declared keys, roles, categorical totals and null semantics agree with gold. Repeated population across causes is declared non-additive. Published withheld rates remain NULL; pooled-rate prose states the per-100,000 formula.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — identifiers are strings, year Int32, population Int64, rates Float64, and YPLL Float64 preserves the health-specific half-year exception. Geography nulling, source suppression, zero semantics, manifest-before-validation sequencing and quality masks are coherent.

## Spot Checks

Source row indexes below are zero-based raw `rowHeaders` indexes. Paths abbreviated by a source filename resolve under its year in the shared mortality directory listed above.

### Check 1: Earliest-year state observation

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_garank_c01_none.json.gz`, row 0, Georgia/All: YPLL 644,476.5; rate 8,183.323543461318.
- Transform path: topic `main()` lines 918–920 -> `_ypll.build_year`, `read_population_under_75`, `finish_year`.
- Gold: 2000 state, demographic/cause `all`: those exact values; population under 75 is 7,875,486. State geography keys are NULL.
- Result: MATCH — preserved, with correct denominator and geography.

### Check 2: Population aggregation and rate formula

- Bronze: `data/bronze/health/oasis/dtt_population/2024/population_2024_age-sex.json.gz`, Georgia/All Sexes ages under 75: 120711 + 519485 + 688813 + 720672 + 454104 + 308256 + 800014 + 767835 + 773194 + 753178 + 735731 + 684578 + 707696 + 678913 + 671627 + 590755 + 479047 = 10,454,609. Mortality `mortality_2024_garank_c01_none.json.gz` row 0 publishes 811,127 years and rate 7,758.558928411383.
- Transform path: `_ypll._under_75_rows` / `read_population_under_75`, reached from topic line 919; published rate retained after the rate proof.
- Gold: 2024 state/all/all population 10,454,609, YPLL 811,127, rate 7,758.558928411383; 811127 / 10454609 × 100000 reproduces it.
- Result: MATCH — 17 source age rows correctly aggregated; no rate rescaling error.

### Check 3: County and latest-year continuity

- Bronze: `mortality_2024_garank_c01_none.json.gz`, row 3420, Fulton/All: YPLL 68,503.5, rate 6,663.38864149688. `mortality_2025_garank_c01_none.json.gz`, row 0, Georgia/All: YPLL 781,334.5, rate 7,431.878564300175.
- Transform path: topic line 919 -> population join and `attach_geography`; final export at line 938.
- Gold: 2024 county `13121` carries those Fulton metrics and population 1,028,058; 2025 state carries those exact Georgia metrics and population 10,513,284.
- Result: MATCH — preserved across the latest source year and county/state layouts.

### Check 4: Withheld rate retains published years

- Bronze: `mortality_2000_garank_c01_none.json.gz`, row 59, Appling/HIV: YPLL 57 and rate code -5. Also 2024 Georgia/meningococcal infection, row 4: YPLL 101.5 and code -5.
- Transform path: source cell decoding -> `_ypll.check_against_deaths` / `finish_year`, called at topic line 919.
- Gold: Appling `13001`, year 2000, `all`/`hiv_disease`: YPLL 57, rate NULL; the 2024 Georgia meningococcal row retains 101.5, rate NULL.
- Result: MATCH — withheld rates are not recreated from years/population.

### Check 5: Both derived residuals

- Bronze: 2024 Georgia all-group YPLL is 811,127; its 55 source cause categories sum to 661,552; seven platform race-group all-cause cells sum to 809,953.
- Transform path: `_rate_topic.add_race_unknown` then `add_residual_cause`, reached from topic line 919.
- Gold: `all_other_causes`/`all` = 811127 − 661552 = 149,575; `race_unknown`/`all` = 811127 − 809953 = 1,174. Both have NULL rates; unknown race also has NULL population. In 2000 the corresponding residuals are 116,170 and 24,848; in 2025, 142,341 and 702.
- Result: MATCH — valid aggregation/subtraction, checked exhaustively beyond these examples.

### Check 6: Death-based race mask

- Bronze: Catoosa 2000 all-cause deaths total 465; unknown-race deaths are 151, or 32.47%, above 20%. `mortality_2000_garank_c01_race-eth.json.gz` row 6242, Catoosa/White/All/Not Hispanic, publishes YPLL 2,100.5 and rate 4,302.628075134681.
- Transform path: topic line 927 -> `_ypll.mask_unknown_race`; threshold is measured on deaths, not years lost.
- Gold: county `13047`, 2000, `white`/`all`: YPLL NULL, rate NULL, population 48,819 retained. Independent reconstruction identifies precisely the same 52 county-years in 10 counties during 2000–2006; 20,748 YPLL cells are NULL for this reason.
- Result: MATCH — intentional documented quality masking; rows and denominator survive.

### Check 7: Single-cause batch and split Asian convention

- Bronze: `mortality_2025_garank_c12_race-eth.json.gz`, row 7, Georgia/White/Not Hispanic, has no Cause header because its request selects only Legal Intervention: YPLL 474.5, rate 9.74907784407516. Separately, 2024 `garank_c01_race-eth` row 92, Georgia/Asian/All/Not Hispanic, publishes 14,039.5 and 2,537.8659836117436.
- Transform path: `decode_file(fill_dims=['Cause'])`, explicit cause mapping and race-pair selection, reached from topic line 919.
- Gold: 2025 state/white/legal_intervention retains 474.5 and 9.74907784407516, population 4,867,127. The 2024 Asian all-cause row retains 14,039.5 and its exact rate, population 553,201; Pacific Islander is a separate row.
- Result: MATCH — request-derived single-cause fill and separate Asian semantics are correct.

### Check 8: Filtered summary and check-only source disposition

- Bronze: `mortality_2024_garank_c01_none.json.gz`, row 9120, County Summary/All, repeats Georgia's 811,127 YPLL and 7,758.558928411383 rate.
- Transform path: `_rate_topic._read_breakdown` checks summaries and filters them; topic `_check_against_nchs` lines 335–404 reads the separate NCHS totals only for verification.
- Gold: exactly one Georgia all/all row, no County Summary key or extra county. Independently compared all 26 NCHS none-request totals: 160 places × 26 years = 4,160 exact YPLL/rate matches.
- Result: MATCH — summary filtered intentionally; NCHS check rows introduce no observations.

## Notes

- No must-fix transformation accuracy issue was found. The full-source comparison completed; no early-stop criterion was invoked.
- No transform, contract, validator, bronze, gold, dimension or supporting document was changed or regenerated. Only this report was written.
- This is an audit of local source-to-gold accuracy and contract declarations. It does not certify deployed API behavior or approve this currently unapproved topic for serving.
