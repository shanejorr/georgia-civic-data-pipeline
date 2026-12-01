# Data Review: medicare_clinicians

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction from the Georgia bronze listings and geocoder responses matches all 800 gold cells exactly; no accuracy defect requiring a change to `transform.py` was found.

## Summary

- Review date: 2026-10-29 America/New_York (2026-10-30 UTC).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the shared Census ZIP/county inputs.
- Artifact freshness: FRESH — every bronze checksum matches, the transform predates the manifest, and validation follows contract emission and the manifest.
- The 866,127,695-byte national CSV was scanned lazily. The Georgia reconstruction projected only six of its 30 columns; the optimized plan showed `PROJECT 6/30 COLUMNS` and the Georgia predicate on the CSV scan. Separate national accounting projected `State` only. No eager national DataFrame was loaded.
- Findings were derived without reading any previous reviewer report. Only this report was written; the transform and validators were not run in a mode that writes artifacts.

## Files Reviewed

- Transform: `src/etl/health/cms/medicare_clinicians/transform.py`.
- Contract: `contracts/health/medicare_clinicians.odcs.yaml`.
- Bronze directory: `data/bronze/health/cms/medicare_clinicians/` — `DAC_NationalDownloadableFile_2026-10-24.csv`, `DAC_NationalDownloadableFile_metadata_2026-10-24.json`, and all four `census_geocoder_2026-10-24_batchNN_request.csv` / `_response.csv` pairs.
- Shared bronze: `data/bronze/census/reference/zcta/` — `tl_2020_us_zcta520.zip`, `tab20_zcta520_county20_natl.txt`, `dec_dhc_2020_zcta_ga_parts.json`, `dec_dhc_2020_zcta_national.json`; `data/bronze/census/reference/blocks/` — 159 `dec_pl_2020_blocks_{county}.json` responses and `tl_2020_13_tabblock20.zip`.
- Gold: `data/gold/health/medicare_clinicians/year=2026/counties.parquet` (795 rows) and `data/gold/health/medicare_clinicians/year=2026/states.parquet` (5 rows). These are the only topic Parquet files.
- Manifest: `data/gold/health/medicare_clinicians/_transform_manifest.json`.
- Validation report: `data/gold/health/medicare_clinicians/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, and the tract dimension consumed by the shared block-population reconciliation.
- Supporting code: `src/etl/health/cms/geocode_clinicians.py`, `src/etl/health/_zip_county.py`, `src/etl/health/hrsa/_shortage.py` (`read_block_population`), and relevant manifest and schema-hash code in `src/utils/transformers.py` and `src/utils/contract_emitter.py`.
- Supporting documents: the three bronze structure reports; `CLAUDE.md` / its `AGENTS.md` symlink; `src/etl/CLAUDE.md`; `src/etl/health/CLAUDE.md`; `docs/contract-creation.md`; `docs/codex-review-contract.md`; `docs/health-data-sources.md` C6.3; `topic-status.yaml`; the cleaning standards and checklist, bronze-structure, transform, Claude-review, fix-from-reviews and full-pipeline skill instructions.

## Contract Verification

- Schema/parquet column match: PASS — both files have exactly `year`, `county_fips`, `tract_geoid`, `specialty_group`, `num_clinicians`, in that order. Physical Polars types are `Int32`, `String`, `String`, `String`, `Int64`.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, `categorical`, `metric`; primary-key positions 1–4 match `(year, county_fips, tract_geoid, specialty_group)`. The state rows have both geography keys NULL; all tract keys are NULL. There are zero duplicate grain tuples.
- Metric units and derived quality checks: PASS — the sole metric and headline is `num_clinicians`, `unit: count`, with nonnegative SQL. No proportion conversion, denominator or component metric is implied. A separate authored check enforces never-NULL counts.
- Categorical enums: PASS — exactly `all`, `primary_care`, `ob_gyn`, `behavioral_health`, `np_pa`; each has 160 gold rows in 2026, matching its contract value coverage and the manifest.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, partition `year`, and `health/medicare_clinicians/year={year}/{detail}.parquet` describe the two actual files. Available years and year range are 2026 only.
- Foreign-key descriptors: PASS — county and tract keys point to the global dimensions. The 159 non-NULL county keys exactly equal the county dimension's 159 unique keys. The tract relationship is vacuous because every tract key is NULL.
- Schema hash/version consistency: PASS — recomputing the emitter's hash over properties and grain gives `76cbfb0504b250d0cff4f0228714782573069613a1d83a232cca2bd8c12187ce`, exactly the declared hash; version is `1.0.0`.
- Consumer semantics: PASS — `has_total: true` / total `all`, non-additivity on both county and specialty, snapshot `year_meaning`, no suppression and real zeros describe the actual calculation. The contract correctly distinguishes the 2026 snapshot year from graduation year and the 2020 geography/reference vintage.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-30T03:33:56.917393+00:00`; validation `2026-10-30T03:35:06.695001+00:00`; `passed: true`, 22 passing checks, zero failures and zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all are present and passing, as are geography nulling, types, suppression and disclosure checks.
- Validator warnings explained: N/A — none recorded; independent inspection also finds no metric NULLs or invalid counts.
- §15b quality-check coverage (cross-column invariants authored): PASS — county/group bounded by the state/group, specialty bounded by `all`, complete five-group/160-place cube, never-NULL counts, always-NULL tract key and first-snapshot year are authored. The groups and counties overlap, so partition-sum equality would be false and is correctly not enforced.
- Independent execution: PASS — executed all nine contract SQL queries against the current Parquet in an in-memory DuckDB connection: `non_empty` returned 800; all eight violation queries returned 0. No validation artifacts were rewritten.

## Manifest Verification

- Files processed coverage: PASS — all ten topic data files appear individually. Six additional entries describe the shared references, including the explicit `dec_pl_2020_blocks_{county}.json` family covering all 159 county responses. No superseded snapshot exists.
- Categorical and recode coverage: PASS — actual Georgia `pri_spec` distincts equal all 89 `bronze_values_seen` and all 89 mapping keys. Independently declared membership for the 16 selected specialties agrees with every mapping; the other 73 explicitly belong to `all` only. `unmapped_count` is 0; produced values equal both gold and the contract enum. No fallback manufactures an unknown group.
- Row-count reconciliation: PASS — actual national 3,630,233 -> Georgia 100,548 -> retained Georgia listings 100,534 -> 800 aggregate/scaffold cells, as detailed below. Actual raw CSV data lines also number 3,630,233; no parser loss is evident.
- Metric stats sanity: PASS — 800 non-NULL values, 0 NULLs, minimum 0, maximum 48,845 and mean 223.07875 (manifest rounds to 223.0788). Statistics cover the final 800 rows.
- Read loss: PASS — no events recorded; raw national lines equal parsed rows, and each request/response pair has identical unique IDs and matching row counts.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one 2026-10-24 snapshot, one schema era, latest and only snapshot for calendar 2026. The metastore is an identifier/release-date input. Geocoder files supply county placement, not additional clinicians. Shared 2020 Census files supply lookup geography, not a 2020 fact partition. `_provenance.md` and structure reports are documentation. `BlockAssign_ST13_GA.zip` in shared blocks bronze is intentionally unused: this path reads TIGER block interior points and county prefixes directly, and does not need a block-assignment crosswalk.
- Filter accounting: PASS — exactly 3,529,685 listings fail `State = GA`, then 5 geocoded outside Georgia and 9 without a Georgia county or Georgia ZIP are excluded. The remaining 100,534 listings are all accounted for. A missing street or failed geocode alone does not drop a listing.
- Join accounting: PASS — address normalization/hash reconstruction matches the actual request key for every Georgia listing with a street. There are 9,435 unique request keys and exactly the same 9,435 unique response keys; 372 source listings have no street and legitimately no geocode. The ZIP table has 752 unique keys. Both listing joins are many-to-one and preserve 100,548 rows; no street-bearing listing lacks a response. Missing ZIP matches are handled explicitly rather than silently dropped. All placed county keys are in the dimension.
- Deduplication accounting: PASS — the 100,548 listings have 71,272 distinct `(NPI, placed county, primary specialty, inclusion)` combinations, so 29,276 repeat contributions at that projection are deliberately collapsed by distinct-NPI aggregation, not arbitrary row selection. Every listing has a disposition. Final gold has 800 unique keys before any meaningful deduplication; the explicit maximum-count tie-break is a no-op for this run.
- Aggregation/unpivot accounting: PASS — every included listing contributes to `all` and, for a selected primary specialty, one additional group; county contributions require a placed county, while state contributions include unplaced Georgia listings. Python sets independently recomputed every state/county/group count without calling the transform's placement, mapping, cube or reconciliation functions. All 800 expected values match gold. The scaffold creates only missing empty cells and fills them with real 0s.

### File and placement ledger

The four request/response pairs contain 2,500 / 2,500 / 2,500 / 1,935 rows respectively, totaling 9,435 addresses on each side, with no duplicate or unmatched IDs. Source national rows are counted separately; these geocoder rows are lookup records and must not be added to the clinician-listing total.

| 2026 placement disposition | Listings | Distinct NPIs within method | Distinct non-NULL address IDs | Output treatment |
|---|---:|---:|---:|---|
| Georgia exact geocode | 62,196 | 37,227 | 6,576 | Geocoded county and state |
| Georgia non-exact geocode | 25,198 | 16,167 | 1,776 | Geocoded county and state |
| No match, ZIP county available | 10,900 | 9,127 | 947 | ZIP-rule county and state |
| Tie, ZIP county available | 477 | 441 | 77 | ZIP-rule county and state |
| No street, ZIP county available | 371 | 323 | 0 | ZIP-rule county and state |
| Georgia ZIP, county unplaced | 1,392 | 1,309 | 50 | State only |
| Geocode outside Georgia | 5 | 5 | 5 | Excluded |
| No county and non-Georgia ZIP | 9 | 9 | 4 | Excluded |
| Total Georgia-tagged source listings | 100,548 | 48,854 across all methods | 9,435 across all methods | 100,534 included listings |

Method NPI/address counts overlap and are not additive. The retained listings represent 48,845 distinct clinicians; 47,706 have a county placement and 1,139 appear only in the state total. Nine NPIs disappear entirely under the explicit out-of-state exclusions; the other five excluded listings' NPIs have valid included listings. There are 15,092 clinicians in multiple counties, explaining why the county sum of 69,915 exceeds 48,845 statewide. No county-sum residual is published.

| Specialty group | State count | Sum of county counts (overlapping) | County zero cells |
|---|---:|---:|---:|
| all | 48,845 | 69,915 | 2 |
| primary_care | 6,673 | 9,571 | 9 |
| ob_gyn | 1,101 | 1,348 | 81 |
| behavioral_health | 3,552 | 3,865 | 51 |
| np_pa | 13,751 | 19,842 | 9 |

There are 648 observed place/group cells and 152 empty scaffold cells; the empty cells are independently verified as having no qualifying NPI. Counties `13101` and `13125` have no included clinician of any specialty. The resulting write is 795 county rows plus 5 state rows.

### Shared lookup joins

The shared allocator was rebuilt read-only from bronze. Its checks reconcile 232,717 unique P.L. 94-171 blocks with 232,717 unique TIGER block IDs, with equal population on every block and equal totals for every tract. Spatial assignment gives 230,701 blocks in exactly one ZCTA and 2,016 in none (17 residents); no point is assigned twice. County membership comes from each block's GEOID prefix.

Independent key checks find 1,356 unique Georgia relationship keys: 1,333 ZCTA/county pairs plus 23 county/no-ZCTA pairs. The allocator's full comparison against block-summed land/water succeeds without unmatched pairs. Its ZCTA population comparison has 752 unique Georgia DHC keys; all match the 33,774 unique national DHC keys. Joining national population back to county parts is many-to-one. Removing zero-population parts, with the documented three zero-resident ZCTA exceptions, gives 1,330 share rows and 752 unique largest-county keys. The largest county was selected independently in Python by descending population, then ascending county FIPS. No HRSA ZIP-to-ZCTA crosswalk or fractional clinician count was introduced.

The gold scaffold is the intentional Cartesian product `1 year × 160 places × 5 groups = 800`, not an accidental join expansion. Its NULL-equal left join has one count per cell, and independently reconstructed values confirm neither missing observed cells nor multiplied output. The transform's final county reconciliation join is one-to-one on county, with 0-filled counties treated explicitly.

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate passes all 10 topic data files, 4 ZCTA files and 161 block-reference files, with no unanalyzed files. Transform mtime `2026-10-30T03:33:27.542089+00:00` precedes the manifest. Imported geocoder and ZIP helper files also predate it.
- Contract freshness: PASS — contract mtime `2026-10-30T03:33:57.657719+00:00` follows gold/manifest generation and precedes passing validation. Schema, hash, types, coverage, enum and current values agree; no `_metadata.json` is used.
- Year coverage: PASS — the file's pull date supplies calendar 2026. Metastore modified/released dates are 2026-10-02 / 2026-10-15. Graduation years and the 2020 reference vintage do not become observation years.
- Row preservation: PASS — all source listings are included in the explicit ledger, validly aggregated or explicitly excluded. All 800 cells match independently reconstructed NPI sets.
- Column coverage: PASS — see lineage below; optional gender and telehealth breakdowns are deliberately not published, consistent with the chosen specialty-only grain.
- Recode accuracy: PASS — all 89 primary-specialty map entries and all observed values are accounted for; no unknown/pass-through fallback exists. Specialty subsets are clearly described rather than implied to exhaust all clinicians.
- Asian-family demographic recodes (§5b): N/A — no race data or demographic column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic categories. Specialty overlap is independently documented as non-additive.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recoding or collision path.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order matches the health standard and contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no NPI, clinician name, address, coordinates, group identifier, source address ID or other dimension attributes reach gold. `tract_geoid` is the required health FK placeholder, always NULL.
- Canonical column vocabulary (§16): PASS — `num_clinicians` is a count; identifiers and `specialty_group` use the correct names and snake_case. Education-specific vocabulary is inapplicable.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject column.
- Tidy long format (§9): PASS — each specialty group is a row; neither years nor specialties are embedded in metric column names.
- FK keys present in dimension tables (§13): PASS — 159 unique county keys exactly match the dimension; tract keys are all NULL. No district/school/demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — categorical totals, headline metric, county FK, non-additivity and dated snapshot semantics match the stored facts. This audit does not approve or enable serving.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — one headcount family, prescribed types, no impossible negative counts, no suppression substitution, real zero cells, shared geography nulling, year partitions, manifest statistics after deduplication, and validation before export followed by contract-driven validation after emission. Direct lazy reading has explicit raw-versus-parsed loss accounting, appropriate to the national file's size.

### Field-level lineage

| Gold field | Bronze/constant lineage | Transform path | Independent result |
|---|---|---|---|
| year | Selected snapshot filename date `2026-10-24`, calendar year | `Snapshot.year`, selection 515–542; assignment 906–912 | Only 2026; latest/only snapshot |
| county_fips | Geocoder state+county on Georgia matches; otherwise largest-population Georgia ZCTA county for ZIP5; NULL on state rows/unplaced listings | Placement 698–757; county/state aggregation 921–949; geography nulling 997–1001 | Every listing's method reconstructed from raw response fields and source ZIP; all output county cells match |
| tract_geoid | Documented health-domain NULL placeholder | Cube 975–978; column declaration 1307–1314 | All 800 NULL |
| specialty_group | `pri_spec` membership plus the documented `all` total | Maps 201–253; strict recode 760–784; contributions 928–935 | All 89 raw values reviewed, 5 final values, no unmapped values |
| num_clinicians | Distinct source `NPI` per place/group among included listings; 0 only for empty scaffold cells | Distinct counts 947–949; scaffold 952–978 | Exact agreement on every one of 800 cells |

Source enrollment/PAC/address IDs distinguish listings but are not counting units; NPI is the clinician identity. Names, credentials, school/graduation year, secondary specialties, organization and assignment fields are outside the chosen fact family. Address line 1, city, state and normalized ZIP construct the geocoder key; line 2 is deliberately omitted for county geocoding. Geocoder match status supplies placement logic; coordinates/tract/block are unnecessary for a county topic. These fields are neither silently retained as attributes nor mistaken for metrics.

## Spot Checks

All national source rows below are from `data/bronze/health/cms/medicare_clinicians/DAC_NationalDownloadableFile_2026-10-24.csv`, identified by NPI and specialty. Response filenames are in that same directory; gold rows are in `data/gold/health/medicare_clinicians/year=2026/`. Street addresses and names are omitted.

### Check 1 — Exact geocode and multiple counties

- Bronze: NPI (redacted), `CERTIFIED CLINICAL NURSE SPECIALIST (CNS)`, address ID `7e596d1a884e9f78`; `census_geocoder_2026-10-24_batch02_response.csv` row 908 is an exact Georgia match to `13247`. Two source listings for this NPI place it in `13241` and `13247`.
- Transform path: 734–752 (placement), 760–784 (`all`-only specialty), 928–949 (distinct counts).
- Gold: contributes once to `counties.parquet` `(13247, all)=1,032` and `(13241, all)=99`, and once to `states.parquet` `(NULL, all)=48,845`; it creates no selected-specialty contribution.
- Result: MATCH — valid aggregation with county overlap and statewide deduplication.

### Check 2 — Failed geocode uses ZIP county

- Bronze: NPI (redacted), `CLINICAL SOCIAL WORKER`, ZIP5 `30720`, address ID `413f4beb1146b346`; `census_geocoder_2026-10-24_batch01_response.csv` row 1281 is `No_Match`. The ZIP's largest-population Georgia county is `13313`.
- Transform path: 712–713, 749–750 and behavioral-health mapping 207–211; aggregation 928–949.
- Gold: contributes to `(13313, behavioral_health)=30`, `(13313, all)=595`, and the statewide behavioral-health count 3,552. This NPI has one source listing.
- Result: MATCH — county fallback retains the listing and preserves its specialty.

### Check 3 — Non-exact geocode retained

- Bronze: NPI (redacted), `PSYCHIATRY`, address ID `fedd242f1a562f00`; `census_geocoder_2026-10-24_batch04_response.csv` row 967 is a non-exact Georgia match to `13215`.
- Transform path: 706–707, 747–748 and behavioral-health grouping.
- Gold: contributes to `(13215, behavioral_health)=109` and `(13215, all)=1,389`, plus state counts.
- Result: MATCH — non-exact matches use the geocoded county as declared.

### Check 4 — Tie and no-street fallbacks

- Bronze: NPI (redacted), `PHYSICIAN ASSISTANT`, ZIP5 `30577`, address ID `295d67836f3425e9`; `census_geocoder_2026-10-24_batch01_response.csv` row 224 is `Tie`. Separately, NPI (redacted), `PHYSICIAN ASSISTANT`, has no street and ZIP5 `30360`.
- Transform path: 714–717, 749–750; NP/PA map 212; distinct aggregation.
- Gold: the tied address uses county `13257`, whose `np_pa` cell is 44; the no-street listing uses county `13089`, whose `np_pa` cell is 1,888. Both also contribute to their `all` and state cells.
- Result: MATCH — neither missing exact placement nor missing street silently drops the listing.

### Check 5 — Georgia unplaced preserved in state

- Bronze: NPI (redacted), `PSYCHIATRY`, ZIP5 `30374`, address ID `d6c463d376e13875`; `census_geocoder_2026-10-24_batch04_response.csv` row 990 is `No_Match`. No ZIP county is available, and this NPI has just one source listing.
- Transform path: 720–721 and 752 retain it as Georgia; 938–944 omit an unplaced listing from county contributions but include the state contribution.
- Gold: contributes once to state `all=48,845` and `behavioral_health=3,552`, to no county cell. Independent sets reproduce all 1,139 state-only NPIs.
- Result: MATCH — missing county is neither fabricated nor treated as a lost statewide clinician.

### Check 6 — Negative/disposition traces

- Bronze: NPI (redacted), `CHIROPRACTIC`, address ID `98f2f526db331b71`; `census_geocoder_2026-10-24_batch03_response.csv` row 693 matches county `47071` outside Georgia despite source `State=GA`. NPI (redacted), `NURSE PRACTITIONER`, ZIP5 `71446`, address ID `9707fc6eef4dc528`, has `No_Match` in batch03 response row 2176 and no Georgia ZIP/county. Each has just one source listing. A national-filter example is NPI (redacted), `State=AL`, `PHYSICIAN ASSISTANT`.
- Transform path: 710–711 excludes the other-state geocode; 720–722 excludes the non-Georgia ZIP; 795–809 records both reasons. `georgia_rows` applies the state predicate before collection.
- Gold: the first two NPIs are absent from the reconstructed included-NPI sets; the AL listing never enters those sets. All independently reconstructed aggregate cells still exactly match gold.
- Result: MATCH — explicit, counted geography exclusions rather than unexplained loss.

### Check 7 — Malformed ZIP does not erase a valid match

- Bronze: NPI (redacted), `OPTOMETRY`, malformed source ZIP `3033830ND`; normalized ZIP is NULL. Address ID `bca470a6ec327c7e` has an exact Georgia match to `13089` in `census_geocoder_2026-10-24_batch03_response.csv` row 2012.
- Transform path: shared ZIP normalization returns NULL; 704–705 and 747–748 give the valid geocode precedence over ZIP fallback.
- Gold: contributes to `(13089, all)=6,769` and statewide `all`; optometry is correctly an `all`-only specialty.
- Result: MATCH — invalid ZIP does not nullify source-backed county placement.

### Check 8 — Formula-level aggregate and zero reconstruction

- Bronze: after independent placement, Fulton `13121` has 16,627 included listings but 11,621 distinct NPIs. Its primary-care subset has 2,092 listings but 1,609 distinct NPIs. DeKalb `13089` NP/PA has 2,326 listings and 1,888 distinct NPIs; Cobb `13067` behavioral health has 554 listings and 388 distinct NPIs.
- Transform path: 947–949 uses `n_unique(NPI)` rather than listing totals; 969–977 fills absent cells only.
- Gold: the four county cells are respectively 11,621, 1,609, 1,888 and 388, exactly matching the independent sets. Taliaferro `13265` has one included listing/NPI in `all` and `primary_care`, and no qualifying NPI in the other groups; its three corresponding zeros match. The complete output contains precisely 152 such empty cells.
- Result: MATCH — aggregate formula and real-zero scaffold independently verified, including all 800 cells rather than only these examples.

## Notes

- No required transformation fixes or unresolved evidence-backed accuracy risks were identified. This is a review of the current single snapshot; future snapshots must pass the same freshness, specialty and geocoder coverage guards.
- The manifest's generic `total_filtered=3,629,433` is the arithmetic difference between national input rows and aggregate output rows. It includes aggregation compression and is not a literal source-record rejection total. Actual exclusions are the separately recorded `total_filtered_explicit=3,529,699`; the listing ledger above explains the remaining compression.
- The independent calculation implements address cleaning/hashing, specialty selection, inclusion/placement and NPI-set aggregation separately from the topic transform. It reuses the inspected shared Census allocator to rebuild population shares from raw references, then selects largest counties independently; it does not claim an independent replacement for Census geocoding or the underlying geographic source truth.
- The scope is the declared Medicare-only, snapshot, practice/billing-address headcount. The contract makes the geographic uncertainty, missing county placements, selected specialty definitions and overlapping counties explicit. No per-resident rate is claimed or fabricated.
- All work was headless. No transform, contract, bronze, gold, dimension, approval status or prior reviewer report was edited.
