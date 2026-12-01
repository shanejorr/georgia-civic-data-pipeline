# Data Review: health_care_employment

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 2

Summary: All 33,211 gold rows and their five stored metrics reconcile to bronze under the implemented rules, but the contract authorizes an inaccurate pooled-pay calculation and misstates the reasons for pay NULLs.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 130 bronze files match the profiling SHA-256 inventory; transform mtime `2026-10-28T04:38:28.693559+00:00` precedes manifest generation `2026-10-28T04:38:37.165983+00:00`; passing validation is dated `2026-10-28T04:44:39.016663+00:00`.
- Coverage: exhaustive independent CSV parsing and key/metric comparison, not only sampled values. All 731,713 national source records have a disposition: 698,256 outside Georgia, 246 Georgia unknown-county records excluded, and 33,211 retained records. No unexplained loss, multiplication, or duplicate natural keys.
- Findings: HIGH — rounded employment is an invalid exact denominator for the declared pooled average pay; MEDIUM — served NULL descriptions conflate disclosure suppression with undefined pay and overstate what happens when employment rounds to zero.

## Files Reviewed

- Transform: `src/etl/census/bls_qcew/health_care_employment/transform.py` (all 1,504 lines).
- Contract: `contracts/census/health_care_employment.odcs.yaml`.
- Bronze files: all 130 CSVs in `data/bronze/census/bls_qcew/health_care_employment/`: 70 bulk members for 2000–2013, named `{year}.annual {code} {title}.csv`, and 60 API files for 2014–2025, named `qcew_api_{year}_a_industry_{code}.csv`; each year has codes `62`, `621`, `622`, `623`, `624`.
- Gold files: all 52 `data/gold/census/health_care_employment/year={2000..2025}/{states,counties}.parquet` files, 490 state rows and 32,721 county rows.
- Manifest: `data/gold/census/health_care_employment/_transform_manifest.json`.
- Validation report: `data/gold/census/health_care_employment/_validation.json`.
- Supporting docs: `docs/contract-creation.md`, `docs/codex-review-contract.md`, root `CLAUDE.md` / its `AGENTS.md` symlink, `src/etl/CLAUDE.md`, `src/etl/census/CLAUDE.md`, the cleaning standards/checklist and bronze/transform/review/fix/full-pipeline workflow instructions, and this bronze directory's `bronze-data-structure.md`.
- Supporting code: topic `download.py`; relevant reader, transformer, manifest, metadata, contract-emitter/reader, vocabulary and generic-validator logic; county dimension and its contract; pooled-rate consumers in `src/mcp/tools.py` and `src/datatalk/pooled.py`.
- Publisher definitions: [BLS QCEW field definitions](https://www.bls.gov/help/def/en.htm) and [2025 annual averages methodology](https://www.bls.gov/cew/publications/employment-and-wages-annual-averages/2025/home.htm).

## Contract Verification

- Schema/parquet column match: PASS — all 52 files have the same 11 columns, in contract order: `year`, `county_fips`, `district_code`, `tract_geoid`, `industry`, `ownership`, `num_employees`, `num_establishments`, `total_wages`, `avg_annual_pay`, `employment_location_quotient`.
- Column roles and grain: PASS — `year` + three geography FKs + `industry` + `ownership`; one row per natural key, state geography NULL, no demographic axis. The single headline metric is `num_employees`.
- Metric units and derived quality checks: PASS — employment/establishments are `count`, wages/pay `currency`, and the location quotient a natural `ratio`, retained without dividing by 100. Range checks and authored nonnegative-wage/positive-pay checks match those meanings. The pooling declaration has a separate semantic failure (Fix 1).
- Categorical enums: PASS — five industry values and four ownership values exactly match observed bronze maps and gold. Both have `has_total: false`; neither invents an ownership or all-industries total. Key-metric value-coverage row counts also match actual non-NULL employment rows for every enum value.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition `year`, path `census/health_care_employment/year={year}/{detail}.parquet`, coherent local/S3 servers and 2000–2025 availability without gaps.
- Foreign-key descriptors: PASS — populated county FIPS join to the global counties dimension; district and tract FKs are retained in the census key shape and always NULL. There is no school composite key in this topic.
- Schema hash/version consistency: PASS — independent canonical recomputation gives `5e04cf0490a31ef4de818b3154eb7bfc36e18c0663da1a72645ea92a181de902`, exactly the contract hash. Version `1.0.0` is appropriate for this unapproved initial topic. Column declarations, roles and actual physical types agree.
- Authored pooling and NULL semantics: FAIL — `pooled_rates` treats rounded employment as an exact pay denominator; blanket NULL descriptions contradict 74 masked pay cells and 15 retained positive-pay cells with zero rounded employment. See Fixes 1–2.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp above is later than the manifest, `passed: true`; 21 passing checks, zero failing checks, one warning check.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — every recorded check is passing or the explained warning below. Independently executed all 24 literal contract SQL queries against an in-memory DuckDB view; all assertions pass, including the non-empty check's `mustBeGreaterThan: 0`.
- Validator warnings explained: PASS — establishment NULL rates are 932/1,441 = 64.7% in 2001, 913/1,432 = 63.8% in 2002 and 918/1,439 = 63.8% in 2003. All 2,763 are retained `N` rows whose source establishments are placeholder zero; their NULLs are correct. Establishments are published on later `N` rows and remain present. These are source disclosure regimes, not failed renames.
- §15b quality-check coverage (cross-column invariants authored): PASS — sector/subsector reconciliation with rounding and the 2000 exception, county upper bounds, row-presence checks, suppression co-null relationships, structural geography NULLs and per-row pay rounding bounds are authored. However, these checks do not establish that the separate pooled-pay declaration is valid; their success does not clear Fix 1.

## Manifest Verification

- Files processed coverage: PASS — exact set equality with the 130 current CSVs; every file's full national record count and ordered columns agree with its manifest entry. The two signatures are 43 columns for all 70 bulk files and 38 for all 60 API files.
- Categorical and recode coverage: PASS — exhaustive verification of all five industry mappings and all four ownership mappings, including bulk labels. Observed sets, maps, manifest outputs and contract enums agree; both `unmapped_count` values are zero. No fallback categories.
- Row-count reconciliation: PASS — manifest Georgia input 33,457 minus explicitly filtered 246 equals actual gold 33,211. All 26 per-year bronze/gold/filter counts agree, including expansion factors below 1 solely from excluding `13999`.
- Metric stats sanity: PASS — independently recalculated all 130 metric/year summaries from final parquet: non-NULL counts, NULL counts/fractions, minima, maxima and means match the manifest at its recorded precision. The masked-pay note accounts for exactly 74 additional NULLs.
- Read loss: PASS — no manifest loss events; independent physical-data-line and parsed-record counts agree in every CSV. No unacknowledged read loss.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 130 files read independently; Georgia filter follows exact `13xxx` source geography. National totals are recorded per file, while `row_counts.bronze` intentionally starts after the Georgia filter (`read_file`, lines 977–991).
- Filter accounting: PASS — 698,256 out-of-state/national/MSA records excluded before Georgia accounting; 246 `13999` records explicitly excluded afterward (`transform_file`, lines 1212–1222). All other Georgia records remain, including withheld and zero-employment rows.
- Join accounting: PASS — no relational joins in the transform. Code lookups are total functions on the observed sets: five unique industry keys and four unique ownership keys, zero unmatched inputs, one output per input. Independently checked the county serving join: 159 distinct fact FIPS, 159 unique dimension keys, zero unmatched keys and no possible dimension multiplication. District/tract inputs have no populated keys.
- Deduplication accounting: PASS — zero duplicate `(year, area_fips, industry_code, own_code)` source keys and zero duplicate output grain tuples. All 33,211 rows survive concatenation and the documented dedup no-op. The explicit establishment tie-break never selects between competing observations.
- Aggregation/unpivot accounting: PASS — source already long; no unpivot, synthesized aggregate or many-to-one collapse. The state and sector observations are publisher rows. Consequently there is no collapsed-row transform formula to recompute; the separate contract-driven pooling formula is recomputed in Check 8 and fails.

### Annual ledger

`N` counts retained source rows with withheld employment. Pay masks are additional to `N`; neither operation removes rows. State/counties columns are actual parquet file row counts for that year.

| Year | National source | Georgia input | Excluded 13999 | states.parquet | counties.parquet | Gold | N | Pay masks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2000 | 10,560 | 376 | 0 | 18 | 358 | 376 | 0 | 0 |
| 2001 | 28,085 | 1,450 | 9 | 18 | 1,423 | 1,441 | 932 | 0 |
| 2002 | 28,108 | 1,441 | 9 | 18 | 1,414 | 1,432 | 913 | 0 |
| 2003 | 28,273 | 1,448 | 9 | 18 | 1,421 | 1,439 | 918 | 0 |
| 2004 | 28,284 | 1,338 | 7 | 19 | 1,312 | 1,331 | 818 | 0 |
| 2005 | 28,412 | 1,338 | 7 | 19 | 1,312 | 1,331 | 827 | 0 |
| 2006 | 28,317 | 1,311 | 9 | 19 | 1,283 | 1,302 | 780 | 0 |
| 2007 | 28,341 | 1,307 | 9 | 19 | 1,279 | 1,298 | 792 | 0 |
| 2008 | 28,444 | 1,304 | 9 | 19 | 1,276 | 1,295 | 791 | 0 |
| 2009 | 28,631 | 1,320 | 11 | 19 | 1,290 | 1,309 | 786 | 0 |
| 2010 | 29,113 | 1,323 | 10 | 19 | 1,294 | 1,313 | 792 | 5 |
| 2011 | 29,170 | 1,317 | 10 | 19 | 1,288 | 1,307 | 779 | 5 |
| 2012 | 29,168 | 1,321 | 10 | 19 | 1,292 | 1,311 | 787 | 8 |
| 2013 | 29,241 | 1,322 | 10 | 19 | 1,293 | 1,312 | 793 | 7 |
| 2014 | 29,299 | 1,322 | 10 | 19 | 1,293 | 1,312 | 792 | 7 |
| 2015 | 29,332 | 1,320 | 10 | 19 | 1,291 | 1,310 | 793 | 3 |
| 2016 | 29,287 | 1,320 | 10 | 19 | 1,291 | 1,310 | 790 | 3 |
| 2017 | 29,247 | 1,306 | 11 | 19 | 1,276 | 1,295 | 787 | 0 |
| 2018 | 29,214 | 1,311 | 10 | 19 | 1,282 | 1,301 | 799 | 0 |
| 2019 | 29,245 | 1,306 | 8 | 19 | 1,279 | 1,298 | 803 | 0 |
| 2020 | 29,327 | 1,302 | 10 | 19 | 1,273 | 1,292 | 795 | 0 |
| 2021 | 29,312 | 1,277 | 11 | 19 | 1,247 | 1,266 | 769 | 0 |
| 2022 | 29,377 | 1,283 | 12 | 19 | 1,252 | 1,271 | 314 | 11 |
| 2023 | 29,276 | 1,262 | 12 | 19 | 1,231 | 1,250 | 315 | 7 |
| 2024 | 29,307 | 1,269 | 12 | 19 | 1,238 | 1,257 | 365 | 10 |
| 2025 | 27,343 | 1,263 | 11 | 19 | 1,233 | 1,252 | 376 | 8 |
| Total | 731,713 | 33,457 | 246 | 490 | 32,721 | 33,211 | 18,406 | 74 |

### Per-file Georgia disposition

Each cell is `Georgia input → gold` for exactly one source file, identified by year, industry and the filename patterns in Files Reviewed. Every decrement is `13999`; no other per-file loss occurs. This accounts for all 130 files and all five industry categories.

| Year | 62 | 621 | 622 | 623 | 624 |
|---|---:|---:|---:|---:|---:|
| 2000 | 94 → 94 | 143 → 143 | 15 → 15 | 43 → 43 | 81 → 81 |
| 2001 | 386 → 383 | 326 → 325 | 188 → 187 | 220 → 219 | 330 → 327 |
| 2002 | 385 → 382 | 325 → 324 | 178 → 177 | 223 → 222 | 330 → 327 |
| 2003 | 385 → 382 | 325 → 324 | 177 → 176 | 230 → 229 | 331 → 328 |
| 2004 | 385 → 383 | 328 → 327 | 178 → 177 | 236 → 235 | 211 → 209 |
| 2005 | 384 → 382 | 327 → 326 | 180 → 179 | 237 → 236 | 210 → 208 |
| 2006 | 383 → 380 | 327 → 325 | 149 → 148 | 247 → 246 | 205 → 203 |
| 2007 | 380 → 377 | 327 → 325 | 149 → 148 | 250 → 249 | 201 → 199 |
| 2008 | 378 → 375 | 325 → 323 | 150 → 149 | 252 → 251 | 199 → 197 |
| 2009 | 386 → 383 | 326 → 324 | 158 → 156 | 252 → 250 | 198 → 196 |
| 2010 | 386 → 383 | 326 → 324 | 158 → 156 | 254 → 253 | 199 → 197 |
| 2011 | 387 → 384 | 325 → 324 | 157 → 155 | 247 → 245 | 201 → 199 |
| 2012 | 392 → 389 | 325 → 324 | 158 → 156 | 245 → 243 | 201 → 199 |
| 2013 | 391 → 388 | 322 → 321 | 158 → 155 | 250 → 249 | 201 → 199 |
| 2014 | 386 → 383 | 323 → 322 | 170 → 167 | 249 → 248 | 194 → 192 |
| 2015 | 385 → 382 | 323 → 322 | 166 → 163 | 252 → 251 | 194 → 192 |
| 2016 | 384 → 381 | 325 → 324 | 162 → 159 | 253 → 252 | 196 → 194 |
| 2017 | 380 → 377 | 324 → 323 | 161 → 158 | 246 → 244 | 195 → 193 |
| 2018 | 379 → 376 | 326 → 325 | 162 → 159 | 249 → 248 | 195 → 193 |
| 2019 | 375 → 373 | 322 → 321 | 160 → 158 | 254 → 253 | 195 → 193 |
| 2020 | 375 → 372 | 320 → 319 | 159 → 157 | 254 → 252 | 194 → 192 |
| 2021 | 374 → 371 | 321 → 319 | 159 → 157 | 232 → 230 | 191 → 189 |
| 2022 | 375 → 372 | 322 → 319 | 161 → 159 | 234 → 232 | 191 → 189 |
| 2023 | 367 → 364 | 314 → 312 | 161 → 158 | 230 → 228 | 190 → 188 |
| 2024 | 368 → 365 | 314 → 312 | 164 → 161 | 233 → 231 | 190 → 188 |
| 2025 | 367 → 364 | 314 → 312 | 161 → 159 | 231 → 229 | 190 → 188 |

Ownership reconciliation, independently across every year/place/industry key:

| Ownership | Gold rows | Withheld-employment rows |
|---|---:|---:|
| federal_government | 891 | 0 |
| state_government | 11,564 | 8,035 |
| local_government | 2,769 | 2,221 |
| private | 17,987 | 8,150 |

## Reconciliation Checks

- Artifact freshness: PASS — all prerequisite artifacts current; all 130 checksum matches; no extra parquet or unexplained gold files.
- Contract freshness: PASS — current authored columns/types/maps match gold and contract, with a matching recomputed hash; no `_metadata.json` dependency.
- Year coverage: PASS — every year 2000–2025 has both expected detail files. The 2000 source contains only 133 counties and no `N` rows; the 26 missing counties are not lost in transformation. No zero rows are synthesized for absent cells.
- Row preservation: PASS — all retained source keys match gold exactly, with zero missing, extra or duplicate keys; every stored metric matches an independently built source-derived expected value, including intended suppression and masking.
- Column coverage: PASS — all fact keys/categoricals/required metrics traced below. Optional weekly wage is dropped only after its redundancy check: 14,997 disclosed Georgia rows, maximum `abs(weekly - annual_pay/52)` = $0.50. Other dropped fields have documented constant/label/off-topic/redundant dispositions.
- Recode accuracy: PASS — all nine explicit map entries are semantically and mechanically correct; actual bulk ownership/industry titles agree with pinned mappings. Quarter `A`, size `0`, source year, industry and aggregation codes were checked for every Georgia source record.
- Asian-family demographic recodes (§5b): N/A — no race or demographic fields in bronze or gold.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographics, recode collisions or duplicate source grain.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — all 52 physical schemas use the required census prefix and declared order.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no labels, source administrative codes, crosswalk attributes, topic or detail columns in fact parquet. `county_fips`/`tract_geoid` are allowed geography FKs, not forbidden crosswalk attributes.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — relevant universal rules satisfied; employment and establishment counts use `num_*`, pay uses `avg_*`; education-only names do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject nor demographic is present.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — industry/ownership are rows, years partitioned, five metrics are same-family covered-employment statistics.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 populated county keys resolve uniquely; district/tract always NULL; school/demographic absent.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — keys, filters and joins are correct, but pooled-pay and NULL-reason declarations affect served answers (Fixes 1–2).
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL — stored values, suppression, types, geography, natural keys, manifest and export conform; user-visible aggregation and NULL semantics require the two fixes below. No cosmetic issues are elevated to Required Fixes.

### Field lineage and excluded fields

| Gold field | Bronze lineage / constant | Verification |
|---|---|---|
| year | Filename/discovery year, asserted equal to every source `year`; `qtr=A` | All 33,457 Georgia rows match; cast Int32 |
| county_fips | `area_fips`, except `13000` → NULL and `13999` excluded | All values exact strings; county-dimension coverage complete |
| district_code, tract_geoid | Documented NULL constants: source has no such levels | All 33,211 rows NULL in both fields |
| industry | `industry_code`: 62/621/622/623/624 → the five explicit names | Exact mapping and bulk-title agreement, no fallback |
| ownership | `own_code`: 1/2/3/5 → federal/state/local/private | Exact mapping and bulk-title agreement, no fallback |
| num_employees | `annual_avg_emplvl`; NULL on `N` | All cells match; Int64; 18,406 NULLs |
| num_establishments | `annual_avg_estabs_count` in bulk, `annual_avg_estabs` in API; NULL on 2001–2003 `N` only | All cells match; Int64; 2,763 NULLs |
| total_wages | `total_annual_wages`; NULL on `N` | All cells match; Int64 dollars; 18,406 NULLs |
| avg_annual_pay | Published `avg_annual_pay`; NULL on `N`, additionally 74 disclosed source zeros masked | All cells match the mask; Int64 dollars; 18,480 NULLs; source-positive pay retained even with rounded employment zero |
| employment_location_quotient | `lq_annual_avg_emplvl`; NULL on `N`, its flag checked equal to disclosure flag | All cells match; Float64; 18,406 NULLs; range 0–285.28 is source-backed, median 0.91 |

Bulk label fields are checked then removed. `agglvl_code`, `size_code`, `qtr` and flags control identity/disclosure, not fact grain. UI taxable wages/contributions concern the tax system; other location quotients are explicitly outside this topic's selected statistics; `oty_*` are change statistics intentionally excluded. No required fact field silently disappears.

## Spot Checks

Source CSV line numbers below are one-based and include the header. Metric tuples use `(num_employees, num_establishments, total_wages, avg_annual_pay, employment_location_quotient)`.

### Check 1 — Earliest bulk era and state geography

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/2000.annual 62 Health care and social assistance.csv:380`, area `13000`, ownership `5`, disclosed: `(296375, 15660, 9680550734, 32663, 0.78)`.
- Transform path: `read_file` bulk rename, lines 985–987; `to_gold`, lines 1151–1195; shared geography nulling, lines 1473–1477.
- Gold: `data/gold/census/health_care_employment/year=2000/states.parquet`, industry `health_care_and_social_assistance`, ownership `private`, all three geography keys NULL, same metric tuple.
- Result: MATCH — one source state row preserved; no aggregate synthesized.

### Check 2 — Early establishment suppression

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/2001.annual 62 Health care and social assistance.csv:912`, area `13001`, ownership `5`, disclosure `N`; all five source metrics print zero.
- Transform path: `cast_and_flag`, lines 1096–1116; `to_gold`, lines 1146–1147 and 1187–1191.
- Gold: `data/gold/census/health_care_employment/year=2001/counties.parquet`, county `13001`, sector/private row retained, all five metrics NULL.
- Result: MATCH — suppressed zeros are not served as real counts or pay.

### Check 3 — Later establishment disclosure on a withheld row

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/2004.annual 62 Health care and social assistance.csv:922`, same county/sector/private, disclosure `N`, establishments `19`, employment/wages/pay/LQ zero. Also `2013.annual 62 Health care and social assistance.csv:1125`, county `13121`, ownership `3`, establishments `4`, other metrics withheld.
- Transform path: `estabs_withheld` condition, line 1147; metric projection, lines 1187–1191.
- Gold: corresponding `year=2004/counties.parquet` row `(NULL,19,NULL,NULL,NULL)` and `year=2013/counties.parquet` Fulton/local-government row `(NULL,4,NULL,NULL,NULL)`.
- Result: MATCH — post-2003 published establishments survive; the other metrics remain NULL.

### Check 4 — API era and latest year

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/qcew_api_2014_a_industry_62.csv:980`, state/private `(432921,23208,20309275617,46912,0.82)`; `qcew_api_2025_a_industry_62.csv:1005`, state/private `(613199,37190,43000587838,70125,0.85)`.
- Transform path: column-signature/filename checks, lines 966–977; `to_gold`, lines 1175–1195.
- Gold: matching sector/private state rows in `year=2014/states.parquet` and `year=2025/states.parquet`, respectively, exactly equal to the source tuples.
- Result: MATCH — era boundary, calendar-year attribution and latest-year coverage verified.

### Check 5 — Undefined pay is not disclosure suppression

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/qcew_api_2023_a_industry_623.csv:651`, county `13235` (Pulaski), ownership `2`, disclosure blank, employment `0`, establishments `1`, wages `$105`, annual pay `0`, LQ `0.00`.
- Transform path: `_null_undefined_average_pay`, lines 1278–1302, masks the zero pay after normal disclosure handling.
- Gold: `data/gold/census/health_care_employment/year=2023/counties.parquet`, `nursing_and_residential_care_facilities` / `state_government`, tuple `(0,1,105,NULL,0.0)`.
- Result: MATCH — cell masking preserves other values and the row. Its served description as withheld is MISMATCH (Fix 2): the source disclosure flag is blank.

### Check 6 — Positive pay survives rounded-zero employment

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/2009.annual 62 Health care and social assistance.csv:989`, county `13055` (Chattooga), ownership `1`, disclosure blank: `(0,0,16145,64580,0.00)`.
- Transform path: `to_gold`, lines 1187–1191, then mask only zero pay, lines 1278–1302.
- Gold: corresponding `year=2009/counties.parquet` sector/federal-government row `(0,0,16145,64580,0.0)`.
- Result: MATCH — a fraction of a job can round to zero while its published pay is positive. There are 15 such retained rows, versus 74 zero-employment rows with masked zero pay. Blanket descriptions that pay is NULL whenever employment rounds to zero are MISMATCH (Fix 2).

### Check 7 — Explicit negative/disposition trace

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/qcew_api_2025_a_industry_624.csv:949`, area `13999`, private, employment `1517`, wages `$84,899,146`.
- Transform path: unknown-area filter, lines 1212–1222.
- Gold: no `county_fips='13999'` row anywhere; `year=2025/counties.parquet` excludes this record. Source state rows are preserved independently.
- Result: MATCH — valid exclusion of an undefined county, one of exactly 246 such records; no county or state observation fabricated from it.

### Check 8 — Formula-level reproduction of incorrect pooled pay

- Bronze: `data/bronze/census/bls_qcew/health_care_employment/qcew_api_2022_a_industry_62.csv:1274` and `:1318`: state-government sector rows for Schley `13249` and Twiggs `13289`, both disclosed. Schley has employment `0`, wages `$15,688`, published pay `$62,752`; Twiggs has employment `1`, wages `$88,871`, published pay `$76,175`.
- Transform path: source employment is preserved as the rounded integer at line 1187; source pay is preserved at line 1190. `emit_contract`, lines 1414–1420, declares the exact pooled formula using that rounded count. `USAGE`, lines 731–733, and pay description, lines 909–910, repeat the unqualified formula.
- Gold: both observations in `data/gold/census/health_care_employment/year=2022/counties.parquet` exactly retain those values. Executing the consumer expression gives `(15688+88871)/(0+1) = $104,559`, which exceeds both source averages. A positive-weight combined mean must lie between them. Using the published pays to bound the unrounded denominators gives an implied combined mean approximately `$73,805.74–$73,806.74` (pay rounding ±$0.50), not `$104,559`; this is an audit bound, not a proposed reconstructed gold value.
- Result: MISMATCH — the two stored rows are faithful, but their contract enables an incorrect aggregate (Fix 1). The same defect also occurs on their ambulatory-care rows; it is not a sector/subsector double-counting case.

### Check 9 — Published component reconciliation

- Bronze: the five `qcew_api_2025_a_industry_{62,621,622,623,624}.csv` files, area `13000`, ownership `5`.
- Transform path: source observations are preserved without aggregation; `_sector_sum_check` authors the reconciliation, lines 406–435.
- Gold: in `year=2025/states.parquet`, private subsector jobs are `285483 + 179126 + 66501 + 82090 = 613200`, versus published sector `613199` (difference −1, within rounding). Wages are `22627825045 + 14586609592 + 2893290876 + 2892862325 = 43000587838`, exactly the published sector. Establishments sum to `27144+686+1898+7463=37191`, versus sector `37190`, also difference −1.
- Result: MATCH — publisher rounding preserved instead of overwriting the sector with a synthetic total. All applicable contract component checks also pass exhaustively.

## Required Fixes

### Fix 1: Remove the exact pooled-pay declaration based on rounded employment

- **Severity**: HIGH
- **Issue**: `avg_annual_pay` is based on unrounded employment, while `num_employees` is rounded to an integer. Declaring the former as a `pooled_rates` ratio of `total_wages / num_employees` authorizes materially incorrect MCP/Data Talk results. The emitter's pooling contract requires the declared numerator/denominator to reproduce the metric on each row; that condition is false here. A per-row rounding tolerance does not make the cross-place formula exact.
- **Evidence**: Bronze `data/bronze/census/bls_qcew/health_care_employment/qcew_api_2022_a_industry_62.csv:1274` and `:1318`, area `13249`/`13289`, own `2`, preserve published pays `$62,752`/`$76,175`, wages `$15,688`/`$88,871` and rounded employment `0`/`1`. Gold `data/gold/census/health_care_employment/year=2022/counties.parquet` contains the identical rows. The authored contract's formula produces `$104,559`, above both component averages and about 41.7% above the source-supported pooled value. `src/mcp/tools.py:1804`–`1815` actually computes this ratio without a rounding qualification; Data Talk consumes that result. BLS explicitly bases average pay on unrounded values. See [BLS field definitions](https://www.bls.gov/help/def/en.htm).
- **Location**: `src/etl/census/bls_qcew/health_care_employment/transform.py:1414`–`1420`; related unqualified claims at `:731`–`733`, `:909`–`910` and the module explanation at `:103`–`105`.
- **Suggested fix**: Remove the `avg_annual_pay` `pooled_rates` declaration while only the rounded denominator is available. Keep BLS's published row pay. Revise the authored usage/description so sums of wages divided by rounded employment are identified only as an approximation that may be badly biased for small cells, rather than the exact pooled pay or BLS's aggregate method. Do not NULL valid positive pay or infer unrounded gold counts from rounded pays to satisfy the declaration. Re-enable exact pooling only with a source-backed denominator that supports it; regenerate the contract through the transform.

### Fix 2: Distinguish undefined pay from withheld cells in served NULL descriptions

- **Severity**: MEDIUM
- **Issue**: `LIMITATIONS` and `USAGE` classify NULLs as withheld, although `_null_undefined_average_pay` introduces 74 pay NULLs on disclosed source records. The limitation and `avg_annual_pay.null_meaning` also describe pay as NULL wherever employment rounds to zero, contradicting the 15 valid positive pays retained on such rows. These are incorrect explanations of current gold, including the limitations prefix consumed by Data Talk.
- **Evidence**: Bronze `data/bronze/census/bls_qcew/health_care_employment/qcew_api_2023_a_industry_623.csv:651` has a blank disclosure flag, Pulaski `13235` / state-government, employment `0`, wages `$105`, pay `0`. Gold `data/gold/census/health_care_employment/year=2023/counties.parquet` keeps wages/employment but masks pay to NULL; this is not confidentiality suppression. Conversely, bronze `2009.annual 62 Health care and social assistance.csv:989` and its gold `year=2009/counties.parquet` Chattooga/federal-government row retain employment `0` and positive pay `$64,580`. The manifest records 74 pay masks, and exhaustive gold inspection finds 89 disclosed zero-employment rows: 74 with NULL pay and 15 with positive pay. The actual mask tests `avg_annual_pay == 0`, not simply zero employment.
- **Location**: `src/etl/census/bls_qcew/health_care_employment/transform.py:694`–`696`, `:714`–`715`, `:733` and `:898`–`902`; mask establishing the real rule at `:1278`–`1302`.
- **Suggested fix**: Update the authored limitations, usage and pay `null_meaning` to distinguish BLS-withheld metrics from disclosed zero-pay cells masked as undefined. State that zero source pay is masked, all those rows have zero rounded employment, and valid positive published pay can remain when employment rounds to zero. Keep the existing cell-level mask and positive published values; this fix changes the emitted explanation, not the schema or valid stored observations.

## Notes

- No early-stop condition triggered. Both eras, all publication regimes, all categories and every retained source metric were reviewed.
- Existing Claude/Codex review reports were not read. Only this `data-review-codex.md` was created; transform, contract, validator output, bronze and gold were not modified, and the transform was not rerun.
- Review snapshot: transform SHA-256 `f914e3eba14627520565cb8751970c804612edf24583082abb56a0731a829462`; contract `8fa631054c6ba78ddf067988f4270f2284b4577a5418209a0a0aa0def0e77cc1`; manifest `e2f90b634c5bd12fce01d0545405e15be566f2a5728904552d4992386a79ee81`; validation `5cc0825582f77a50f412a2f0acf92e261c28393331964593580150e5f44d223b`.
