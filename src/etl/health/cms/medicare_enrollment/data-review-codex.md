# Data Review: medicare_enrollment

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 28,160 gold rows and 112,640 metric cells match independent reconstruction from bronze; the only excluded observations are 176 fully suppressed Unknown-county records.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 10 bronze checksums match the structure report, both transform modules predate the manifest, and validation is newer than the manifest and every gold file.
- Independently decoded every source page and reconstructed every retained key, three beneficiary counts, and the calculated share without using the transform's mappings or arithmetic helpers. There are zero missing keys, extra keys, duplicate keys, or unequal metric cells.
- Separately executed the current read/derive/deduplication pipeline in memory, without calling its writers or `main()`. Its final frame exactly matches current gold.
- One source schema covers January 2013–July 2026. Annual rows cover 2013–2025; 2026 has seven monthly observations per place and no fabricated annual figure.

## Files Reviewed

- Transform: `src/etl/health/cms/medicare_enrollment/transform.py`
- Shared reader and declarations: `src/etl/health/cms/_medicare_enrollment.py`
- Contract: `contracts/health/medicare_enrollment.odcs.yaml`
- Bronze directory: `data/bronze/health/cms/medicare_monthly_enrollment/`, resolved through this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze facts: `enrollment_county_p001.json` through `enrollment_county_p006.json`, plus `enrollment_state_p001.json`; all seven files were decoded in full.
- Bronze metadata/documentation: `dataset_meta.json`, `Medicare Monthly Enrollment Data Dictionary.pdf`, `MME_RY24_Methodology_20240627_508.pdf`, `bronze-data-structure.md`, and `_provenance.md`. Both PDFs were read through text extraction to stdout.
- Gold files: all 28 files under `data/gold/health/medicare_enrollment/year=2013/` through `year=2026/`, each containing `counties.parquet` and `states.parquet`.
- Manifest: `data/gold/health/medicare_enrollment/_transform_manifest.json`
- Validation report: `data/gold/health/medicare_enrollment/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet`; `contracts/_dimensions/counties.odcs.yaml` and `contracts/_dimensions/tracts.odcs.yaml`.
- Supporting context: repository and ETL `CLAUDE.md` instructions; `src/etl/health/CLAUDE.md`; `docs/health-data-sources.md` C3; `docs/contract-creation.md`; `docs/codex-review-contract.md`; cleaning standards/checklist and the bronze, transform, review, fix, and pipeline skill instructions; relevant transformer, contract-emitter, metadata, contract-reader, vocabulary, and validator utilities.
- Independence: no prior Claude, Codex, or Kimi review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all 28 files have the same eight columns in exactly the contract and authored declaration order. Physical types agree with the contract-derived Polars type specification.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, one categorical `month`, and four metrics. The logical grain and primary-key positions are `(year, county_fips, tract_geoid, month)`. Geography FKs are nullable; `year` and `month` are required and populated.
- Metric units and derived quality checks: PASS — `pct_medicare_advantage` is a bounded `proportion`; the three beneficiary columns are `count`. Exactly one key metric is declared; MA is its numerator and total beneficiaries its denominator. Unit bounds and enum membership are executable SQL checks.
- Categorical enums: PASS — all 13 declared month values match independent source mapping, manifest values, and actual gold. `has_total`, `total_value = all`, every `value_coverage` entry, and `total_row_years = 2013–2025` agree with gold, including the absence of an annual row in 2026.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning, local/S3 Parquet locations, path template `health/medicare_enrollment/year={year}/{detail}.parquet`, `sub_topic = cms`, and year range `2013-2026` match the files. No unexpected Parquet files exist.
- Foreign-key descriptors: PASS — `county_fips -> counties.county_fips` and `tract_geoid -> tracts.tract_geoid`, both global, match the dimension contracts. All 159 populated county keys resolve; there are no populated tract keys.
- Schema hash/version consistency: PASS — current `build_columns()` declarations reproduce contract names, order, logical/physical types, required flags, descriptions, enums, roles, units, component markers, headline marker, and null meanings. Recomputed schema hash is `ae77c8f05bbab961343e3054bcc673fef45e82d5c6cfedbe925489e3b72e5831`; version is `1.0.0`.
- Serving semantics: PASS — descriptions explicitly identify the numerator as Medicare Advantage **and other health plans**, annual counts as person-years/average monthly enrollment, and the share as our calculation. `non_additive` prevents treating months as additive and identifies the total's overlap with its component count columns. Usage gives the ratio-of-sums formula for pooling counties within one year and month.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-28T10:17:37.421568+00:00`; validation `2026-10-28T10:21:21.931709+00:00`; `passed: true`. Transform mtime is `10:16:42.923378+00:00`, shared-helper mtime `10:17:36.073448+00:00`, and newest Parquet mtime `10:17:37.420024+00:00` on the same date.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 recorded checks pass, including all 19 contract SQL checks. FK details report 159 resolving county keys and no populated tract keys.
- Validator warnings explained: N/A — zero warnings and zero failures. Every metric is populated in every year; no null-rate spike is hidden by averaging.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks enforce delivery-system partition reconciliation (exact monthly, tolerance one annually), share formula, share/component null equivalence, published delivery-system counts, annual averages for each count, no tract observations, complete state/county coverage per month, annual rows only in complete years, historical month coverage, source-year floor, and non-null totals. All entries declare `type: sql` and scope through geography/null-aware expressions.

## Manifest Verification

- Files processed coverage: PASS — all seven fact pages appear exactly once with correct row counts and all 60 source headers. A page's recorded `year` is its maximum observed source year, as implemented by the shared reader; pages span years, and coverage was reconciled using actual `YEAR` values rather than that file-level label. `dataset_meta.json` supplies release/schema metadata; the two PDFs supply definitions, not fact rows.
- Categorical and recode coverage: PASS — every source month label is accounted for, every mapping is semantically correct, and `unmapped_count` is zero. The State/County routing is explicit and all source rows agree with their page's level and `GA`/`Georgia` identifiers.
- Row-count reconciliation: PASS — 28,336 bronze rows minus 176 explicitly filtered Unknown-county rows equals 28,160 gold rows. Every year's bronze, filtered, and gold counts matches the manifest exactly. The expansion factor is `160/161 = 0.9937888198757764` throughout.
- Metric stats sanity: PASS — all 56 year/metric combinations reproduce the manifest's populated/null counts, minimum, maximum, and rounded mean. The source counts and gold counts match exactly; independently computed shares have maximum absolute difference zero.
- Read-loss accounting: PASS — no read-loss events are present, consistent with exact JSON-array row counts and complete parsing. There are no masks or reclassified observations requiring explanation.

Every month mapping was checked against actual source values:

| Bronze | Gold | Result |
|---|---|---|
| January | `01` | PASS |
| February | `02` | PASS |
| March | `03` | PASS |
| April | `04` | PASS |
| May | `05` | PASS |
| June | `06` | PASS |
| July | `07` | PASS |
| August | `08` | PASS |
| September | `09` | PASS |
| October | `10` | PASS |
| November | `11` | PASS |
| December | `12` | PASS |
| Year | `all` | PASS — published annual person-years, not December |

Actual final-data ranges (all metrics have zero nulls and zero zero-valued cells):

| Metric | Minimum | Maximum |
|---|---:|---:|
| `pct_medicare_advantage` | 0.12545611358057454 | 0.7385524372230429 |
| `num_beneficiaries` | 435 | 2,033,942 |
| `num_beneficiaries_original_medicare` | 169 | 1,060,512 |
| `num_beneficiaries_ma` | 66 | 1,142,241 |

## Row and Join Accounting

- Bronze file/year disposition: PASS — the following ledger accounts for every fact page. All source rows have 60 string-valued fields, the expected header order, and a unique `(YEAR, MONTH, BENE_FIPS_CD)` key.
- Filter accounting: PASS — only `BENE_FIPS_CD = 13999` is removed (`_medicare_enrollment.py:459–474`). All 176 such rows have `*` in every one of their 53 count fields: 9,328 suppressed cells, including all 528 suppressed cells in this topic's three source metrics. These rows are not one of Georgia's 159 counties and have no county-dimension target. No retained count is suppressed or silently failed parsing.
- Join accounting: PASS — the county-name check (`_medicare_enrollment.py:363–384`) has 159 distinct source FIPS/name pairs and a 159-row dimension with 159 unique keys; left join output is 159 rows, with zero unmatched keys on either side and zero name disagreements after case normalization. This check does not enrich or filter fact rows. The state-versus-county diagnostic join (`_medicare_enrollment.py:671–683`) has 176 unique year/month keys on each side, produces 176 rows, and has zero unmatched keys on either side; it feeds notes/prose only. Neither join multiplies gold observations.
- Deduplication accounting: PASS — zero duplicate source keys before filtering and zero duplicate natural keys before and after deduplication. County keys include year, county FIPS, and month; state keys include year and month. The documented larger-total tie-break is unused: 28,160 rows enter and leave deduplication (`transform.py:622–635`).
- Aggregation/unpivot accounting: N/A for production of gold observations — source is already at the served place/year/month grain. Three counts are selected and one share is calculated per retained row; annual and state rows are copied from published rows. No source observations collapse or expand. Diagnostic county sums and annual means were independently recomputed below.

File ledger; filenames below are relative to the shared bronze directory:

| File | Rows read | Source-year row counts | Unknown rows removed | Rows preserved |
|---|---:|---|---:|---:|
| `enrollment_county_p001.json` | 5,000 | 2013: 2,080; 2014: 2,080; 2015: 840 | 31 | 4,969 |
| `enrollment_county_p002.json` | 5,000 | 2015: 1,240; 2016: 2,080; 2017: 1,680 | 31 | 4,969 |
| `enrollment_county_p003.json` | 5,000 | 2017: 400; 2018: 2,080; 2019: 2,080; 2020: 440 | 31 | 4,969 |
| `enrollment_county_p004.json` | 5,000 | 2020: 1,640; 2021: 2,080; 2022: 1,280 | 32 | 4,968 |
| `enrollment_county_p005.json` | 5,000 | 2022: 800; 2023: 2,080; 2024: 2,080; 2025: 40 | 31 | 4,969 |
| `enrollment_county_p006.json` | 3,160 | 2025: 2,040; 2026: 1,120 | 20 | 3,140 |
| `enrollment_state_p001.json` | 176 | 2013–2025: 13 each; 2026: 7 | 0 | 176 |
| **Total** | **28,336** | **14 calendar years** | **176** | **28,160** |

Year/detail ledger; gold state and county columns are the exact row counts of that year's `states.parquet` and `counties.parquet`:

| Year | Bronze state | Bronze county | Unknown removed | Gold state | Gold county | Month values per place |
|---|---:|---:|---:|---:|---:|---|
| 2013 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2014 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2015 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2016 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2017 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2018 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2019 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2020 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2021 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2022 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2023 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2024 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2025 | 13 | 2,080 | 13 | 13 | 2,067 | `01`–`12`, `all` |
| 2026 | 7 | 1,120 | 7 | 7 | 1,113 | `01`–`07` |

Current-code stage ledger, executed in memory:

| Step | Input rows | Output rows | Disposition |
|---|---:|---:|---|
| Decode and concatenate all pages | 28,336 JSON objects | 28,336 | No read loss, skipped page, or repeated key |
| Filter Unknown county and attach keys | 28,336 | 28,160 | 176 fully suppressed Unknown observations excluded |
| Select/cast three counts | 28,160 | 28,160 | All retained count strings parse exactly |
| Calculate MA share | 28,160 | 28,160 | MA count divided by published total |
| Harmonize/select/concatenate | 28,160 | 28,160 | No missing-column fallback fires |
| Collision guard and deduplication | 28,160 | 28,160 | No duplicate group exists |
| Geography nulling | 28,160 | 28,160 | State county FIPS and every tract GEOID are NULL |
| Existing gold, all partitions | 28,160 | 28,160 | Exact equality to final in-memory frame |

## Reconciliation Checks

- Artifact freshness: PASS — native freshness gate returned `PASS: all 10 bronze file checksums match; no unanalyzed files`; inventory, code mtimes, runtime timestamps, and full reconstruction agree.
- Contract freshness: PASS — current authored schema matches contract and every Parquet file, with matching recomputed hash. No legacy metadata artifact is used.
- Year coverage: PASS — all 14 years exist, with the exact source month sets. `YEAR`, rather than release filename or page-level manifest year, determines each observation's year.
- Row preservation: PASS — independently reconstructed and matched all 28,160 retained natural keys and 112,640 metric cells, with zero differences. Every year/month has 160 gold rows: one state and 159 counties.
- Column coverage: PASS — every one of 60 source columns has an explicit disposition: seven identifiers, three selected counts, and 50 enumerated exclusions. Reverse lineage for every gold column is documented below.
- Recode accuracy: PASS — all 13 month mappings and both geography-level routes agree with actual source values; there is no fallback category or invented observation.
- Asian-family demographic recodes (§5b): N/A — this topic deliberately excludes demographic partitions. Bronze `API_TOT_BENES` is explicitly Asian/Pacific Islander in CMS's dictionary; no Asian-only or combined race rows are emitted.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis is served.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collision occurs.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order is `year`, `county_fips`, `tract_geoid`, `month`, `pct_medicare_advantage`, `num_beneficiaries`, `num_beneficiaries_original_medicare`, `num_beneficiaries_ma`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the required keys, month categorical, and four metrics reach Parquet. `tract_geoid` is the mandated health geography FK, always NULL here.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable count/share naming conforms and recorded vocabulary validation passes; education-specific names are N/A.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither grade nor subject is present.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — year and month are row keys; the retained metrics are the headline's numerator/denominator and complementary delivery-system count, one measure family.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS for the applicable health FK — all 159 county keys resolve; tract keys are all NULL. Education/demographic keys are absent.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — month is a declared categorical grain contributor with the annual total's actual availability; county/tract FK roles and non-additivity declarations express the data's shape. This is an artifact audit, not a live endpoint test.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — year `Int32`, identifiers/month `String`, counts `Int64`, share `Float64`; suppression is inherited; no impossible values, silent defaults, unexplained nulls, empty outputs, or lost observations occur. Pre-export validation and null-spike checks precede export; generic validation is the final pipeline action.

Field lineage and source-column disposition:

| Gold column or source group | Bronze origin / explicit disposition | Logic and result |
|---|---|---|
| `year` | `YEAR` | Strict `Int32` cast in `_medicare_enrollment.py:474–482`; exact source year on every row |
| `county_fips` | `BENE_FIPS_CD`, conditioned on `BENE_GEO_LVL` | Five-digit county strings preserved; state `13` becomes NULL; `13999` excluded |
| `tract_geoid` | Documented health-domain constant | Typed NULL on every row; CMS publishes no tract observations |
| `month` | `MONTH` | All 12 month names mapped to `01`–`12`; `Year` mapped to `all`; no fallback |
| `pct_medicare_advantage` | `MA_AND_OTH_BENES / TOT_BENES` | `transform.py:326–337`; ratio of published counts, no average of county/month shares |
| `num_beneficiaries` | `TOT_BENES` | Exact `Int64`; denominator marker |
| `num_beneficiaries_original_medicare` | `ORGNL_MDCR_BENES` | Exact `Int64`; complement within delivery-system family |
| `num_beneficiaries_ma` | `MA_AND_OTH_BENES` | Exact `Int64`; numerator marker; includes other health plans |
| Remaining geography identifiers/labels | `BENE_GEO_LVL`, `BENE_STATE_ABRVTN`, `BENE_STATE_DESC`, `BENE_COUNTY_DESC` | Routing, GA scope checks, and county name/FIPS validation; labels do not enter facts |
| 24 demographic count fields | Six `AGED_*`/`DSBLD_*`, two sex, six race, ten age-band fields | Explicitly excluded in `NOT_IN_GOLD`; CMS does not cross these with delivery system. The structure report explicitly permits exclusion, so no unsupported demographic MA share is fabricated |
| 10 dual-eligibility fields | `DUAL_*`, `FULL_DUAL_*`, `PART_DUAL_*`, `NODUAL_*`, `QMB_*`, `SLMB_*`, `QDWI_QI_BENES`, `OTHR_FULL_DUAL_MDCD_BENES` | Explicit separate measure family, assigned to the dual-eligibility sibling; no assumption that sibling output passes this audit |
| Nine Part A/B variant fields | Three each of `A_B_*`, `A_*`, `B_*` | Explicit same-event variant exclusion, permitted by the structure report |
| Seven prescription-drug fields | `PRSCRPTN_DRUG_*` | Explicit Part D/LIS family exclusion; optional separate topic |

Aggregate/formula reconciliations:

- All 26,080 monthly rows satisfy `Original + MA = total` exactly. Among 2,080 annual rows, `total - Original - MA` is zero on 1,573 rows, -1 on 300, and +1 on 207. The 507 nonzero annual differences comprise 506 county rows and one state row; all are explained by separately rounded published person-year counts.
- For all 2,080 place/complete-year cells and all three counts (6,240 comparisons), the published annual value differs from the mean of twelve monthly source counts by at most 0.5. Annual observations are retained source rows, not transform-generated rollups.
- State minus county sums, checked for every year/month and each count: monthly total and Original Medicare gaps are 0–3; monthly MA gap is always zero. Annual total gaps are -13 to -1, Original Medicare -13 to +4, and MA -13 to -3. These are already present in bronze and reflect the excluded Unknown category and independent annual rounding; no residual is used to reconstruct suppressed counts.
- Source-backed narrative values also reproduce: annual Georgia share 26.41089193% in 2013, first at least half in 2022 (50.34296866%), and 55.36171192% in 2025.

## Spot Checks

Source row numbers below are **one-based positions in the JSON array**, not line numbers. Bronze filenames are relative to `data/bronze/health/cms/medicare_monthly_enrollment/`; gold filenames are relative to `data/gold/health/medicare_enrollment/`.

### Check 1

- Bronze: `enrollment_county_p001.json`, row 161: Appling County, FIPS `13001`, `YEAR = 2013`, `MONTH = January`, total 3,348, Original 2,691, MA/other 657.
- Transform path: shared `add_keys()` at `_medicare_enrollment.py:474–489`; `select_counts()` at 512–558; `add_key_metric()` at `transform.py:326–337`.
- Gold: `year=2013/counties.parquet`, `(2013, 13001, NULL, 01)`: counts 3,348 / 2,691 / 657; share `657 / 3348 = 0.19623655913978494`.
- Disposition: preserved; month recoded and share derived.
- Result: MATCH.

### Check 2

- Bronze: `enrollment_state_p001.json`, row 1: Georgia, FIPS `13`, `YEAR = 2013`, `MONTH = Year`; total 1,412,936, Original 1,039,767, MA/other 373,169.
- Transform path: shared state-key nulling and `Year -> all` in `add_keys()`; unchanged count selection; `transform.py:326–337`. Annual semantics are cross-checked by `check_identities()` at 340–360.
- Gold: `year=2013/states.parquet`, `(2013, NULL, NULL, all)`: identical counts; share `373169 / 1412936 = 0.2641089192999541`.
- Recalculation from the twelve monthly source rows: total sum 16,955,226 / 12 = 1,412,935.5; Original 12,477,203 / 12 = 1,039,766.9166666666; MA 4,478,023 / 12 = 373,168.5833333333. All three published annual figures are within 0.5.
- Disposition: published annual/state row preserved with geography nulled; no annual aggregation produces this gold row.
- Result: MATCH.

### Check 3

- Bronze: `enrollment_county_p006.json`, row 3,060: Fulton County, FIPS `13121`, `YEAR = 2026`, `MONTH = July`; total 164,581, Original 75,755, MA/other 88,826.
- Transform path: `add_keys()` maps July to `07` and retains the source year; `select_counts()` preserves counts; `transform.py:326–337` calculates the share.
- Gold: `year=2026/counties.parquet`, `(2026, 13121, NULL, 07)`: 164,581 / 75,755 / 88,826; share `88826 / 164581 = 0.5397099300648313`.
- Disposition: preserved in the latest partial year; there is no 2026 `all` row.
- Result: MATCH.

### Check 4

- Bronze: `enrollment_state_p001.json`, row 157: Georgia, `YEAR = 2025`, `MONTH = Year`; total 1,994,391, Original 890,263, MA/other 1,104,129. Components sum to 1,994,392, one above the separately rounded published total.
- Transform path: `select_counts()` retains all three published figures; `transform.py:326–337` divides by `TOT_BENES`; annual identity tolerance is one at 352–360.
- Gold: `year=2025/states.parquet`, `(2025, NULL, NULL, all)`: identical counts; share `1104129 / 1994391 = 0.5536171192108268`. The denominator is the published total, not the rounded components' sum.
- Recalculation: monthly sums are 23,932,697 total, 10,683,155 Original, and 13,249,542 MA. Dividing by twelve gives 1,994,391.4166666667 / 890,262.9166666666 / 1,104,128.5, all within 0.5 of the annual source/gold values.
- Disposition: preserved; valid source rounding retained rather than adjusted.
- Result: MATCH.

### Check 5

- Bronze: `enrollment_county_p001.json`, row 2: Atkinson County, FIPS `13003`, `YEAR = 2013`, `MONTH = Year`; total 1,248, Original 991, MA/other 258.
- Transform path: unchanged count selection, annual tolerance in `check_identities()`, and share calculation at `transform.py:326–360`.
- Gold: `year=2013/counties.parquet`, `(2013, 13003, NULL, all)`: 1,248 / 991 / 258; share `258 / 1248 = 0.20673076923076922`.
- Recalculation: monthly total 14,981 / 12 = 1,248.4166666666667; Original 11,889 / 12 = 990.75; MA 3,092 / 12 = 257.6666666666667. The separately rounded components sum to 1,249, while the published total is 1,248; neither is overwritten.
- Disposition: preserved annual county row with justified rounding difference.
- Result: MATCH.

### Check 6

- Bronze: `enrollment_county_p006.json`, row 3,160: `YEAR = 2026`, `MONTH = July`, Unknown county `13999`; all 53 count fields, including this topic's three, are `*`.
- Transform path: `_medicare_enrollment.py:459–474` confirms every count is suppressed, records `unknown_county_13999`, and excludes the non-county record before key/FK generation.
- Gold: no `(2026, 13999, NULL, 07)` observation and no `13999` anywhere in gold. The separately published Georgia state row remains intact.
- Disposition: intentionally filtered; no suppressed number is imputed or recovered.
- Result: MATCH.

### Check 7

- Bronze: `enrollment_state_p001.json`, row 176: Georgia, `YEAR = 2026`, `MONTH = July`; total 2,033,942, Original 891,701, MA/other 1,142,241.
- Transform path: state geography nulling, July-to-`07` recode, exact count parsing, and `transform.py:326–337`.
- Gold: `year=2026/states.parquet`, `(2026, NULL, NULL, 07)`: identical counts; share `1142241 / 2033942 = 0.5615897601799855`.
- Disposition: published latest-month state row preserved, without relabeling it an annual observation.
- Result: MATCH.

## Notes

- The result applies to the on-disk July 2026 CMS release, not to the current contents of the moving CMS latest-release pointer. No remote refresh was performed.
- CMS's locally stored methodology establishes annual person-years and `*` suppression/countersuppression; its data dictionary establishes geography of residence and the combined Medicare Advantage/other-health-plan numerator. Those source documents, rather than secondary prose, ground the interpretation.
- There is no production collapse of multiple source observations into one gold row; the annual-average recomputations above verify published annual rows and diagnostic formulas instead.
- No required fix or unresolved accuracy risk was identified. This audit does not approve the topic, certify sibling topics, or test live serving surfaces.
- Only this report was written. Transform code, contracts, bronze, gold, and validation artifacts were not modified.
