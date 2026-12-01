# Data Review: births_by_payer

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independently reconstructed all 15,200 gold rows from the raw OASIS responses; every key, count, denominator and share matches. All 37,674 source rows have an explained disposition.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 271 profiled input checksums match; current transform and relevant helpers precede the manifest; validation follows it and passes.
- Coverage: all 26 payer responses, 26 total-only responses and 36 gold Parquet files, rather than sampled years alone. The payer response layout is constant; recording coverage changes in 2000-2004, 2005-2006, 2007, 2008 onward, and the Medicare/PeachCare exception years were checked explicitly.
- No transformation correctness defects identified. The documented start-year and unrecordable-payer exclusions were audited as the current topic policy.

## Files Reviewed

- Transform: `src/etl/health/oasis/births_by_payer/transform.py`
- Contract: `contracts/health/births_by_payer.odcs.yaml`
- Shared bronze, resolved from `topic-status.yaml`: `data/bronze/health/oasis/dtt_birth/`.
- Bronze data: all `2000/birth_2000_payer.json.gz` through `2025/birth_2025_payer.json.gz`, their matching `.request.json` files, all 26 corresponding `none` response/request pairs, and the geography, payer and page configuration. Checksummed the entire shared inventory.
- Gold: all `data/gold/health/births_by_payer/year=2008/` through `year=2025/`, each containing `counties.parquet` and `states.parquet`.
- Manifest: `data/gold/health/births_by_payer/_transform_manifest.json`
- Validation report: `data/gold/health/births_by_payer/_validation.json`
- Supporting implementation: `src/etl/health/oasis/{_births,_payer,_rate_topic,_hospital,_dtt}.py`; relevant contract-emission and shared transformation/validation utilities.
- Reference data: `data/gold/_dimensions/counties.parquet`, county/tract dimension contracts, and the `demographic = 'all', mother_age = 'all'` rows in `data/gold/health/births/` for 2008-2025.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, root and ETL/domain agent instructions, cleaning standards/checklist, bronze/transform/review/fix/pipeline workflow skills, and shared bronze `bronze-data-structure.md` and `_provenance.md`.
- Independence: no prior Claude, Codex or Kimi review report was read to develop these findings.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year, county_fips, tract_geoid, payer, pct_of_births, num_births, num_births_all_payers`, in that order, matching the contract and current `column_specs()`.
- Column roles and grain: PASS — year; county/tract foreign keys; payer categorical; three metrics. Natural grain is `(year, county_fips, tract_geoid, payer)`; zero duplicate tuples. State geography keys are NULL, and tract keys are always NULL.
- Types and nullability: PASS — `Int32`, `String`, `String`, `String`, `Float64`, `Int64`, `Int64`. Required year, payer and counts have no NULLs. Geography nullability and nullable share agree with the contract.
- Metric units and derived quality checks: PASS — share is `proportion`, both counts are `count`; exactly one headline metric, with numerator/denominator components correctly marked. Bounds and cross-column SQL match these meanings.
- Categorical enums: PASS — exactly the seven source-derived payer codes; `has_total: false`. The five routinely recorded payers each have 2,880 rows, Medicare 320, PeachCare 480. Contract value coverage correctly describes Medicare in 2013-2014 and PeachCare in 2013, 2014 and 2016, including the 2015 gap.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitions and `health/births_by_payer/year={year}/{detail}.parquet`; local/S3 server paths agree with the layout. Available years are exactly 2008-2025.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips` and `tract_geoid -> tracts.tract_geoid` match dimension contracts. All 159 populated county keys resolve; tract linkage is structurally unused.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `73cfc50c43bef88761953bfadde4e9e66b48b4aeca6d62ca7a177a545116f8bd` equals the contract. Current authored names, types, units, components and natural keys match it.
- Additivity and interpretation: PASS — `non_additive` specifically prohibits summing the repeated denominator across payers, while numerator counts partition the births. Prose states that shares are our calculation, unknown payer is included, the data counts births rather than mothers, and the overlapping `births` topic must not be added to this topic.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T04:18:36.002498+00:00`; validation timestamp `2026-10-30T04:18:36.495325+00:00`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 recorded checks pass, including every required check; no failures or warnings. Independently executed all 19 contract SQL checks against the actual Parquet union: non-empty returns 15,200, and every violation query returns 0.
- Validator warnings explained: N/A — zero warnings; every metric has zero NULLs in every year.
- §15b quality-check coverage (cross-column invariants authored): PASS — formula; zero-denominator/null-share equivalence; payer partition counts and shares; denominator consistency; numerator <= denominator; county-to-state reconciliation; no payer total; recording-year exclusions; always-NULL tract key; year floor and full annual grids. These checks are enforced SQL, not descriptive assertions alone.

## Manifest Verification

- Files processed coverage: PASS — 26 payer responses, each 1,449 decoded rows, exactly match the actual inventory and request years, including the eight years intentionally omitted from gold. Served-year `none` cross-check reads are documented in notes; those responses are supporting checks rather than additional fact observations.
- Categorical and recode coverage: PASS — all eight non-summary source labels are represented in the map, `unmapped_count = 0`; the seven retained outputs exactly match Parquet and contract enums. Source `Unknown payors` is an observed category, not a fallback for failed mappings.
- Row-count reconciliation: PASS — 37,674 bronze - 22,474 explicitly filtered = 15,200 gold, exactly in each year as well as globally.
- Metric stats sanity: PASS — recomputed every recorded annual non-null/null count, null proportion, minimum, maximum and rounded mean for all three metrics; no discrepancies. Stats describe final gold, after exclusions and deduplication.
- Read loss: PASS — no read-loss events or unexplained omissions. Independently checked both value copies for all 1,243,242 first-copy cells across the 26 payer responses using the decoder's display-copy convention; all agree. Birth-count copies also agree exactly after source NULL-as-zero decoding.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the shared directory has 130 responses and 130 matching requests (26 years x five breakdowns), plus 11 configuration files. All 271 are profiled and hash-identical. The only other files are the two profiling/provenance documents. Payer is this topic's fact input; `none` corroborates totals; the 78 `mage`, `race-eth` and `ses` responses and their requests are other breakdowns outside this topic's payer grain. None is an omitted payer input.
- Filter accounting: PASS — 11,592 early-year rows; 3,042 served-year summary rows; 2,880 all-payer total rows; 4,960 unrecordable Medicare/PeachCare rows. Every unrecordable-payer row has exactly zero births in bronze. No unknown geography is filtered.
- Join accounting: PASS — denominator attachment takes 1,280 non-summary source rows per served year and joins to exactly 160 unique place totals (`m:1`), retaining 1,280 rows. Across 18 years: 23,040 before and after; 0 unmatched left keys or unused right place keys. Dropping total rows then leaves 20,160 rows before the 4,960 payer exclusions.
- Geography lookup: PASS — 159 unique county names map to 159 unique FIPS, each naming the same county in the 159-row dimension; 0 mismatches and 0 duplicate dimension keys. Georgia alone maps to the state NULL geography. No multiplication or accidental NULL geography.
- Supporting joins: PASS — total-only comparison has 160 unique keys on both sides per served year (2,880 matched pairs); county-summary/state comparison has nine payer-label pairs per response. An independent raw check also corroborated every `none` total for all 26 years, including excluded years. The published-rate check retains all 18,020 eligible payer rows through its `m:1` total join, with 0 unmatched left keys and 0 unused right keys. The 2007 transition calculation has 159 county rows matched to their totals, with only Georgia's unused total. The `births` gold corroboration is a unique 1:1 full join of 2,880 place-years, with no unmatched keys or count discrepancies.
- Deduplication accounting: PASS — zero duplicate `(place, payer)` keys in all 26 raw responses and zero final natural-key duplicates. Thus the collision guard and explicit count-based tie-break remove no observations.
- Aggregation/unpivot accounting: N/A — payer data is already long, and no source observations collapse into newly aggregated gold rows. The published all-payer count is attached as a denominator, not fabricated by summing overlapping rows. Source summary identities and an explicit share/partition recomputation are nevertheless verified below.

Each ledger row refers to `data/bronze/health/oasis/dtt_birth/{year}/birth_{year}_payer.json.gz`. “Early” counts the whole omitted response; summary counts apply only to served years, avoiding double counting early summary rows. County/state columns are the corresponding output file row counts.

| Year | Decoded | Early | Summary | All payer | Unrecordable payer | Gold | State | County |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2001 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2002 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2003 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2004 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2005 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2006 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2007 | 1449 | 1449 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2008 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2009 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2010 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2011 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2012 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2013 | 1449 | 0 | 169 | 160 | 0 | 1120 | 7 | 1113 |
| 2014 | 1449 | 0 | 169 | 160 | 0 | 1120 | 7 | 1113 |
| 2015 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2016 | 1449 | 0 | 169 | 160 | 160 | 960 | 6 | 954 |
| 2017 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2018 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2019 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2020 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2021 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2022 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2023 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2024 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| 2025 | 1449 | 0 | 169 | 160 | 320 | 800 | 5 | 795 |
| **Total** | **37674** | **11592** | **3042** | **2880** | **4960** | **15200** | **95** | **15105** |

The 169 summary rows per served response are 160 `Selected Payors Total` rows plus nine `County Summary` rows. Before payer exclusions, every real place has eight non-summary rows, including `All Payors`. The seven component payers sum exactly to `All Payors` and `Selected Payors Total` in all 161 source geographies in all 26 years; every payer's counties sum to Georgia and to County Summary.

## Reconciliation Checks

- Artifact freshness: PASS — all 271 checksums match the shared bronze profile; latest non-document bronze mtime is `2026-10-24T22:30:07.453784+00:00`. Transform mtime is `2026-10-30T03:26:17.771767+00:00`; the relevant payer helper also predates the manifest. Manifest/validation timestamps above are correctly ordered.
- Contract freshness: PASS — emitted after the manifest (`2026-10-30T04:18:36.426250+00:00` mtime), before validation; current declarations, hash and every Parquet schema agree. No legacy metadata dependency.
- Year coverage: PASS — exactly 2008-2025 served, no gaps or stale early-year partitions; early-year omissions are explicit and source-backed. Before 2005 only Medicaid/unknown have births; 2005-2006 are entirely unknown; 2007 Georgia is 113,837 unknown / 150,804 births, or 75.4867%.
- Row preservation: PASS — independent reconstruction used request measure indices and the first raw value block, without invoking the transform's gold-building functions. A NULL-aware 1:1 comparison found 0 missing keys, 0 extra keys, 0 mismatched metrics; maximum absolute share difference is 0.
- Column coverage: PASS — every in-scope field has the lineage listed below. Other breakdowns and other measure families remain outside this payer topic. Independently confirmed both Birth Rate and General Fertility Rate use the all-payer denominator: 18,020 eligible cells checked for each measure, 0 identity failures; they cannot be interpreted as payer-specific population rates.
- Recode accuracy: PASS — every non-summary Payor label has one explicit mapping, no fallback; the all-payer code is subsequently excluded by policy after its count supplies the denominator. Summary labels are discarded as summaries, not treated as unknown payer.
- Asian-family demographic recodes (§5b): N/A — no demographic column or race observations in payer requests.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic breakdown.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recode or collision.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — checked in every actual Parquet file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the seven declared fact fields; FIPS and GEOID are the legitimate geography FKs.
- Canonical column vocabulary (§16): PASS — share uses `pct_of_`, counts use `num_`, payer values use snake_case.
- Shared categorical utilities applied (§10a): N/A — no grade or subject; shared `_payer.map_payers()` performs the relevant strict mapping and manifest recording.
- Tidy long format (§9): PASS — payer is a row category; no year/payer/demographic columns encode category values.
- FK keys present in dimension tables (§13): PASS — all 159 county keys resolve; no populated tract keys and no education/demographic FKs.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — payer is a required choice without a total; its temporal availability, headline share, components and denominator non-additivity are declared correctly.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — numeric types/scale, geography nulling, constant-NULL tract key, source NULL-as-zero semantics, manifest accounting and pre-export validation are coherent. No negative/coded birth counts; 13,664 raw NULL count cells decode as published zeros across the 26 source responses. All gold metrics are non-null; share range [0,1], numerator range [0,63,034], denominator range [9,146,464].
- Source anomalies preserved: PASS — independent reproduction of the documented coding screen finds 198 county-payer-years, spanning 129 county-years in 45 counties, exactly matching manifest notes. These rows remain in gold, including Terrell 2010's all-unknown payer mix.

### Field lineage and categorical map

| Gold field | Source and transformation | Verification |
| --- | --- | --- |
| `year` | Request `Times[0]`, checked against response filename/year; cast `Int32` | All 26 requests agree; only 2008-2025 retained |
| `county_fips` | Source Geography -> page geography FIPS, cross-checked against county dimension; Georgia -> NULL | 159 unique matches, no unmatched counties |
| `tract_geoid` | Documented NULL constant for this state/county topic | NULL in all 15,200 rows |
| `payer` | Strict shared Payor map, then documented total/unrecordable exclusions | All eight source labels accounted for below |
| `num_births` | Request-selected `Births` cell; source NULL -> zero; whole nonnegative count -> `Int64` | All 15,200 retained cells equal bronze |
| `num_births_all_payers` | Same place/year's `Births` under `All Payors`, attached many-to-one | Every denominator equals bronze, `none` and `births` gold |
| `pct_of_births` | `num_births / num_births_all_payers`, NULL only for zero denominator | Every computed value equals gold exactly; no zero denominator occurs |

| Source Payor | Canonical value | Disposition / gold rows |
| --- | --- | --- |
| All Payors | `all` | Source total supplies denominator; 2,880 served-year total rows excluded |
| Medicaid payors | `medicaid` | 2,880 |
| Medicare payors | `medicare` | 320, in 2013-2014 only |
| Private Insurance | `private_insurance` | 2,880 |
| Self-Pay payors | `self_pay` | 2,880 |
| Peachcare payors | `peachcare` | 480, in 2013, 2014, 2016 only |
| All other payors | `other` | 2,880 |
| Unknown payors | `unknown` | 2,880; preserved as its own observed category |
| Selected Payors Total | No fact category | Summary row cross-check only |

## Spot Checks

### Check 1: First served year and unknown-payer denominator

- Bronze: `data/bronze/health/oasis/dtt_birth/2008/birth_2008_payer.json.gz`, Georgia / Unknown payors = 34,430; Georgia / All Payors = 146,464.
- Transform path: `transform.py:219` configures the shared payer topic; `_payer.py:555` maps the payer and `_payer.py:588` attaches the total and divides.
- Gold: `data/gold/health/births_by_payer/year=2008/states.parquet`, payer `unknown`, both geography keys NULL; numerator 34,430, denominator 146,464, share `0.2350748306751147`.
- Result: MATCH — preserved counts, correct inclusion of unknown in the denominator.

### Check 2: Medicare's exceptional recording era

- Bronze: `data/bronze/health/oasis/dtt_birth/2013/birth_2013_payer.json.gz`, Georgia / Medicare payors = 13, All Payors = 128,511.
- Transform path: `transform.py:227` supplies `_payer.birth_payer_rules()`; 2013 is allowed. Shared map/share path retains the row.
- Gold: `data/gold/health/births_by_payer/year=2013/states.parquet`, `medicare`, 13 / 128,511 = `0.00010115865567928037`.
- Result: MATCH — the small positive count is retained; no blanket small-cell masking is invented.

### Check 3: PeachCare's non-contiguous recording era

- Bronze: `data/bronze/health/oasis/dtt_birth/2016/birth_2016_payer.json.gz`, Georgia / Peachcare payors = 615, All Payors = 129,940.
- Transform path: `transform.py:227`, `_payer.birth_payer_rules()` retains 2016; map and share helpers process the same source count.
- Gold: `data/gold/health/births_by_payer/year=2016/states.parquet`, `peachcare`, 615 / 129,940 = `0.004732953670925042`.
- Result: MATCH — 2016 survives, while the explicitly unrecordable 2015 rows are excluded.

### Check 4: Latest year and concrete formula reconciliation

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_payer.json.gz`, Georgia: Medicaid 49,852; private 57,371; self-pay 10,218; other 7,533; unknown 169; Medicare/PeachCare zero; All Payors 125,143.
- Transform path: `_payer.py:420` checks the source partition, `_payer.py:588` attaches the published denominator and computes shares, `_payer.py:612` removes the redundant total; `transform.py:1309` onward supplies the shared formula/partition quality checks.
- Gold: `data/gold/health/births_by_payer/year=2025/states.parquet`, five payer rows; 49,852 + 57,371 + 10,218 + 7,533 + 169 = 125,143; Medicaid share `49,852 / 125,143 = 0.39836027584443395`; payer shares sum to 1 within floating-point tolerance.
- Result: MATCH — denominator and formula reconcile. There is no collapsed-row gold aggregation to audit; this recomputes the source partition and derived share directly.

### Check 5: County lookup and extreme published coding mix

- Bronze: `data/bronze/health/oasis/dtt_birth/2010/birth_2010_payer.json.gz`, Terrell / Unknown payors = 144; All Payors = 144.
- Transform path: `_rate_topic.py:1676` verifies county/FIPS mapping; `_rate_topic.py:1700` attaches geography; `transform.py:791` screens coding blocks for documentation without altering the observations.
- Gold: `data/gold/health/births_by_payer/year=2010/counties.parquet`, `county_fips = '13273'`, payer `unknown`, numerator/denominator 144/144, share 1.0.
- Result: MATCH — source extreme preserved with correct county key, rather than masked or dropped.

### Check 6: Source NULL is a real zero, not suppression

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_payer.json.gz`, row 1,187 (one-based), Taliaferro / Unknown payors, `Births = null`; All Payors = 9.
- Transform path: `_dtt.py:531` decodes NULL as source zero; shared map/share/geography path preserves the observation.
- Gold: `data/gold/health/births_by_payer/year=2025/counties.parquet`, FIPS `13265`, payer `unknown`, count 0, denominator 9, share 0.0.
- Result: MATCH — documented OASIS zero semantics retained, no missing-value fabrication.

### Check 7: Explicit negative/disposition traces

- Bronze: `data/bronze/health/oasis/dtt_birth/2005/birth_2005_payer.json.gz`, Georgia has 140,903 births, all unknown payer; 2000 Georgia has 56,171 Medicaid and 76,115 unknown births; 2007 Georgia has 113,837 unknown of 150,804. Also `2025/birth_2025_payer.json.gz` has zero Medicare births in every place.
- Transform path: `transform.py:539` (`check_dropped_years`) verifies the early recording eras and records whole responses as filtered; `transform.py:227` and `_hospital.py:1164` drop unrecordable payer rows only after proving their counts zero.
- Gold: no 2000-2007 partition; no 2025 Medicare row. The 2025 All Payors total is absent as a row but preserved as 125,143 on every Georgia payer row.
- Result: MATCH — exclusions are explicit, quantified and consistent with current policy; they do not hide a positive Medicare/PeachCare count. Early births remain covered by the separate `births` topic.

## Notes

- This audit establishes fidelity to the current bronze snapshot and documented topic scope. It does not establish that OASIS's original payer coding is correct; the contract already documents recording changes and county anomalies.
- Only this report was written. The transform, contracts, dimensions, bronze, gold and stored validator output were not changed or regenerated. Contract SQL was re-executed in memory to preserve the read-only review boundary.
