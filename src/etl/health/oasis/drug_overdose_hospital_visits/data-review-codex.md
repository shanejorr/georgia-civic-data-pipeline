# Data Review: drug_overdose_hospital_visits

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 184,800 gold rows and 739,200 metric cells found no missing keys, extra keys, or value mismatches. The documented fentanyl exclusions, population handling, and race-quality mask are accurate.

## Summary

- Review date: 2026-10-30 (UTC).
- Review mode: Contract-and-manifest-first, followed by exhaustive source reconstruction.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `health oasis drug_overdose_hospital_visits`.
- Artifact freshness: FRESH — both shared bronze inventories pass the repository checksum gate; transform and helper mtimes precede the manifest; the contract and passing validation follow it.
- Independence: no prior Claude, Codex, or Kimi topic review was read. The reconstruction read gzipped source JSON, indexed values using each saved request's measure order, and applied explicit source-header selections independently of the transform's build functions.
- Only this report was written. No transform, validator, contract, bronze, gold, or supporting documentation was modified.

## Files Reviewed

- Transform: `src/etl/health/oasis/drug_overdose_hospital_visits/transform.py`.
- Shared execution paths: `src/etl/health/oasis/_rate_topic.py`, `_hospital.py`, `_overdose.py`, and `_dtt.py`.
- Contract: `contracts/health/drug_overdose_hospital_visits.odcs.yaml`.
- Bronze visit files: all 50 `data/bronze/health/oasis/dtt_erinpatientdrugoverdoses/{2016..2025}/erinpatientdrugoverdoses_{year}_drugoverdose_c01_{none,payer,race-eth,ses,sex}.json.gz` responses, their saved request bodies, and the cached geography/drug configuration. All 531,300 decoded source rows were accounted for.
- Bronze denominators: all 30 `data/bronze/health/oasis/dtt_population/{2016..2025}/population_{year}_{none,race-eth,sex}.json.gz` responses and request bodies, totaling 80,500 decoded rows. Population years before 2016 and age-specific requests are outside this topic's all-age, 2016–2025 scope.
- Gold files: all 20 files at `data/gold/health/drug_overdose_hospital_visits/year={2016..2025}/{counties,states}.parquet`.
- Manifest: `data/gold/health/drug_overdose_hospital_visits/_transform_manifest.json`.
- Validation report: `data/gold/health/drug_overdose_hospital_visits/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet` and `demographics.parquet`; contract FK descriptors were also inspected.
- Supporting docs: both shared bronze directories' `bronze-data-structure.md`; `docs/codex-review-contract.md`; `docs/contract-creation.md`; repository and health ETL instructions; data-cleaning standards and checklist; bronze profiling, transform, review, fix-from-reviews, and full-pipeline workflow instructions.

## Contract Verification

- Schema/parquet column match: PASS — all ten columns, in order, match the contract and `STANDARD_COLUMNS` minus the internal `detail_level`. The saved validator independently reports agreement for all 20 files.
- Column roles and grain: PASS — natural key is `year, county_fips, tract_geoid, demographic, drug_type, setting`; 184,800 rows have 184,800 distinct natural keys. Year is Int32; geography/demographic/categorical columns are strings; visits/population are Int64; both rates are Float64.
- Metric units and derived quality checks: PASS — both rates use `rate_per_population`, preserving their per-100,000 scale; visits and population use `count`. Only the age-adjusted rate is the key metric. Neither count is incorrectly marked as a component of that age-adjusted rate, consistent with the explicit health-domain decision.
- Categorical enums: PASS — actual gold, contract, and manifest agree on 11 demographics, four drug types, and three settings. The fentanyl value-coverage span begins in 2021.
- Detail levels and layout metadata: PASS — `states` and `counties`, default `counties`, year partitions 2016–2025, local/S3 layout and `health/drug_overdose_hospital_visits/year={year}/{detail}.parquet` agree with disk.
- Foreign-key descriptors: PASS — county, tract and demographic descriptors target the corresponding global dimensions; tract keys are always NULL. All 159 populated county keys and 11 demographic keys resolve.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the emitter's schema hash from contract properties and grain yields `8de4e66147ca1dcb419ee752bcfaa52c9f59df3939f10e2133c0b2d574e97212`, exactly the recorded hash. Authored types, keys and categorical sets agree with current gold.
- Additivity metadata: PASS — drug types explicitly overlap; population is explicitly non-additive across settings. The visit counts partition as ER plus inpatient, while population is repeated. The crude-rate pooling declaration references the correct numerator and denominator; its existing serving prerequisite is noted below.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T04:21:39.782721+00:00`; contract mtime `04:21:39.930163+00:00`; validation timestamp `04:21:40.013592+00:00`, with `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing check entries, zero failures and zero warnings. All 30 contract quality SQL checks passed.
- Validator warnings explained: N/A — no warnings. Source-code rates, the deliberate race mask and undefined no-population rates explain the metric NULLs; these were independently reconstructed rather than accepted from the validator alone.
- §15b quality-check coverage (cross-column invariants authored): PASS — enforced crude-rate formula; withholding on 1–4 visits; zero-count rates; no-population rates; unknown-race population/rate NULLs; population completeness/consistency; setting partition; fentanyl start; drug subset bounds; race/sex and population partitions; county/state reconciliation; full grid; race mask in both directions; always-NULL tract and first-year rules.
- The generic validator was not rerun because it writes `_validation.json`; this read-only audit used its fresh saved result and additional in-memory checks.

## Manifest Verification

- Files processed coverage: PASS — all 50 visit responses appear exactly once with correct year and decoded row count. The 30 relevant population inputs are additionally accounted for by the helper's `derived_rows.population_rows_read` notes (8,050 decoded rows per year per setting), rather than being listed as visit observations in `files_processed`.
- Categorical and recode coverage: PASS — every manifest mapping has `unmapped_count: 0`. Four actual drug labels map exactly to `all`, `any_opioid`, `heroin`, `fentanyl`; the three measure prefixes map to `all`, `er`, `inpatient`. Actual race/ethnicity and sex labels support the recorded demographic mapping and explicit exclusions.
- Row-count reconciliation: PASS — 531,300 visit-source rows; 184,800 gold rows; all ten annual totals match manifest and parquet. The explicit flow below explains the reshaping and why source-minus-gold is not the explicit filter count.
- Metric stats sanity: PASS — recomputed non-NULL counts, NULL counts, minima and maxima match every metric/year manifest entry. Counts/rates are non-negative and no categorical fallback values appear.
- Read loss: PASS — no `read_loss` events. Raw value-array lengths equal row-header counts multiplied by requested measure counts in all 80 relevant responses; no repeated block or truncated cell array was silently consumed.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all five visit breakdowns have the same source shape in each year; requests' `Times` match their directory and year. All population requests used by the topic also match their year. Cached configuration and saved requests are provenance/decoding inputs, not additional observations.
- Filter accounting: PASS — payer rows belong to a separate family and SES rows remain in bronze under the documented project decision. Summary rows are cross-checks; unselected race/ethnicity cells would overlap the platform's mutually exclusive groups; duplicate all-group rows repeat the `none` response. Early fentanyl is an explicit code-availability exclusion, not an inferred zero count.
- Join accounting: PASS — the race selector has eight unique `(Race, Ethnicity)` entries including its all-group cross-check, with one selected source cell per place/drug/group. Per-year population lookup has exactly 1,600 unique `(place, demographic)` keys and zero duplicate keys. Across all settings/drugs/years, zero direct-row population lookups are unmatched. Unknown-race rows deliberately have no denominator. All 159 county names/FIPS resolve; Georgia maps to NULL county FIPS, with no out-of-scope geography lost from the selected rows. The race-mask lookup contains 145 unique county-year keys; it changes cells, never row counts. Summary-comparison joins are validation-only, not fact-producing joins.
- Deduplication accounting: PASS — zero duplicate candidate keys before deduplication and zero duplicates after export. The all-group copies intentionally removed from race/sex requests total 1,280 source rows per year; they are distinct from deduplicating fact candidates. The count-sort tie-break never chooses between conflicting observations in this inventory.
- Aggregation/unpivot accounting: PASS — each setting reads its corresponding count/crude/adjusted triple; the three frames are stacked. Per setting, the only new observation lane is `race_unknown = all - seven known race groups`. There is no averaging or synthetic county/state rollup; the statewide row is OASIS's published Georgia row.

### Annual source-to-gold ledger

Each year's five visit files contain:

| Breakdown | Decoded rows | Disposition |
|---|---:|---|
| none | 805 | Direct all-group observations plus summary cross-checks |
| race-eth | 36,225 | Seven selected race groups, all-group cross-checks, other source cells and summaries |
| sex | 3,220 | Male/female observations, all-group cross-checks and summaries |
| payer | 7,245 | Entire response explicitly outside this topic |
| ses | 5,635 | Entire response explicitly retained in bronze only |
| Total | 53,130 | Every row assigned a disposition |

For every year, the independently counted flow is:

```text
53,130 source rows
- 7,245 payer rows
- 5,635 SES rows
- 17,210 summary rows from the three retained breakdowns
- 15,360 race/ethnicity cells outside the platform selection
- 1,280 duplicate all-group rows in race and sex requests
= 6,400 directly selected place × group × drug observations
+ 640 derived race_unknown observations
= 7,040 observations per setting before the fentanyl exclusion
× 3 setting triples
= 21,120 rows
- 5,280 early-fentanyl rows in each of 2016–2020 only
= 15,840 rows in 2016–2020; 21,120 in 2021–2025
```

Over all years: `531,300 - 493,700 explicit filters + 19,200 derived unknown-race rows + 128,000 additional setting rows = 184,800`. The 128,000 is the two additional settings on the 6,400 direct observations per year; the derived-row term already includes all three settings. The manifest's 346,500 `total_filtered` is source-minus-gold, whereas 493,700 `total_filtered_explicit` records actual exclusions at their respective stages. They describe different quantities and reconcile through the additions above.

| Year | Source rows | County gold rows | State gold rows | Total gold | Masked county-years |
|---|---:|---:|---:|---:|---:|
| 2016 | 53,130 | 15,741 | 99 | 15,840 | 36 |
| 2017 | 53,130 | 15,741 | 99 | 15,840 | 32 |
| 2018 | 53,130 | 15,741 | 99 | 15,840 | 17 |
| 2019 | 53,130 | 15,741 | 99 | 15,840 | 13 |
| 2020 | 53,130 | 15,741 | 99 | 15,840 | 11 |
| 2021 | 53,130 | 20,988 | 132 | 21,120 | 11 |
| 2022 | 53,130 | 20,988 | 132 | 21,120 | 8 |
| 2023 | 53,130 | 20,988 | 132 | 21,120 | 5 |
| 2024 | 53,130 | 20,988 | 132 | 21,120 | 4 |
| 2025 | 53,130 | 20,988 | 132 | 21,120 | 8 |
| Total | 531,300 | 183,645 | 1,155 | 184,800 | 145 |

## Reconciliation Checks

- Artifact freshness: PASS — `scripts/check_bronze_freshness.py health oasis drug_overdose_hospital_visits` reports all 111 overdose-bronze and 271 population-bronze checksums matching, with no unanalyzed files. Current transform and all four executed shared helpers predate the manifest.
- Contract freshness: PASS — contract follows the manifest, schema matches authored declarations and gold, and there is no legacy metadata dependency.
- Year coverage: PASS — 2016–2025, exactly ten partitions and two nonempty files per year. All years have the intended grid; fentanyl begins in 2021 only.
- Row preservation: PASS — independent reconstruction produces exactly the exported 184,800 keys, zero missing keys and zero extra keys. All 739,200 corresponding metric cells match, including NULLs; floating comparison used relative tolerance `1e-12` and absolute tolerance `1e-10`.
- Column coverage: PASS — every relevant bronze field has a disposition. `Times` supplies year; Geography supplies county/state identity; Race/Ethnicity and Sex supply demographic; Cause supplies drug_type; each of the nine measures supplies its setting's three metrics; population responses supply the denominator. Payer and SES belong to explicitly excluded scopes. No measure family is silently lost within the selected scope.
- Recode accuracy: PASS — all explicit drug, setting, race/ethnicity and sex mappings agree with actual source labels; no fallback, unknown sentinel or lowercase-only recode introduces a category.
- Asian-family demographic recodes (§5b): PASS — every year's source has separate `Asian` and `Native Hawaiian or Other Pacific Islander` rows. Gold uses `asian` and `pacific_islander`, with no combined rollup.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic includes any race; other known race groups are non-Hispanic; race_unknown is the residual. Male/female is a separate partition; the all-group lane is retained only once.
- Demographic collision aggregation before dedup (§5): N/A — the actual selected labels are one-to-one at the natural grain; no alias collisions require aggregation.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is `year, county_fips, tract_geoid, demographic, drug_type, setting, age_adjusted_visit_rate_per_100k, visit_rate_per_100k, num_visits, num_population`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no forbidden columns or descriptive names in facts.
- Canonical column vocabulary (§16): PASS — year, geography, demographic, drug/setting axes, `num_` counts and per-100,000 rates are coherent; education-specific names are inapplicable.
- Shared categorical utilities applied (§10a): N/A for grade/subject utilities — neither field exists. Demographic normalization uses the shared `normalize_demographic_column` path in `_rate_topic.py:918`.
- Tidy long format (§9): PASS — drugs, demographics, settings and years are row values rather than metric column families.
- FK keys present in dimension tables (§13): PASS — 159/159 county keys and 11/11 demographic keys resolve; dimension primary keys are unique. No school/district keys exist; all tract keys are NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — enums, total markers, grain, units, NULL semantics and population additivity declarations match the actual fact model. This is schema verification, not approval or a live API test.
- Standards compliance (catch-all for §1–§16): PASS — correct types, leading-zero-safe string IDs, geography nulling through the shared health rules, source withholding preserved, nonempty year-partitioned outputs, final-frame manifest stats, and validation calls in the proper pipeline order.

### Metric and formula reconciliation

| Metric | Minimum | Maximum | NULL cells |
|---|---:|---:|---:|
| age_adjusted_visit_rate_per_100k | 0 | 19,096.7097312 | 91,844 |
| visit_rate_per_100k | 0 | 61,111.1111111 | 57,221 |
| num_visits | 0 | 27,470 | 9,891 |
| num_population | 0 | 11,302,748 | 16,800 |

- All 127,579 non-NULL crude rates reproduce `visits × 100,000 / population`; zero discrepancies above absolute tolerance `1e-7`.
- All 531,300 decoded source rows, including excluded breakdowns and summaries, satisfy combined visits = ER visits + inpatient visits.
- Only source rate codes `-5`, `-2`, `-3` appear in these responses; all become NULL in the appropriate metric. No count is coded. Source JSON `null` means zero under the OASIS decoder/profile convention.
- There are 2,325 gold rows with zero population; both rates are NULL. The recorded no-population mask changes 2,323 crude-rate cells; source withholding and the subsequent race mask account for the distinction between this event count and row count.
- Independently recomputed unknown shares select exactly the manifest's 145 county-years, distributed as in the ledger. Their race-group rows remain, their population remains, and their count/adjusted/crude cells are NULL. The final 9,891 NULL visit counts equal the manifest's race-mask count.
- The largest crude rate is Johnson County's 2019 non-Hispanic Asian all-drug combined row: 11 visits / 18 residents × 100,000 = 61,111.1111111. Visits can repeat per resident, so this is an unbounded event rate, not an impossible proportion. Its published value is preserved; the age-adjusted rate is NULL.

## Spot Checks

### Check 1: Earliest year, statewide encounter and population

- Bronze: `data/bronze/health/oasis/dtt_erinpatientdrugoverdoses/2016/erinpatientdrugoverdoses_2016_drugoverdose_c01_none.json.gz`, Georgia / any drug overdose: combined 24,384, ER 14,713, inpatient 9,671; combined crude 236.31030302842353 and adjusted 235.9804958. Population's 2016 `none` response gives 10,318,636.
- Transform path: `_measures` at `transform.py:231`, `build_setting` at `:555`, population join in `_rate_topic.py:1140`, and export in `main` at `transform.py:1550`.
- Gold: `year=2016/states.parquet`, `demographic=all, drug_type=all, setting=all`: 24,384 visits, population 10,318,636, crude 236.31030302842353, adjusted 235.9804958. The ER/inpatient rows retain 14,713/9,671; their sum is 24,384.
- Result: MATCH — preserved and reshaped; the statewide county/tract keys are NULL.

### Check 2: Latest year, setting expansion

- Bronze: `data/bronze/health/oasis/dtt_erinpatientdrugoverdoses/2025/erinpatientdrugoverdoses_2025_drugoverdose_c01_none.json.gz`, Georgia / any drug overdose: 25,269 combined visits, 15,992 ER, 9,277 inpatient; combined crude 223.56510115947026 and adjusted 224.6480364. Population is 11,302,748.
- Transform path: setting triples at `transform.py:246` and `build_gold` at `:591`.
- Gold: `year=2025/states.parquet` retains all three settings and the combined row's four metrics exactly. `15,992 + 9,277 = 25,269`.
- Result: MATCH — all nine source measures retain their setting-specific meaning.

### Check 3: First identifiable fentanyl year and earlier-row disposition

- Bronze: the 2021 `none` response's Georgia / fentanyl row has 518 combined, 336 ER and 182 inpatient visits, crude 4.799390125375265, adjusted 4.992307500000001. The corresponding 2020 row has JSON-null (zero) counts in all three settings; every pre-2021 fentanyl count in every breakdown is zero.
- Transform path: `DROP` at `transform.py:322`, `build_setting` at `:555`, `_overdose.fentanyl_drop_rules`, and `_hospital.drop_rate_rows`.
- Gold: `year=2021/states.parquet`, `all/fentanyl/all`, retains 518, population 10,793,038 and both rates exactly; 2016–2020 gold has no fentanyl rows.
- Result: MATCH — 2021 preserved; 26,400 early-fentanyl rows across the three settings are explicitly excluded under the documented code-availability decision.

### Check 4: Suppressed rate, count retained

- Bronze: the 2016 `none` response, Appling / any opioid overdose / inpatient triple: count 3, crude `-5`, adjusted `-5`.
- Transform path: decoder cell-code handling, `build_setting` at `transform.py:555`, and `_rate_topic.finish_year`.
- Gold: `year=2016/counties.parquet`, `county_fips=13001, demographic=all, drug_type=any_opioid, setting=inpatient`: count 3, population 18,477, both rates NULL.
- Result: MATCH — withholding preserved; the hidden rate is never recomputed from the published count.

### Check 5: Derived unknown-race formula and split Asian convention

- Bronze: the 2016 `race-eth` response, Georgia / any drug overdose / combined visits: Hispanic 647; non-Hispanic White 12,877, Black 6,184, Asian 166, American Indian/Alaska Native 37, Native Hawaiian/Other Pacific Islander 3, Multiracial 444. The all-group total is 24,384; the source's All Races / Unknown ethnicity cell is 4,026.
- Transform path: `_rate_topic.race_eth_rows` at `:924` and `add_race_unknown` at `:945`, through `transform.py:555`.
- Gold: `year=2016/states.parquet` retains the seven groups separately and `race_unknown=4,026`, with unknown population and both rates NULL. Concrete recomputation: `24,384 - (647 + 12,877 + 6,184 + 166 + 37 + 3 + 444) = 4,026`, exactly the source's unknown-ethnicity cell.
- Result: MATCH — valid derived residual; no demographic collision or Asian/Pacific Islander conflation.

### Check 6: High-unknown-race county mask

- Bronze: the 2023 `race-eth` response, Atkinson / any drug overdose: all 12 combined visits have unknown ethnicity; Hispanic has JSON-null (zero) visits and published zero rates. The Hispanic population is 2,349.
- Transform path: `mask_race` at `transform.py:884`, selecting the all-drug/all-setting unknown share; `_hospital.mask_unknown_race` and `_rate_topic.mask_unknown_race`.
- Gold: `year=2023/counties.parquet`, `county_fips=13003, demographic=hispanic, drug_type=all, setting=all`: count and both rates NULL, population 2,349 retained. The `race_unknown` row retains count 12 with no population/rates; the all/sex lanes remain.
- Result: MATCH — 12/12 exceeds 20%; the documented quality mask prevents an ethnicity-recording failure from appearing as a true absence.

### Check 7: County/setting lookup and excluded payer slice

- Bronze: the 2024 `none` response, Fulton / any opioid overdose: ER count 302, crude 27.69453115543051, adjusted 25.862123900000004; population 1,090,468. Separately, the 2025 `payer` response's Georgia / any drug overdose / Medicaid row counts 6,077 combined visits (4,246 ER + 1,831 inpatient).
- Transform path: county lookup and `build_setting` at `transform.py:555`; payer exclusion is `NOT_IN_GOLD` at `:260` and `check_bronze` at `:469`.
- Gold: Fulton is `county_fips=13121` and retains the four ER metrics exactly in `year=2024/counties.parquet`. The Medicaid slice contributes no separate observation to this topic; payer has no gold categorical column here and all 72,450 payer-source rows are recorded as excluded.
- Result: MATCH — county/setting lineage correct; payer disposition explicit and consistent with the topic boundary.

## Needs Follow-up

- The existing health-domain serving prerequisite remains: the documented `fix-weighted-rate-scale` consumer change must reach the serving branch before this topic is served. Its `pooled_rates` declaration identifies visits/population, while the published crude rate is per 100,000. This audit confirms the stored rate and its components are correct; it does not certify the consumer's pooled-rate implementation or remove that prerequisite. This is not a required change to this transform.

## Notes

- No must-fix transformation issue was demonstrated; therefore there is no Required Fixes section.
- The review covered the complete current source inventory relevant to this topic, not only the displayed traces. There is one structural source schema across 2016–2025, with a deliberate fentanyl availability boundary in 2021; both sides were checked exhaustively.
- Source descriptions and policy decisions were assessed against repository artifacts and actual saved data, without refreshing upstream responses or reinterpreting previously recorded user decisions.
- PASS concerns bronze-to-gold accuracy for the artifacts reviewed. It does not approve the topic, deploy it, change the approval tracker, or certify live serving behavior.
