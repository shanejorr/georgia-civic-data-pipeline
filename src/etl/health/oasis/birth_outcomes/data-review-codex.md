# Data Review: birth_outcomes

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 270,240 gold rows reconcile to an independent reconstruction from all 130 bronze responses, with no missing keys, extra keys or metric mismatches. No new must-fix defect was found under the documented health-domain decisions. The existing owner judgment on percent-denominator tagging remains material; see Needs Follow-up.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 271 profiled source/config/request checksums match; all 130 responses are represented in the manifest; the current transform and its relevant helpers predate the manifest and passing validation.
- Independence: No prior Claude, Codex or Kimi review report was read. Findings came from current code, contracts, runtime artifacts and actual bronze/gold. The health-domain instructions explicitly retain the denominator choice as an owner judgment.
- Method: Read every response directly with gzip/JSON, index its first value block using its request's Measure list, independently select the one-way groups, calculate residuals, apply the documented masks, and compare every natural key and all three metrics against parquet. The reconstruction did not call the transform's row-building or mapping helpers. Counts were checked exactly; floating values used a 1e-12 numerical tolerance.
- Completion: Report written within the requested first 10 minutes. Source, transform, contracts, validation and gold were left unchanged.

## Files Reviewed

- Transform: `src/etl/health/oasis/birth_outcomes/transform.py`.
- Shared transform paths: `src/etl/health/oasis/_birth_pct.py`, `_births.py`, `_rate_topic.py`, `_dtt.py`; payer mapping configuration used by these paths.
- Contract: `contracts/health/birth_outcomes.odcs.yaml`.
- Bronze: `data/bronze/health/oasis/dtt_birth/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`. All `2000` through `2025` directories: `birth_{year}_{none,race-eth,mage,payer,ses}.json.gz` and their 130 `.request.json` bodies. Eleven config files complete the 271-file inventory. This topic has no separate bronze directory.
- Gold: all 52 files, `data/gold/health/birth_outcomes/year={2000..2025}/{counties,states}.parquet`.
- Manifest: `data/gold/health/birth_outcomes/_transform_manifest.json`.
- Validation: `data/gold/health/birth_outcomes/_validation.json`.
- Supporting context: shared bronze `bronze-data-structure.md`; `docs/codex-review-contract.md`; `docs/contract-creation.md`; root `AGENTS.md`/`CLAUDE.md`; `src/etl/CLAUDE.md`; `src/etl/health/CLAUDE.md`, especially OASIS birth outcomes; relevant data-cleaning standards/checklist and bronze, transform, review, fix and pipeline workflow guidance. Relevant contract-emitter, generic-validator and shared-transformer implementation was inspected.

## Contract Verification

- Schema/parquet column match: PASS — every file has the same ten columns in contract order: `year`, `county_fips`, `tract_geoid`, `demographic`, `mother_age`, `payer`, `outcome`, `pct_of_births`, `num_births_with_outcome`, `num_births`.
- Column roles and grain: PASS — seven natural-key columns, followed by three metrics. Actual types are Int32 year, String keys/categories, Float64 percent and Int64 counts; no duplicate natural key. Nullable geography agrees with state/county layout; the two counts allow the race-mask NULLs.
- Metric units and derived quality checks: PASS — percent is `proportion`, both counts are `count`; range SQL is present and passes. Exactly one key metric, `pct_of_births`. The retained component tags follow the explicit domain instruction; they have a known exception detailed below.
- Categorical enums: PASS — actual distinct values exactly equal contract enums and manifest gold values for all four categorical/FK axes: demographic 9, mother_age 10, payer 8, outcome 3. No fallback-created value.
- Detail levels and layout metadata: PASS — `counties` and `states`, default counties, year partitioning, correct path template and local/S3 servers; years 2000–2025 with no gaps. All tract keys are NULL. No empty or unexplained parquet file.
- Foreign-key descriptors: PASS — county, tract and demographic descriptors target the corresponding global dimensions, with the correct natural keys. No school or district key applies.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `4a5680d16f5e8df1bff4f276133726ade64734f44611282e4bbbc191de57be9d` matches the emitted contract. Contract identity is `health.birth_outcomes`, sub-topic oasis, domain health.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-30T05:45:33.303756+00:00`; validation `2026-10-30T05:45:33.766817+00:00`, `passed: true`, 22 pass, 0 fail, 0 warning. The topic transform was last modified at 05:29:46 UTC; the percent helper at 05:37:57 UTC, both before this successful run.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — recorded checks pass; independent schema/grain/FK checks also pass. Executed the existing read-only `check_contract_quality_sql` function against current parquet: all 33 SQL assertions pass. The validator report was not rewritten.
- Validator warnings explained: N/A — no recorded warnings. Direct inspection explains the NULL patterns through source suppression, undefined percentages, residuals and the race mask.
- §15b quality-check coverage: PASS — authored checks cover the count/percent relationship and bounded exception years, source withholding, no percent without births, residual percent NULLs, subset counts, one breakdown per row, denominator equality across outcomes, race/age/payer and county reconciliation, payer eras, full grids, tract nulling, minimum year, both masks, count-null restrictions, and very low birthweight within low birthweight.

## Manifest Verification

- Files processed coverage: PASS — all 130 response filenames and their decoded row counts match actual files. Each of five request shapes occurs in all 26 years. Request/config files have ancillary roles and are checksum-covered.
- Categorical and recode coverage: PASS — every explicit map agrees with actual source labels and output values; all `unmapped_count` values are zero. Demographic manifest labels are the helper's effective labels derived from race/ethnicity pairs, including the calculated Race Unknown label; actual raw pairs were audited independently.
- Row-count reconciliation: PASS — 305,578 decoded rows minus 219,658 explicitly excluded rows plus 4,160 residual rows equals 90,080 wide rows; three outcomes yield exactly 270,240 gold rows. Use the explicit filter ledger for accounting: the manifest's `total_filtered` of 35,338 is its net bronze-minus-long-gold figure, not the number of source exclusions.
- Metric stats sanity: PASS — recomputed every per-year metric statistic: non-NULL count, NULL count/fraction, minimum, maximum and rounded mean all match the manifest. Percent range 0–1; outcome counts 0–21,256; births 0–150,804. No negative count or impossible proportion is retained.
- Read loss: PASS — no `read_loss` events. Every response contains two value blocks; all repeated values agree after the documented display formatting, including `null` as zero and `-5` as `*`. No inconsistent copy was found.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every response is read once. The first value block is the source; the second is the checked display copy. Request bodies identify years and measures; configs supply vocabularies/geography. All other birth-measure families remain in shared bronze for sibling topics or documented exclusions.
- Filter accounting: PASS — independently counted all exclusions shown below, including source summary rows and duplicate totals. No actual non-county geography survives the summary removal and needs dropping. SES stays in bronze under the domain decision.
- Join accounting: PASS — the raw race/ethnicity inner join has eight unique allowed pairs: it retains 1,280 of 5,120 non-summary cells per year, including the duplicate all row; the other 3,840 cells have the documented disposition. No allowed pair is absent at any of the 160 places. Geography lookup has 159 unique county names/FIPS and no unmatched county. All comparison joins operate on one row per geography for each compared slice: 160 left and 160 right keys, zero unmatched and no multiplication. Race-share aggregation has 4,160 unique place-year keys, one all/residual pair each; its mask RHS has 97 unique keys. The missing-share propagation RHS is empty for this topic. Both masking left joins preserve 270,240 rows. Known-status bound joins are inactive here. Dimension keys are unique, so fact joins cannot multiply rows.
- Deduplication accounting: PASS — zero duplicate raw header keys in all 130 files; zero duplicate final natural keys. Repeated totals from different requests are explicitly compared and removed before concatenation. The helper's later collision guard/dedup has no rows to collapse.
- Aggregation/unpivot accounting: PASS — 160 residual rows are computed per year from all minus seven disjoint known groups, with no coded count input; other rows preserve source counts. Every retained/derived wide row becomes exactly three outcome rows. Percent is source percent / 100, with no averaging or invented outcome total. A concrete residual recomputation appears in Check 7.

Per-file shape, unchanged in every year:

| Breakdown | Decoded rows/year | Non-summary rows/year | Disposition |
|---|---:|---:|---|
| none | 161 | 160 | One total per place |
| race-eth | 7,245 | 5,120 | Keep eight pairs/place for checks; remove duplicated all; calculate unknown residual separately |
| mage | 1,771 | 1,600 | Ten ages/place; duplicated all removed |
| payer | 1,449 | 1,280 | Eight payers/place; duplicated all removed; apply recorded years |
| ses | 1,127 | 960 | Check totals and percent semantics; exclude all SES rows from gold |

Full source exclusion ledger:

| Disposition | Rows |
|---|---:|
| OASIS summary rows, cross-check only | 68,458 |
| Race/ethnicity cells outside the platform's one-way groups | 99,840 |
| Race/ethnicity and mother-age all rows duplicating none | 8,320 |
| All-payor rows duplicating none | 4,160 |
| SES non-summary rows | 24,960 |
| Payer detail before 2008 | 8,960 |
| Medicare/PeachCare outside recorded years | 4,960 |
| **Total exclusions** | **219,658** |
| Derived race_unknown rows before unpivot | +4,160 |

The 4,960 unrecorded payer rows have zero births and zero outcome counts in every excluded place/year; no nonzero event is dropped by this rule. Pre-2008 payer rows follow the owner's explicit coverage decision even where early Medicaid/unknown counts exist.

Year/detail ledger (ranges group years with identical accounting):

| Years | Decoded/year | Excluded/year | Residuals added/year | Wide/year | State gold/year | County gold/year | Total gold/year |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2000–2007 | 11,753 | 9,033 | 160 | 2,880 | 54 | 8,586 | 8,640 |
| 2008–2012 | 11,753 | 8,233 | 160 | 3,680 | 69 | 10,971 | 11,040 |
| 2013–2014 | 11,753 | 7,913 | 160 | 4,000 | 75 | 11,925 | 12,000 |
| 2015 | 11,753 | 8,233 | 160 | 3,680 | 69 | 10,971 | 11,040 |
| 2016 | 11,753 | 8,073 | 160 | 3,840 | 72 | 11,448 | 11,520 |
| 2017–2025 | 11,753 | 8,233 | 160 | 3,680 | 69 | 10,971 | 11,040 |

Total state rows: 1,689; county rows: 268,551. Each outcome carries 90,080 rows. The annual wide grid is one all row, seven known races, one race_unknown, nine age groups, and the year's five/seven/six/zero payer groups per place; breakdowns are never crossed.

Additional independent source reconciliations returned zero mismatches: 1,898 County Summary versus Georgia comparisons; 1,898 county-to-state count sums; 66,976 Selected Total versus All comparisons; 16,640 cross-request total comparisons; and 4,160 each of mother-age, payer and SES-selected count partitions. Each comparison checked all applicable family values/counts, not just births.

## Reconciliation Checks

- Artifact freshness: PASS — checksum inventory is exactly the 271 current non-Markdown files, with no missing, changed or unanalyzed file. Manifest coverage and current output agree.
- Contract freshness: PASS — schema order/types/enums, hash, layout, run ordering and current gold agree. No `_metadata.json` dependency.
- Year coverage: PASS — every request Times value agrees with its filename/folder, 2000–2025; every year has both gold detail files.
- Row preservation: PASS — independent full-key comparison found 0 missing, 0 extra, 0 duplicated keys, and 0 three-metric mismatches across all 270,240 rows.
- Column coverage: PASS — lineage for every output column is listed below. All six outcome measures and Births are represented; unrelated birth families are legitimately excluded from this topic.
- Recode accuracy: PASS — complete source distinct-value inspection supports all demographic, age, payer and outcome maps. No unknown fallback or pass-through normalization.
- Asian-family demographic recodes (§5b): PASS — source explicitly has separate Asian and Native Hawaiian or Other Pacific Islander rows in every year, so `asian` and `pacific_islander` are correct; no combined bucket is synthesized.
- Demographic mutual exclusivity (§5a): PASS — Hispanic of any race plus six non-Hispanic race groups and the residual form the partition. No Hispanic race-only row overlaps these in gold. The all row is the documented total.
- Demographic collision aggregation before dedup (§5): N/A — seven source pairs map one-to-one to seven unique canonical known groups; no alias collision or subgroup collapse occurs.
- Fact-table column order (§1): PASS — year, geography, demographic, three topic categoricals, then metrics in every parquet.
- Forbidden columns absent (§11/§12): PASS — no topic/detail_level/name/crosswalk columns; county_fips and tract_geoid are the required natural geography keys.
- Canonical column vocabulary (§16): PASS — snake_case, count `num_` names, documented percent name; school/assessment-specific vocabulary is inapplicable.
- Shared categorical utilities (§10a): N/A for grade and subject; neither exists. The demographic helper uses shared demographic normalization, with its effective map recorded.
- Tidy long format (§9): PASS — outcome and breakdowns are rows, with counts and source percent beside each other.
- FK keys present in dimensions (§13): PASS — all 159 county keys and 9 demographic keys exist; county dimension has 159 unique keys and demographics 57. Tract dimension has 2,796 unique keys, with no non-NULL tract fact key. No unmatched key or dimension duplicate.
- Contract-driven API semantics: PASS under the explicit health-domain policy — filter axes, totals, joins, null semantics and outcome non-additivity are coherent. The accepted component-denominator exception limits exact pooling; see Needs Follow-up.
- Standards compliance: PASS under documented domain decisions — no impossible value, fabricated default, suppression reversal, unexplained row change or wrong detail attribution found. Both pre-export checks and final generic validation are wired in `main()`.

Field-level lineage:

| Gold column | Source / operation |
|---|---|
| year | Single-year request Times, checked against folder/file year; Int32 |
| county_fips | Raw Geography -> source config FIPS, cross-checked to counties; Georgia -> NULL |
| tract_geoid | Documented typed NULL constant for state/county grain |
| demographic | All for none/age/payer; All Races × Hispanic -> hispanic; named race × Not Hispanic -> canonical race; calculated residual -> race_unknown |
| mother_age | Age labels in mage, exact map; all on other one-way slices |
| payer | Payor labels, exact map and recorded-year rules; all on other slices |
| outcome | Three specific count/percent measure pairs, explicitly mapped to low_birthweight / very_low_birthweight / preterm |
| pct_of_births | Corresponding source percent / 100; -5 -> NULL; zero-birth -> NULL; residual -> NULL; known-race mask -> NULL |
| num_births_with_outcome | Corresponding outcome count; raw null -> 0; residual subtraction; known-race mask -> NULL |
| num_births | Source Births for that exact one-way group, repeated per outcome; raw null -> 0; residual subtraction; known-race mask -> NULL |

NULL accounting also reconciles exactly: 128,997 percent NULLs = 64,768 source -5 cells + 50,844 no-birth masks + 12,480 residual percentages + 905 additional race-mask cells. Each count has 2,037 NULLs, exactly 97 masked place-years × seven known groups × three outcomes. Masks preserve rows. The 20%-missing measure mask changes no cell in this topic.

## Spot Checks

### Check 1: Earliest-year total and scale

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_none.json.gz`, Georgia: Births 132,286; low birthweight 11,416; percent 8.629786976701995.
- Transform path: `SETTING` measure pair at transform.py:191–196; `main()` at :823 delegates source assembly to `_birth_pct.build_gold`, then `to_long` divides percent by 100.
- Gold: `year=2000/states.parquet`, all breakdowns, low_birthweight: births 132,286, outcome count 11,416, percent 0.08629786976701995.
- Result: MATCH — preserved and unpivoted; 11,416 / 132,286 reproduces the proportion.

### Check 2: Latest county total

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_none.json.gz`, Fulton: births 10,932, low birthweight 1,253, percent 11.46176362971094.
- Transform path: source pair :191–196 and `main()` :823; county config resolves Fulton to 13121; percent scaled in `to_long`.
- Gold: `year=2025/counties.parquet`, 13121/all/all/all/low_birthweight: count 1,253, births 10,932, percent 0.1146176362971094.
- Result: MATCH — preserved, with correct natural geography key.

### Check 3: Explicit Asian-only source convention

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_race-eth.json.gz`, Georgia/Asian/Not Hispanic: births 6,044, low birthweight 600, percent 9.927200529450694. A separate Native Hawaiian or Other Pacific Islander row exists.
- Transform path: `main()` :823 -> `_births.build_one_way_year` -> `_rate_topic.race_eth_rows` -> shared demographic normalization.
- Gold: state/asian/all/all/low_birthweight: 600 of 6,044; percent 0.09927200529450694.
- Result: MATCH — correct exclusive non-Hispanic group; no Asian/PI conflation.

### Check 4: Withheld percent, small count retained

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_none.json.gz`, Atkinson: very low birthweight count 1, percent -5, births 152.
- Transform path: VLBW pair :198–203; shared decoder maps -5 to NULL; percent conversion preserves NULL.
- Gold: county 13003/all/all/all/very_low_birthweight: percent NULL, count 1, births 152.
- Result: MATCH — source suppression inherited; count remains published and percent is not recomputed.

### Check 5: Source null means zero, percent undefined

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_race-eth.json.gz`, Appling/Asian/Not Hispanic: Births null, low birthweight null, percent 0.
- Transform path: decoder null -> 0; `_birth_pct.mask_no_births` precedes long-format output in `main()` :823.
- Gold: county 13001/asian/all/all/low_birthweight: count 0, births 0, percent NULL.
- Result: MATCH — row preserved; true counts retained, 0/0 not served as a percentage.

### Check 6: Race mask preserves the row and masks all three metrics

- Bronze: `data/bronze/health/oasis/dtt_birth/2008/birth_2008_none.json.gz` and `birth_2008_race-eth.json.gz`, Catoosa: total births 765, seven known groups 18 + 256 + 3 + 2 + 0 + 0 + 2 = 281, residual 484; 484 / 765 = 63.27%, above 20%. White/non-Hispanic low birthweight is 24 of 256, percent 9.375.
- Transform path: `main()` :830 calls `bp.mask_unknown_race` after pins and before missing-share masking, as required by the domain decision.
- Gold: county 13047/white/all/all/low_birthweight still exists, with all three metrics NULL; all and race_unknown rows retain their counts.
- Result: MATCH — intentional mask on precisely the source-derived place-year, with no row loss.

### Check 7: Concrete residual recomputation

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_race-eth.json.gz`, Georgia: all births 125,143; seven known groups 23,224 + 53,971 + 37,688 + 6,044 + 93 + 135 + 3,224 = 124,379. All low-birthweight births 12,542; known groups 1,821 + 3,792 + 5,915 + 600 + 10 + 16 + 306 = 12,460.
- Transform path: `main()` :823 -> `_births.add_race_unknown`; subtraction precedes the later race mask.
- Gold: state/race_unknown/all/all/low_birthweight: births 764, outcome count 82, percent NULL. Other outcome residuals independently reproduce 10 very low birthweight and 91 preterm births.
- Result: MATCH — 125,143 − 124,379 = 764; 12,542 − 12,460 = 82. No suppressed count is inferred, because all input counts are published.

### Check 8: Payer era retained and excluded cases

- Bronze: `data/bronze/health/oasis/dtt_birth/2013/birth_2013_payer.json.gz`, Georgia/Medicare payors: births 13, low-birthweight count 4, percent -5. The corresponding Medicare source rows in 2015 have zero births and all three outcome counts zero in all 160 places.
- Transform path: `SETTING.payer=True` at :216; `_birth_pct._payer_rows` retains Medicare only in 2013–2014 under decision 5a; source -5 remains NULL.
- Gold: state/2013/medicare/low_birthweight: count 4, births 13, percent NULL. No Medicare rows in year=2015; all-payer totals remain.
- Result: MATCH — valid era-specific preservation and explicit negative/disposition trace; excluded zero rows do not remove a recorded event.

### Check 9: Mother-age schema path

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_mage.json.gz`, Georgia/45 - 55, preterm: 90 of 326 births, source percent 27.607361963190186.
- Transform path: `_births.mother_age_rows` maps 45 - 55 -> 45_55; preterm measure pair :205–210; long-format percent scaling.
- Gold: state/all/45_55/all/preterm: count 90, births 326, percent 0.27607361963190186.
- Result: MATCH — mother's-age slice preserved with demographic/payer at all.

### Check 10: Inexact-denominator years remain source values

- Bronze: `data/bronze/health/oasis/dtt_birth/2008/birth_2008_payer.json.gz`, Bulloch/Unknown payors/preterm: count 6, births 12, percent 54.54545454545454. The percent's implied denominator is 11. Georgia's 2008 total has count 17,370, births 146,464 and source percent 11.870267610638821, implying denominator 146,332. The 2021 total low-birthweight row is 13,148 / 123,939 = 10.608444476718386%, with all births 123,971.
- Transform path: inexact years declared :185 and :191–210; `_birth_pct.prove_percent` verifies integer excluded births; `births_column()` :676–693 retains denominator tagging under the explicit owner judgment.
- Gold: Bulloch 13031/all/all/unknown/preterm: count 6, births 12, percent 0.5454545454545454; corresponding Georgia 2008/2021 rows preserve their source percents and all-birth counts exactly.
- Result: MATCH for source fidelity — ratio 6 / 12 is 0.5 and does not reproduce the stored percent. This accepted contract-semantic exception is carried below.

## Needs Follow-up

- **Carried owner judgment: component tagging and exact pooling.** `src/etl/health/CLAUDE.md` explicitly retains `num_births` as the denominator component despite the exception years; transform.py:676–693 implements that choice. The independent audit confirms 1,916 current non-NULL gold percentages differ from `num_births_with_outcome / num_births`: preterm 2008–2014 and 2021, plus both birthweight outcomes in 2021. The maximum difference is 4.54545 percentage points for Bulloch's 2008 unknown-payer row (6/11 versus 6/12); the maximum statewide difference is about 0.0107 points. The published percent and all-birth counts are faithful, but generic ratio-of-sums pooling from these components targets all births and cannot reproduce the source's known-status percentage in those slices. Keep this consumer limitation attached to the existing owner decision. Recommendation if that decision is revisited: remove the unsupported denominator declaration/blanket pooling instruction, or supply a valid published denominator without deriving suppressed values. This report does not reclassify the documented exception as a new automatic transform fix.
- **Preserved source breaks.** The 2008 preterm recording break and Tennessee-border birthweight anomalies in Catoosa, Dade and Walker remain in the source/gold and are caveated in current transform prose. Catoosa 2009 very low birthweight is 65 of 810 births (8.024691%); retaining that possible-domain source figure follows the current decision. Its suspected recording cause remains an interpretation, not a verified correction.

## Notes

- PASS refers to source fidelity and conformance to current documented domain decisions; it does not establish epidemiologic validity of OASIS's source records or universal exactness of the component denominator.
- No new correction to transform.py is required by the evidence gathered here. No Required Fixes section is emitted for this PASS verdict.
- No transform, exporter or validation-writing command was run. Audit code ran from standard input with bytecode creation disabled; only this report was written.
