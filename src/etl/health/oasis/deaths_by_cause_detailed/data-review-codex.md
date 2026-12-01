# Data Review: deaths_by_cause_detailed

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 3,843,840 gold rows and 15,375,360 metric cells reconcile to an independent reconstruction from the actual mortality and population responses, including derived unknown-race counts and both quality masks. No required transform changes were found.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass the checksum gate; current transform and shared helpers predate the manifest; validation is newer and passing.
- Coverage: every in-scope response, year, geography, demographic, cause, and metric, rather than sampled value reconciliation. The three request shapes (`none`, `race-eth`, `sex`) are stable throughout 2000–2025.
- Method: independently indexed raw response headers and measure arrays, selected platform race/ethnicity pairs explicitly, recomputed residuals and masks, and compared every expected key and four metrics to gold. The audit did not call the transform's builder or decoder. Numeric comparison tolerance was relative 1e-12 / absolute 1e-10; counts, keys, and NULL placement matched exactly.
- Memory: gold used projected Polars lazy scans, with year and trace filters applied before collection. Gzipped JSON response arrays require decompression; these were read one response at a time with only the required headers and measures retained. Reconciliation held one year at a time.

## Files Reviewed

- Transform: `src/etl/health/oasis/deaths_by_cause_detailed/transform.py`
- Shared implementation: `src/etl/health/oasis/_rate_topic.py`, `_dtt.py`, and the race-mask and quality-check functions in `_hospital.py`.
- Contract: `contracts/health/deaths_by_cause_detailed.odcs.yaml`
- Bronze mortality: `data/bronze/health/oasis/dtt_mortality/{2000..2025}/mortality_{year}_detailed_c{batch}_{breakdown}.json.gz`, with paired `.request.json` files: 520 in-scope responses, all read directly.
- Bronze population: `data/bronze/health/oasis/dtt_population/{2000..2025}/population_{year}_{none,race-eth,sex}.json.gz`, with paired requests: 78 in-scope responses, all read directly.
- Bronze context: both `bronze-data-structure.md` files and mortality `config/data/{geographies,causes}.json` / page configuration through the implementation and source inventory.
- Gold files: all 52 `data/gold/health/deaths_by_cause_detailed/year={2000..2025}/{counties,states}.parquet` files.
- Manifest: `data/gold/health/deaths_by_cause_detailed/_transform_manifest.json`
- Validation report: `data/gold/health/deaths_by_cause_detailed/_validation.json`
- Dimensions: current counties and demographics schema/FK evidence; county name/FIPS mapping checked directly against `data/gold/_dimensions/counties.parquet`.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, root and ETL `CLAUDE.md` instructions, `src/etl/health/CLAUDE.md`, data-cleaning standards and review checklist, and the bronze-structure, transform, Claude-review, fix-from-reviews, and full-pipeline skill instructions. No previous topic review was read.
- External semantic reference: [Georgia DPH OASIS mortality definitions](https://oasis.state.ga.us/dtt/content/DefMort.html), fetched through Tavily, to verify the cause-code meanings, population-rate interpretation, nested causes, and separate Asian/Pacific Islander classifications.

## Contract Verification

- Schema/parquet column match: PASS — every file has the same nine columns, in exactly the contract order; all physical types agree.
- Column roles and grain: PASS — natural grain is `year, county_fips, tract_geoid, demographic, cause`; county FIPS is NULL statewide and tract GEOID is always NULL. No duplicate natural keys exist in gold.
- Metric units and derived quality checks: PASS — the two rates use `rate_per_population`, the two counts use `count`, with non-negative checks. The age-adjusted rate alone is the key metric; it correctly has no count numerator/denominator declaration. Crude pooling declares deaths and population, with the per-100,000 factor documented.
- Categorical enums: PASS — actual gold, contract, and manifest agree on all 84 causes and 11 demographics; the authored cause map equals the manifest map. Both manifest unmapped counts are zero.
- Detail levels and layout metadata: PASS — `counties` and `states`, calendar years 2000–2025, year partitioning, default counties, and `health/deaths_by_cause_detailed/year={year}/{detail}.parquet` match disk. No unexpected parquet files or years exist.
- Foreign-key descriptors: PASS — county, tract, and demographic descriptors are coherent. All 159 county mappings are unique and match the counties dimension by name as well as FIPS; all 11 demographic keys resolve according to current validation. No tract key is populated.
- Schema hash/version consistency: PASS — version `1.0.0`; independently recomputed hash equals `b00318e4832fe3b9674fbf349e53ca4f6c3218adc5441d39e6e1ca1dba1c739b`. Authored schema, actual types, and emitted property order agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-30T05:51:28.012295+00:00` is newer than manifest generation `2026-10-30T05:51:26.888311+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 reported checks pass, including all 30 contract SQL checks. The generic validator executes the contract's literal SQL and checks dimension keys; no per-topic validator is required.
- Validator warnings explained: N/A — zero warnings and zero failures.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover crude-rate arithmetic, suppressed and zero-event rates, no-population rates, unknown-race NULLs, population repetition, nested-cause bounds and complete groups, demographic partitions, county/state totals, race-mask applicability and bounded county sums, full yearly grids, pre-2020 COVID-19 zeros, and geography/year constraints.

## Manifest Verification

- Files processed coverage: PASS — the 520 mortality response names and individual decoded row counts match actual input. Population is accounted for separately by the explicit reader and `notes.derived_rows[year].population_rows_read` (8,050/year), rather than in the mortality-only `files_processed` list; all 78 population responses were independently checked.
- Categorical and recode coverage: PASS — every cause and every actual race/ethnicity/sex label is accounted for. Strict cause mapping preserves all 84 labels without fallback; seven disjoint platform race groups plus a residual replace the overlapping source cross-tab.
- Row-count reconciliation: PASS — 20,821,164 decoded mortality rows become 3,843,840 gold rows through the ledger below. Every year has 147,840 rows. The manifest's net filtering differs from gross removals because 349,440 residual rows are added; this is explained, not missing data.
- Metric stats sanity: PASS — all 104 metric/year summaries reproduce their stored count, NULL count, minimum, maximum, and rounded mean. Source-code tallies also reproduce exactly. No unacknowledged read-loss events exist; raw response value-array dimensions agree exactly with header count × requested measures.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 26 years have the same 20 mortality batches plus three population responses. The shared inventory contains 1,508 mortality responses and 130 population responses in total. The other 988 mortality responses belong to the Georgia/NCHS rankable lists, SES, or age-crossed inputs; the other 52 population responses are age-crossed inputs. These are outside this rate topic's declared scope, as specified by `response_files`/`BREAKDOWNS` and health domain conventions. Request sidecars and configuration are decoding/provenance inputs, not additional observations.
- Filter accounting: PASS — summary rows, overlapping race/ethnicity cells, and repeated all-group totals have explicit dispositions and exact counts. No geography is unexpectedly filtered: every retained source place matches Georgia or one of the 159 counties.
- Join accounting: PASS — the eight-pair race/ethnicity lookup is unique; seven groups survive after removing the cross-checked `all` copy. Each year's population right side has exactly 1,600 unique `(place, demographic)` keys, with no duplicate right keys. All 134,400 known-demographic mortality rows/year match exactly one population; the 13,440 residual rows/year intentionally have no population. Every population key is used across 84 causes. The race-mask join uses 52 unique county-year keys and changes no row count. Independent reconstruction confirms no output multiplication or unintended NULL enrichment.
- Deduplication accounting: PASS — no repeated `(place, demographic, cause)` key appeared in the independently retained source records in any year. All final natural keys are unique. The helper's collision guard precedes its count-sorted deduplication, which is therefore a no-op on this input. Repeated all-group source totals are removed explicitly before this step.
- Aggregation/unpivot accounting: PASS — source JSON measure arrays are projected to three mortality metrics, without an observation expansion. The sole added observation family is `race_unknown = all − seven known groups`, 13,440 rows/year. Population joins preserve grain. Cause parents remain published rows; no artificial residual cause is added to this nested list.

The following ledger applies to **each year 2000–2025**, independently checked for every file:

| Input / step | Rows | Disposition |
| --- | ---: | --- |
| `detailed_c01_none` | 13,685 | 245 summaries removed; 13,440 all-group observations kept |
| `detailed_c01..c16_race-eth` | 43,470 each | Sixteen batches; five causes each |
| `detailed_c17_race-eth` | 36,225 | Last batch; four causes |
| All 17 race/ethnicity batches | 731,745 | Remove 301,665 summaries, 322,560 overlapping/non-platform cells, and 13,440 repeated all-group totals; keep 94,080 observations |
| `detailed_c01_sex` | 44,436 | First sex batch |
| `detailed_c02_sex` | 10,948 | Last sex batch |
| Both sex batches | 55,384 | Remove 15,064 summaries and 13,440 repeated all-group totals; keep 26,880 observations |
| Total mortality read | 800,814 | Gross removals 666,414; 134,400 published observations remain |
| Add unknown-race residual | +13,440 | One per place and cause |
| Final gold | 147,840 | 146,916 county rows + 924 state rows |
| Population read | 8,050 | 161 none + 7,245 race/ethnicity + 644 sex; select 1,600 unique denominator keys |

Across all years: `20,821,164 − 8,241,324 summaries − 8,386,560 non-platform cross-tab cells − 698,880 repeated totals + 349,440 residuals = 3,843,840` gold rows. Net filtered is 16,977,324, exactly the manifest. Each demographic has 13,440 rows/year (84 statewide + 13,356 county); each cause has 1,760 rows/year (160 places × 11 demographics). This also reconciles every major category and detail level.

Race masking affects 7, 9, 6, 10, 7, 5, and 8 county-years respectively in 2000–2006, and none thereafter: 52 county-years across 10 counties. It NULLs 30,576 death-count cells and 27,611 previously published cells in each rate. It preserves populations, all-group rows, sex rows, residual rows, and every key.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate confirms all 3,027 mortality and 271 population data/configuration files, with no unanalyzed files; no current topic/shared implementation is newer than the manifest.
- Contract freshness: PASS — column declarations, runtime output, version, hash, and layout agree; no legacy metadata dependency was used.
- Year coverage: PASS — exact years 2000–2025 across requests, manifest, contract, and both gold detail files/year.
- Row preservation: PASS — every retained and derived key is present exactly once, with no extra gold keys; all 26 yearly death-count accounting sums agree between independently reconstructed and gold frames. These overlapping cause/demographic sums are accounting checks, not distinct death totals.
- Column coverage: PASS — every in-scope key, categorical, and metric has lineage in the table below. YPLL belongs to its separate event family; significance flags and derivable percentages are valid exclusions. SES and age inputs are out of scope under domain decisions.
- Recode accuracy: PASS — every authored cause entry was reviewed against its source label; the ICD-based corrections preserve the more precise underlying meaning. The source definitions confirm, for example, A39 meningococcal infection, C15 esophageal cancer, C43 melanoma, F10–F19 substance-use disorders, and Q00–Q07 nervous-system malformations.
- Asian-family demographic recodes (§5b): PASS — source explicitly separates Asian and Native Hawaiian/Other Pacific Islander throughout the reviewed years; `asian` and `pacific_islander` correctly stay separate.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic groups and unknown race/ethnicity form the race partition; male/female form the gender partition. No combined Asian/Pacific Islander row exists.
- Demographic collision aggregation before dedup (§5): N/A — the retained pairs are one-to-one with canonical groups; duplicate all-group lanes are deliberately compared and removed, not collapsed by deduplication.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — exact order shown in the lineage table.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the nine contract columns exist; `tract_geoid` is the domain's nullable FK slot, not a leaked attribute.
- Canonical column vocabulary (§16): PASS — count prefixes and rate names agree with the health schema; no education-specific vocabulary applies.
- Shared categorical utilities applied (§10a): N/A — neither grade nor academic subject is present; demographics use the shared normalizer.
- Tidy long format (§9): PASS — years, places, causes, and demographic categories are rows, not metric-column names.
- FK keys present in dimension tables (§13): PASS — 159 county keys and 11 demographic keys resolve; tract is unpopulated; education keys are inapplicable.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract declares the correct independent cause filter and demographic FK. `cause` is non-additive because parent and child rows overlap and population repeats; adjusted rates are explicitly unsuitable for summing/averaging.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — `year` Int32, IDs/categoricals String, rates Float64, counts Int64; leading zeros and aggregate geography NULLs preserved; source suppression codes become NULL, while source JSON null is a documented real zero. Shared geography nulling, pre-export checks, final-frame statistics, and self-validation are present.

| Gold column | Source and transformation |
| --- | --- |
| `year` | Request `Times`, checked against the filename/folder, then Int32 |
| `county_fips` | Source residence geography → validated page county map; Georgia → NULL |
| `tract_geoid` | Documented NULL constant for this state/county topic |
| `demographic` | Selected race × ethnicity pair or source sex → canonical shared alias; `all` from the unstratified request; residual explicitly derived |
| `cause` | Source Cause header → strict 84-entry authored map |
| `age_adjusted_death_rate_per_100k` | Source Age-Adjusted Death Rate, unchanged numeric scale; negative codes and the two justified masks → NULL |
| `death_rate_per_100k` | Source Death Rate, unchanged per-100,000 scale; same relevant NULL/mask handling |
| `num_deaths` | Source Deaths, or all minus seven groups for unknown; JSON null → 0; quality race mask → NULL |
| `num_population` | Corresponding Population response at the same year/place/group; repeated across causes; unknown group → NULL |

Independent crude-rate arithmetic found zero violations. Global gold ranges/NULL counts are: adjusted rate 0–7,871.9821915 / 1,003,268 NULLs; crude rate 0–4,081.632653061224 / 1,003,230 NULLs; deaths 0–112,353 / 30,576 NULLs; population 0–11,302,748 / 349,440 NULLs. The extreme adjusted rate remains source-backed rather than being clipped. Reconstructed source codes match the manifest: adjusted `-5` 569,535, `-2` 5,364, `-3` 19; crude `-5` 574,855 and `-2` 25. The no-population mask additionally removes 51,299 published zero-rate cells per rate.

## Spot Checks

### Check 1: Earliest year, unstratified state row and crude-rate formula

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_detailed_c01_none.json.gz`, header `Georgia / All Causes`: deaths 63,657, crude 773.7286447332741, adjusted 972.5354672. Population `2000/population_2000_none.json.gz` is 8,227,303.
- Transform path: `_rate_topic.py:1020` reads/project measures, `:1058` maps causes, `:1370` selects population, `:1700` maps geography; `transform.py:430` delegates the build.
- Gold: `year=2000/states.parquet`, `all/all`: same three source values and population, geography keys NULL. `63,657 × 100,000 / 8,227,303 = 773.7286447332741`.
- Result: MATCH — preserved and denominator joined correctly.

### Check 2: Latest year

- Bronze: `data/bronze/health/oasis/dtt_mortality/2025/mortality_2025_detailed_c01_none.json.gz`, `Georgia / All Causes`: 97,802 deaths, crude 865.293997530512, adjusted 742.8487263000001; corresponding population 11,302,748.
- Transform path: same year-checked read, cause mapping, and population join as Check 1.
- Gold: `year=2025/states.parquet`, `all/all`: all four values match.
- Result: MATCH — latest-year coverage and values preserved.

### Check 3: Race/ethnicity shape, separate Pacific Islander group

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_detailed_c01_race-eth.json.gz`, `Georgia / Native Hawaiian or Other Pacific Islander / All Causes / Not Hispanic`: 44 deaths, crude 598.7209144101238, adjusted 728.1590303; matching population 7,349.
- Transform path: `_rate_topic.py:924` selects the exact pair and shared demographic normalization; `:1370` selects the same population group.
- Gold: `year=2024/states.parquet`, `pacific_islander/all`: all four values match; no combined Asian rollup is created.
- Result: MATCH — recoded without category conflation.

### Check 4: Sex request shape

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_detailed_c01_sex.json.gz`, `Georgia / All Causes / Male`: 50,274 deaths, crude 928.3241914740198, adjusted 899.5345934000001; male population 5,415,565.
- Transform path: `_rate_topic.py:937` selects and normalizes sex; `:1072` removes repeated all-sex totals and joins the selected population.
- Gold: `year=2024/states.parquet`, `male/all`: same values.
- Result: MATCH — third schema shape preserved.

### Check 5: Suppression preserves the count

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_detailed_c01_none.json.gz`, `Appling / Infectious and Parasitic Diseases`: deaths 4, crude `-5`, adjusted `-5`.
- Transform path: `_dtt.py:531` decodes the suppression code; strict cause/geography mappings retain the observation.
- Gold: `year=2000/counties.parquet`, FIPS `13001`, `all/infectious_and_parasitic_diseases`: deaths 4, both rates NULL, population 17,396.
- Result: MATCH — no fabricated rate or dropped small count.

### Check 6: Derived residual and quality-mask arithmetic

- Bronze: the 2000 state all-causes total is 63,657; seven selected known-race counts are 309, 16,816, 535, 4, 86, 2, and 44,015. Their sum is 61,767; residual is **1,890**. For Catoosa, all causes are 465, known groups sum to 314, and residual is **151**; `151/465 = 0.3247311828 > 0.20`.
- Transform path: `_rate_topic.py:943` recomputes the residual; `transform.py:500` and `_hospital.py:1555` apply the all-causes county-year quality mask.
- Gold: `year=2000/states.parquet`, `race_unknown/all`: deaths 1,890, population and rates NULL. In Catoosa (`13047`), `white/all` has NULL deaths and rates but population 51,339; its key and row survive. The independently recomputed mask agrees on every affected cause and county-year.
- Result: MATCH — formula-level aggregation and mask scope verified.

### Check 7: Real zero and zero-population rate mask

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_detailed_c01_race-eth.json.gz`, `Atkinson / Native Hawaiian or Other Pacific Islander / All Causes / Not Hispanic`: deaths JSON null, rates 0 and 0; matching population is 0.
- Transform path: `_dtt.py:531` treats source null as zero; `_rate_topic.py:1422` masks rates on population zero without removing the observation.
- Gold: `year=2000/counties.parquet`, FIPS `13003`, `pacific_islander/all`: deaths 0, population 0, rates NULL.
- Result: MATCH — neither a missing count nor a defined rate on no population is fabricated.

### Check 8: Negative/disposition traces

- Bronze: `2000/mortality_2000_detailed_c01_none.json.gz`, `County Summary / All Causes`: 63,657 deaths and the same rates as Georgia. In `2000/mortality_2000_detailed_c01_race-eth.json.gz`, `Georgia / White / All Causes / All Ethnicities` has 46,112 deaths, whereas `Not Hispanic` has 44,015.
- Transform path: `_rate_topic.py:665` cross-checks summaries; `:1020` removes them; `:924` retains the explicit non-Hispanic White pair and excludes the overlapping race-only row.
- Gold: one Georgia `all/all` row, no `County Summary` geography; `white/all` is 44,015, not 46,112.
- Result: MATCH — intentional filters avoid duplicate state observations and Hispanic double counting.

### Check 9: Cause meaning and county residence key

- Bronze: `2024/mortality_2024_detailed_c01_none.json.gz`, `Georgia / Meningitis`: deaths 3 and both rates `-5`; `Cobb / All Causes`: deaths 4,952, crude 627.7261785394212, adjusted 595.4721267.
- Transform path: `transform.py:204` maps the Detailed label to `meningococcal_infection`, supported by the source's A39 definition; `_rate_topic.py:1700` maps Cobb to `13067`.
- Gold: `year=2024/states.parquet`, `all/meningococcal_infection`: 3 deaths and NULL rates; `year=2024/counties.parquet`, `13067/all/all`: the three Cobb values match.
- Result: MATCH — source-specific meaning and residence geography preserved.

## Notes

- This is an audit of faithful transformation of the supplied OASIS responses. Age-adjusted rates were verified against every published source value, not independently recalculated from underlying vital records and age-standard weights that are outside these responses.
- The race and dementia coding breaks, nested cause overlap, and suppression limitations are documented in the authored contract prose. They do not justify changing source-backed numeric values beyond the declared masks.
- No transform, contract, validation output, bronze, gold, or other review file was edited. Only this report was written; neither the transform nor the write-producing validator was rerun.
- Attribution: Georgia Civic Data (georgiacivicdata.org) and Georgia Department of Public Health OASIS. Documentation is CC BY 4.0; original source data remains under its publisher's terms.
