# Data Review: deportation_detainers

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,201 extracted source rows from six monthly PDFs reconcile to all 192 gold cells; no confirmed transformation accuracy defects were found.

## Summary

- Review date: 2026-11-11
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all six PDF SHA-256 checksums match the current bronze structure report; file coverage, schemas, years, counts and values match the current manifest and gold.
- Coverage: every page of every PDF, all three PDF text-layer eras, all 94 country labels, all 134 offense labels, and every output cell.
- Method: inspected contract and manifest first, then independently reconstructed PDF rows from `page.chars`, grouped by baseline and horizontal position. This bypassed the transform's word extraction and line-reading functions. Independently extracted label/value dictionaries and full numeric columns matched the transform's extraction for all 12 tables. Recomputed category sums and zero-filled cells and compared them with actual Parquet values.

## Files Reviewed

- Transform: `src/etl/immigration/gdc/deportation_detainers/transform.py`
- Contract: `contracts/immigration/deportation_detainers.odcs.yaml`
- Bronze directory: `data/bronze/immigration/gdc/deportation_detainers/`, containing exactly these six data files:
  - `gdc_deportation_detainers_2025-03-31.pdf`
  - `gdc_deportation_detainers_2025-04-30.pdf`
  - `gdc_deportation_detainers_2025-08-29.pdf`
  - `gdc_deportation_detainers_2025-12-31.pdf`
  - `gdc_deportation_detainers_2026-08-31.pdf`
  - `gdc_deportation_detainers_2026-10-31.pdf`
- Gold files: `data/gold/immigration/deportation_detainers/year=2025/states.parquet` (128 rows) and `data/gold/immigration/deportation_detainers/year=2026/states.parquet` (64 rows).
- Manifest: `data/gold/immigration/deportation_detainers/_transform_manifest.json`
- Validation report: `data/gold/immigration/deportation_detainers/_validation.json`
- Supporting material: the bronze `bronze-data-structure.md`; `topic-status.yaml`; `CLAUDE.md` / its `AGENTS.md` alias; `src/etl/CLAUDE.md`; `src/etl/immigration/CLAUDE.md`; `docs/contract-creation.md`; `docs/codex-review-contract.md`; the prescribed pipeline, standards and review skill instructions; relevant portions of `src/utils/{transformers,metadata,contract_emitter,contract_reader,validators}.py`; citizenship definitions in `src/etl/immigration/deportation_data/_shared.py`.
- Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — both files have exactly `year`, `month`, `county_fips`, `citizenship_country`, `offense_group`, `num_inmates_with_detainer`, in that order. This matches `CONTRACT_COLUMNS` and contract properties.
- Column roles and grain: PASS — calendar `year` is Int32; month and categorical values are strings; county is a nullable string FK; the metric is Int64. Grain is `(year, month, county_fips, citizenship_country, offense_group)`, with county NULL for the state rows. No duplicate grain tuples exist.
- Metric units and derived quality checks: PASS — the sole metric has `unit: count` and is the single key metric. It is not percentage-scaled. Non-negative and completeness checks apply; no rate components are appropriate.
- Categorical enums: PASS — actual gold has all 25 country values including `all`, all eight offense values including `all`, and five observed month codes within the 12-code month domain. Unobserved allowed month codes do not create rows. The manifest's pre-grid country values exclude `all` and `mauritania`; these are respectively the published total sentinel and an explicitly zero-filled country, not unmapped values.
- Detail levels and layout metadata: PASS — state only; default `states`; year partitioning; correct local and S3 paths; available years 2025–2026. No county or annual-total file is present. The six observed months match the limitations and value coverage metadata.
- Foreign-key descriptors: PASS — `county_fips` references global `counties.county_fips`; all 192 values are intentionally NULL, so no populated FK requires a lookup. No school or demographic FK exists.
- Schema hash/version consistency: PASS — version `1.0.0`; independently recomputing the hash from current contract properties and grain gives `caa895da38025404f4ace0727606353740d64af1a307667c1a2acde9c38d0409`, exactly the recorded hash. Current transform column declarations and Parquet schema agree.
- API semantics: the contract declares both month and offense group non-additive, describes offense values as inmate-offense pairs, and declares the uncrossed relationship between country and offense. Its three example queries execute successfully against current gold.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, timestamp `2026-11-11T15:46:18.859005+00:00`, after manifest generation `2026-11-11T15:46:18.790678+00:00`. Transform mtime is earlier, `2026-11-11T15:46:09.298081+00:00`; contract and Parquet mtimes are consistent with that run.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 20 checks pass, zero failures and zero warnings. Required schema, grain, quality, vocabulary, FK and geography checks are present.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage (cross-column invariants authored): PASS — seven authored checks cover country sum = total; offense sum >= total; offense sum <= 110% of total; no crossed breakdown rows; exactly 32 rows and one total per month; county always NULL; and counts never NULL. Five generated checks cover non-empty data, three enums, and non-negative counts. Executed all 12 SQL checks independently in an in-memory DuckDB view: 192 rows for `non_empty`, zero violations for each other check.
- The generic validator's existing report was read; it was not rewritten.

## Manifest Verification

- Files processed coverage: PASS — exactly the six held PDFs, with the correct dates, Tableau versions and row counts. No current data file is omitted and no unexpected gold file exists.
- Categorical and recode coverage: PASS — actual bronze resolves to exactly the manifest's 94 canonical country labels and 134 canonical offense labels. Both `unmapped_count` values are zero. Topic-local country aliases preserve `Null` as `unknown` and `RUSSIAN FEDERATION` as `russia`; `KOREA, REPUBLIC OF` is `south_korea`. All remaining countries are either their named shared country or a documented member of `other`.
- Row-count reconciliation: PASS — 794 bronze rows -> 128 gold rows in 2025; 407 -> 64 in 2026; 1,201 -> 192 overall. The manifest's derived `total_filtered: 1009` describes net aggregation contraction, not 1,009 discarded observations. The exact ledger below accounts for it.
- Metric stats sanity: PASS — actual 2025 count/min/max/mean = 128 / 0 / 1,942 / 174.5234; actual 2026 = 64 / 0 / 2,027 / 191.1094. Both years have zero metric NULLs. All values match the final-frame manifest summaries. Means are diagnostics across overlapping breakdown rows, not estimates of the inmate population.
- Read loss: PASS — no `read_loss` events. Independent full numeric-column comparisons confirm 1,201 raw table entries = 1,201 parsed entries, including the two printed totals per report.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every PDF contributes exactly one monthly snapshot. All rows are statewide; there is no county information to discard.
- Filter accounting: PASS — title/header furniture and off-page duplicate renderings are not observations. Each PDF has exactly one country and two offense page-boundary repeats removed. All other data rows survive through aggregation; no genuine source observation is filtered away.
- Join accounting: PASS — normalized-label dictionaries have one label per key (94 country, 134 offense), and every source key resolves. No lookup changes row counts. The only DataFrame joins are the two deliberate month × vocabulary grids and their left joins to grouped cells. Six unique months × 24 countries = 144 grid rows, joined to 135 unique observed country cells: nine unmatched grid cells become real zeros; zero observed cells fall outside the grid. Six × seven offense groups = 42 grid rows, joined to 42 unique cells: zero unmatched keys on either side. Each right-side grouping key is unique, so neither left join multiplies rows.
- Deduplication accounting: PASS — 18 repeated page-boundary rows have equal normalized keys and equal counts on adjacent pages. They are removed before the 1,201-row source frame. Two equal printed totals per report become one total. There is one file per month. Every aggregated output cell is unique before the final safety deduplication by construction, and actual gold has zero duplicate natural keys; no winner selection removes a distinct observation.
- Aggregation/unpivot accounting: PASS — bronze is already long. Country rows collapse from 486 to 135 observed cells, then receive nine zero cells. Offense rows collapse from 703 to 42 grouped cells. Twelve printed totals collapse to six. Therefore `1201 - (486-135) - (703-42) - (12-6) + 9 = 192`.

All filenames in the ledger below have prefix `gdc_deportation_detainers_` and suffix `.pdf` in the bronze directory above. Source rows include the two Grand Totals; country/offense rows exclude their respective total. Every output is `states.parquet` with 32 rows per month.

| As-of date | Country rows | Offense rows | Source rows | Boundary repeats removed | Observed country cells | Zeros added | Gold rows | Grand Total / country sum | Offense sum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025-03-31 | 81 | 114 | 197 | 3 | 22 | 2 | 32 | 1,770 | 1,821 |
| 2025-04-30 | 79 | 113 | 194 | 3 | 22 | 2 | 32 | 1,779 | 1,835 |
| 2025-08-29 | 80 | 115 | 197 | 3 | 22 | 2 | 32 | 1,881 | 1,940 |
| 2025-12-31 | 81 | 123 | 206 | 3 | 23 | 1 | 32 | 1,942 | 1,999 |
| 2026-08-31 | 80 | 117 | 199 | 3 | 23 | 1 | 32 | 2,012 | 2,067 |
| 2026-10-31 | 85 | 121 | 208 | 3 | 23 | 1 | 32 | 2,027 | 2,086 |
| **Total** | **486** | **703** | **1,201** | **18** | **135** | **9** | **192** | — | — |

`mauritania` is absent in all six reports and supplies six zeros. `unknown` is absent in the first three and supplies three zeros; its later counts are 1, 4 and 5. No offense-group zero is needed. Absent months are never synthesized.

The entire 134-entry offense map was reviewed against the documented platform grouping, including its explicit exceptions. Every observed label belongs to exactly one map entry, every map entry is observed in at least one report, and all grouped sums reconcile to gold:

| Group | Mapped codes | Semantics checked |
|---|---:|---|
| `violent` | 37 | Homicide, assault, kidnapping, robbery and documented person/weapons exceptions; new `SIMPLE BATTERY` retained here. |
| `sex_offense` | 18 | Sexual offenses, child sexual exploitation and registration; documented computer-pornography placement. |
| `property` | 26 | Burglary, theft, forgery, arson, fraud and documented racketeering placement; both new forgery codes and theft of services retained here. |
| `drug_trafficking` | 19 | Explicit trafficking labels, conspiracy to traffic and the documented methamphetamine-manufacturing code. |
| `drug_other` | 16 | Remaining controlled-substance possession, sale, manufacture-near-child and generic drug codes. |
| `traffic_dui` | 4 | Habitual driving, impairment, hit-and-run and motor-vehicle code. |
| `other` | 14 | Explicit residual public-order, obstruction, miscellaneous and weapons codes; no unmapped fallback. |

The 94 country mappings were checked for membership in the shared vocabulary rather than accepting every `other` result automatically. The three new labels (`KAZAKHSTAN`, `PARAGUAY`, `SAINT VINCENT AND GRENADINES`) are not aliases of a named shared country and correctly contribute one each to October's `other` count of 153.

## Field Lineage

| Gold field | Bronze field or documented constant | Transform path | Disposition |
|---|---|---|---|
| `year` | Printed `Data as of` year | `_read_as_of`, `extract_report`, `transform_file`, lines 637–644, 730–838 | Retained as Int32; printed date must agree with filename. |
| `month` | Printed as-of month | `transform_file`, line 776 | Zero-padded calendar month; August 29 stays August; no annual total. |
| `county_fips` | Implicit statewide scope | `build_gold`, lines 980–981; shared geography nulling in `main` | NULL, never an invented county. |
| `citizenship_country` | Country label on pages 1–2 | `_resolve_labels`, `_with_citizenship`, `build_gold`, lines 884–908, 942–958 | Normalize label, apply two explicit aliases and shared country vocabulary, sum collapsed countries, zero-fill absent values. `all` is the published total or the offense-table lane. |
| `offense_group` | Offense label on pages 3–5 | `OFFENSE_GROUPS`, lines 357–505; `build_gold`, lines 962–973 | Explicitly group source codes and sum counts. `all` is the country-table lane or published total. |
| `num_inmates_with_detainer` | Each printed count or Grand Total | `_read_page`, `transform_file`, `build_gold`, lines 664–705, 768–838, 920–982 | Preserve integer counts; sum grouped labels; retain one of two equal totals; add only the nine documented zeros. |

Title, dual-citizenship footnote, Tableau version and PDF metadata are correctly excluded as prose/provenance. The source has no other fact key, metric or categorical field left without a disposition.

## Reconciliation Checks

- Artifact freshness: PASS — all six checksums match; transform precedes manifest; validation follows it; all source files and gold partitions are accounted for.
- Contract freshness: PASS — schema, descriptions of coverage, key metric, enums, grain and layout match current transform/output; no `_metadata.json` dependency.
- Year coverage: PASS — 2025 and 2026 with exactly the six source months; no interpolated months or `month='all'` observations.
- Row preservation: PASS — every one of the 1,201 source entries is accounted for, including redundant totals; all 192 output cells match independent recomputation.
- Column coverage: PASS — every classified fact key, categorical and metric is mapped; excluded fields are provenance/prose.
- Recode accuracy: PASS — all 228 distinct source category labels resolve; country aliases, spacing variants, new October labels and offense group sums match gold.
- Asian-family demographic recodes (§5b): N/A — no race data or demographic columns; citizenship is a separate categorical.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic breakdown.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column. Country/offense label aggregation happens before final deduplication.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — domain exception places month immediately after year, followed by county, categoricals and count.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the six declared columns are stored.
- Canonical column vocabulary (§16): PASS — `num_` count prefix and domain-standard year/month/county/country names; no conflicting education vocabulary applies.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject. Country mapping uses the shared immigration citizenship expression.
- Tidy long format (§9): PASS — country and offense values are rows, never column names; two source breakdowns remain separate lanes.
- FK keys present in dimension tables (§13): PASS — validator confirms the county relationship; no populated county values, school keys or demographic keys exist.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — correct grain and roles; non-additive month/offense declarations and dependent filter accurately describe the supported queries.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — correct types, zero/null semantics, source-specific PDF completeness guards, explicit recodes, shared geography nulling, final-frame stats, pre-export validation and final contract-driven validation. The published-aggregate disclosure exemption is present. No impossible count or suppression marker was observed.

## Spot Checks

### Check 1: Earliest era, named country

- Bronze: `data/bronze/immigration/gdc/deportation_detainers/gdc_deportation_detainers_2025-03-31.pdf`, page 2, `MEXICO = 1,024`; printed date March 31, 2025.
- Transform path: `transform_file` lines 775–809; `_resolve_labels` / `_with_citizenship` lines 884–908; country aggregation lines 942–958.
- Gold: `year=2025/states.parquet`, `(month='03', county_fips=NULL, citizenship_country='mexico', offense_group='all')`, count 1,024.
- Disposition: preserved under normalized country key.
- Result: MATCH.

### Check 2: Tagged era, missing citizenship is a real category

- Bronze: `data/bronze/immigration/gdc/deportation_detainers/gdc_deportation_detainers_2025-12-31.pdf`, page 1, `Null = 1`.
- Transform path: `COUNTRY_ALIASES` lines 334–337; `_with_citizenship` lines 903–908; shared citizenship mapper.
- Gold: `year=2025/states.parquet`, `(month='12', citizenship_country='unknown', offense_group='all')`, count 1, not NULL and not `other`.
- Disposition: recoded and preserved; this is not suppression.
- Result: MATCH.

### Check 3: Latest era and page-boundary negative/disposition trace

- Bronze: `data/bronze/immigration/gdc/deportation_detainers/gdc_deportation_detainers_2026-10-31.pdf`, `JAMAICA = 54` appears at the boundary of pages 1 and 2; the word reader's spaced `J A M A I C A` spelling resolves to the same key.
- Transform path: normalized key lines 212–220; `_read_page` lines 664–705 removes the adjacent equal repeat before aggregation.
- Gold: `year=2026/states.parquet`, `(month='10', citizenship_country='jamaica', offense_group='all')`, count 54, not 108, exactly one row.
- Disposition: one repeated rendering excluded, one source observation preserved. October's offense-boundary repeats `FORG 2ND AFT 6/30/12 = 1` and `SALE METHAMPHETAMINE = 4` are likewise counted once.
- Result: MATCH.

### Check 4: Collapsed offense-group formula, including three new codes

- Bronze: `data/bronze/immigration/gdc/deportation_detainers/gdc_deportation_detainers_2026-10-31.pdf`, pages 3–5. Property rows in printed order have counts `2 + 3 + 1 + 18 + 7 + 5 + 2 + 1 + 2 + 2 + 1 + 1 + 1 + 1 + 1 + 1 + 2 + 19 + 1 + 10 + 3 + 1 + 1 = 86`. The three new property codes are second-degree forgery, third-degree forgery and theft of services, each 1; none is dropped.
- Transform path: explicit `property` map lines 417–444; offense grouping and sum in `build_gold` lines 962–973.
- Gold: `year=2026/states.parquet`, `(month='10', citizenship_country='all', offense_group='property')`, count 86.
- Disposition: 23 source offense rows aggregated into one cell; complete recomputation matches. Additional complete recomputations give `drug_trafficking = 311` and `traffic_dui = 1 + 2 + 10 + 1 = 14`, both matching gold.
- Result: MATCH.

### Check 5: New country labels and collapsed residual bucket

- Bronze: `data/bronze/immigration/gdc/deportation_detainers/gdc_deportation_detainers_2026-10-31.pdf`, pages 1–2, `KAZAKHSTAN = 1`, `PARAGUAY = 1`, `SAINT VINCENT AND GRENADINES = 1`. All 63 country rows outside the named-country vocabulary sum to 153.
- Transform path: explicit country label inventory; `_with_citizenship` lines 903–908; country aggregation lines 942–958.
- Gold: `year=2026/states.parquet`, `(month='10', citizenship_country='other', offense_group='all')`, count 153. Named Russia and South Korea remain separate at 2 and 7; `unknown` is 5.
- Disposition: all residual-country counts aggregated, with explicit label coverage; no named shared country swallowed by the fallback.
- Result: MATCH.

### Check 6: Published total versus overlapping offense sums

- Bronze: `data/bronze/immigration/gdc/deportation_detainers/gdc_deportation_detainers_2026-10-31.pdf`, pages 1 and 3 each print `Grand Total = 2,027`; 85 country rows sum to 2,027, while 121 offense rows sum to 2,086.
- Transform path: `build_gold` lines 924–940 compares the two published totals and retains one; offense sums are independently grouped, never used to derive the total.
- Gold: October `all/all = 2,027`; country parts sum to 2,027; offense parts sum to 2,086, an excess of 59 (about 2.9%). All exactly match bronze.
- Disposition: redundant totals consolidated; offense-pair sums retained with the contract's overlap caveat.
- Result: MATCH.

### Check 7: Zero-fill has a source-backed disposition

- Bronze: `data/bronze/immigration/gdc/deportation_detainers/gdc_deportation_detainers_2025-03-31.pdf`, country table has no Mauritania or missing-citizenship row; its 81 listed countries already sum exactly to the 1,770 Grand Total.
- Transform path: `_grid` lines 910–917 adds the full shared country domain and fills unmatched cells with zero.
- Gold: March `mauritania/all = 0` and `unknown/all = 0`; no absent month is added. Later printed missing-citizenship rows replace that zero with 1, 4 and 5.
- Disposition: two absent categories represented as real zeros; no suppressed or unreadable value was converted to zero.
- Result: MATCH.

## Notes

- This is a review of the held source snapshots, not a live-source freshness check or approval/publication action. No transform, contract, bronze, gold, validation artifact or test file was modified. Only this report was written.
- Offense grouping is explicitly this platform's classification, not a code-to-category table supplied in these PDFs. The audit verified all source labels, their declared assignments and all resulting sums; it did not independently reproduce the separate external veterans-profile comparison cited in the transform. The bronze aggregates cannot recover distinct inmates within or across offense groups. Gold and contract correctly avoid claiming that offense sums are distinct-person totals.
- Source coverage is sparse. The missing months, stock semantics, no annual total, absence of a country-by-offense cross, and real-zero convention are documented. These limits constrain analysis but do not demonstrate a transformation defect.
