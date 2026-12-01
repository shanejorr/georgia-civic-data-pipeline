# Data Review: drug_overdose_deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 274,560 gold rows from the actual bronze responses matches every key and all four metric columns, including suppression and the authorized masks. No transformation accuracy fix is required. The existing pooled-rate serving dependency remains open below.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 490 profiled bronze-file checksums match, no unanalyzed files; current transform and directly used helpers predate the manifest; validation follows the manifest and passes.
- Method: decoded the raw response arrays independently using the request measure order and observed header layouts, without invoking the transform or its decoding/mapping helpers. Reconstructed all 26 years, population lookups, residuals and masks, then compared 274,560 natural keys and 1,098,240 metric cells against Parquet. Zero missing keys, extra keys, duplicate keys or metric mismatches (numeric tolerance: relative 1e-12, absolute 1e-10).
- All three consumed request shapes (`none`, `race-eth`, `sex`) were inspected across every year. Their layouts are stable throughout 2000–2025; there is no additional chronological schema era.

## Files Reviewed

- Transform: `src/etl/health/oasis/drug_overdose_deaths/transform.py`.
- Contract: `contracts/health/drug_overdose_deaths.odcs.yaml`.
- Shared bronze, resolved from `topic-status.yaml`:
  - `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/`: all 104 responses inventoried; 78 consumed responses, their request sidecars and saved configuration inspected. Consumed paths are `{year}/mortalitydrugoverdoses_{year}_drugoverdose_c01_{none,race-eth,sex}.json.gz`, 2000–2025. The other 26 responses are the intentionally excluded SES breakdown.
  - `data/bronze/health/oasis/dtt_population/`: all 130 responses inventoried; all 78 all-age `none`, `race-eth` and `sex` responses and their sidecars read independently. Paths are `{year}/population_{year}_{none,race-eth,sex}.json.gz`. The 52 age-specific responses are outside this topic.
- Gold: all 52 files under `data/gold/health/drug_overdose_deaths/year=2000/` through `year=2025/`, each containing `states.parquet` and `counties.parquet`.
- Manifest: `data/gold/health/drug_overdose_deaths/_transform_manifest.json`.
- Validation report: `data/gold/health/drug_overdose_deaths/_validation.json`.
- Supporting source profiles: `bronze-data-structure.md` in both shared bronze directories.
- Supporting implementation: `src/etl/health/oasis/{_dtt,_rate_topic,_overdose,_hospital}.py`; relevant contract emitter/reader, metadata, transformer, demographic and validator code; global counties, tracts and demographics Parquet dimensions.
- Workflow/standards: `CLAUDE.md` (also the `AGENTS.md` target), `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `.claude/skills/data-cleaning-standards/{SKILL.md,code-review-checklist.md}`, and the bronze-data-structure, transform-topic, data-review-claude, fix-from-reviews and full-pipeline skill instructions. No prior review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files have the same nine columns, in declared order, with matching physical types and required-field nullability.
- Column roles and grain: PASS — natural key `year, county_fips, tract_geoid, demographic, drug_type`; geographic FKs are nullable for state rows, and tract is always NULL. Exactly one headline metric: `age_adjusted_death_rate_per_100k`.
- Metric units and derived quality checks: PASS — both published rates retain their per-100,000 scale (`rate_per_population`, not a percentage); counts and population are `count`. All four metrics have non-negative SQL guards. Counts/population correctly have no component tags for the age-adjusted headline, following the explicit domain decision.
- Categorical enums: PASS — the six drug types and eleven demographics match actual source-derived gold values and manifest output sets. No fallback category was introduced.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning, local/S3 paths and `health/drug_overdose_deaths/year={year}/{detail}.parquet` match disk.
- Foreign-key descriptors: PASS — county, tract and demographic descriptors agree with the global dimensions. There are no education joins.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the emitter's schema hash yields `ecfdd55396eaa8875f7df19b592dc159630e126efd00682690111632ebefd1b1`, identical to the contract. The declared column specifications and gold types agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-30T06:05:44.917960+00:00`; validation `2026-10-30T06:05:45.506536+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 validator results pass, zero failures. Independently executed all 29 contract SQL checks on current gold: the non-empty check returns 274,560 (>0); the other 28 checks return zero violations.
- Validator warnings explained: N/A — no warnings; no null-rate spikes reported.
- §15b quality-check coverage (cross-column invariants authored): PASS — covers crude-rate formula, rates on 1–4 deaths, zero deaths, zero population, unknown-race nulls, population presence/constancy, all five drug subset relations, race/sex count and population totals, county/state reconciliation including masked race bounds, both directions of the race mask, full yearly grid, null tract and minimum year.

## Manifest Verification

- Files processed coverage: PASS for the event source — all 78 consumed overdose response filenames match `files_processed` exactly, with correct year, request shape and row count. Population coverage was verified separately against all 78 actual consumed responses: the manifest records 8,050 population rows read per year in `notes.derived_rows`, rather than individual population filenames. This provenance limitation does not hide an omitted input in the audited output.
- Categorical and recode coverage: PASS — every drug map entry is source-backed; effective demographic mappings reproduce the seven exclusive race/ethnicity groups, two sexes, total and calculated residual. Both mappings report `unmapped_count: 0`. No unacknowledged read-loss events exist.
- Row-count reconciliation: PASS — event bronze 1,465,100 rows; explicit filters 1,215,500; calculated unknown-race rows +24,960; final gold 274,560. The manifest's net `total_filtered` (1,190,540) is explicit removals minus derived rows, not the explicit removal count; both quantities reconcile.
- Metric stats sanity: PASS — independently recomputed each metric's per-year null/non-null counts, min, max, rounded mean and null share; zero disagreements. Final rates are non-negative, maximum age-adjusted rate 152.7910938 and crude rate 126.09015446043922; maximum death count 2,678. These population rates may exceed 1.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each consumed event response has the following accounting in every year. Counts below are per file, not samples.

| Request shape | Decoded rows | Summary rows removed | Other race/ethnicity cells removed | Duplicate all-group rows removed | Retained observations |
|---|---:|---:|---:|---:|---:|
| none | 1,127 | 167 | 0 | 0 | 960 |
| race-eth | 50,715 | 19,995 | 23,040 | 960 | 6,720 |
| sex | 4,508 | 1,628 | 0 | 960 | 1,920 |
| Total per year | 56,350 | 21,790 | 23,040 | 1,920 | 9,600 |

- Filter accounting: PASS — summary rows are cross-checks; race-only rows including Hispanic people, redundant ethnicity views and unknown cells are excluded in favor of the mutually exclusive platform groups and residual. The two breakdown totals duplicate the `none` request. These are the three reasons in `filtered_explicit_by_reason`, with full-period counts 566,540, 599,040 and 49,920 respectively. No additional geography loss occurs: every selected place is Georgia or a known county.
- Out-of-scope source disposition: PASS — 26 SES responses contain 205,114 rows (7,889/year), intentionally excluded by the explicit domain rule: no SES rate/count topic without group populations. Population's 26 age-race-eth responses (4,144,140 rows) and 26 age-sex responses (368,368 rows) are unused all-age-topic inputs, retained for other purposes. Sidecars/configuration are provenance and lookup inputs, not observations.
- Population accounting: PASS — 8,050 decoded rows/year minus 2,290 summaries, 3,840 unused race/ethnicity views and 320 duplicate totals = 1,600 unique `(place, demographic)` rows/year. Full period: 209,300 read -> 41,600 lookup rows. Those ten groups per place supply six drug-type rows each; the unknown-race residual has no denominator.
- Join accounting: PASS — eight unique `(Race, Ethnicity)` selector pairs, one output label per pair; the inner join retains precisely the selected groups. Population right keys are unique (1,600/year); all 9,600 non-residual event rows/year match, and exactly 960 residual rows/year are intentionally unmatched. Each population key is used by six drug types; no output row multiplies. Geography uses 159 unique county/FIPS pairs plus Georgia; all resolve to the dimension. Race-mask right keys are 33 unique place-years; each flags exactly 42 rows (seven races x six drugs), retaining 274,560 rows. Summary comparison joins operate on unique source header combinations and do not feed duplicate rows into gold.
- Deduplication accounting: PASS — raw response header combinations are unique in every consumed event and population response. Source totals are explicitly reconciled and excluded before concatenation; all 274,560 reconstructed and actual final natural keys are unique. The transform's collision guard precedes `deduplicate_by_levels`, so final deduplication is a no-op on these inputs.
- Aggregation/unpivot accounting: PASS — no wide-to-long unpivot or drug aggregation. Add 960 calculated `race_unknown` rows/year to 9,600 directly retained rows = 10,560/year. This is a residual calculation, not a source rate reconstruction; concrete recomputation appears below. Independently verified 209,300 `Selected Causes Total` rows equal the all-drug row and 9,100 `County Summary` rows equal Georgia, including the unused percent measure in those comparisons.

Every year has 160 places x 11 demographics x 6 drug types. Each drug type has 1,760 rows/year; each demographic has 960 rows/year. Per-year output and count-mask accounting:

| Year | Event rows read | Explicitly removed | Residual rows added | State rows | County rows | Death counts masked |
|---|---:|---:|---:|---:|---:|---:|
| 2000 | 56,350 | 46,750 | 960 | 66 | 10,494 | 210 |
| 2001 | 56,350 | 46,750 | 960 | 66 | 10,494 | 210 |
| 2002 | 56,350 | 46,750 | 960 | 66 | 10,494 | 294 |
| 2003 | 56,350 | 46,750 | 960 | 66 | 10,494 | 126 |
| 2004 | 56,350 | 46,750 | 960 | 66 | 10,494 | 42 |
| 2005 | 56,350 | 46,750 | 960 | 66 | 10,494 | 168 |
| 2006 | 56,350 | 46,750 | 960 | 66 | 10,494 | 294 |
| 2007 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2008 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2009 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2010 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2011 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2012 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2013 | 56,350 | 46,750 | 960 | 66 | 10,494 | 42 |
| 2014 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2015 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2016 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2017 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2018 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2019 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2020 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2021 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2022 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2023 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2024 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |
| 2025 | 56,350 | 46,750 | 960 | 66 | 10,494 | 0 |

## Reconciliation Checks

- Artifact freshness: PASS — bronze freshness command succeeds for both shared directories (219 + 271 checksummed files). Transform mtime 05:27:05 UTC; directly used helpers latest 05:37:34 UTC; manifest 06:05:44 UTC. No stale or unexpected Parquet files.
- Contract freshness: PASS — emitted 06:05:45 UTC, after gold/manifest; current columns, enums and hash agree. No legacy metadata dependency.
- Year coverage: PASS — exactly 2000–2025 in bronze requests, manifest, contract and all gold partitions.
- Row preservation: PASS — exact ledger above, no unexplained losses or multiplication; every expected natural key present.
- Column coverage: PASS — `Times` -> year; Geography -> county FK and state nulls; Race/Ethnicity/Sex -> demographic; Cause -> drug_type; three death measures -> age-adjusted rate, crude rate and count; Population -> num_population. Tract NULL is the domain-required constant. The percent-of-deaths measure is deliberately excluded under the source profile/domain rule, and SES/age are excluded breakdowns.
- Recode accuracy: PASS — all six drug labels map one-to-one; no drug-type residual or synthesized stimulant/fentanyl-specific type. Hispanic uses All Races/Hispanic; other known races use Not Hispanic; unknown is the remaining count, with no invented denominator or rate.
- Asian-family demographic recodes (§5b): PASS — actual responses in every year contain separate Asian and Native Hawaiian or Other Pacific Islander labels. Gold retains `asian` and `pacific_islander`; no combined rollup.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — seven known race groups plus unknown partition the count before the authorized mask; the two sexes independently partition it. Drug types intentionally overlap, and the contract declares `drug_type` non-additive.
- Demographic collision aggregation before dedup (§5): N/A — no normalized-label collisions; observed selectors and canonical source groups are unique, so no collision aggregation is needed.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — `year, county_fips, tract_geoid, demographic, drug_type, age_adjusted_death_rate_per_100k, death_rate_per_100k, num_deaths, num_population`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the nine declared fact columns. `tract_geoid` is the authorized geography FK, not a dimension-only crosswalk attribute.
- Canonical column vocabulary (§16): PASS — count prefixes and rate names are consistent; education-specific vocabulary is inapplicable.
- Shared categorical utilities applied (§10a): N/A for grade/subject, neither exists; demographic normalization uses the shared utility through `_rate_topic._normalize_demographic`.
- Tidy long format (§9): PASS — years, drug types and demographics are row values.
- FK keys present in dimension tables (§13): PASS — all 159 populated county keys and all 11 demographic values resolve. Right dimensions have 159/159 unique counties, 57/57 unique demographics and 2,796/2,796 unique tracts; tract has no populated fact keys. No composite school key applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS for schema, grain and joins — correct standalone rates, enum filters and non-additivity declaration. Pooled-rate runtime scaling remains a separate serving dependency below.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — year Int32; counts Int64; rates Float64; IDs/categories String. Counts remain published integers, source codes become NULL, undefined rates are masked without dropping rows, and metric stats are computed after the final masks. `validate_output` and null-spike checks precede export; generic validation ends the transform.

NULL accounting also reconciles exactly: each rate has 64,162 NULL cells = 34,228 source-coded cells + 24,960 residual rows + 3,666 no-population masks + 1,308 additional unknown-race masks. The adjusted source-code total is 34,139 `-5` plus 89 `-2`; crude is 34,228 `-5`. Death counts have exactly 1,386 NULLs from the race mask; population has exactly 24,960 NULLs on residual rows. No other key or metric nullification was found.

## Spot Checks

Source row numbers below are one-based positions in `rowHeaders`; gold keys refer to the corresponding `year={year}/{states|counties}.parquet` file.

### Check 1: Earliest year, published state total

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2000/mortalitydrugoverdoses_2000_drugoverdose_c01_none.json.gz`, row 1, Georgia/all drugs: Deaths 383, crude 4.65523148959021, adjusted 4.5960388. Population module's Georgia total: 8,227,303.
- Transform path: `transform.py:289-306` -> `_rate_topic.build_year`, population join and `finish_year`; geography maps Georgia to NULL keys.
- Gold: `(2000, NULL, NULL, all, all)` contains exactly those three values and population 8,227,303.
- Result: MATCH — preserved, geography recoded and denominator attached.

### Check 2: Newest year and crude-rate formula

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2025/mortalitydrugoverdoses_2025_drugoverdose_c01_none.json.gz`, row 1: 1,679 deaths, crude 14.854794603931715, adjusted 14.752111900000001. Population 11,302,748 from `data/bronze/health/oasis/dtt_population/2025/population_2025_none.json.gz`, row 1.
- Transform path: `transform.py:304-306`; `_rate_topic.build_year:1139-1148`, `finish_year:1294-1308` and `check_crude_rate`.
- Gold: `(2025, NULL, NULL, all, all)` preserves all values. `1679 / 11302748 * 100000 = 14.854794603931715`, reproducing the crude rate. All published, unmasked crude rates also pass this formula independently.
- Result: MATCH — preserved per-100,000 scale; the adjusted rate is independently published, not recomputed as a crude rate.

### Check 3: Race/ethnicity selection

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2000/mortalitydrugoverdoses_2000_drugoverdose_c01_race-eth.json.gz`, row 2: Georgia/All Races/all drugs/Hispanic, count 5, crude 1.132307915285251, adjusted 1.7609588.
- Transform path: `transform.py:304` -> `_rate_topic.race_eth_rows:924-934`, unique pair selection then shared demographic normalization; population joined by the same pair-derived group.
- Gold: `(2000, NULL, NULL, hispanic, all)` = adjusted 1.7609588, crude 1.132307915285251, deaths 5, population 441,576.
- Result: MATCH — Hispanic of any race, without also retaining Hispanic people inside the non-Hispanic race groups.

### Check 4: Sex request shape

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2025/mortalitydrugoverdoses_2025_drugoverdose_c01_sex.json.gz`, row 2: Georgia/all drugs/Male, deaths 1,098, crude 20.101628561448372, adjusted 20.1579951.
- Transform path: `transform.py:304` -> `_rate_topic.sex_rows:937-940`, duplicate All Sexes excluded by `build_year:1121-1126`.
- Gold: `(2025, NULL, NULL, male, all)` preserves those values and population 5,462,244.
- Result: MATCH — preserved sex observation; duplicate total is not added to gold.

### Check 5: Source-suppressed rates

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2000/mortalitydrugoverdoses_2000_drugoverdose_c01_none.json.gz`, row 5: Georgia/Heroin Without F-Codes, Deaths 2, both rate cells `-5`.
- Transform path: `transform.py:304-306` -> `_dtt.decode_cell:531-545`, then drug map `Heroin Without F-Codes -> heroin`.
- Gold: `(2000, NULL, NULL, all, heroin)` retains 2 deaths and population 8,227,303; both rates are NULL.
- Result: MATCH — suppression inherited; no replacement rate calculated from the available count.

### Check 6: Calculated unknown-race residual

- Bronze: 2000 Georgia/all-drug total is 383. The race-eth response supplies Hispanic 5, non-Hispanic White 294, Black 71, Asian 2, Native American 1, Pacific Islander 0 and Multiracial 0.
- Transform path: `transform.py:304` -> `_rate_topic.add_race_unknown:943-974`, after selecting the seven exclusive groups.
- Gold: `(2000, NULL, NULL, race_unknown, all)` has `383 - (5 + 294 + 71 + 2 + 1 + 0 + 0) = 10` deaths; both rates and population NULL.
- Result: MATCH — exact residual recomputation; no suppressed source count is revealed because the contributing counts are all published.

### Check 7: Zero population and source NULL meaning zero

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2000/mortalitydrugoverdoses_2000_drugoverdose_c01_race-eth.json.gz`, row 808: Atkinson/Native Hawaiian or Other Pacific Islander/all drugs/Not Hispanic, raw Deaths `null` (= OASIS zero), both rates 0. Matching population is 0.
- Transform path: `transform.py:304` -> `_dtt.decode_cell` and `_rate_topic.mask_no_population_rates:1422-1461`.
- Gold: `(2000, 13003, NULL, pacific_islander, all)` has deaths 0, population 0 and both rates NULL.
- Result: MATCH — keeps the real zero count, masks undefined rates, preserves the row. Across all years, exactly 3,666 cells per rate receive this mask.

### Check 8: Authorized unknown-race quality mask

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2006/mortalitydrugoverdoses_2006_drugoverdose_c01_race-eth.json.gz`, row 36,263: Polk/White/all drugs/Not Hispanic, deaths 5, crude 16.49892756970797, adjusted 16.574536600000002. Polk's all-drug total is 7 and calculated unknown count 2: `2/7 > 0.20`.
- Transform path: `transform.py:1079` -> topic `mask_race` -> `_hospital.mask_unknown_race` -> `_rate_topic.mask_unknown_race:1573-1615`.
- Gold: `(2006, 13233, NULL, white, all)` has count and both rates NULL, population 30,305 retained. Polk's total (7), unknown (2), male (3) and female (4) counts remain. The same mask is applied to all six drug types' seven known race groups.
- Result: MATCH — deliberate source-to-gold difference required by the dated domain decision. Exactly 33 county-years in 28 counties are affected; Georgia is never masked.

### Check 9: Intentionally excluded duplicate summary

- Bronze: `data/bronze/health/oasis/dtt_mortalitydrugoverdoses/2000/mortalitydrugoverdoses_2000_drugoverdose_c01_none.json.gz`, row 7: Georgia/Selected Causes Total, count 383 and rates 4.65523148959021 / 4.5960388, identical to row 1.
- Transform path: `transform.py:300-304` -> `_overdose.check_selected_total_is_total`; `_rate_topic._read_breakdown:1052-1054` removes summaries after checking.
- Gold: exactly one `(2000, NULL, NULL, all, all)` row; no `selected_causes_total` drug type.
- Result: MATCH — cross-checked and filtered; retaining it would duplicate the total.

### Check 10: Overlapping drug categories

- Bronze: 2020 Georgia/all-group `none` response publishes any opioid 1,300, natural/semi-synthetic/synthetic opioid 1,165, heroin 393, with all overdoses 1,907.
- Transform path: `transform.py:202-229,289-306,1044-1057` — one-to-one drug recodes, no residual/sum, explicit non-additivity.
- Gold: preserves those four counts separately. `1165 + 393 - 1300 = 258` demonstrates why the opioid subtypes cannot be summed into an exclusive partition.
- Result: MATCH — overlapping source categories are preserved and disclosed rather than collapsed or completed with an invented residual.

## Needs Follow-up

- **Existing serving dependency: pooled crude-rate scale.** Before approving/serving this topic, merge and verify the shared `fix-weighted-rate-scale` work explicitly required by `src/etl/health/CLAUDE.md:369-371` and the transform's opening documentation. The current pooled branch in `src/mcp/tools.py:1802-1814` computes count/population without the per-100,000 multiplier: the 2025 state inputs would yield approximately 0.000148547946 instead of the stored/published 14.854794604. The topic is currently `approved: false`. This requires shared consumer work, not a correction to the audited bronze-to-gold values; this PASS does not clear that serving dependency.

## Notes

- The event manifest names 78 source responses and counts the population dependency separately. The audit read all 78 required population responses directly, so this report does not infer denominator correctness from the manifest alone.
- The custom JSON decoder is appropriate here: `read_bronze_file` does not support this gzipped, request-dependent OASIS representation. The independent read verified exact header/measure/value cardinality in every consumed response; no silently skipped rows or default-created observations were found.
- All source-to-gold discrepancies are fully explained by source negative codes, calculated residual rows, no-population masks or the authorized unknown-race mask. No deeper checks were deferred because of an early-stop condition.
- Review was local and read-only apart from this report. The transform, gold, bronze, contracts, validator outputs and approval tracker were not changed or regenerated. The PASS is an accuracy review, not approval to publish the topic.
