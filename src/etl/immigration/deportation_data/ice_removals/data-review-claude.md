# Data Review: ice_removals

**Date**: 2026-09-06
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Re-review after the structural change that replaced `arresting_agency` with
`ice_program` as the third categorical. Gold is an exact aggregate of the bronze: an
independent re-read of all four FOUO workbooks (one at a time, header lifted from row 4
under the four-row banner), an exact `Apprehension State == 'GEORGIA'` filter (the only
Georgia-like token in the column — no case or whitespace variants exist), an independent
recode and a DuckDB `GROUP BY CUBE` reproduced **all 140,400 gold cells with 0
mismatches** (17,795 non-zero cells in both; no cube cell falls outside the grid). The
five change-specific checks pass: (a) the `Final Program` / `Final Program Code` headers
are swapped by content in every workbook (labels such as `Border Patrol` sit under the
`...Code` header, codes such as `BP` under `Final Program`, 1:1 pairs in all four files —
29/28/31/33), and the LABEL column is the one recoded; (b) every Georgia label maps to the
right group and the groups land exactly on the expected counts (CAP 8,086; Fugitive
Operations 2,595; other 1,283; 287g_program 1,178; docket_control 527; ATD 176;
287g_task_force 72; border_patrol 6); (c) the two 287(g) labels stay distinct (`287` ↔
`287G Program` 11,376 and `TFM` ↔ `287g Task Force` 1,939 nationally; 1,178 / 72 in
Georgia); (d) the grid is 52 slots × 2,700 = 140,400 zero-filled rows with exact
partitions; (e) the contract's column order and prose are as specified, with the 13,913 /
10 split and DDP's caveat quoted verbatim. Every national figure the `limitations` quote
reconciles to the workbooks. v1 parity: N/A (no baseline for the immigration domain). No
Required Fixes; two LOW judgment calls (a shared-vocabulary lumping choice and bronze-doc
drift), plus prose nits in Notes.

## Manifest Verification

Preconditions: FRESH (transform mtime 16:20:44 < manifest 16:21:17 <= validation
16:24:12 UTC), `passed: true` (20 pass / 0 fail / 0 warning), no `read_loss` /
`masked_values` / `reclassified` sections (zero events).

| Column | Map entries | Bronze values seen | Unmapped | Contract enum == gold values | Status |
|--------|-------------|--------------------|----------|-------------------------------|--------|
| `ice_program` | 27 (20 seen in Georgia) | 20 | 0 | yes (`all` + 8 groups) | PASS |
| `criminality` | 4 (3 seen; `3 Other` is an unused alias) | 3 | 0 | yes (`all` + 3) | PASS |
| `demographic` | 3 | 3 (`Female`, `Male`, `Unknown`) | 0 | yes (`all`, `female`, `male`) | PASS |
| `citizenship_country` | 104 (effective map) | 104 | 0 | yes (25 values; `mauritania` is in the enum with 0 Georgia rows) | PASS |

**2a Completeness.** The bronze doc's categorical table lists `Gender` =
`Male`/`Female`/`Unknown` (3 seen), `Case Criminality` = 3 values (3 seen — the FY2026
workbook nationally also holds exactly these three, 170,977 / 102,963 / 100,609; the
doc's sample-data `3 Other` is a truncation), and 33 `Final Program` labels nationally,
of which 20 occur in Georgia and all 20 are in `bronze_values_seen`. `Citizenship
Country`: 104 distinct Georgia values, 0 NULLs (the doc's 5 national NULLs are not
Georgia rows). Nothing documented was skipped.

**2b Correctness — `ice_program`, every Georgia label (count / gold group / verdict):**

| Bronze label (`Final Program Code` column) | Code paired | Georgia rows | Gold | Correct? |
|---|---|---|---|---|
| `ERO Criminal Alien Program` | `CAP` | 8,086 | `criminal_alien_program` | yes — jail/prison handoffs (codebook: "criminal alien program, which involves arrests in prisons and jails") |
| `Fugitive Operations` | `FUG` | 2,595 | `fugitive_operations` | yes |
| `287G Program` | `287` | 1,178 | `287g_program` | yes — jail-enforcement model; the code pairs only with this label (11,376 ↔ 11,376 nationally) |
| `287g Task Force` | `TFM` | 72 | `287g_task_force` | yes — task-force model, its own code; kept distinct |
| `Detained Docket Control` | `DDC` | 333 | `docket_control` | yes |
| `Non-Detained Docket Control` | `NDD` | 194 | `docket_control` | yes |
| `Alternatives to Detention` | `ATD` | 176 | `alternatives_to_detention` | yes |
| `Border Patrol` | `BP` | 6 | `border_patrol` | yes — all six carry `Arresting Agency = CBP` |
| `Mobile Criminal Alien Team` | `MCT` | 455 | `other` | defensible (ICE codes MCT apart from CAP) — see Judgment Call 1 |
| `Detention and Deportation` | `DDP` | 386 | `other` | yes — legacy DRO catch-all |
| `Homeland Security Investigations` | `HSI` | 355 | `other` | yes |
| `Intelligence` | `INT` | 38 | `other` | yes |
| `Non-User Fee Investigations` | `NUF` | 24 | `other` | yes |
| `HSI Criminal Arrest Only` | `CAO` | 9 | `other` | yes |
| `User Fee Investigations` | `UF` | 6 | `other` | yes |
| `Joint Terrorism Task Force` | `JTF` | 4 | `other` | yes |
| `Inspections - Land` / `Inspections - Air` | `ISL` / `ISA` | 2 / 2 | `other` | yes — CBP OFO port inspections (the other 4 CBP-agency rows) |
| `Violent Criminal Alien Section` | `VCS` | 1 | `other` | yes (CAP-adjacent, negligible) |
| `Joint Criminal Alien Response Team` | `JCT` | 1 | `other` | yes (negligible) |

The seven map entries with no Georgia rows (`ERO CAP`, `Criminal Alien Program`,
`Juvenile`, `Law Enforcement Area Response Units`, `ERO Criminal Prosecutions`,
`Inspections - Sea`, `Default program area for interface records`) are semantically right
as written. Eight labels that exist nationally are absent from the map (`Adjudications`
480, `Quick Response Team` 46, `Asylum` 26, `DHS HQ I & A` 22, `Examinations` 17, `DHS HQ
Civil Rights and Liberties` 2, `PICS Default Value - for user initialization only` 1,
`Probation and Parole` 1 in FY2026); none occurs in Georgia, and `replace_strict` raises
rather than NULLing if one ever does (see Notes).

**2b — `criminality`:** `1 Convicted Criminal` → `convicted_criminal`, `2 Pending
Criminal Charges` → `pending_criminal_charges`, `3 Other Immigration Violator` →
`other_immigration_violator`: all correct; the rank prefix is stripped, the meaning kept.

**2b — `demographic`:** `Male` → `male`, `Female` → `female`, `Unknown` → `all` only
(21 Georgia rows: 1/5/14/1 in 2023–2026). Correct: the demographics dimension has no
unknown-gender key; the gap `all − male − female` equals the bronze `Unknown` count in
every year (0 / 1 / 5 / 14 / 1).

**2b — `citizenship_country` (104 effective entries):** the 22 named countries map to
themselves (`KOREA` and `SOUTH KOREA` → `south_korea`, 44 + 284; `CHINA, PEOPLES REPUBLIC
OF` → `china`); `STATELESS` (2 rows) → `unknown`; the remaining 81 labels → `other`. I
read every entry: no named country is routed to `other` and no `other` label is one of
the 22. The `other` bucket in 2025 (110 rows) is 50 countries led by Bahamas 8, Chile 8,
Romania 7.

**2c/2d** — `gold_values_produced` equals each contract `enum`; `unmapped_count` is 0 on
all four columns.

**2e Asian/PI (Risk 1):** N/A — `demographic` is gender only (`all`/`female`/`male`); no
race buckets, no `pct_asian`. **2f Mutual exclusivity (Risk 6):** PASS — single
convention; `male`/`female` are disjoint by source.

**Row-count reconciliation (Georgia rows by calendar year of `Departed Date`):**

| Year | Bronze (Georgia rows) | Filtered | Gold rows | Slots × 2,700 | Recomputed annual total |
|------|----|---|--------|-------------------|------|
| 2022 | 262 | 0 | 10,800 | 4 (10, 11, 12, all) | 262 |
| 2023 | 1,019 | 0 | 35,100 | 13 | 1,019 |
| 2024 | 1,173 | 0 | 35,100 | 13 | 1,173 |
| 2025 | 5,736 | 0 | 35,100 | 13 | 5,736 |
| 2026 | 5,733 | 0 | 24,300 | 9 (01–08, all) | 5,733 |
| **Total** | **13,923** | **0** | **140,400** | **52** | **13,923** |

Assessment: the expansion factors are the grid, not the data (rows per year = slots ×
3 × 4 × 9 × 25). Gold parquet sums to 140,400 = manifest `total_gold`; 122,605 cells are
zero-filled, 17,795 non-zero. Georgia has 0 exact duplicates (the 870 national duplicates
are all within-file: 9 / 37 / 182 / 642) and 0 rows outside the coverage window
(Georgia dates run 2022-10-03 → 2026-08-05).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| `Departed Date` | `year`, `month` | MAPPED (calendar year/month; 0 unparseable; all timestamps midnight) |
| `Apprehension State` | filter → `county_fips` (NULL) | MAPPED (exact `GEORGIA` filter; state-only) |
| `Gender` | `demographic` | MAPPED |
| `Case Criminality` | `criminality` | MAPPED |
| `Final Program Code` (holds the LABEL) | `ice_program` | MAPPED — the label column is the one recoded |
| `Citizenship Country` | `citizenship_country` | MAPPED |
| (derived row count) | `num_removals` | MAPPED (doc proposes `removals`; `num_` prefix per domain convention) |
| `Arresting Agency` | — (limitations figure only) | CORRECTLY EXCLUDED per the settled decision (13,913 ICE / 10 CBP; doc still says fact_categorical — Judgment Call 2) |
| `Final Program` (holds the CODE) | — | CORRECTLY EXCLUDED (1:1 with the label) |
| `Latest Apprehension Program` (+ code) | — | CORRECTLY EXCLUDED (and, as the doc's correction says, this pair is NOT swapped — confirmed: label under `...Program`, code under `...Code`) |
| `Case Threat Level`, `Prior Deport Yes No`, `Case Category`, `Case Status`, `Departure Country`, `Birth Year`, `Progrocessing Disposition`, `Docket AOR`, `Port of Departure` | — | DEFERRED under the domain's three-categorical budget (doc classifies them fact_categorical — Judgment Call 2) |
| `Apprehension City`, `Apprehension Date`, `Alien File Number`, `Anonymized Unique Identifier`, `MSC *`, `Entry *`, `Final Charge *`, `TOA Case Category`, `Final Order *` | — | CORRECTLY EXCLUDED (reasons in the doc hold; the PII/redaction columns are dropped right after the exact-row dedup) |

Every gold column traces to bronze; nothing is fabricated. The expected-column guard
(`missing` check in `read_georgia_removals`) covers all seven source columns plus the code
column.

## Value-Level Spot Checks

All counts below were recomputed directly from the Georgia rows of the re-read workbooks
(exact `Apprehension State == 'GEORGIA'`, calendar keys from `Departed Date`).

**Extreme rows (4a).**

| # | Gold cell (year, month, demographic, criminality, ice_program, citizenship) | Bronze recount | Gold | Verdict |
|---|---|---|---|---|
| T1 global max | 2025, all, all, all, all, all | 5,736 rows with `Departed Date` in 2025 | 5,736 | MATCH |
| T2 max monthly | 2026, 07, all, all, all, all | 1,032 | 1,032 | MATCH |
| T3 first / last month | 2022, 10 / 2026, 08 (all others `all`) | 82 / 193 (first Georgia date 2022-10-03; last 2026-08-05) | 82 / 193 | MATCH |
| T14 zero cell | 2024, all, all, all, 287g_task_force, all | 0 (no `TFM` rows before 2025) | 0 | MATCH |
| T15 zero cell | 2023, all, all, all, all, mauritania | 0 (no `MAURITANIA` rows in any year) | 0 | MATCH |

**Annual `month = 'all'` rows and `other` rows.**

| # | Gold cell | Bronze recount | Gold | Verdict |
|---|---|---|---|---|
| T4 | 2025, all, all, all, all, **other** | 110 (50 countries: Bahamas 8, Chile 8, Romania 7, Indonesia 5, Canada 4, Kenya 4, …) | 110 | MATCH |
| T5 | 2026, 05, male, convicted_criminal, all, **other** | 6 | 6 | MATCH |
| T8 | 2026, all, all, all, **287g_task_force**, all | 52 (all with code `TFM`) | 52 | MATCH |
| T9 | 2026, all, all, all, **287g_program**, all | 312 (all with code `287`) | 312 | MATCH |
| T10 | 2026, all, all, all, docket_control, all | 190 (`Detained` 118 + `Non-Detained` 72) | 190 | MATCH |
| T11 | 2025, all, all, all, border_patrol, all | 3 — `2025-08-04` / `2025-12-16` / `2025-12-02`, all `Final Program='BP'`, `Final Program Code='Border Patrol'`, `Arresting Agency='CBP'`, cities Lumpkin / LAGRANGE / GRIFFIN | 3 | MATCH |
| T12 | 2025, all, all, all, **other** (program), all | 872 (HSI 308, MCAT 279, Detention and Deportation 241, Intelligence 17, NUF 8, CAO 6, UF 6, JTTF 3, Insp-Air 2, VCS 1, Insp-Land 1) | 872 | MATCH |
| T13 | 2025, all, female, all, alternatives_to_detention, all | 32 | 32 | MATCH |
| T18 | 2023 and 2026 annual criminality parts | 2023: 871 / 134 / 14; 2026: 1,839 / 2,874 / 1,020 (`1 Convicted` / `2 Pending` / `3 Other Immigration Violator`) | same | MATCH |

**Ordinary fine-grain traces (4b).**

- T6 `(2024, 03, male, convicted_criminal, criminal_alien_program, guatemala)`: bronze row
  `Departed Date='2024-03-11 00:00:00' | Apprehension State='GEORGIA' | Gender='Male' |
  Case Criminality='1 Convicted Criminal' | Final Program='CAP' | Final Program Code='ERO
  Criminal Alien Program' | Citizenship Country='GUATEMALA' | Arresting Agency='ICE'` — the
  only such row; gold `num_removals = 1`. MATCH.
- T7 `(2025, 09, male, other_immigration_violator, criminal_alien_program, mexico)`:
  bronze 8, gold 8. MATCH.
- T16 gender per year: gold `male + female` = 262 / 1,018 / 1,168 / 5,722 / 5,732 against
  `all` = 262 / 1,019 / 1,173 / 5,736 / 5,733; each gap equals the bronze `Gender =
  'Unknown'` count that year (0 / 1 / 5 / 14 / 1). MATCH.
- T17 `unknown` citizenship: the only two Georgia `unknown` rows are `STATELESS`
  (`2023-05-18`, `2025-11-23`) → gold `unknown` = 1 in 2023 and 1 in 2025, 0 elsewhere.
  MATCH.

**4c Sentinel year-attribution (Risk 3):** the transform's only year literal is the
filename `FY` regex, used for provenance. Trace: the FY2023 workbook's 1,040 Georgia rows
split 262 (calendar 2022) + 778 (2023); the FY2024 workbook 241 (2023) + 822 (2024); the
FY2025 workbook 351 (2024) + 3,633 (2025); the FY2026 workbook 2,103 (2025) + 5,733
(2026). Gold years are the departure years, not the workbook labels (2022 exists in gold
with 262 although no "FY2022" workbook exists). PASS.

**4d Aggregate-row reconciliation (Risk 4):** every `all` row is derived by the cube;
the independent CUBE reproduction confirms every marginal equals the sum of its parts
(0 mismatches over 140,400 cells), and the contract's four partition checks +
`gender_parts_within_total` pass in `_validation.json`. No `.mean()` anywhere. PASS.

**4e Dedup tie-break (Risk 5):** N/A — one era, no overlapping years across files
(per-file date ranges are disjoint: 2022-10-03→2023-09-30, 2023-10-02→2024-09-30,
2024-10-01→2025-09-30, 2025-10-01→2026-08-05). The exact-row dedup dropped 0 Georgia rows.

**4f Suppression semantics:** N/A — the source carries no suppression markers, the
topic is state-only, and `suppress_county_cells` is not invoked. All 140,400
`num_removals` are non-null; zeros are real (122,605 zero-filled grid cells).

## Validation Cross-Read

`_validation.json`: 20 pass / 0 fail / 0 warning; `contract_parquet_schema`,
`contract_quality_sql` (15 checks), `grain_uniqueness`, `foreign_keys` (`demographic` →
demographics, all 3 keys resolve; `county_fips` has no populated keys), `column_order`,
`geography_nulling`, `disclosure_control` (no rule for state level) all pass. Contract
`schema_hash`: `a67c8dfa68f8e03fe7e1d716bdba955c0007c0d4aad127bfe8e21d5f94b1be25`.

**5b §4b masking audit:** no `_null_*` helper in transform.py, no `masked_values` section
on the manifest, and none needed — `Departed Date` is the only promoted value column and
is clean (0 unparseable); the corrupt date columns the bronze doc lists are not promoted.
Consistent. PASS.

**5c §15b coverage judgment:** the authored checks cover the grid's structure
(`state_grid_complete_for_coverage` — 52 enumerated slots × 2,700 rows, no extra slot),
the month vocabulary, `county_fips IS NULL` everywhere, the three exact categorical
partitions, the exact month partition, and gender-within-total. Together with the
auto-derived enum and `>= 0` checks and the validator's grain uniqueness, no real
cross-column invariant of this table is left unenforced. PASS.

**5d v1 parity:** `N/A — no v1 baseline` (script output: `baseline has key: False | any
immigration keys: []`; current gold sha256
`701dda15f1c7f1387f262c81340e3873e3417684515e2f890fa4cf6f6bb078c4`).

**Contract prose fidelity (change-specific item e).** Column order in the contract is
`year, month, county_fips, demographic, criminality, ice_program, citizenship_country,
num_removals` (primaryKeyPosition 1–7 + the metric), matching the gold parquet columns.
`summary` ("by ICE program, gender, criminal history, and country of citizenship") and
`purpose` describe the four breakdowns actually served; the token `arresting_agency`
appears nowhere in the contract, and `limitations` states "of the 13,923 Georgia removals
counted, 13,913 began with an ICE arrest and 10 with a CBP arrest ... The arresting agency
is therefore NOT published as a breakdown" — figures verified above. DDP's caveat is
quoted verbatim against the bronze doc: `"continue[s] to have questions about the
reliability of the removals data"` and "recent releases differ from the late-July-2025
release it believes was most reliable". Every other quoted figure reconciles: 71.7% /
1,250,386 / 896,039 / 829,606 / 66.6% CBP / 870 national duplicates / 0 Georgia
duplicates. The `ice_program` description's claims also hold: CAP = 8,086 / 13,923 = 58.1%;
`287g_task_force` first appears in Georgia in 2025 (20) then 2026 (52); `border_patrol` =
six Georgia removals. No contradiction with the bronze doc found.

## Cross-Era Consistency

Single era, four workbooks with identical 35-column layouts (and the `Progrocessing
Disposition` misspelling in all four). No overlap years. Cross-year NULL sweep (3c): no
flags on `month`, `criminality`, `ice_program`, `citizenship_country`, `num_removals`;
`county_fips` is 100% NULL in every year by design (state-only; contract says so).

Year-over-year continuity (3d), monthly `all` series: 2022 [82, 93, 87]; 2023 [69 … 83]
(63–109/month); 2024 [62 … 120]; 2025 [109, 150, 229, 248, 324, 347, 543, 674, 1009, 696,
719, 688]; 2026 [629, 705, 673, 834, 932, 735, 1032, 193 (five days)]. The 2024→2025
annual jump (1,173 → 5,736, 4.9x) is a ramp across 2025 rather than a step, the largest
adjacent-month ratio is 1.5x (Aug→Sep 2025), and nothing reverts the following year — no
scale or cumulative-publication signature. The `other` program group rises from 32 (2024)
to 872 (2025), composed of HSI 308 / MCAT 279 / Detention and Deportation 241 — a real
composition shift in the source, reproduced exactly.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `events.select(SOURCE_COLUMNS + ["_event_date"])` after the exact-row dedup is the deliberate PII/unused drop; the seven needed columns are guarded by an explicit missing-column raise. |
| Era routing | PASS | One era; the filename FY is provenance only; year/month come from `Departed Date`. |
| Filter logic logged + justified | PASS | Exact `GEORGIA` match (the only Georgia-like value in the column, all four files); coverage filter records drops on the manifest (0 today). |
| Program-column orientation (`_check_program_columns`) | PASS | Requires `Border Patrol` under the `...Code` header and `BP` under `Final Program`, raises if either sentinel crosses over or the pairing is not 1:1 — per workbook. Verified by content on all four files; the recode reads the LABEL column. |
| Normalization map completeness | PASS | All maps `replace_strict` (raise on an unseen label); citizenship routes unlisted countries to `other` by design and records the effective per-value map. Eight national labels are outside `ICE_PROGRAM_MAP` — a future Georgia occurrence blocks, never NULLs (Notes). |
| `strict=False` casts | PASS | Only `parse_datetime` (`to_datetime(strict=False)`); an unparseable date is counted, warned, and recorded as a filtered row by `filter_to_coverage` — 0 in Georgia. |
| Dedup keys + tie-break | PASS | Exact-row dedup on all 35 source columns (0 Georgia drops); `deduplicate_by_levels` is a formality on a complete grid, preceded by `assert_no_natural_key_collisions`. |
| Year extraction | PASS | Calendar year/month of `Departed Date`; 2022 (Oct–Dec) and 2026 (Jan–Aug 5) partial as the contract states. |
| §4b masks (5b) | PASS | None applied, none needed; manifest carries no `masked_values`. |

## NEEDS_JUDGMENT

### Judgment Call 1: `Mobile Criminal Alien Team` (455 Georgia removals) is grouped as `other`, not `criminal_alien_program`
- **Severity if confirmed**: LOW
- **Suspicion**: ICE publicly describes Mobile Criminal Alien Teams as the mobile arm of
  the Criminal Alien Program (CAP officers covering jails without an on-site presence), so
  a domain reader may expect MCT under `criminal_alien_program`. The shared
  `ICE_PROGRAM_MAP` puts it in `other`, which is why `other` (872) outranks `287g_program`
  (461) in 2025.
- **Evidence available**: Georgia `Final Program Code = 'Mobile Criminal Alien Team'`
  pairs 1:1 with code `MCT`, distinct from `CAP`, on every row (455 rows; 279 in 2025).
  The contract's `ice_program` description explicitly lists "Mobile Criminal Alien Team"
  among the `other` constituents, so nothing served misstates the grouping.
- **Why uncertain**: ICE's own program coding keeps `MCT` apart from `CAP` (as it does
  `VCS` and `JCT`), and the vocabulary is shared across the sub_topic — folding MCT into
  CAP here alone would make `criminal_alien_program` mean different things in sibling
  topics. This is a lumping decision, not a wrong meaning.
- **Location**: `src/etl/immigration/deportation_data/_shared.py` → `ICE_PROGRAM_MAP`
  (`"Mobile Criminal Alien Team": "other"`); served prose in `transform.py` `COLUMNS`
  (`ice_program` description).
- **If confirmed, suggested fix**: decide once for the sub_topic. Recommendation: keep
  `other` (faithful to ICE's coding, and the description already names MCAT); if the
  CAP reading is preferred, remap `Mobile Criminal Alien Team`, `Violent Criminal Alien
  Section` and `Joint Criminal Alien Response Team` → `criminal_alien_program` in the
  shared map, re-run every topic that uses it, and bump each contract's minor version
  (an enum's membership changes, not its values).

### Judgment Call 2: the bronze structure doc still specifies `arresting_agency` as a grain categorical (and nine other fact_categoricals gold does not carry)
- **Severity if confirmed**: LOW
- **Suspicion**: `bronze-data-structure.md` ETL consideration 2 ("It should be a
  grain-contributing categorical") and the Gold Schema Classification row for `Arresting
  Agency` (`fact_categorical` → `arresting_agency`) now contradict the settled decision
  recorded in the transform docstring and `src/etl/immigration/CLAUDE.md` (the split is
  13,913 / 10 for Georgia and lives in `limitations`). The table also classifies
  `threat_level`, `prior_removal`, `case_category`, `case_status`, `departure_country`,
  `age_group`, `processing_disposition`, `ice_field_office` and `port_of_departure` as
  `fact_categorical`, which the domain's three-categorical budget defers.
- **Evidence available**: gold carries `criminality`, `ice_program`,
  `citizenship_country` only; the doc's classification table is quoted above.
- **Why uncertain**: not a data defect — the doc is not a served surface and the
  transform's choice is correct and documented. But `/transform-topic` and the sibling
  reviewers read the structure doc as the spec, so the drift will be re-flagged on every
  future pass.
- **Location**: `data/bronze/immigration/deportation_data/ice_removals/bronze-data-structure.md`
  (consideration 2; Gold Schema Classification).
- **If confirmed, suggested fix**: update the doc's consideration 2 to record the
  reversal (empty-for-Georgia partition → `limitations` figure) and mark the deferred rows
  as `deferred` (kept in bronze; additive minor bump later) rather than `fact_categorical`.
  Do not change the transform.

## Notes

- Contract `schema_hash` `a67c8dfa68f8e03fe7e1d716bdba955c0007c0d4aad127bfe8e21d5f94b1be25`;
  validation 20 pass / 0 fail / 0 warning; manifest `total_bronze` 13,923, `total_gold`
  140,400, `total_filtered` 0. Gold parquet: five `year=YYYY/states.parquet` files, dtypes
  Int32 / Utf8 ×6 / Int64 as declared.
- National reconciliation (independent re-read): 1,250,386 rows; `Arresting Agency` CBP
  832,219 / ICE 418,167 (0 NULL); `Apprehension State` NULL 896,039 (829,606 CBP, 66,433
  ICE); 870 exact duplicates, all within-file; workbook banners `ICE Removals FY2023` …
  `ICE Removals FY2026YTD (10/01/2025 - 08/05/2026)`; 35 columns in every file.
- Prose nits (no bronze line refutes them; not fixes): (i) `citizenship_country`
  description says "an unrecorded country is 'unknown'", but the only Georgia `unknown`
  rows are two `STATELESS` records (recorded, just not a country) — a shared-vocabulary
  choice already surfaced in the EOIR review; (ii) the auto-derived `usage` text says
  "Join the counties dimension on county_fips" although `county_fips` is always NULL here;
  (iii) `limitations` say coverage "stops on 6 August" (the release's advertised end), while
  the FY2026 banner and the last Georgia departure are 2026-08-05 — consistent with the
  bronze doc's stated window, worth a word if the description is ever revised; (iv)
  `purpose` says "each removal is counted once", which is true per source row but each
  removal appears in many cube cells — the `limitations` paragraph on pinning `all`
  covers this.
- `mauritania` is in the shared 22-country enum but has 0 Georgia removals in every year;
  the column is all-zero for it (honest, but a pinned query on it returns only zeros).
- Forward-compatibility: eight `Final Program` labels present nationally (`Adjudications`,
  `Quick Response Team`, `Asylum`, `DHS HQ I & A`, `Examinations`, `DHS HQ Civil Rights
  and Liberties`, `PICS Default Value - for user initialization only`, `Probation and
  Parole`) are not in `ICE_PROGRAM_MAP`. If a future release puts one on a Georgia row the
  transform raises (blocking) rather than mis-grouping — add them to the shared map
  (all `other`) when that happens. `CRIMINALITY_MAP`'s `3 Other` alias is unused by any
  workbook (the national vocabulary is the three full labels).
- The FY2026 workbook's own banner (`10/01/2025 - 08/05/2026`) and the last observed
  departure (2026-08-05) both sit one day inside the coverage end used by
  `filter_to_coverage` (2026-08-06); nothing is dropped and the 2026-08 slot (5 days, 193
  removals) is correctly present and labelled partial.
- Scratch artifacts (Georgia rows parquet, national tallies JSON, the CUBE comparison
  script) are in the session scratchpad and were not written into the repo. No file other
  than this report was modified.
