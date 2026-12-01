# Data Review: congenital_syphilis

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 39,520 natural keys and all 118,560 metric cells matches current gold, including suppression, derived unknown race, row exclusions, and both race masks. No transformation-accuracy fix is required.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass their checksum gates; transform and relevant shared helpers precede the manifest; all gold files precede the manifest; contract and passing validation follow it.
- Coverage: all 72 STD responses and all 48 birth responses used by this topic, 2000–2023; all 48 gold Parquet files. The reconstruction reads raw JSON headers and row-major measure arrays directly, without calling the transform's readers, demographic selectors, masks, or gold builder.
- Independent case-mask verification: a separately constructed integer program over primitive race × ethnicity cells constrains all published margins and suppressed intervals, minimizing `5 × unknown - total`. This verifies masking where the total or component counts are hidden, rather than trusting the transform's computed bounds.

## Files Reviewed

- Transform: `src/etl/health/oasis/congenital_syphilis/transform.py`.
- Contract: `contracts/health/congenital_syphilis.odcs.yaml`.
- Bronze files: `data/bronze/health/oasis/dtt_std/{2000..2023}/std_{year}_sexuallytran_c01_{none,race-eth,sex}.json.gz`, their 72 request sidecars, and configuration inventories; `data/bronze/health/oasis/dtt_birth/{2000..2023}/birth_{year}_{none,race-eth}.json.gz`, their 48 sidecars, and relevant configuration. These are shared bronze directories declared by the topic tracker.
- Gold files: `data/gold/health/congenital_syphilis/year={2000..2023}/{counties,states}.parquet` — 48 files, 39,520 rows.
- Manifest: `data/gold/health/congenital_syphilis/_transform_manifest.json`.
- Validation report: `data/gold/health/congenital_syphilis/_validation.json`.
- Shared implementation: `src/etl/health/oasis/_std.py`, `_infant.py`, `_rate_topic.py`, `_dtt.py`; relevant schema-hash, geography, manifest, demographic and validation utility behavior.
- Supporting docs: `CLAUDE.md`/`AGENTS.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, both shared `bronze-data-structure.md` reports, data-cleaning standards/checklist and the workflow skills specified by the review skill.
- Independence: no prior Claude or Codex review report was read before reaching these findings.

## Contract Verification

- Schema/parquet column match: PASS — all 48 schemas exactly match the seven contract properties in order: `year`, `county_fips`, `tract_geoid`, `demographic`, `congenital_syphilis_rate_per_100k_births`, `num_congenital_syphilis_cases`, `num_births`.
- Column roles and grain: PASS — `year` Int32; geography/demographic FKs String; rate Float64; counts Int64. Natural grain is `(year, county_fips, tract_geoid, demographic)`, with 39,520 unique tuples. State rows have both geography keys NULL; every tract key is NULL.
- Metric units and derived quality checks: PASS — rate is `rate_per_population`, correctly preserving cases per 100,000 live births; both count columns are `count`. Exactly one key metric and the correct numerator/denominator components are declared. Sex rows deliberately have no published denominator. All three metrics have non-negative range checks.
- Categorical enums: PASS — the demographic enum, manifest outputs and actual gold distinct values agree on 11 canonical values. No standalone cause column is needed: the topic contains only congenital syphilis.
- Detail levels and layout metadata: PASS — 24 `counties` and 24 `states` files, year partitions 2000–2023, default counties, matching path template/local gold server and available-year metadata. No empty or unexpected Parquet files.
- Foreign-key descriptors: PASS — counties, tracts and demographics target the corresponding global dimension contracts and natural keys. All 159 populated county keys and 11 demographic keys resolve; no populated tract keys.
- Schema hash/version consistency: PASS — version 1.0.0; recomputed schema hash matches `04cd65a783e692b1b9de47fae27da761610a899812a154e21f2c6525f88cfa98`; identity is `health.congenital_syphilis`, domain health, sub-topic oasis.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation timestamp `2026-10-30T05:28:57.130840+00:00` follows manifest generation `2026-10-30T05:28:56.929105+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing validator checks, zero failures, zero warnings. Independently executed every one of the 31 contract SQL checks against current gold in an in-memory DuckDB connection: non-empty = 39,520; all 30 violation-count queries = 0.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage (cross-column invariants authored): PASS — rate/component reconciliation, suppressed/zero/no-birth behavior, both race-mask halves, all-or-none birth masking, race and sex totals, county/state reconciliation, required row grid, omitted historical groups and geography structure are authored. Checks that cannot recover pre-mask source counts from gold are supplemented by transform-time source checks and this independent reconstruction.

## Manifest Verification

- Files processed coverage: FAIL for complete file-level provenance only — all 72 STD response files are recorded correctly, but the 48 birth response filenames are absent from `files_processed`. The manifest instead records `births_rows_read: 7406` for every year in `notes.derived_rows`. All 48 actual birth responses were independently read and reconciled; this is a provenance follow-up, not evidence of omitted denominator data or a required accuracy fix.
- Categorical and recode coverage: PASS — demographic mappings have zero unmapped values; actual raw race, ethnicity and sex inventories were inspected across all years. Summary labels, marginal cross-tabs and unknown sex have explicit dispositions. `Race Unknown` is a documented derived label, not an observed raw label.
- Row-count reconciliation: PASS — manifest total 2,561,832 STD rows and 39,520 gold rows match independent counts. Explicit filters total 2,526,152; 3,840 derived unknown-race rows explain why explicit filtering exceeds net filtering by 3,840. No unexplained loss or multiplication.
- Metric stats sanity: PASS — all 72 column/year statistic groups match gold non-null counts, NULL counts, minima and maxima. Rate range 0–620.5673758865248; cases 0–127; births 0–150,804. NULL totals: rate 11,828, cases 1,616, births 12,111.
- Read-loss events: none recorded; no unacknowledged events.

## Row and Join Accounting

- Bronze file/year disposition: PASS — three STD response shapes recur every year, with no missing years or temporal column-schema break. Births use only `none` and `race-eth`, 2000–2023. The other 82 birth responses are outside this topic: 78 mother-age/payer/SES responses and four none/race-eth responses for 2024–2025. Configuration, request sidecars and profiling/provenance markdown are supporting artifacts, not fact rows.
- Filter accounting: PASS — every removed row is accounted for below. Unrecorded Pacific Islander rows (1,280) and multiracial rows (1,440) all carry source case count 0; their omission follows the documented project decision rather than count-based suppression. Sex `Unknown` stays within `all` only. Summary and duplicate totals are cross-check inputs, not additional observations.
- Join accounting: PASS — independent birth lookup has exactly 1,280 unique `(place, demographic)` keys per year, 30,720 total. The 28,000 eligible surviving case rows all match one denominator; 11,520 sex/unknown-race rows deliberately have no denominator. The 2,720 unused lookup rows correspond exactly to dropped historical race rows. No unmatched eligible key or multiplication. Race selection has eight unique raw race/ethnicity pairs including all, with seven distinct output groups after all is excluded; all 160 places are recognized (Georgia plus 159 county mappings). The mask lookups have one row per place-year; 16 case-mask and 97 birth-mask keys are disjoint and leave row counts unchanged. The other joins in count-code, sex-rate and equality checks compare unique subsets/aggregations and do not construct additional output facts.
- Deduplication accounting: PASS — the independent pre-dedup output grid already has 39,520 unique keys, matching all gold keys. Duplicate natural-key groups before/after final dedup = 0; the documented count-based tie-break is a no-op. Repeated birth response blocks agree on every Births value and are display copies, not additional source observations.
- Aggregation/unpivot accounting: PASS — no count aggregation or weighted averaging occurs. Explicit demographic selection reshapes crossed source tables; each place-year gets one derived unknown-race residual. That collapsed calculation is recomputed concretely in Check 2. There is no overlapping race rollup.

### Complete STD row ledger

| Step | Rows removed/added | Rows remaining |
| --- | ---: | ---: |
| Read all 72 STD responses | +2,561,832 | 2,561,832 |
| County Summary / selected-total cross-check rows | −856,872 | 1,704,960 |
| Other STI causes, served by the sibling topic | −1,562,880 | 142,080 |
| Race/ethnicity cells outside platform groups | −92,160 | 49,920 |
| Repeated all-race/all-sex total rows | −7,680 | 42,240 |
| Unknown-sex rows (represented within all) | −3,840 | 38,400 |
| Derived race_unknown rows | +3,840 | 42,240 |
| Unrecorded historical race-group rows | −2,720 | 39,520 |
| Birth lookup, geography, masks, final dedup/export | 0 | 39,520 |

Every year reads STD rows `none=2,093`, `race-eth=94,185`, `sex=10,465` (106,743 total), plus birth rows `none=161`, `race-eth=7,245` (7,406 total). Birth rows enrich existing facts, so their 177,744 decoded rows are a separate denominator-source ledger, not additional case facts. Their 1,280 retained lookup rows per year consist of 160 all rows plus 1,120 race-group rows; the remaining 6,126 rows per year are summary, duplicate total or unused race/ethnicity cross-tab rows.

| Year | STD decoded | Birth decoded | Gold states | Gold counties | Gold total |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2000 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2001 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2002 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2003 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2004 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2005 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2006 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2007 | 106,743 | 7,406 | 9 | 1,431 | 1,440 |
| 2008 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2009 | 106,743 | 7,406 | 10 | 1,590 | 1,600 |
| 2010 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2011 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2012 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2013 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2014 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2015 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2016 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2017 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2018 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2019 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2020 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2021 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2022 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| 2023 | 106,743 | 7,406 | 11 | 1,749 | 1,760 |
| Total | 2,561,832 | 177,744 | 247 | 39,273 | 39,520 |

Across all years, eight demographic values each have 3,840 rows (`all`, asian, black, female, hispanic, male, native_american, white), race_unknown also has 3,840, multiracial 2,400 and pacific_islander 2,560. These totals match the historical exclusions exactly.

### Metric and masking accounting

- Source case codes: `-7` -> NULL on 1,072 rows; `-6` -> NULL on 95 rows. Derived unknown-race residual unavailable on 356 rows. Case mask adds 93 NULL case values: 1,072 + 95 + 356 + 93 = 1,616.
- Births: 11,520 intentionally unavailable on sex/unknown-race rows, plus 591 birth-mask cells = 12,111 NULLs.
- Rate: 1,127 source `-5` codes + 95 source `-6` codes + 6,282 undefined zero-birth rates + 3,840 unknown-race rates + 85 case-mask cells + 399 birth-mask cells = 11,828 NULLs.
- The independent integer constraints reproduce all 16 masked case place-years, including 14 with suppressed totals. Independent live-birth sums reproduce all 97 masked birth place-years. No overlap; 113 place-years total, never statewide. Case masks retain births; birth masks retain case counts, including real zeros.
- Gold metrics are source values or explicit NULL masks. No source rates are recomputed to undo suppression; the independent oracle reproduces every cell with relative tolerance 1e-12 / absolute tolerance 1e-10 for floating-point comparison.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate: all 155 STD and 271 birth data/config/request checksums match, with no unanalyzed files. The two additional markdown artifacts per directory are documentation. Current source inventory, source years and all gold partitions reconcile.
- Contract freshness: PASS — current emitted contract follows the manifest; property schemas and hash agree with gold and the authored declaration. No legacy metadata dependency.
- Year coverage: PASS — every year 2000–2023 and no additional gold year; later births are deliberately outside the STD module's observed range.
- Row preservation: PASS — exhaustive raw-source reconstruction has 39,520 expected keys, zero missing/extra keys, zero duplicate keys and zero metric mismatches.
- Column coverage: PASS — request Times -> year; raw Geography + checked county map -> county_fips; county/state-only scope -> NULL tract_geoid; raw race/ethnicity/sex or explicit residual -> demographic; raw STD count/rate -> cases/rate; raw Births + one-to-one lookup -> num_births. Constant Cause is expressed by the topic identity; the age-adjusted measure has no applicable published value and is intentionally omitted. Other birth measures describe other families and stay outside this topic.
- Recode accuracy: PASS — Hispanic means any race; the six other known race groups use Not Hispanic. Unknown race/ethnicity is separated as the documented residual; male/female keep their own source observations. Selected totals and unknown-sex labels are explicitly excluded.
- Asian-family demographic recodes (§5b): PASS — the actual source publishes separate Asian and Native Hawaiian or Other Pacific Islander labels throughout the inventory. Gold uses split keys, with documented historical non-recording omissions, and no combined Asian/Pacific Islander rollup.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic plus non-Hispanic race groups and unknown are disjoint; male/female are a separate axis. No overlapping within-category synthesis.
- Demographic collision aggregation before dedup (§5): N/A — selected source pairs map one-to-one; no canonical subgroup collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in all 48 Parquet schemas.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the seven permitted properties are stored.
- Canonical column vocabulary (§16): PASS — count prefixes, named per-100k-birth rate, geography and demographic keys conform.
- Shared categorical utilities applied (§10a): N/A for grade/subject; demographics use the shared normalizer in `_rate_topic._normalize_demographic`.
- Tidy long format (§9): PASS — group/year values are rows, not metric columns.
- FK keys present in dimension tables (§13): PASS — all county and demographic keys resolve; tract FK is always NULL. School/district composite keys are not applicable.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain and FK descriptors agree with actual data; key metric and components describe the same case-rate family. Demographic all pins avoid mixing race and sex axes. Sex and unknown-race rows cannot pool with an unpublished denominator.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for accuracy — types, preserved IDs, scale exemptions, non-negative values, suppression, geography nulling and final-frame statistics agree. Undefined zero-birth rates are NULL while their zero counts stay; high but possible rates are preserved. Final validation and null-spike checks run before export; no read-loss events. The file-level birth provenance gap is separately recorded below.

## Spot Checks

Source row numbers below are one-based positions in each JSON response's `rowHeaders`, rather than text-file lines. Gold rows use the same year partition and `states.parquet` or `counties.parquet` according to geography.

### Check 1 — earliest-year aggregate and rate denominator

- Bronze: `data/bronze/health/oasis/dtt_std/2000/std_2000_sexuallytran_c01_none.json.gz`, Georgia/Congenital Syphilis: cases 21, rate 15.874695734998411. `data/bronze/health/oasis/dtt_birth/2000/birth_2000_none.json.gz`: Georgia Births 132,286.
- Transform path: `transform.py:1426` calls `_std.build_gold`; `Capture.read_births` at line 305 supplies the denominator lookup; `_std.finish_year` preserves the published rate and counts.
- Gold: `(2000, county_fips=NULL, demographic=all)`: cases 21, births 132,286, rate 15.874695734998411. Independently, 21 × 100,000 / 132,286 reproduces the rate.
- Result: MATCH — preserved, geography correctly nulled, rate correctly remains on its per-100,000 scale.

### Check 2 — collapsed unknown-race residual beside a hidden source cell

- Bronze: `data/bronze/health/oasis/dtt_std/2000/std_2000_sexuallytran_c01_race-eth.json.gz`: Georgia all cases 21; Hispanic 1; non-Hispanic White 1, Black 14, Asian 1, Native American 0, Pacific Islander 0, Multiracial 0. The separate non-Hispanic Unknown raw cell is `-6`.
- Transform path: `transform.py:1426` -> `_std.platform_rows` -> `_std.race_unknown_rows` (`_std.py:610`), the explicitly authorized residual rule; the residual is computed before historical zero-row exclusions.
- Gold: `(2000, NULL, race_unknown)` has cases `21 − (1 + 1 + 14 + 1 + 0 + 0 + 0) = 4`, births/rate NULL. The known counts sum to 17. This is the publisher-table identity allowed by the project's looser residual rule, not an unacknowledged suppression reversal.
- Result: MATCH — concrete recomputation of the source rows collapsed into the derived residual.

### Check 3 — small statewide count, withheld rate

- Bronze: `data/bronze/health/oasis/dtt_std/2005/std_2005_sexuallytran_c01_none.json.gz`, row 12: Georgia cases 2, rate `-5`, adjusted rate `-2`; corresponding birth none response gives 140,903 births.
- Transform path: `transform.py:1426` -> `_dtt.decode_cell`/`_std.finish_year`; published state count retained, negative rate code NULLed.
- Gold: `(2005, NULL, all)`: cases 2, births 140,903, rate NULL.
- Result: MATCH — suppression preserved; the transform does not derive a replacement rate.

### Check 4 — latest-year race selection and extreme valid rate

- Bronze: `data/bronze/health/oasis/dtt_std/2023/std_2023_sexuallytran_c01_race-eth.json.gz`, row 62,198: Muscogee / Black or African-American / Congenital Syphilis / Not Hispanic = cases 7, rate 620.5673758865248. Corresponding birth race/ethnicity response gives 1,128 births.
- Transform path: `transform.py:1426` -> `_rate_topic.race_eth_rows`, birth lookup and geography mapping; source rate survives both mask tests.
- Gold: `(2023, 13215, black)`: cases 7, births 1,128, rate 620.5673758865248. Recomputed 7 × 100,000 / 1,128 agrees.
- Result: MATCH — published extreme retained; non-Hispanic source selection correct.

### Check 5 — sex rates with intentionally unavailable denominator

- Bronze: `data/bronze/health/oasis/dtt_std/2023/std_2023_sexuallytran_c01_sex.json.gz`, row 58: Georgia female cases 68, rate 110.87920688755545; male cases 59, rate 92.6551188027074.
- Transform path: `transform.py:190` declares male/female unavailable denominators; build at line 1426 selects sex rows; `check_sex_rates` at line 379 verifies implied birth denominators.
- Gold: female cases 68/rate 110.87920688755545; male cases 59/rate 92.6551188027074; both births NULL. Rates imply 61,328 female and 63,677 male births, which sum to Georgia's published 125,005 total.
- Result: MATCH — reshape preserves published sex rates without fabricating sex-specific birth counts.

### Check 6 — birth-only mask preserves zero cases

- Bronze: `data/bronze/health/oasis/dtt_std/2000/std_2000_sexuallytran_c01_race-eth.json.gz`, row 13,578: Catoosa / non-Hispanic White cases/rate 0/0. `data/bronze/health/oasis/dtt_birth/2000/birth_2000_race-eth.json.gz`: all births 708 (row 1,036), White births 310 (row 1,043); seven known groups sum to `10 + 310 + 2 + 3 + 2 + 0 + 0 = 327`.
- Transform path: `transform.py:456` `births_unknown_shares`, then `mask_unknown_race` at line 474. Unknown-birth share `(708 − 327) / 708 = 53.8136%`, above 20%; no case share exists because cases are zero.
- Gold: `(2000, 13047, white)` retains cases 0, births NULL, rate NULL; all row retains births 708 and cases/rate 0/0.
- Result: MATCH — birth masking changes its own event's count and the rate, preserving the case count and row.

### Check 7 — exact hidden-cell bounds for case mask

- Bronze: `data/bronze/health/oasis/dtt_std/2000/std_2000_sexuallytran_c01_race-eth.json.gz`: Fulton all cases 9 (row 35,156), non-Hispanic total 8, Hispanic `-7`, non-Hispanic Black `-7`, non-Hispanic Unknown `-6`; non-Hispanic White 0. Hispanic is therefore 1; Black is at most 4; unknown is at least 4. White births are 4,374 in the birth race/ethnicity response.
- Transform path: capture at `transform.py:327` obtains table bounds; `mask_unknown_race` at line 474 masks known race counts/rates from those bounds.
- Gold: `(2000, 13121, white)` has cases/rate NULL, births 4,374. Independent integer minimization gives `5 × unknown − total >= 11`, equivalent to unknown at least 4 of 9, surely above 20%.
- Result: MATCH — source zero is deliberately NULLed by the case-quality mask; births remain published.

### Check 8 — intentionally excluded historical observation

- Bronze: `data/bronze/health/oasis/dtt_std/2009/std_2009_sexuallytran_c01_race-eth.json.gz`, row 448: Georgia Multiracial / Congenital Syphilis / Not Hispanic = cases/rate 0/0. Birth race/ethnicity row 33 gives 4,335 multiracial births.
- Transform path: `transform.py:1422` drop hook -> `_std.apply_drops` and declared unrecorded multiracial year 2009. The case-source evidence is the separate STI total, not the positive birth denominator.
- Gold: no `(2009, NULL, multiracial)` row; all 160 such place rows are omitted that year. Multiracial rows resume in 2010.
- Result: MATCH — negative/disposition trace; explicit project exclusion, not an unmatched birth join or suppressed row deletion.

## Needs Follow-up

- File-level birth provenance is incomplete: `_std.record_year` records only the STD files, while `_infant.read_births` returns the combined birth row count. Consider recording the 48 birth response filenames in the topic manifest with their source directory and per-file row counts. Current denominator coverage and all denominator values were independently verified, so this is not listed as a transformation-accuracy fix.

## Notes

- No existing transform, helper, contract, bronze or gold file was changed, and the transform/validator were not rerun because they write artifacts. The only created/updated file is this report.
- The review evaluates the local bronze snapshot under documented project decisions. The source's interpretation of congenital-syphilis residence/race/year and historical non-recording is qualified in the contract; no live public-health recommendation or external-source refresh is part of this audit.
- Suppressed counts were used as intervals to verify whether the mask threshold is certain; their underlying individual values were not emitted as gold data.
- No early-stop condition triggered. The manifest provenance limitation above does not prevent the completed, exhaustive bronze-to-gold value reconciliation.
