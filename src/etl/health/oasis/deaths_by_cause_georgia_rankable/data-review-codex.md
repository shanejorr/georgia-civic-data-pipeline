# Data Review: deaths_by_cause_georgia_rankable

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independently reconstructed all 2,608,320 gold rows for 2000–2025 from the actual bronze responses and population inputs; found no key, count, population, rate, residual, or masking mismatches.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass their complete checksum and unanalyzed-file gates; current transform and relevant helpers predate the manifest; validation follows the manifest and contract.
- Method: Read raw response headers and row-major values directly, independently select the platform demographic cells, calculate both residuals and the prescribed masks, then compare all four metrics and natural keys against projected lazy Parquet scans, one year at a time. Integer metrics agree exactly; rate comparison tolerance was 1e-10 relative, with NULL equality checked explicitly. No transform was run.
- Bronze JSON is gzip-compressed nested response data, not a scan-compatible table: one response was decompressed at a time and only the three mortality measures or population measure were retained. Gold scans used projection and partition selection; targeted traces additionally pushed down demographic/cause/geography filters. No complete bronze or gold dataset was materialized.

## Files Reviewed

- Transform: `src/etl/health/oasis/deaths_by_cause_georgia_rankable/transform.py`.
- Contract: `contracts/health/deaths_by_cause_georgia_rankable.odcs.yaml`.
- Bronze mortality: every `data/bronze/health/oasis/dtt_mortality/{2000..2025}/mortality_{year}_garank_c01_none.json.gz`, all twelve `mortality_{year}_garank_c{01..12}_race-eth.json.gz` batches, and `mortality_{year}_garank_c01_sex.json.gz`, with their request sidecars: 364 responses. Also inspected all 26 `mortality_{year}_nchs_c01_none.json.gz` inputs used solely for the injury comparison.
- Bronze population: all 78 `data/bronze/health/oasis/dtt_population/{2000..2025}/population_{year}_{none,race-eth,sex}.json.gz` responses and their request sidecars.
- Source configuration: mortality/population page scripts and row-dimension rules; mortality `config/data/geographies.json`; source race, ethnicity and cause labels observed in the responses.
- Gold: all 52 `data/gold/health/deaths_by_cause_georgia_rankable/year={2000..2025}/{counties,states}.parquet` files; global counties and demographics dimensions.
- Manifest: `data/gold/health/deaths_by_cause_georgia_rankable/_transform_manifest.json`.
- Validation report: `data/gold/health/deaths_by_cause_georgia_rankable/_validation.json`.
- Supporting docs: both shared `bronze-data-structure.md` files; `docs/codex-review-contract.md`; `docs/contract-creation.md`; root/ETL/health agent instructions; data-cleaning standards and checklist; bronze-structure, transform-topic, data-review-claude, fix-from-reviews and full-pipeline skill instructions.
- Relevant implementation: `src/etl/health/oasis/_rate_topic.py`, `_dtt.py`, `_hospital.py`; shared schema-hash, geography, deduplication and validation interfaces. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all 52 file footers match the contract's nine columns, in order: `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `age_adjusted_death_rate_per_100k`, `death_rate_per_100k`, `num_deaths`, `num_population`.
- Column roles and grain: PASS — year, county/tract/demographic FKs, cause categorical, and four metrics. Grain is `(year, county_fips, tract_geoid, demographic, cause)`; all tract values are NULL and the county key is NULL on Georgia rows. Year is Int32, counts Int64, rates Float64, and keys/categoricals strings.
- Metric units and derived quality checks: PASS — both rates are `rate_per_population`, already per 100,000 in bronze; both counts are `count`. Age-adjusted rate is the sole key metric and correctly has no crude-rate components. Crude-rate pooling names deaths and population; population is declared non-additive across causes. The contract states the x100,000 formula and the different denominators for sex-specific cancer rates.
- Categorical enums: PASS — actual gold has exactly the declared 57 causes and 11 demographics; every source cause map entry was observed and audited. `all_other_causes` is an explicitly calculated additional category, not a source recode.
- Detail levels and layout metadata: PASS — `counties` and `states`, default counties, annual partitions, 2000–2025 availability and matching path template/local layout. Every file is nonempty.
- Foreign-key descriptors: PASS — county -> counties, tract -> tracts, demographic -> demographics. County and demographic dimension keys are unique and every populated fact key resolves; tract has no populated key.
- Schema hash/version consistency: PASS — version 1.0.0; independently recomputed hash `71c1f06a43c992908a1dc0d16343986e0d5db63955c498a19a3e5e17f74acecd` matches the emitted contract.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-30T05:43:01.995638+00:00`; contract written at 05:43:02 UTC; validation `2026-10-30T05:43:03.045705+00:00`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 recorded checks pass, including contract/parquet schema, grain uniqueness, contract quality SQL, foreign keys, canonical vocabulary and geography nulling. Independently executed all 29 contract quality SQL statements against current Parquet using in-memory DuckDB, two threads and a 1 GB memory limit: every assertion passes.
- Validator warnings explained: N/A — zero warnings and zero failures.
- §15b quality-check coverage (cross-column invariants authored): PASS — crude-rate formula; 1–4 death rate suppression; zero-death and zero-population rules; no rates/population for race_unknown; no residual-cause rates; population completeness and constancy across causes; cause/race/sex partitions; county/state sums and bounded masked-county race sums; mask enforcement in both directions; full grid; COVID-19 before 2020; tract nulling and year floor.

## Manifest Verification

- Files processed coverage: PASS — exactly 364 fact-input mortality responses, 14 per year, match the actual selected inventory and each actual decoded row count. Population input counts are documented as 8,050 decoded rows per year in `notes.derived_rows`; the 26 additional NCHS comparison files are listed in `notes.injury_cross_check_files`.
- Categorical and recode coverage: PASS — both recorded maps have `unmapped_count: 0`. Observed non-summary source causes exactly equal the 56 map keys, including `All`. The cause mapping's produced values describe source recodes; its additional calculated `all_other_causes` category is separately accounted for by `notes.derived_rows` and the contract. Demographic provenance records effective labels; actual race × ethnicity pair selection was verified directly rather than inferred from those labels.
- Row-count reconciliation: PASS — 13,813,800 mortality rows -> 2,608,320 gold rows, with every subtraction and residual addition accounted for below. Manifest `total_filtered` is the net difference, not the gross number of filtered source rows.
- Metric stats sanity: PASS — independently checked all 520 per-year non-null counts, NULL counts, minima, maxima and means, allowing the documented four-decimal mean rounding. Deaths range 0–112,353; population 0–11,302,748; crude rates 0–4,081.632653061224; adjusted rates 0–7,871.982191499999. NULL totals are respectively 20,748, 237,120, 747,825 and 747,863. Stats describe final masked gold. No unacknowledged read-loss events exist.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all selected files and every request year were inspected. Georgia-rankable none/race-eth/sex feed this topic. Other mortality cause lists feed siblings; NCHS none also supplies a documented comparison. SES and age breakdowns are intentionally outside this topic; population age crosses are not its all-age denominator inputs. Config and request files supply decoding/geography metadata.
- Filter accounting: PASS — the following identical ledger holds for every year 2000–2025. Summary rows, overlapping non-platform race/ethnicity cells and repeated totals have explicit code-backed dispositions; no geography rows were rejected.

| Operation | Rows per year | Rows over 26 years |
| --- | ---: | ---: |
| Read mortality: none (1 file) | 9,177 | 238,602 |
| Read mortality: race × ethnicity (12 files) | 485,415 | 12,620,790 |
| Read mortality: sex (1 file) | 36,708 | 954,408 |
| Total mortality decoded | 531,300 | 13,813,800 |
| Remove summary rows | -208,740 | -5,427,240 |
| Remove non-platform race/ethnicity cells | -215,040 | -5,591,040 |
| Remove duplicate all-race/all-sex totals | -17,920 | -465,920 |
| Preserved source observations | 89,600 | 2,329,600 |
| Add race_unknown for each place/cause | +8,960 | +232,960 |
| Add all_other_causes for each place/group | +1,760 | +45,760 |
| Gold rows | 100,320 | 2,608,320 |

- Join accounting: PASS — race lookup has eight unique race/ethnicity pairs, including its check-only total: 71,680 matched rows per year, with 215,040 other non-summary race/ethnicity cells explicitly excluded; the total's 8,960 matched rows are subsequently checked against none and removed. Population projection produces exactly 1,600 unique `(place, demographic)` keys per year from 8,050 decoded rows. The left population join preserves 100,320 rows; all 91,200 non-race_unknown rows match, while the 9,120 race_unknown rows intentionally have no population. County lookup has 159 distinct names and FIPS codes, all resolving to the dimension. The race-mask lookup has one row per affected place-year and preserves the grid. No unaccounted join multiplication or unmatched required key was found.
- Deduplication accounting: PASS — every directly selected `(place, demographic, cause)` key is unique before residual calculations; independently constructed expected keys and gold keys satisfy a one-to-one full join in every year. All 17,920 repeated totals per year agree with their none-request copy on all three mortality measures. Final deduplication removes no legitimate observation; divergent duplicates would hit the helper's collision guard first.
- Aggregation/unpivot accounting: PASS — race_unknown is total minus the seven disjoint known race groups; all_other_causes is total minus the 55 named causes. Independently recomputed every residual, with no negative results. No wide-to-long metric expansion is required: OASIS response rows already carry cause and demographic headers.
- Detail/category accounting: PASS — every year has 160 places × 11 groups × 57 causes: 627 state rows and 99,693 county rows; each demographic has 9,120 rows and each cause 1,760 rows. Full key/value comparison proves these cells' coverage, not only their aggregate counts.
- Mask accounting: PASS — independently identified the same 52 county-years in 10 counties, distributed 7/9/6/10/7/5/8 in 2000–2006 and none later. Exactly 52 × 7 × 57 = 20,748 death counts are NULL under the race mask. Population remains present. The separate no-population mask, source negative rate codes, race_unknown and residual-cause rate absence all match expected values on every gold row.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate: 3,027 mortality files and 271 population files match, no unanalyzed files. Current relevant source precedes the manifest; gold agrees with a fresh independent derivation.
- Contract freshness: PASS — current output, declared columns and emitted contract agree; no legacy metadata dependency was used.
- Year coverage: PASS — exactly 2000–2025; every file's actual year column equals its partition year.
- Row preservation: PASS — exact ledger above and zero mismatches in all 26 one-to-one expected/gold joins.
- Column coverage: PASS — request Times -> year; Geography -> county FIPS/state NULL; tract -> documented NULL constant; Race/Ethnicity/Sex -> demographic; Cause or singleton request CauseTypes -> cause; Deaths -> num_deaths; published Death Rate and Age-Adjusted Death Rate -> respective gold rates; population-module Population -> num_population. Residual keys/metrics have explicit formulas. YPLL belongs to its separate family; significance flags and redundant percentages are valid exclusions.
- Recode accuracy: PASS — every cause map key is observed; all pair-based race and sex selections agree with bronze and no fallback category is fabricated.
- Asian-family demographic recodes (§5b): PASS — actual bronze separately publishes Asian and Native Hawaiian or Other Pacific Islander, so separate non-Hispanic `asian` and `pacific_islander` are appropriate.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic race groups and race_unknown partition deaths; no combined Asian/Pacific Islander row. Male/female form a separate gender partition.
- Demographic collision aggregation before dedup (§5): N/A — selected pair/sex labels produce unique canonical keys; no alias collision needs aggregation.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in every file footer.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the nine declared fact columns are present; tract_geoid is the health-domain FK, always NULL here.
- Canonical column vocabulary (§16): PASS — count names use num_, rates name their population scale; education-specific vocabulary does not apply.
- Shared categorical utilities applied (§10a): N/A — no grade_level or academic subject; demographic normalization uses the shared normalizer.
- Tidy long format (§9): PASS — causes, groups and years are row values.
- FK keys present in dimension tables (§13): PASS — all 159 county FIPS and 11 demographic keys resolve; both dimensions have unique keys. No school/district keys and no populated tract keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — cause enum and all-total declaration, demographic FK and total, geography layout, metric units and masking explanations agree with the data. This is a data audit, not approval to serve the topic or a test of running API consumers.
- Standards compliance (§1–§16): PASS — required scalar types, natural keys, masks, source suppression, shared geography nulling, one measure family, final-data manifest statistics and validation sequence are coherent. Source zeros are real zeros; a source negative rate code remains NULL rather than being reconstructed from counts.

## Spot Checks

Source row indexes below are zero-based response-header indexes. Shared helper locations are named explicitly because `transform.py` delegates the actual transformations.

### Check 1: Earliest year and state total

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_garank_c01_none.json.gz`, row 0, Georgia/All: 63,657 deaths, crude 773.7286447332741, adjusted 972.5354672. Population none response supplies 8,227,303.
- Transform path: `transform.py:1355` main -> `_rate_topic.build_year`, `read_population`, `attach_geography`, `finish_year`.
- Gold: `year=2000/states.parquet`, demographic=all/cause=all: identical measures, population 8,227,303 and both geography keys NULL. Formula 63,657 / 8,227,303 × 100,000 = 773.7286447332741.
- Result: MATCH — preserved, population-enriched and geography-normalized.

### Check 2: Latest year and sex breakdown

- Bronze: `data/bronze/health/oasis/dtt_mortality/2025/mortality_2025_garank_c01_sex.json.gz`, row 1, Georgia/All/Male: 50,777 deaths, crude 929.5996297492386, adjusted 877.0531952; population sex response supplies 5,462,244.
- Transform path: main -> `_rate_topic.sex_rows`, shared demographic normalization and population join.
- Gold: `year=2025/states.parquet`, male/all: count 50,777, population 5,462,244, identical rates. Crude formula reproduces 929.5996297492386.
- Result: MATCH — preserved and recoded Male -> male.

### Check 3: Singleton cause batch and suppressed rates

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_garank_c12_race-eth.json.gz`, row 1: Georgia/All Races/Hispanic, 2 deaths and both rates -5. This response has no Cause header; the request selects Legal Intervention only.
- Transform path: main -> `_rate_topic.decode_file(fill_dims=['Cause'])`, `_map_causes`, race-pair selection and source-code decoding.
- Gold: `year=2024/states.parquet`, hispanic/legal_intervention: 2 deaths, population 1,327,693, both rates NULL.
- Result: MATCH — correctly fills the singleton cause and preserves suppression.

### Check 4: Formula-level residual cause

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_garank_c01_none.json.gz`, Georgia's All = 96,886; its 55 listed categories sum to 75,681.
- Transform path: main -> `_rate_topic.add_residual_cause`.
- Gold: `year=2024/states.parquet`, all/all_other_causes = 21,205 deaths: 96,886 - 75,681. Both rates NULL because none is published for the residual.
- Result: MATCH — calculated residual, not an additional published cause/rate.

### Check 5: Formula-level unknown-race residual

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_garank_c01_race-eth.json.gz`, Georgia/All: total 63,657; disjoint known groups 535 Hispanic, 44,015 non-Hispanic white, 16,816 black, 309 Asian, 86 American Indian/Alaska Native, 2 Pacific Islander and 4 multiracial; sum 61,767.
- Transform path: main -> `_rate_topic.race_eth_rows` and `add_race_unknown` before cause residuals.
- Gold: `year=2000/states.parquet`, race_unknown/all = 1,890 deaths: 63,657 - 61,767; population and both rates NULL.
- Result: MATCH — exact partition residual with no invented population/rate.

### Check 6: Intentional disposition of an overlapping source row

- Bronze: the same 2000 race-eth file, row 30, Georgia/White/All/All Ethnicities: 46,112 deaths. Its separate White/Not Hispanic observation has 44,015 deaths.
- Transform path: main -> `_rate_topic.race_eth_rows`, inner selection against the eight explicit race/ethnicity pairs; manifest filter for non-platform cells.
- Gold: white/all has 44,015, representing non-Hispanic white. The 46,112 all-ethnicity white observation is intentionally excluded because it overlaps the Hispanic category. It is included in the counted 215,040 excluded non-platform cells per year.
- Result: MATCH — explicit valid exclusion, not accidental join loss.

### Check 7: Prescribed race-quality mask

- Bronze: the same 2000 race-eth file, Catoosa/All: total 465 (row 6210); known groups 1 Hispanic, 309 white, 3 black, 1 Asian and zero in the remaining groups, sum 314. Unknown residual 151; 151 / 465 = 32.47%, above 20%.
- Transform path: `transform.py:532` mask_race -> `_hospital.mask_unknown_race` -> shared unique place-year mask; called after source checks in main.
- Gold: `year=2000/counties.parquet`, county_fips=13047: all/all remains 465, race_unknown/all remains 151, male/female remain 231/234. Seven race groups have NULL deaths and both rates on all 57 causes; their populations remain, e.g. white 51,339 and Asian 381.
- Result: MATCH — quality mask preserves keys, population and unmasked totals.

### Check 8: No residents is not a zero rate

- Bronze: 2000 Baker/Asian/All/Not Hispanic in the mortality race-eth response has a null count cell (=0) and displayed zero rates; the population race-eth response supplies 0 residents.
- Transform path: main -> `_rate_topic.mask_no_population_rates`, before final export and race mask.
- Gold: `year=2000/counties.parquet`, county_fips=13007, asian/all: deaths=0, population=0, both rates NULL. Baker's unknown count is 0, so the race-quality mask does not explain these NULLs.
- Result: MATCH — preserves the real zero count and masks the undefined rates.

### Check 9: Additional comparison inputs do not overwrite source categories

- Bronze: all 26 NCHS none responses, Georgia/Unintentional Injuries, compared with the eight gold Georgia-rankable injury categories from the matching source observations.
- Transform path: `transform.py:595` `_injury_gaps_vs_nchs`, check-only inputs listed in the manifest.
- Gold: sums differ from NCHS by -1 in 2006, -1 in 2008, -22 in 2009 and -2 in 2013, and agree in all other years; independently reproduced the exact documented gap map. Gold retains Georgia-rankable source counts.
- Result: MATCH — known source classification differences are measured and caveated, not silently repaired or merged.

## Notes

- No must-fix transformation defect was found. The independent reconciliation covers every fact-input file, all years and every gold row, rather than extrapolating from the listed examples.
- The audit verifies faithful transformation of cached OASIS responses, not the publisher's death certification, population estimates or age-adjustment method. Published age-adjusted rates were compared directly, not recomputed from unpublished age-specific inputs.
- Only this report was written. Transform, contract, validator, bronze, gold and other review reports were not changed.
