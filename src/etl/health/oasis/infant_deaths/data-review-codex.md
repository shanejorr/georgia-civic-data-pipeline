# Data Review: infant_deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independently reconstructed all 4,347,200 current gold rows from the actual infant-mortality and births responses, with zero missing keys, duplicate keys, or metric mismatches. Race residuals, suppression, both event-specific race masks, the contract, and all 30 quality SQL checks reconcile.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `health/oasis/infant_deaths`.
- Artifact freshness: FRESH — all 4,505 checksummed files across the three shared bronze directories match their profiling reports; no unanalyzed files. Current transform and relevant helpers precede the manifest. Validation follows manifest generation and contract emission.
- Independence: no prior Claude or Codex review report was read. Expected values were reconstructed directly from gzip JSON response arrays and paired request bodies, without calling the transform's row-building, demographic, residual, or masking functions.
- Resource use: gold was scanned lazily with projected columns and year/file filters; collections were limited to one year or small aggregates. Gzipped bronze JSON cannot support Parquet-style predicate pushdown: it was decoded one response at a time, retaining only relevant fields/rows. Audit scripts ran inline and created no supporting files.

## Files Reviewed

- Transform: `src/etl/health/oasis/infant_deaths/transform.py`.
- Contract: `contracts/health/infant_deaths.odcs.yaml`.
- Manifest: `data/gold/health/infant_deaths/_transform_manifest.json`.
- Validation report: `data/gold/health/infant_deaths/_validation.json`.
- Bronze: actual responses, request bodies, configuration, and `bronze-data-structure.md` in `data/bronze/health/oasis/{dtt_infantmortality,dtt_birth,dtt_mortality}/`. The tracker resolves all three as this topic's shared bronze.
- Gold: all 52 Parquet files, `data/gold/health/infant_deaths/year={2000..2025}/{states,counties}.parquet`; county and demographic dimensions were independently checked for unique keys and FK coverage.
- Helpers: relevant decoding, race/ethnicity selection, birth lookup, age reshape, geography, masking, deduplication, export, manifest, contract-hash, and validation paths in `_dtt.py`, `_infant.py`, `_rate_topic.py`, `_births.py`, `src/utils/transformers.py`, `contract_emitter.py`, and the generic validator.
- Supporting instructions: root and ETL/domain instructions; `docs/contract-creation.md`, `docs/codex-review-contract.md`, the cleaning standards/checklist and bronze/transform/review/fix/pipeline skill instructions; `docs/health-data-sources.md`, OASIS/A2.
- Primary source semantics: [OASIS infant mortality definitions](https://oasis.state.ga.us/dtt/content/DefInfantDeath.html) and [known reporting issues](https://oasis.state.ga.us/dtt/content/KDIInfantMort.html), retrieved 2026-10-30. The definitions support the age periods, resident geography, per-1,000-births rate, selected-cause subtotal handling, and ICD-based recodes. The reporting-issues page supports the 2010 under-reporting and birth-race caveats.

## Contract Verification

- Schema/parquet column match: PASS — every file has the same nine columns, in exact contract order: `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `age_at_death`, `death_rate_per_1k_births`, `num_deaths`, `num_births`.
- Column roles and grain: PASS — `year` Int32; geography and categorical/FK columns String; rate Float64; both counts Int64. Actual natural keys are unique across every year. County keys are five-character strings; both geography keys are NULL on state rows; tract keys are always NULL.
- Metric units and derived quality checks: PASS — headline rate is `rate_per_population`, on the published per-1,000 scale; counts are `count`, with numerator/denominator components. Suppressed rates are never reconstructed into gold. Non-negative range checks are present. The period denominator is same-calendar-year live births, not a birth cohort.
- Categorical enums: PASS — 11 demographics, 19 causes and five age periods match actual gold and the manifest. Every manifest `unmapped_count` is zero. `cause` and `age_at_death` carry `all` totals and non-additivity declarations covering their nested deaths and repeated births.
- Detail levels and layout metadata: PASS — `states` and `counties`, default `counties`, 2000-2025 without gaps, partition `year`, path `health/infant_deaths/year={year}/{detail}.parquet`, and local/S3 servers agree with disk.
- Foreign-key descriptors: PASS — county, tract and demographic FKs target the global dimensions. All 159 populated county keys and all 11 demographic keys resolve; county and demographic dimension keys are unique. No populated tract key requires matching.
- Schema hash/version consistency: PASS — version `1.0.0`; independent hash recomputation from the ordered property schema, roles, units, enums and grain equals `df64e86b0267b6c14d2e0319f9bc7197741af613c01b81b551d4c9fb6cc13803`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-30T05:43:43.189265+00:00`; contract mtime `05:43:44.955425+00:00`; validation `2026-10-30T05:43:45.022332+00:00`, `passed: true`, 22 passes, zero failures and zero warnings. Transform mtime is `05:37:43.113173+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all recorded checks pass. Independently executed all 30 contract SQL checks against an in-memory DuckDB view over current Parquet: every assertion passed, with zero violations for each violation-count query.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage: PASS — rate/components, withheld rates, zero/no-birth relationships, structural birth nulls, unknown-race nulls, repeated denominators, age identities, cause bounds, race/sex partitions, county totals, both race-mask halves, mask consistency, full annual grid, tract nulling and minimum year are authored and enforced.

## Manifest Verification

- Files processed coverage: PASS — all 546 gold-feeding infant responses are present and match the manifest's filenames and decoded row counts: 26 `none`, 494 `race-eth` (19 causes/year), 26 `sex`. Auxiliary birth and mortality inputs have explicit code-backed purposes; their counts/check results are represented in notes, rather than as additional primary infant observations.
- Categorical and recode coverage: PASS — every actual selected source race/ethnicity/sex label, cause and age measure stem is accounted for. Hispanic means any race; the six other race groups are non-Hispanic. Unknown race/ethnicity contributes to the residual, not an arbitrary fallback. Published Asian and Pacific Islander buckets remain separate.
- Row-count reconciliation: PASS — 3,997,630 primary decoded rows minus 3,207,230 explicit exclusions = 790,400 selected wide rows; five age rows each = 3,952,000; plus 395,200 derived unknown-race rows = 4,347,200 gold rows. The legacy `total_filtered: 0` is a net-contraction field, not the explicit exclusion ledger; `total_filtered_explicit` and its reasons reconcile exactly.
- Metric stats sanity: PASS — independently recomputed each metric's count, null count, minimum and maximum for every year, with zero manifest mismatches. Overall: deaths 0-1,198, births 0-150,804, rate 0-333.3333333333333. The large rate is a source-backed small-denominator value, not a proportion-scale error.
- Read loss: none recorded. Response array lengths reconcile exactly to header counts times requested measures; births have the documented second display block.

## Row and Join Accounting

### Shared-bronze disposition

| Directory | Actual response inventory | Disposition for this topic |
|---|---:|---|
| `dtt_infantmortality` | 598 | 546 feed gold; 52 SES responses are checked but intentionally excluded pending an SES dimension category. |
| `dtt_birth` | 130 | 52 `none`/`race-eth` responses supply denominators; 26 SES responses support the SES-rate check; 26 mother's-age and 26 payer responses belong to other birth families. |
| `dtt_mortality` | 1,508 | 130 all-cause age/race/ethnicity/sex responses verify deaths under one; the other 1,378 serve other mortality families. |

Configuration and request files are provenance, not fact observations. The complete inventories, including those files, passed the checksum/unanalyzed-file gate.

### Primary row ledger

Every year from 2000 through 2025 has this exact independently observed ledger; no schema-era exception or missing year occurred.

| Breakdown/step | Files/year | Decoded rows/year | Summary exclusions | Non-platform cross cells | Repeated `all` exclusions | Retained wide rows |
|---|---:|---:|---:|---:|---:|---:|
| `none` | 1 | 3,220 | 180 | 0 | 0 | 3,040 |
| `race-eth` | 19 | 137,655 | 40,375 | 72,960 | 3,040 | 21,280 |
| `sex` | 1 | 12,880 | 3,760 | 0 | 3,040 | 6,080 |
| Total | 21 | 153,755 | 44,315 | 72,960 | 6,080 | 30,400 |

- Bronze file/year disposition: PASS — inspected every primary file and both denominator files for each year. The three breakdown shapes are the material source eras; all were reconstructed for all 26 years.
- Filter accounting: PASS — summary rows are checked comparison/subtotal rows, not additional deaths. Race-only rows including Hispanic people and unused cross cells are excluded to construct mutually exclusive platform races; unknowns survive through the residual. The two duplicate total lanes are cross-checked against `none`. No non-Georgia/non-county rows survive summary removal, so geography filtering removes zero additional fact rows.
- Join accounting: PASS — the race-pair lookup has eight unique pairs including its comparison total; it selects 24,320 rows/year from the 97,280 non-summary race/ethnicity cells. After removing 3,040 duplicate totals, 21,280 race rows remain. Birth lookup has exactly 1,280 unique `(place, demographic)` keys/year: 160 places x eight published groups. Its left join matches 121,600 long rows/year; the other 45,600 are precisely male/female/race_unknown rows with no published denominator. Unexpected unmatched birth keys: zero. Geography mapping is one-to-one for 159 counties plus the state. Each mask lookup is unique per place/year; neither mask changes row count. Summary, mortality and SES comparison joins affect checks, not fact production.
- Deduplication accounting: PASS — independently found zero pre-dedup selected natural-key duplicates and zero final duplicate keys in every year. Repeated source totals are explicitly removed before concatenation. The helper's collision guard/dedup therefore changes no legitimate observation; there is no survivor-choice discrepancy to recompute.
- Aggregation/unpivot accounting: PASS — 30,400 selected wide rows x five periods = 152,000; residuals add 160 places x 19 causes x five periods = 15,200; total 167,200/year. Each year writes 1,045 state and 166,155 county rows. All 26 years therefore contribute exactly 4,347,200 rows across 52 nonempty files.

### Metric and masking ledger

The independent reconstruction compared every key and all three metric cells with current gold, including NULLs, at relative/absolute tolerance `1e-12` for rates: zero discrepancies. No death count carries a source suppression code; the only source rate code is `-5`, on 153,968 retained rows.

| Disposition | Independently reproduced count |
|---|---:|
| Source rates suppressed (`-5`) | 153,968 |
| Published zero rates NULLed because live births are zero | 824,565 |
| Derived race_unknown rows, with no rate or births | 395,200 |
| Additional rate cells NULLed by race masks | 77,056 |
| Final rate NULLs: sum of the preceding four rate dispositions | 1,450,789 |
| Race-group death counts NULLed by deaths' unknown share | 72,485 |
| Race-group birth counts NULLed by births' unknown share | 64,505 |
| Structural birth NULLs on sex/race_unknown rows | 1,185,600 |
| Final birth NULLs | 1,250,105 |

The death mask affects 109 place-years; the birth mask 97; 24 overlap, giving 182 unique place-years. Deaths-only cases retain published births; births-only cases retain published deaths. All other years/places keep their race-group counts. The masks use the all-cause/all-age place-year shares and apply to every cause/period of that place's seven known groups; `all`, sex and race_unknown rows remain intact.

## Reconciliation Checks

- Artifact freshness: PASS — checksums, source inventory, runtime chronology, exact file counts and complete value reconstruction agree.
- Contract freshness: PASS — current property order/types, enums, hash, years and layout agree with current transform and gold; no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2000-2025, 167,200 rows per year, no gaps or extra partitions.
- Row preservation: PASS — every primary row is retained, deliberately reshaped, used for a checked comparison, or assigned an explicit exclusion; no unexplained loss or multiplication.
- Column coverage: PASS — request `Times` -> year; geography name -> county FIPS/state NULL; race/ethnicity/sex -> demographic; cause label -> cause; five death/rate pairs -> age rows and metrics; birth-module `Births` -> denominator. Redundant percentages and source dimension labels stay outside facts. Mortality measures other than deaths under one belong to other topics; SES exclusion is explicit.
- Recode accuracy: PASS — all 19 cause mappings were reviewed, including broader ICD-based names for Prematurity -> `prematurity_and_low_birth_weight` and Neural Tube Defects -> `nervous_system_malformations` (OASIS specifies P07 and Q00-Q07). No lowercase-only or unknown fallback creates gold categories.
- Asian-family demographic recodes (§5b): PASS — actual source responses publish separate Asian and Native Hawaiian/Other Pacific Islander rows, including 2000 and 2025. Gold contains `asian` and `pacific_islander`, never the combined rollup.
- Demographic mutual exclusivity (§5a): PASS — Hispanic of any race plus six non-Hispanic races and the unknown residual partition deaths; gender is a separate axis. No synthetic race rollup overlaps the split source groups.
- Demographic collision aggregation before dedup (§5): N/A — selected keys are already unique; no alias collision exists to aggregate. The deliberate unknown residual is explicitly recomputed and verified.
- Fact-table column order (§1): PASS — year -> geography -> demographic -> categoricals -> metrics in every file.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, county names, source crosswalk labels, or other dimension attributes in gold. `tract_geoid` is the required, entirely NULL health FK.
- Canonical column vocabulary (§16): PASS — descriptive count names, categorical `cause`/`age_at_death`, explicit per-1,000 rate name; recorded vocabulary check passes.
- Shared categorical utilities applied (§10a): N/A — neither academic subject nor grade is present; demographic selection uses the shared canonical normalizer after the explicit race/ethnicity mapping.
- Tidy long format (§9): PASS — age periods, causes and demographic values are rows, not wide metric names; year is a partition and a column.
- FK keys present in dimension tables (§13): PASS — county and demographic anti-joins return zero unmatched keys, dimension key duplication is zero; no school/district keys apply.
- Contract-driven API semantics: PASS — correct natural grain, key metric and components, enums, FK joins, per-population unit, and non-additivity for nested causes/ages. Sex rates remain source-published but unpoolable because their birth counts are not published; the contract explains this.
- Standards compliance (§1-§16): PASS — correct types, geographic nulling, real-zero semantics, source suppression, documented masks and caveats, one measure family, year/detail layout, and final-frame manifest statistics. Source-wide recording problems are caveated rather than silently corrected.
- Auxiliary mortality reconciliation: PASS — independently read all 130 comparison files and matched 133,120 race x ethnicity cells plus 12,480 sex cells under age one against infant all-cause responses, including unknown source categories: zero missing keys, duplicate comparison keys or count mismatches.

## Spot Checks

### Check 1: Earliest year, state total and rate

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2000/infantmortality_2000_infantdeathc_c01_none.json.gz`, Georgia/All Causes: 1,125 infant deaths, rate 8.504301286606292; `dtt_birth/2000/birth_2000_none.json.gz`: 132,286 births.
- Transform path: `build_year`, lines 568-627; geography/year assignment in `build_gold`; `_infant.to_long` and `read_births`.
- Gold: `data/gold/health/infant_deaths/year=2000/states.parquet`, demographic/cause/age all: deaths 1,125; births 132,286; rate 8.504301286606292 = 1,125 x 1,000 / 132,286.
- Result: MATCH — preserved, reshaped and enriched by the unique birth lookup.

### Check 2: Latest year and age-period reshape

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2025/infantmortality_2025_infantdeathc_c01_none.json.gz`, Georgia/All Causes: infant 866, early neonatal 444, late neonatal 111, neonatal 555, postneonatal 311; corresponding births response: 125,143.
- Transform path: `build_year`, lines 607-627; `_infant.to_long` projects each source pair to its period.
- Gold: `year=2025/states.parquet`: all 866, early 444, late 111, neonatal 555, postneonatal 311; births 125,143 on each. Headline rate 6.920083424562301. Recompute: 444 + 111 = 555; 555 + 311 = 866.
- Result: MATCH — all five published periods preserved; no synthetic double-counted total.

### Check 3: Sex breakdown keeps its rate without inventing births

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2024/infantmortality_2024_infantdeathc_c01_sex.json.gz`, Georgia/All Causes/Male: 453 deaths, rate 7.013143839115694.
- Transform path: `build_year`, lines 572-625; `sex_rows`; male/female intentionally have no matching published birth-module denominator.
- Gold: `year=2024/states.parquet`, male/all/all: deaths 453, rate 7.013143839115694, births NULL. The inferred 64,593 births are not stored as published data.
- Result: MATCH — correct demographic normalization and intentional unmatched-denominator disposition.

### Check 4: Unknown-race residual recomputation

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2000/infantmortality_2000_infantdeathc_c01_race-eth.json.gz`, Georgia/All Causes: total 1,125; Hispanic 59; non-Hispanic White 396, Black 592, Asian 7, American Indian/Alaska Native 6, Pacific Islander 0, multiracial 4.
- Transform path: `add_race_unknown`, lines 528-555, called at 614; the seven mutually exclusive groups sum to 1,064, so residual = 1,125 - 1,064 = 61.
- Gold: `year=2000/states.parquet`, race_unknown/all/all: deaths 61, rate NULL, births NULL. The same formula in 2024 gives 817 - 814 = 3; in 2025, 866 - 864 = 2, both matching gold.
- Result: MATCH — concrete formula-level verification of every source row collapsed into a residual; all residuals also matched in the full comparison.

### Check 5: Split Asian/Pacific Islander and suppression

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2024/infantmortality_2024_infantdeathc_c01_race-eth.json.gz`, Georgia/All Causes/Not Hispanic: Asian deaths 20, rate 3.3156498673740056; Native Hawaiian/Other Pacific Islander deaths 1, rate code -5.
- Transform path: `race_eth_rows` at line 575 selects the distinct non-Hispanic cells; shared decoder NULLs -5; `map_causes` and age reshape preserve their identities.
- Gold: `year=2024/states.parquet`, all/all: `asian` deaths 20 and rate 3.3156498673740056; `pacific_islander` deaths 1 and rate NULL. No `asian_pacific_islander` row exists.
- Result: MATCH — separate source buckets and source withholding both preserved.

### Check 6: Births-only race mask preserves deaths

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2008/infantmortality_2008_infantdeathc_c01_race-eth.json.gz`, Tift/Black/Not Hispanic: five deaths, rate 263.1578947368421. `dtt_birth/2008/birth_2008_race-eth.json.gz`: group births 19, all births 654, seven known groups sum to 195.
- Transform path: birth lookup and source-rate proof, lines 617-627, then `race_unknown_shares` and `RaceMask.apply`, lines 826-905. Birth unknown share = (654 - 195) / 654 = 70.18348623853211%, exceeding 20%.
- Gold: `year=2008/counties.parquet`, county `13277`, black/all/all: deaths five, births NULL, rate NULL. The published source rate is verified as 5 x 1,000 / 19 before masking.
- Result: MATCH — births and rate validly masked; death count and row retained.

### Check 7: Deaths-only race mask preserves births

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2016/infantmortality_2016_infantdeathc_c01_race-eth.json.gz`, Early/All Causes: one death in all, zero in each known platform race group; residual one, unknown share 100%. The birth response publishes 72 Black/non-Hispanic births.
- Transform path: residual at line 614; separate death and birth shares and `RaceMask.apply`, lines 826-905.
- Gold: `year=2016/counties.parquet`, county `13099`, black/all/all: deaths NULL, rate NULL, births 72. The all and race_unknown death rows keep their values.
- Result: MATCH — the event-specific mask does not null a valid birth denominator merely because deaths lack race.

### Check 8: Summary/subtotal filter has a valid disposition

- Bronze: `data/bronze/health/oasis/dtt_infantmortality/2024/infantmortality_2024_infantdeathc_c01_none.json.gz`: Georgia/Selected Causes Total = 275 deaths; County Summary/All Causes = 817; Georgia/All Causes = 817. The 14 leaf causes sum to 275; the four cause groups sum to 712, leaving 105 of 817 deaths outside those groups.
- Transform path: `check_summary_rows`, lines 393-452, checks the source-defined subtotal and state comparison; `read_breakdown`, lines 470-480, drops summary rows. Primary definitions confirm that selected-cause subtotals omit selected parents.
- Gold: exactly one state all/all/all row with 817; no Selected Causes Total or County Summary pseudo-category or duplicate geography. The 19 legitimate cause rows remain, including `all`.
- Result: MATCH — summary rows are comparison/subtotal lanes, not lost fact observations; no fabricated residual cause is added.

## Notes

- No transform, bronze, gold, contract, validation, helper, or tracking file was edited; this audit writes only this report.
- Review covers the current on-disk snapshot. It does not approve the topic, change source suppression policy, add SES categories, or certify the underlying government's records.
- Source limitations remain material: period deaths use births from the same calendar year; deaths carry the infant's race while births carry the mother's; small-group series have recording breaks, and OASIS identifies 2010 under-reporting. These are disclosed in the current contract and are not newly introduced transformation defects.
