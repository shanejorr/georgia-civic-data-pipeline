# Data Review: resident_population

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 18,118 gold observations exactly match the selected bronze observations; place keys, balances, source-era coverage, and the county bridge reconcile without unexplained loss or duplication.

## Summary

- Review date: 2026-11-13
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the places dimension and place_counties lookup used by the new geography.
- Artifact freshness: FRESH — all six profiled bronze checksums match; current transform predates manifest generation; validation follows the manifest and passes every recorded check.
- Method: independent all-string CSV reads, Python CSV record-count cross-checks, reconstruction of every served natural-key/value tuple, bidirectional anti-joins against actual Parquet, source-part reconciliations, dimension and bridge checks, and read-only execution of contract SQL. No transform or dimension build was rerun.
- Accepted scope decisions: begin in 2000; use SUMLEV 162 balances for Athens-Clarke and Augusta-Richmond; exclude city-by-county parts from facts; retain changed place codes separately with successor links.

## Files Reviewed

- Transform: `src/etl/census/pep/resident_population/transform.py`
- Shared series configuration: `src/etl/census/pep/_population.py`
- Download inventory: `src/etl/census/pep/resident_population/download.py`
- Contract: `contracts/census/resident_population.odcs.yaml`
- Bronze files: `data/bronze/census/pep/resident_population/{sub-est00int.csv,sub-est2020int.csv,sub-est2025_13.csv}`; checksum/inventory accounting also covers the three file-layout PDFs, `sub-est00int.pdf`, `sub-est2020int.pdf`, and `SUB-EST2025.pdf`. PDFs are technical documentation, not additional fact inputs.
- Gold files: all 78 files under `data/gold/census/resident_population/year=2000/` through `year=2025/`, with `states.parquet`, `counties.parquet`, and `places.parquet` each year.
- Manifest: `data/gold/census/resident_population/_transform_manifest.json`
- Validation report: `data/gold/census/resident_population/_validation.json`
- Dimension code and contracts: `src/etl/build_places_dimension.py`, `contracts/_dimensions/places.odcs.yaml`, `contracts/_dimensions/place_counties.odcs.yaml`.
- Dimension data: `data/gold/_dimensions/{places,place_counties,counties}.parquet`.
- Gazetteer input: `data/bronze/census/reference/place_gazetteer/2025_gaz_place_13.txt`.
- Cross-topic comparison: actual gold under `data/gold/census/resident_population_by_age_sex_race/`, restricted to `demographic=all`, `age_bracket=all`, and `sex=all`.
- Supporting docs: topic `bronze-data-structure.md` and `_provenance.md`; `docs/contract-creation.md`; `docs/codex-review-contract.md`; root and ETL/Census instructions; data-cleaning standards and code-review checklist; bronze, transform, review, fix, and pipeline skill instructions. Relevant shared reader, transformer, metadata, emitter, contract-reader, and validator implementations were inspected. Prior topic reviews were not read.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year: Int32`, `county_fips: String`, `place_fips: String`, `population: Int64`, in that order; these match the contract properties and authored column declaration.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_place`, and `metric`; grain is `(year, county_fips, place_fips)`. State rows have both geography keys NULL; county and place rows populate only their own key. Zero duplicate grain tuples.
- Metric units and derived quality checks: PASS — `population` is the sole measure family and key metric, `unit: count`. Integer values are unchanged, positive, and never NULL. The contract's non-negative check and explicit never-NULL check agree with the source.
- Categorical enums: N/A — no persisted fact categorical or demographic column. The internal detail-level mapping is exhaustively checked against source summary levels and output filenames.
- Detail levels and layout metadata: PASS — `counties`, `places`, `states`; default `counties`; partition `year`; `census/resident_population/year={year}/{detail}.parquet`; available years 2000–2025 without gaps. Both local and S3 declarations describe this layout.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips` and `place_fips -> places.place_fips`, both global. The places contract declares one natural primary key; the bridge declares the composite `(place_fips, county_fips)` key and is not a fact-enrichment join.
- Schema hash/version consistency: PASS — independently reconstructed canonical schema hash is `91d07ceae7b7bb21385ff517e4bb7fd46a4a60bb7ba18218d010f955b3500d9a`, identical to the contract; version is 1.0.0 for this new topic. Identity, sub-topic, year range, and authored schema agree.
- User-visible source semantics: PASS — contract prose distinguishes July 1 estimates from April 1 census/base counts, final intercensal series from Vintage 2025, boundary discontinuities at 2010/2020, pre-incorporation back-estimates, balance geographies, and incorporated places from CDPs. It warns against summing cities to obtain counties or the state.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-11-13T20:22:12.058767+00:00`; validation `2026-11-13T20:22:12.132024+00:00`; `passed: true`. Transform mtime is `2026-11-13T20:18:31.030981+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 pass, 0 fail, 0 warning. Schema covers all 78 files; FK check resolves 159 counties and 545 places. Independent execution of the current topic's eight SQL checks also passes.
- Validator warnings explained: N/A — no warnings recorded; independent source and gold comparisons find no missing population cells.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce county-to-state reconciliation and 159 counties/year, one state/year, era-specific place counts, geography-key exclusivity, place populations below the state, and non-NULL population. Non-empty/non-negative checks are emitted automatically. Additional runtime guards compare place spans with the dimension and state/county totals with sibling gold.
- Supporting dimension checks: PASS — read-only execution passes all eight places SQL checks and all six bridge SQL checks; both dimension schemas match their contracts.

## Manifest Verification

- Files processed coverage: PASS — the three actual CSV filenames, full-file row counts (81,625; 81,378; 1,455), columns, and series assignments match `files_processed`. No additional data file is omitted. The PDFs and two Markdown files have documentation-only dispositions.
- Categorical and recode coverage: PASS — every retained source SUMLEV is covered exactly: `040 -> state`, `050 -> county`, `162 -> place`; these are all three manifest bronze values and all three produced levels. `unmapped_count=0`. Other observed levels (`157`, `170`, `172`) are explicitly filtered, not fallback-recoded.
- Row-count reconciliation: PASS — manifest annualized Georgia input 37,650 minus 19,532 explicit exclusions equals 18,118 actual gold rows. The input figure counts a wide source row once per served year; it is not a count of physical CSV records. Every year agrees individually.
- Metric stats sanity: PASS — final per-year non-NULL counts, minima, and maxima match actual gold; zero NULL population cells, overall minimum 6 and maximum 11,302,748. No scale adjustment, synthetic default, or suppression conversion affects any served value.
- Read loss: PASS — no manifest read-loss events; independent Python CSV counts equal the recorded and independently parsed full-file counts for all three inputs.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every source record is accounted for by state selection, explicit SUMLEV selection, and year-column selection in the ledger below.
- Filter accounting: PASS — the national files exclude 80,186 and 79,925 non-Georgia records; Vintage 2025 excludes none by state. Within Georgia, annualized exclusions are 19,404 SUMLEV 157 records, 32 SUMLEV 170 records, and 96 SUMLEV 172 records. These total the manifest's 19,532 explicit filters exactly.
- Join accounting: PASS — the fact-producing path has no enrichment join. The place-span comparison is a 545-to-545 full join on unique `place_fips`, with zero unmatched keys, multiplied rows, or span differences. The sibling check is a 4,160-to-4,160 full join on unique `(year, county_fips)` using NULL-equal state keys; zero unmatched records or differences. Neither check replaces or enriches fact rows.
- Deduplication accounting: PASS — zero duplicate source `(SUMLEV, STATE, COUNTY, PLACE)` tuples among retained rows in each file; years are disjoint across files. There are 18,118 distinct expected natural keys before dedup and 18,118 actual keys after dedup/export. The population-descending tie-break never chooses between competing observations.
- Aggregation/unpivot accounting: PASS — 695 wide rows expand over 10 years; 698 over 10 years; 698 over 6 years. Concatenation yields 18,118. No source rows collapse into computed fact values; no averaged or summed substitute for a published population is served. Independent part sums are checked below as corroboration, rather than as the production formula.

### File and summary-level ledger

All counts in this table are physical source records, before expansion across years.

| Source file | Served years | File rows | Non-GA excluded | GA rows | 040 kept | 050 kept | 162 kept | 157 excluded | 170 excluded | 172 excluded | Gold after year expansion |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sub-est00int.csv | 2000–2009 | 81,625 | 80,186 | 1,439 | 1 | 159 | 535 | 744 | 0 | 0 | 6,950 |
| sub-est2020int.csv | 2010–2019 | 81,378 | 79,925 | 1,453 | 1 | 159 | 538 | 747 | 2 | 6 | 6,980 |
| sub-est2025_13.csv | 2020–2025 | 1,455 | 0 | 1,455 | 1 | 159 | 538 | 749 | 2 | 6 | 4,188 |

Each file's `ESTIMATESBASE*` and `CENSUS*POP` fields describe April 1, not the selected July 1 event. The additional `POPESTIMATE2010` in `sub-est00int.csv` is deliberately superseded by the 2010s series. None of these excluded columns produces extra fact observations.

### Annual row ledger

Every row below was checked against its source file, manifest counters, and all three physical gold files. Each year has exactly one state row and 159 county rows. County population sums equal the published state value exactly in all 26 years.

| Year | GA source rows for year | Explicitly excluded | State rows | County rows | Place rows | Total gold |
|---|---:|---:|---:|---:|---:|---:|
| 2000 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2001 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2002 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2003 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2004 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2005 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2006 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2007 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2008 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2009 | 1,439 | 744 | 1 | 159 | 535 | 695 |
| 2010 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2011 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2012 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2013 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2014 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2015 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2016 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2017 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2018 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2019 | 1,453 | 755 | 1 | 159 | 538 | 698 |
| 2020 | 1,455 | 757 | 1 | 159 | 538 | 698 |
| 2021 | 1,455 | 757 | 1 | 159 | 538 | 698 |
| 2022 | 1,455 | 757 | 1 | 159 | 538 | 698 |
| 2023 | 1,455 | 757 | 1 | 159 | 538 | 698 |
| 2024 | 1,455 | 757 | 1 | 159 | 538 | 698 |
| 2025 | 1,455 | 757 | 1 | 159 | 538 | 698 |

### Place dimension and bridge accounting

- All 545 unique fact place keys match exactly one dimension row. All first/last years and contiguous-year counts agree; 538 are active in Vintage 2025 and seven are historical. A place FK join cannot multiply facts through duplicate dimension keys.
- All 607 bridge rows were independently reconstructed from SUMLEV 157 parts in the latest source file containing each place: seven rows use share year 2009, two use 2019, and 598 use 2025. There are no duplicate place/county pairs. Every county share, share year, and primary-county flag matches bronze; shares agree within 1e-14 of independently calculated fractions. Primary county is the largest population part, with county-code tie-breaking.
- The 538 incorporated-place Gazetteer GEOIDs are unique and match the active-place set exactly. Area, latitude, and longitude agree with the actual Gazetteer on every active place; all seven historical places correctly have no Gazetteer attributes. The optional Gazetteer left join has seven explained unmatched places and no multiplication.
- Source 162 place populations equal the sum of their non-remainder 157 parts for every place in every served year. The `PLACE=99990` county remainder is never mistaken for a city or a dimension key.
- Successor links preserve separate keys: Helena `1337816` and McRae `1349084` point to McRae-Helena `1349100`; Macon `1349000` and Payne `1359584` point to Macon-Bibb `1349008`. Historical facts are neither relabeled nor spliced into successor codes.
- The bridge is a lookup with potentially multiple counties per place. It is not joined into this fact table, so city population is not repeated once per county.

## Reconciliation Checks

- Artifact freshness: PASS — six matching bronze hashes; fresh manifest/validation; exhaustive reconstruction agrees with current output. No unexpected Parquet files or years.
- Contract freshness: PASS — current authored schema and all actual file schemas agree; contract mtime falls between manifest and validation. No `_metadata.json` dependency.
- Year coverage: PASS — exactly 2000–2025 with the prescribed 10/10/6-year source allocation.
- Row preservation: PASS — bidirectional anti-joins on all four columns, using NULL-equal keys, return zero unmatched observations for every year. All 18,118 keys and population values reconcile exactly; no dropped, additional, or changed fact observation.
- Column coverage: PASS — `year` derives from each selected POPESTIMATE suffix; `county_fips` from STATE+COUNTY on 050; `place_fips` from STATE+PLACE on 162; `population` from the corresponding strict integer estimate cast. Geography-prefix constant `13` is source-backed. Names and functional attributes belong to dimensions; COUSUB/CONCIT/PRIMGEO_FLAG/STNAME and alternate-date estimates are legitimately excluded. SUMLEV controls row disposition and output filename.
- Recode accuracy: PASS — all three retained SUMLEV mappings match source geography semantics; 157/170/172 are separately accounted exclusions. No fallback category or name-based geography inference.
- Asian-family demographic recodes (§5b): N/A — no race field or demographic mapping in this topic.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — the fact table contains only all-resident populations.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recoding or collision.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `county_fips`, `place_fips`, `population` in all 78 files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no labels, temporary source fields, or redundant identifiers are persisted. `place_fips` is the expressly authorized natural geography FK.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — Census `population` and geography-key names match the contract and sibling measure; education-specific clauses are inapplicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — source annual columns become the year axis; one population metric.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS for applicable geography FKs — all 159 county and 545 place codes resolve, with preserved zero-padding. No education/demographic FKs exist.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS at the artifact level — independent place FK, unique dimension key, mutually exclusive county/place row keys, and coherent default/detail metadata. No filterable fact categorical is omitted. Runtime API behavior is outside this audit.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — natural keys, correct types, one measure family, no metric fabrication, no suppressed source cells, no impossible count values, shared geography-nulling helper, explicit filters and no-op dedup, final-frame manifest statistics, year/detail export, and generic validation at the end of `main()`.

## Spot Checks

### Check 1: Earliest-era state aggregate

- Bronze: `data/bronze/census/pep/resident_population/sub-est00int.csv`, STATE `13`, SUMLEV `040`, `POPESTIMATE2000=8227303`.
- Transform path: `transform.py:286–332`, then shared geography nulling/export at `389–404`.
- Gold: `data/gold/census/resident_population/year=2000/states.parquet`, `(2000, NULL, NULL, 8227303)`.
- Result: MATCH — preserved July 1 estimate, not ESTIMATESBASE2000; sum of all 159 published county estimates is also 8,227,303.

### Check 2: 2010s era county and source transition

- Bronze: `data/bronze/census/pep/resident_population/sub-est2020int.csv`, STATE `13`, SUMLEV `050`, COUNTY `121`, `POPESTIMATE2010=925415`.
- Transform path: series selection `SERIES_FILES`, `read_series` at `286–332`, county key construction at `313–316`.
- Gold: `data/gold/census/resident_population/year=2010/counties.parquet`, `(2010, 13121, NULL, 925415)`.
- Result: MATCH — the selected 2010s estimate survives; the earlier file's additional 2010 column does not compete through dedup.

### Check 3: Latest-era city and independent part formula

- Bronze: `data/bronze/census/pep/resident_population/sub-est2025_13.csv`, SUMLEV `162`, PLACE `04000`, Atlanta, `POPESTIMATE2025=529110`. Its two 157 parts are DeKalb COUNTY `089`, 43,340, and Fulton COUNTY `121`, 485,770.
- Transform path: place key construction `transform.py:317–320`, integer metric selection `324–328`; bridge fractions are calculated in `src/etl/build_places_dimension.py:build`.
- Gold: `data/gold/census/resident_population/year=2025/places.parquet`, `(2025, NULL, 1304000, 529110)`. Bridge shares are `43340/529110 = 0.08191113379070515` and `485770/529110 = 0.9180888662092949`, with Fulton primary.
- Result: MATCH — 43,340 + 485,770 = 529,110. The fact copies the published whole-city figure; the bridge performs the verified part aggregation/division. The two part records are excluded from facts.

### Check 4: Athens-Clarke balance versus excluded government

- Bronze: `sub-est2025_13.csv`, 162 PLACE `03440` has 128,612 residents in 2025; its 172 balance copy is also 128,612. The 170 whole-government record has 129,921, equal to the Clarke County 050 record.
- Transform path: `transform.py:300–305` excludes 170/172; `317–328` retains the 162 place.
- Gold: `year=2025/places.parquet` contains place `1303440` at 128,612; `year=2025/counties.parquet` contains county `13059` at 129,921. No extra place observation is created for the 170 or 172 record.
- Result: MATCH — the selected balance is the city; the whole county remains independently available. Earliest-era 162 balance also traces correctly: 2000 population 101,126.

### Check 5: Augusta-Richmond balance

- Bronze: `sub-est2025_13.csv`, 162 PLACE `04204` has 201,999 residents in 2025; the 172 balance duplicates that number, while 170 whole-government population is 206,559.
- Transform path: `transform.py:300–328`, same explicit SUMLEV selection.
- Gold: `year=2025/places.parquet` place `1304204` has 201,999; Richmond county `13245` has 206,559 in `counties.parquet`.
- Result: MATCH — balance and whole county remain distinct; duplicate summary levels are excluded.

### Check 6: Changed place codes remain separate

- Bronze: `sub-est00int.csv`, 162 PLACE `49000`, Macon city, `POPESTIMATE2009=91660`; `sub-est2020int.csv`, 162 PLACE `49008`, Macon-Bibb County, `POPESTIMATE2010=155986`.
- Transform path: direct STATE+PLACE construction at `transform.py:317–320`; dimension-span check at `363–376`.
- Gold: 2009 place `1349000` has 91,660; 2010 place `1349008` has 155,986. The dimension records `1349000` through 2009 with successor `1349008`, whose coverage begins in 2010.
- Result: MATCH — historical codes are not overwritten; differing geographical areas are not treated as one continuous city code.

### Check 7: Published pre-incorporation estimates are preserved

- Bronze: `sub-est2020int.csv`, 162 PLACE `77652`, Tucker, `POPESTIMATE2010=33416`; `sub-est2025_13.csv`, 162 PLACE `48288`, Mableton, `POPESTIMATE2020=77112`.
- Transform path: source-series years at `transform.py:292,322–332`; no incorporation-date filtering or synthetic backfill.
- Gold: 2010 Tucker `1377652` has 33,416; 2020 Mableton `1348288` has 77,112.
- Result: MATCH — figures for the later city's area are published by the source, not fabricated by the transform. Contract limitations explain these back-estimates.

## Notes

- No required transform corrections were established. Only this review report was written; existing worktree edits were left untouched.
- This is a local bronze-to-gold audit, not approval, publication, source-retrieval verification, or an end-to-end API/UI review. Equality with the sibling checks shared totals, not an independent upstream population estimate.
- Place geography and codes are interpreted according to the user's explicit decisions. Older generic PEP guidance mentioning only state/county levels does not override the authorized places addition.
- Estimates can refer to different boundary vintages across the 2010 and 2020 transitions. Exact reproduction of bronze does not establish that a change across these transitions is population growth on constant boundaries; the contract states that limitation.
