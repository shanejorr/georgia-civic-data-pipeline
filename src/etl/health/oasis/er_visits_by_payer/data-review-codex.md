# Data Review: er_visits_by_payer

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independently reconciled all 2,192,960 gold rows against the actual bronze counts, all-payer denominators and calculated shares, with no missing keys, extra keys or value mismatches. Every excluded source row has an explicit, verified disposition.

## Summary

- Review date: 2026-10-30 (UTC and America/New_York).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — all 1,595 shared-bronze checksums match; no unanalyzed files; current gold reconciles exhaustively to current bronze and current mapping/drop rules. Validation follows the manifest.
- Independence: no previous Claude, Codex or Kimi topic review was read. Only this report was modified.
- Execution: gold was read through projected lazy Parquet scans, partition by partition, using streaming collection; predicate and projection pushdown were retained. Bronze is gzipped row-major JSON, which cannot support Parquet-style pushdown: one response was decoded at a time and only the ER visit count and required headers were retained for reconciliation.

## Files Reviewed

- Transform: `src/etl/health/oasis/er_visits_by_payer/transform.py`.
- Contract: `contracts/health/er_visits_by_payer.odcs.yaml`.
- Bronze files: `data/bronze/health/oasis/dtt_er/`; all 96 `2002..2025/er_<year>_detailed_c01..c04_payer.json.gz` responses and corresponding requests, plus all 24 Detailed `none` responses and requests for denominator verification. Saved page configuration, geography lookup and structure report were inspected.
- Gold files: all 48 `data/gold/health/er_visits_by_payer/year=2002..2025/{counties,states}.parquet` files.
- Manifest: `data/gold/health/er_visits_by_payer/_transform_manifest.json`.
- Validation report: `data/gold/health/er_visits_by_payer/_validation.json`.
- Shared implementation: `src/etl/health/oasis/{_payer,_rate_topic,_hospital,_dtt}.py`; relevant manifest, contract-emitter and validator code.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md`, repository and ETL instructions, `src/etl/health/CLAUDE.md`, cleaning standards and code-review checklist, and the bronze/transform/review/fix/full-pipeline workflow instructions.

## Contract Verification

- Schema/parquet column match: PASS — all 48 files have one common schema and exactly the eight contract columns in authored order: `year`, `county_fips`, `tract_geoid`, `cause`, `payer`, `pct_of_er_visits`, `num_er_visits`, `num_er_visits_all_payers`. Current `column_specs()` declares the same names/types and column descriptions.
- Column roles and grain: PASS — calendar year, county/tract FKs, two categoricals, three metrics. Natural grain is `(year, county_fips, tract_geoid, cause, payer)`; state geography keys are NULL, county rows populate only county FIPS.
- Metric units and derived quality checks: PASS — share is the unique headline metric with `unit: proportion`; both integer counts have `unit: count` and numerator/denominator roles. Counts are complete and nonnegative; shares are in [0,1], NULL exactly for a zero denominator. All 24 contract checks have `type: sql`.
- Categorical enums: PASS — actual gold contains the contract's 84 cause codes and seven payer codes. `cause` has an `all` total; payer explicitly has no total. PeachCare begins in 2006; the unrecordable fetal-oxygen cause ends in 2015.
- Detail levels and layout metadata: PASS — counties/states, default counties, partition `year`, path `health/er_visits_by_payer/year={year}/{detail}.parquet`, 2002–2025 without gaps; no additional Parquet outputs.
- Foreign-key descriptors: PASS — county FIPS targets the global counties natural key; tract GEOID targets tracts and is entirely NULL. All 159 county mappings agree with the counties dimension.
- Schema hash/version consistency: PASS — recomputing `_schema_hash(properties, grain)` yields `a8ebd5a61925c168b5f3e47e451a97139612f8ab1e76e01f87d7b9b709e88e2f`, exactly the contract value; version is 1.0.0. This review requests no schema change.
- Consumer semantics: PASS — `non_additive` declares overlapping nested causes and the denominator repeated across payers; numerator counts remain additive across mutually exclusive payers. Usage gives pooled share as SUM(numerator)/SUM(denominator) within one payer/cause, never an average of shares.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-30T03:38:49.642811+00:00` follows manifest `2026-10-30T03:38:48.529449+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 checks pass, zero fail, zero warn; all 24 contract SQL checks pass. Schema verification covers all 48 files; all 159 populated county keys resolve.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce share formula, exact zero-denominator NULL semantics, no payer total, common denominator, complete payer partition and sums, count <= denominator, counties summing to Georgia, nested cause relationships, complete grid, structural geography/year rules and the recorded-era exclusions. COVID-19 before 2020 and SIDS from 2016 are guarded too.
- The generic validator was inspected through its existing output; it was not rerun because that would overwrite `_validation.json`, outside this audit's write authorization.

## Manifest Verification

- Files processed coverage: PASS — exactly 96 payer responses, four per year. Actual per-file header counts equal every manifest `bronze_rows` entry. Twenty-four `none` responses are separately accounted for in `notes.none_rows_read_for_cross_check`, rather than counted as new payer observations.
- Categorical and recode coverage: PASS — actual non-summary bronze distinct sets equal all 84 cause-map inputs and all eight payer-map inputs; both `unmapped_count` values are zero. Seven payer outputs are appropriate after dropping the redundant total.
- Row-count reconciliation: PASS — 3,060,288 decoded rows minus 867,328 explicitly excluded rows equals 2,192,960 gold rows exactly. Every year independently reconciles, and full natural-key joins find zero missing or extra rows.
- Metric stats sanity: PASS — counts have no NULLs or negative values; share range is [0,1] in every year. The independently observed 745,212 NULL shares match the manifest's 109,404 zero-denominator place/cause/years. Per-year gold counts, count minima/maxima and share NULL counts were inspected against manifest statistics.
- Read loss: PASS — no read-loss events recorded; independent response checks confirm exactly one value block of rows x requested measures, without truncated or duplicated value arrays.

## Row and Join Accounting

- Bronze file/year disposition: PASS — shared bronze has 792 responses: 96 payer inputs and 24 Detailed total-response cross-checks participate here; the remaining 672 responses are other breakdowns/cause lists, outside this payer family's scope. Requests/configuration are decoding and mapping inputs, not fact observations.
- File-read accounting: every year has 39,123 rows in each of c01/c02/c03 and 10,143 in c04, totaling 127,512. All 96 file row counts were directly checked.
- Filter accounting: PASS — 479,808 source summary rows, 322,560 redundant All Payors rows, 53,760 pre-2006 PeachCare rows and 11,200 unrecordable-cause rows from 2016 are explicitly excluded. Every excluded PeachCare/cause count was verified zero; no valid positive count was removed.
- Join accounting: PASS — denominator lookup has exactly one All Payors row per place/cause (13,440 per year), and every payer key has its denominator. `_payer.add_share()` uses `validate='m:1'`. Independent gold comparison uses a full, NULL-aware `1:1` join: zero unmatched keys on either side, zero row multiplication. Geography uses a strict dictionary mapping, with 159 distinct county names and distinct FIPS codes, all matching the dimension; no unknown/noncounty observation survived the source summary filter.
- Summary-check joins: supporting cross-checks compare County Summary with Georgia, selected cause totals with the selected listed children, and All Payors with `none`. The manifest records respectively 19,008, 139,104 and 322,560 comparisons; payer partition checks cover 340,032 groups. These checks do not produce fact rows. The independent audit reverified every nonsummary payer partition and all 322,560 `none` denominators.
- Deduplication accounting: PASS — zero duplicate source natural keys across the four batches in every year; independent expected/gold joins enforce uniqueness. The guard and deterministic count-based dedup in `_payer.finish_year()` therefore remove zero rows.
- Aggregation/unpivot accounting: N/A — retained facts are one source observation per output row, with a denominator lookup and a newly calculated share. No aggregate or collapsed-row fact is manufactured. Summary totals are checks, not new gold facts. A concrete partition recomputation appears below.

### Complete year and detail-level ledger

Each year starts with 127,512 decoded payer rows. Each excludes 19,992 summary rows and 13,440 All Payors rows. The additional era exclusions are shown below.

| Year | Additional exclusions | Gold counties | Gold states | Gold total | NULL shares |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2002 | 13,440 PeachCare | 80,136 | 504 | 80,640 | 31,338 |
| 2003 | 13,440 PeachCare | 80,136 | 504 | 80,640 | 31,254 |
| 2004 | 13,440 PeachCare | 80,136 | 504 | 80,640 | 30,894 |
| 2005 | 13,440 PeachCare | 80,136 | 504 | 80,640 | 30,210 |
| 2006 | 0 | 93,492 | 588 | 94,080 | 34,720 |
| 2007 | 0 | 93,492 | 588 | 94,080 | 35,119 |
| 2008 | 0 | 93,492 | 588 | 94,080 | 34,825 |
| 2009 | 0 | 93,492 | 588 | 94,080 | 34,489 |
| 2010 | 0 | 93,492 | 588 | 94,080 | 34,531 |
| 2011 | 0 | 93,492 | 588 | 94,080 | 34,097 |
| 2012 | 0 | 93,492 | 588 | 94,080 | 33,950 |
| 2013 | 0 | 93,492 | 588 | 94,080 | 33,740 |
| 2014 | 0 | 93,492 | 588 | 94,080 | 33,705 |
| 2015 | 0 | 93,492 | 588 | 94,080 | 32,648 |
| 2016 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 30,037 |
| 2017 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 28,966 |
| 2018 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 29,071 |
| 2019 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 28,196 |
| 2020 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 29,715 |
| 2021 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 28,140 |
| 2022 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 27,209 |
| 2023 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 26,376 |
| 2024 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 26,299 |
| 2025 | 1,120 fetal-oxygen cause | 92,379 | 581 | 92,960 | 25,683 |

The complete rectangular grids explain all category-level coverage: 2002–2005 have 160 places x 84 causes x six payers; 2006–2015 have 160 x 84 x seven; 2016–2025 have 160 x 83 x seven. Every retained categorical key and metric was compared individually, beyond these counts. Counts summed across all causes are not event totals because the cause list nests.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate passed; complete direct bronze/gold equality provides stronger evidence than file timestamps alone. A shared hospital helper has a later modification time than the manifest; its currently used cause map, column descriptions and drop rules agree with current artifacts and the exhaustive reconstruction, so no material drift was found.
- Contract freshness: PASS — current authored column names/types/descriptions agree with gold/contract; recomputed schema hash matches. No `_metadata.json` was used.
- Year coverage: PASS — request year equals folder/filename year throughout 2002–2025; all 24 gold partitions are present.
- Row preservation: PASS — all 2,192,960 retained source observations have exactly one corresponding gold row; no missing/extra keys, duplicate keys or metric mismatches.
- Column coverage: PASS — year derives from request Times, geography from the saved lookup, cause/payer from explicit pinned mappings, count from Emergency Room Visits, denominator from All Payors, share from their quotient. Always-NULL tract GEOID is the domain's documented structural constant.
- Recode accuracy: PASS — 84 cause inputs/eight payer inputs exhaust actual bronze. Mappings are strict. Examples with labels needing clarification include Blood Poisoning -> septicemia, Meningitis -> meningococcal_infection, Skin Cancer -> melanoma, and Lymph Cancer (Hodgkin's Disease) -> hodgkin_lymphoma; the contract supplies the narrower code meanings rather than silently broadening them.
- Asian-family demographic recodes (§5b): N/A — no demographic dimension in this one-way payer breakdown.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — payer rows are independently verified mutually exclusive partitions of All Payors; no racial rows are synthesized.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recoding/collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — all 48 Parquet schemas match the eight-column order above.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no forbidden attributes in fact files.
- Canonical column vocabulary (§16): PASS — `num_*` counts and `pct_of_er_visits` share follow the universal vocabulary; education-specific names do not apply.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject column.
- Tidy long format (§9): PASS — cause/payer/year are row dimensions, not metric column names.
- FK keys present in dimension tables (§13): PASS — all 159 county mappings resolve, with no many-to-one name/FIPS collision; tract is always NULL. No district/school/demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — correct nullable geographic natural keys, explicit categorical enums, share components and additivity declarations.
- Standards compliance (§1–§16): PASS — required dtypes, leading-zero county IDs, explicit exclusion accounting, manifest/quality checks, no fabricated counts and one ER-visit measure family. Source population rates, deduplicated people, significance flags and percent-by-cause/state columns are deliberately excluded under documented payer-scope rules, not silently lost.

## Spot Checks

Source row numbers below are one-based positions in the response `rowHeaders` array. Gold results were verified as part of the exhaustive NULL-aware natural-key comparison.

### Check 1: Earliest year and share formula

- Bronze: `data/bronze/health/oasis/dtt_er/2002/er_2002_detailed_c01_payer.json.gz`, row 2, Georgia / All Causes / Medicaid payors: 649,047 visits; row 1 All Payors: 2,663,540.
- Transform path: topic `build_gold()` at lines 471–481 delegates to `_payer.read_year()` and `_payer.add_share()`; geography attachment makes the state keys NULL.
- Gold: `year=2002/states.parquet`, `cause=all`, `payer=medicaid`: 649,047 / 2,663,540 = 0.24367833785113044.
- Result: MATCH — preserved source numerator, looked-up denominator, correct new share.

### Check 2: PeachCare recording boundary and exclusion

- Bronze: `data/bronze/health/oasis/dtt_er/2002/er_2002_detailed_c01_payer.json.gz`, row 6, Georgia / All Causes / Peachcare payors: raw NULL decodes to 0. All PeachCare counts in all 2002–2005 files are zero.
- Transform path: `PAYER_TOPIC.drop` at topic lines 188–192 includes `pay.peachcare_rules()`, applied by `_hospital.drop_rules()` after year finishing. The rule proves zero counts before removal.
- Gold: no pre-2006 PeachCare keys; exactly 53,760 source rows excluded. By contrast `2006/er_2006_detailed_c01_payer.json.gz` row 6 has 24,113 visits, retained in `year=2006/states.parquet` as 24,113 / 3,237,317 = 0.007448451912494204.
- Result: MATCH — explicit authorized structural exclusion and correct first retained year.

### Check 3: County coding anomaly preserved

- Bronze: `data/bronze/health/oasis/dtt_er/2007/er_2007_detailed_c01_payer.json.gz`, row 8,024, Cobb / All Causes / Self-Pay payors: 127,621 visits; All Payors denominator 156,158.
- Transform path: topic coding-block decision 9 and `_payer.add_share()` preserve the source; county lookup maps Cobb to `13067`. Coding-block detection produces caveats, not a data mask.
- Gold: `year=2007/counties.parquet`, county `13067`, cause `all`, payer `self_pay`: 127,621 / 156,158 = 0.8172556000973373.
- Result: MATCH — the unusual share is source-backed and caveated, not fabricated or filtered.

### Check 4: ICD transition and unrecordable cause

- Bronze: every 2016–2025 payer response row for Lack of Oxygen to the Fetus has zero ER visits. Other causes retain observations: `2016/er_2016_detailed_c01_payer.json.gz` row 2, Georgia Medicaid all causes, has 1,096,046 / 3,952,553.
- Transform path: topic lines 188–192 include `hosp.no_icd10cm_rules()`; `_hospital.drop_rules()` checks the excluded cause counts before dropping. Other causes use the normal share calculation.
- Gold: exactly 11,200 fetal-oxygen keys absent from 2016 onward, as authorized; Georgia's 2016 Medicaid/all row is retained at 0.27730077243746004.
- Result: MATCH — no positive counts lost and no unrelated cause/year dropped.

### Check 5: Small published count, suppressed population rate

- Bronze: `data/bronze/health/oasis/dtt_er/2002/er_2002_detailed_c01_payer.json.gz`, row 25, Georgia / Blood Poisoning / All other payors: count 4, population rate coded `-5`; corresponding All Payors count 290.
- Transform path: `_payer` selects the public count only; cause maps to `septicemia`, payer to `other`, and the topic computes payer composition from fully published counts. It never decodes the hidden population rate into a served rate.
- Gold: `year=2002/states.parquet`, septicemia/other: numerator 4, denominator 290, share 0.013793103448275862. No population-rate column exists.
- Result: MATCH — source count preserved; new payer share has a different, fully published denominator from the source's suppressed population rate.

### Check 6: Latest year

- Bronze: `data/bronze/health/oasis/dtt_er/2025/er_2025_detailed_c01_payer.json.gz`, row 2, Georgia / All Causes / Medicaid payors: 884,106; All Payors 4,066,803.
- Transform path: same explicit count projection, strict payer/cause recodes, denominator lookup and share division as the earliest year.
- Gold: `year=2025/states.parquet`, all/medicaid: 884,106 / 4,066,803 = 0.21739582664810664.
- Result: MATCH — no era-specific schema or metric loss.

### Check 7: Partition recomputation

- Bronze: `data/bronze/health/oasis/dtt_er/2024/er_2024_detailed_c01_payer.json.gz`, Georgia / All Causes, seven non-total payers: Medicaid 921,884; Medicare 795,668; private 1,341,458; self-pay 747,485; PeachCare 951; other 203,936; unknown 19,567.
- Transform path: `_payer` checks that the payer counts sum to All Payors, attaches that total to every retained payer row and drops the redundant total row.
- Gold: all seven counts sum to 4,030,949, the denominator on every row; Medicaid share is 0.22870147947790953. Every count and computed share matches the source. Independent grouping also found zero county-versus-state sum mismatches across every year/cause/payer.
- Result: MATCH — exact partition and formula recomputation. No collapsed-row fact aggregation occurs in this topic.

## Notes

- PASS addresses fidelity to the saved publisher data and the repo's explicit transformation decisions. It does not certify the hospitals' original coding. The source-backed county coding anomalies and reporting gaps remain caveated in the contract.
- Bronze profiling text predates the decision to omit the payer `all` row; the dated domain instructions and transform's decision 5b explicitly supersede that older wording. All Payors counts remain on each payer row as the denominator.
- Existing validator summary/cause-hierarchy results are supporting evidence. Exhaustive independent rechecking covered retained row keys and all three metrics, every `none` denominator, source duplicates, filter zero-count conditions, geography mapping, and county/state count reconciliation.
- The requested 10-minute report deadline was missed; review began at 04:26 UTC and this report was written after 04:40 UTC. No transform, contract, bronze or gold artifact was changed.
