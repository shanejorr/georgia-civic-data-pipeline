# Data Review: ice_287g_agreements

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Current gold faithfully applies the Hall County relabel correction, the contract and validator describe it consistently, and no bronze-to-gold accuracy defect has been identified.

## Summary

- Review date: 2026-09-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all four bronze checksums pass the freshness gate; transform mtime precedes manifest generation at `2026-09-26T02:52:20.818696+00:00`; validation at `2026-09-26T03:06:58.163939+00:00` is newer and passing.

## Files Reviewed

- Transform: `src/etl/immigration/deportation_data/ice_287g_agreements/transform.py`
- Contract: `contracts/immigration/ice_287g_agreements.odcs.yaml`
- Bronze files: `ice_287g_agreements_sf_2026-09-19.parquet`, `ice_287g_agencies_2026-09-19.parquet`, `ParticipatingAgencies09212026pm.xlsx`, and `ddp_ice_287g_readme_2026-09-18.txt`
- Gold files: 50 Parquet files, `states.parquet` and `counties.parquet` for each year 2002-2026
- Manifest: `data/gold/immigration/ice_287g_agreements/_transform_manifest.json`
- Validation report: `data/gold/immigration/ice_287g_agreements/_validation.json`
- Supporting docs: `data/bronze/immigration/deportation_data/ice_287g_agreements/bronze-data-structure.md`, `_provenance.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and `src/etl/immigration/CLAUDE.md`

## Contract Verification

- Schema/parquet column match: PASS — validator confirms all 50 Parquet files match the five-property contract schema and order.
- Column roles and grain: PASS — `year`, nullable `county_fips`, `agreement_type`, `num_agreements_signed`, and `num_agreements_active`; grain is `year × county_fips × agreement_type` with state geography encoded by NULL county.
- Metric units and derived quality checks: PASS — both metrics are non-negative counts; the contract carries the relabel-aware active-within-cumulative-signed invariant plus partition, county/state, completeness, and NULL-shape checks.
- Categorical enums: PASS — contract, manifest, and gold use `all`, `jail_and_task_force`, `jail_enforcement_model`, `task_force_model`, and `warrant_service_officer`.
- Detail levels and layout metadata: PASS — `states` is the default, `states`/`counties` files exist in every annual partition, and the path template is coherent.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties dimension; validation resolves all 159 county keys.
- Schema hash/version consistency: PASS — unchanged schema remains version `1.0.0`, hash `2dc5d992aadfda3ef2baf62117b67631aebb07fe23939737f10c2dc01f38f2b6`; the relabel correction changes values/prose, not schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-09-26T03:06:58.163939+00:00` is later than manifest generation; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 21 pass, 0 fail; all 13 contract quality checks pass.
- Validator warnings explained: PASS — the sole warning is the intentional 100% NULL `num_agreements_active` rate for 2007, when a year-end stock cannot be derived before the first dated ICE list.
- §15b quality-check coverage (cross-column invariants authored): PASS — both metric partitions, county≤state, complete grids, contiguous years, signed non-nullness, the 2007 active-stock mask, and cumulative-signing bounds are enforced.

## Manifest Verification

- Files processed coverage: PASS — the agreements snapshot supplies rows, the agency snapshot is a county lookup, and the ICE workbook is QA-only; all appear in `files_processed`, the text codebook is intentionally documentation-only, and `read_loss` is empty (Parquet footer/read and workbook raw/parsed counts agree).
- Categorical and recode coverage: PASS — all seven observed support-type spellings map to four semantic models; `unmapped_count` is 0.
- Row-count reconciliation: PASS — 147 Georgia agreement records produce a documented complete grid of 20,000 gold rows: 25 years × (5 state rows + 159 × 5 county rows) = 20,000.
- Metric stats sanity: PASS — counts are integral and non-negative; signed counts are complete; active counts are NULL only for all 800 grid cells in 2007.

## Categorical Mapping Audit

| Bronze `support_type` | Georgia rows | Gold `agreement_type` | Verdict |
|---|---:|---|---|
| `JAIL & TASK FORCE` | 1 | `jail_and_task_force` | PASS — historical combined model, not split |
| `JAIL ENFORCEMENT` | 8 | `jail_enforcement_model` | PASS |
| `Jail Enforcement` | 1 | `jail_enforcement_model` | PASS |
| `Jail Enforcement Model` | 30 | `jail_enforcement_model` | PASS |
| `TASK FORCE` | 1 | `task_force_model` | PASS |
| `Task Force Model` | 77 | `task_force_model` | PASS |
| `Warrant Service Officer` | 29 | `warrant_service_officer` | PASS |

The actual Georgia bronze inventory is exactly the manifest's seven-value `bronze_values_seen` set. Every mapped value also agrees with the independent JEM/JTF/TFM/WSO token embedded in `agreement_id`; the manifest has `unmapped_count: 0`, and its four produced values equal the contract enum after excluding the synthetic `all` total.

## Row and Join Accounting

- Bronze file/year disposition: PASS — 2,961 national agreement rows are projected and filtered to 147 Georgia agreements; 2,318 agency rows are projected and filtered to a lookup only; 2,559 workbook rows are QA-only; the codebook contributes no rows.
- Filter accounting: PASS — the Georgia predicate is applied before selecting the 147 in-scope agreement rows; membership rows retain every agreement-year that is signed or active; county aggregation excludes only five explicitly state/multi-county agreements from county grain while retaining them at state grain.
- Join accounting: PASS — agreement→agency is a left join on unique `agency_id`, asserted not to change row count; no counties required filling and no agreement/agency county disagreement exists.
- Deduplication accounting: PASS — source `agreement_id` is asserted unique; the complete state/county grids have no repeated natural keys, collision checks run before the formal no-op dedup.
- Aggregation/unpivot accounting: PASS — each agreement is expanded across coverage years only where signed or active, then counted into model cubes and an `all` rollup before zero-filling the exact complete grids. The Hall relabel successor is excluded only from `_signed`, not `_active` eligibility.

### File disposition ledger

| Bronze file | Raw rows | Georgia/in-scope rows | Gold disposition |
|---|---:|---:|---|
| `ice_287g_agreements_sf_2026-09-19.parquet` | 2,961 | 147 | Sole event-row source; transform filters to Georgia, while audit reads used projected Arrow scans with predicate pushdown |
| `ice_287g_agencies_2026-09-19.parquet` | 2,318 | 104 | Unique `agency_id` lookup for county/level only; contributes no event rows |
| `ParticipatingAgencies09212026pm.xlsx` | 2,559 | 126 | QA only; contributes no event rows |
| `ddp_ice_287g_readme_2026-09-18.txt` | n/a | n/a | Codebook only; intentionally not read as tabular data |

The 104-row agency lookup reconciles exactly to the agreement source: its `n_agreements` sums to 147 and `n_active` to 125, with zero per-agency mismatches. The left join retains all 147 rows, has zero unmatched agreement keys, zero right-key duplicates, zero county disagreements, zero fallback fills, and five correctly state-only agreement rows across three agencies.

### Transform row ledger

| Stage | Rows/cells | Accounting |
|---|---:|---|
| Georgia agreement records | 147 | 147 unique `agreement_id` values |
| True signing events | 146 | 147 minus the one Hall relabel successor |
| Agreement × coverage-year cross product | 3,675 | 147 × 25 years |
| Signed-or-active membership rows | 263 | Explicit `_signed OR _active` filter |
| Populated state cube cells | 61 | 41 model cells + 20 `all` marginal cells |
| Complete state grid | 125 | 25 years × 5 model/total values |
| Populated county cube cells | 408 | 222 model cells + 186 `all` marginal cells |
| Complete county grid | 19,875 | 25 × 159 counties × 5 model/total values |
| Final gold | 20,000 | 125 state + 19,875 county; dedup removes 0 |
| Active-stock mask | 800 cells | All 2007 state/county grid cells only; signed metric untouched |

### Signing-event ledger by year

| Year(s) | Raw Georgia agreement rows by `signed` | True signing events | Explanation |
|---|---:|---:|---|
| 2002-2006 | 0 | 0 | National coverage begins in 2002; Georgia has no signings yet |
| 2007 | 2 | 2 | Cobb JEM + state-level Public Safety TFM |
| 2008 | 3 | 2 | Hall JEM successor is a relabel of the Hall JTF instrument, not another signing |
| 2009 | 1 | 1 | Direct count |
| 2010-2012 | 0 | 0 | Real-zero years |
| 2013 | 4 | 4 | Includes Hall's distinct 2013-06-28 JEM renewal |
| 2014-2015 | 0 | 0 | Real-zero years |
| 2016 | 4 | 4 | Direct count |
| 2017 | 0 | 0 | Real-zero year |
| 2018 | 3 | 3 | Direct count |
| 2019 | 1 | 1 | Direct count |
| 2020 | 7 | 7 | Direct count |
| 2021-2024 | 0 | 0 | Real-zero years |
| 2025 | 37 | 37 | Direct count |
| 2026 | 85 | 85 | Partial year through the DDP as-of date |
| **Total** | **147** | **146** | One relabel successor excluded |

The 146 statewide signing events split as 1 `jail_and_task_force`, 38 `jail_enforcement_model`, 78 `task_force_model`, and 29 `warrant_service_officer`. County rows contain 141 events (1/36/75/29 respectively); the five-event difference is exactly two Corrections JEM agreements, two Public Safety TFM agreements, and one Northern Judicial Circuit TFM agreement that lack a single county.

## Reconciliation Checks

- Artifact freshness: PASS — checksum inventory, manifest, contract, Parquet, and validation are current.
- Contract freshness: PASS — contract prose and quality SQL reflect the relabel correction and the current gold; there is no `_metadata.json` dependency.
- Year coverage: PASS — contiguous calendar years 2002-2026, with 2026 explicitly partial through 2026-09-18.
- Row preservation: PASS — all 147 Georgia agreements have an auditable disposition; aggregation and complete-grid expansion explain the 20,000 output rows.
- Column coverage: PASS — every gold field has direct lineage (detailed below), while source status/type/agency/audit fields have explicit non-gold dispositions.
- Recode accuracy: PASS — historical jail/task-force spellings retain their meanings; the combined Hall model remains `jail_and_task_force`; the 2013 JEM record with the 2008 date is treated as a relabel successor rather than a second signing.
- Asian-family demographic recodes (§5b): N/A — no demographic column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `county_fips`, `agreement_type`, then the two metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — filenames encode detail level; agency/person identifiers and names are absent.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — both count metrics use the `num_` prefix; education-only vocabulary is N/A.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject field.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — model is a row categorical, not a column family.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 populated county FIPS keys resolve; education/demographic FKs are N/A.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, model enum, key metric, default detail, and county join are coherent.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — calendar-year semantics, real-zero handling, agreement-level disclosure exemption, state-only geography, one measure family, and complete grids are documented and enforced.

### Field-level lineage and exclusions

| Gold field / source classification | Bronze source and transform | Verdict |
|---|---|---|
| `year` | `signed` calendar year for the signing metric; the contiguous 2002-2026 reference-year frame is bounded by national `first_signed` and release `as_of` for the stock metric | PASS |
| `county_fips` | Agreement-row `county_fips`; agency lookup is an allowed single-county fallback but fires 0 times; NULL for five state/multi-county agreements and all state rows; the counties dimension supplies the 159-county zero grid | PASS |
| `agreement_type` | Strict seven-to-four map from `support_type`, independently cross-checked against the model token in `agreement_id`; `all` is a documented marginal | PASS |
| `num_agreements_signed` | Sum of `_signed`, defined by `signed.year == year`, except the one identified relabel successor | PASS |
| `num_agreements_active` | Sum of `first_appeared <= reference_date < removed_by` (or open-ended NULL removal), then NULLed for unobservable 2007 | PASS |
| Source `status` | Used to assert the 2026 listing-window count equals all 125 `active` source rows; not published because it is a release-snapshot label, while the time-indexed stock metric is the analytical representation | CORRECTLY EXCLUDED |
| Source `jurisdiction_level` / `ice_type` | Used to constrain county fallback and preserve statewide/multi-county rows; agency-type labels are attributes of a future agency dimension, not required to derive either metric | CORRECTLY EXCLUDED |
| Source `agency_id`, `agency`, `ORI9` | Identity/name fields are dimension attributes; `ORI9` is explicitly deferred until a complete law-enforcement-agency dimension exists | CORRECTLY EXCLUDED |
| Listing/source/geometry/MOA audit fields | `first_appeared` and `removed_by` feed the stock; remaining dates, URLs, geometry, provenance, and match-review fields do not belong in the fact table | CORRECTLY EXCLUDED |

### Independent full-value recomputation

Using only projected Georgia bronze columns, the audit independently reconstructed all annual reference dates, identified the single relabel successor, recomputed signed and active membership, aggregated both grains and all model marginals, and joined those values to every gold key with NULL-equal state geography. Results: **0 signed mismatches, 0 active mismatches, and 0 expected cells outside the gold grid across all 20,000 rows**. State `all` signings sum to 146 and county `all` signings to 141, exactly matching the event ledger above.

Additional invariants also reconcile: 147 source rows and 147 unique IDs; 125 source `status=active` rows and 125 listing-window-active rows on 2026-09-18; no `signed > first_appeared`, `first_appeared > last_appeared`, or `last_appeared >= removed_by` cases; no active row with `removed_by`; no inactive row without `removed_by`; 142 populated Georgia county FIPS values are all five-digit `13...` codes; and final gold has zero duplicate natural keys.

## Spot Checks

### Check 1

- Bronze: `ice_287g_agreements_sf_2026-09-19.parquet` contains Hall County pair `GA-hall-county-sheriff-office#JTF#2008-02-29` (`JAIL & TASK FORCE`, first listed 2008-04-29) and `GA-hall-county-sheriff-office#JEM#2008-02-29` (`JAIL ENFORCEMENT`, first listed 2013-04-02), with the same agency and signing date.
- Transform path: `relabel_successors()` at lines 451-505 identifies the chronological old/new pair; `agreement_years()` at lines 601-635 excludes the newer ID from `_signed` while leaving `_active` listing-window logic unchanged.
- Gold: 2008 state rows are `all=2`, `jail_and_task_force=1`, `jail_enforcement_model=1`; Hall County (`13139`) rows are `all=1`, `jail_and_task_force=1`, `jail_enforcement_model=0` for `num_agreements_signed`. The manifest records exactly one 2008 reclassification and names the successor ID.
- Result: MATCH

### Check 2

- Bronze: the Hall relabel successor is listed from 2013-04-02 until removal on 2013-09-03; the distinct renewal `GA-hall-county-sheriff-office#JEM#2013-06-28` is first listed 2013-09-03.
- Transform path: `_active` uses `first_appeared <= reference_date < removed_by`; the relabel successor remains eligible for active counts, while the later renewal independently supplies Hall's 2013 year-end JEM stock.
- Gold: Hall County 2013 has `jail_enforcement_model num_agreements_signed=1` and `num_agreements_active=1`, tracing to the genuine 2013 renewal rather than a fabricated signing for the 2008-dated relabel.
- Result: MATCH

### Check 3

- Bronze: Georgia has two 2007 signings, while the first dated national agreement listing is 2008-04-29.
- Transform path: `_null_unobservable_active()` masks the 2007 stock after complete-grid construction and records all 800 affected cells; earlier pre-signing years remain real zero.
- Gold: every 2007 `num_agreements_active` cell is NULL; `num_agreements_signed` remains populated, and 2002-2006 active cells remain zero.
- Result: MATCH

### Check 4

- Bronze: 2007 has Cobb County `GA-cobb-county-sheriff-office#JEM#2007-02-13` at county `13067` and the state-level `GA-department-of-public-safety#TFM#2007-07-27` with NULL county.
- Transform path: county aggregation accepts only populated county FIPS values, while state aggregation retains every agreement.
- Gold: 2007 state signings are `all=2`, JEM=1, TFM=1; county `13067` has `all=1`, JEM=1, and no county receives the Public Safety signing.
- Result: MATCH

### Check 5

- Bronze: ICE's QA workbook contains `Wrens Police Department`, Task Force Model, signed 2026-09-21—after the DDP release as-of date 2026-09-18.
- Transform path: `qa_against_ice_sheet()` records it under `sheet_signings_after_ddp_as_of`; the workbook never contributes fact rows.
- Gold: 2026 is bounded to the DDP release and contains 85 signing events from the agreement table, with no fabricated Wrens event pending the next DDP snapshot.
- Result: MATCH

## Notes

- Bronze agreement and agency checks used projected scanners with the Georgia predicate pushed into the scan; gold checks used lazy Parquet scans with year/county/model predicates and column projection.
- The current change is value/prose-only. It correctly reduces the four specified 2008 signed cells by one while preserving the successor's listing-window eligibility for active-stock calculations.
- The approved baseline hash is still `730777a63ef9106c689d95459c0ecdf6543272ca3da85ada4f92ecf9a1bc6c33`; current gold hashes to `b14e670ad7758021bcc7f7fb9129de1807e34e30c515fdb576f09e8b487d0bc4`. This expected drift is not a transform defect, but the topic must be re-approved after this review to refresh `approved_gold_sha256`.
