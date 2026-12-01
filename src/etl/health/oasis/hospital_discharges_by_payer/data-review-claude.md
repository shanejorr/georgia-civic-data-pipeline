# Data Review: hospital_discharges_by_payer

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Decisions 1, 5a and 5b landed exactly as stated, and nothing else moved. An independent re-decode of all 130 payer responses (raw `rowHeaders` and row-major `values`, without the project decoder), with the new rules applied, matches every one of the 2,354,240 gold rows on count, all-payer count and share, with 0 missing and 0 extra rows. Every dropped row is 0 in bronze. The payers' shares sum to 1 in all 268,955 place-year-causes that have stays, and the denominator equals `hospital_discharges_by_cause` (`demographic = 'all'`) on all 347,840 place-year-causes. Every prose fact other than the two the decisions change is identical to the pre-decision manifest. The contract the run emitted is what today's code (with the later `_hospital.py` edits) emits, field for field. There are no required fixes. One LOW judgment call concerns a serving effect of 5b: the Data Explorer can no longer chart the seven payers together. v1 parity: N/A (no v1 baseline; health domain).

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Gold values | Status |
|---|---|---|---|---|---|
| payer | 8 (`All Payors` -> `all` mapped, then dropped by 5b) | 8 (structure doc: the same 8 plus `Selected Payors Total`, a summary row) | 0 | 7 = contract enum (7) | PASS |
| cause | 84 | 84 (plus `Selected Causes Total`, a summary row) | 0 | 84 = contract enum (84) | PASS |

**2b, every entry.** The payer map is unchanged from the pre-decision manifest (executed: `payer map same as before: True`). Each label means what its gold code says: Medicaid payors -> medicaid; Medicare payors -> medicare; Private Insurance -> private_insurance; Self-Pay payors -> self_pay; Peachcare payors -> peachcare; All other payors -> other; Unknown payors -> unknown. The column description glosses each one from OASIS DefMorb "Payor". `All Payors` -> `all` is now used only to find the denominator before the row is dropped. The cause map is byte-identical to the sibling's and to the pre-decision one (executed: `cause map identical to sibling: True 84`; `cause map same as before: True`). The prior review checked all 84 entries against DefMorb's ICD ranges, and none has changed.

**2c.** `gold_values_produced` for payer is {medicaid, medicare, other, peachcare, private_insurance, self_pay, unknown}. That is the contract `enum` (7), with `has_total: false` and no `total_value`. Cause: 84 = the authored enum. **2d:** unmapped 0 for both.

**2e Asian/PI:** N/A (no `demographic` column). **2f mutual exclusivity:** PASS. With the `all` row gone, payer has no rollup beside its parts. The seven payers partition the denominator exactly (below).

### Decisions 1, 5a and 5b: verified on bronze and gold

The independent check (`data/_scratch/health/decisions/reviews/payer.claude_verify.py`; 13 s, 460 MB peak) printed:

`{'years': 26, 'bronze_rows': 3352986, 'summary_rows': 557466, 'all_rows_dropped': 349440, 'rule_rows_dropped': 91840, 'rule_rows_nonzero': 0, 'gold_rows': 2354240, 'missing_in_gold': 0, 'extra_in_gold': 0, 'count_mismatch': 0, 'total_mismatch': 0, 'share_mismatch': 0, 'share_null_mismatch': 0, 'neg_or_frac': 0, 'partition_bad': 0, 'none_mismatch': 0, 'payer_sum_ne_total': 0, 'share_sum_ne_1': 0, 'share_groups': 268955, 'null_share_groups_with_nonnull': 0, 'sibling_rows': 347840, 'sibling_mismatch': 0, 'all_payer_value_in_gold': 0, 'unmapped_geo': [], 'payer_sets': {'medicaid, medicare, other, private_insurance, self_pay, unknown': '2000-2005 (6 yrs)', 'medicaid, medicare, other, peachcare, private_insurance, self_pay, unknown': '2006-2025 (20 yrs)'}}`

- **5b (no `all` row):** 0 `payer = 'all'` rows in gold, and 349,440 All Payors rows dropped (26 x 160 x 84). Each one's count is the `num_discharges_all_payers` on its seven payer rows (`total_mismatch: 0`). That column is the same on every payer row of a place-year-cause, and the payers' counts sum to it (`payer_sum_ne_total: 0`). The shares sum to 1 within 1e-9 wherever there are stays (`share_sum_ne_1: 0` over 268,955 groups). In the other 78,885 place-year-causes every payer's share is NULL (`null_share_groups_with_nonnull: 0`), which matches `null_meaning` (78,885 place-cause-years, 534,230 rows).
- **5a (PeachCare before 2006):** 80,640 rows dropped (6 x 160 x 84), each with a PeachCare count of 0 in bronze. Gold has six payers in 2000-2005 and seven from 2006 (`payer_sets`), and the contract `value_coverage` gives peachcare `first_year: 2006`.
- **Decision 1 (`lack_of_oxygen_to_the_fetus` from 2016):** 11,200 rows dropped (10 x 160 x 7). Count and all-payer count are both 0 in bronze on every one. `value_coverage` gives the cause `last_year: 2015`.
- **Nothing else moved:** the old gold matched bronze under the old rules exactly (prior review: 0 mismatches on 2,795,520 rows), bronze is unchanged (`check_bronze_freshness`: "all 2195 bronze file checksums match; no unanalyzed files"), and the new gold matches bronze under the new rules exactly. The only differences are therefore the three decisions. Corroborating this, every `prose_facts` entry is identical to the pre-decision manifest except `first_year_with_stays` (the `all` key gone) and `zero_denominator` (643,880 rows / 80,485 groups -> 534,230 / 78,885: 1,600 lack-of-oxygen groups gone, and 8 payer rows per group now 7, or 6 before 2006). Notes `summary_row_checks`, `none_rows_read_for_cross_check`, `page_payer_labels` and `cause_groups` are identical. The only per-year metric-stat change is the `num_discharges` maximum, which is now the largest payer (Medicare 479,077 in 2025) instead of the `all` row (1,143,661).
- **Hashes:** all 52 gold files differ from `gold_sha_before.txt` (expected, since every year lost its `all` rows), with no file added or removed. The helper pass's byte-identical run is on record in the orchestrator's step-1 log (`hospital_discharges_by_payer: IDENTICAL (52 files)`). I did not reproduce it.
- **Contract vs today's code:** `_hospital.py` was saved at 00:00, after this run (23:37). Rebuilding the prose from the manifest's `prose_facts` with today's code reproduces `purpose`, `limitations`, `usage`, every column description and all 17 authored quality checks exactly (with the 6 derived ones, the 23 the validator ran) (`payer.claude_prose_fresh.py`: all SAME). So the late `_hospital.py` edits do not change this topic's contract, and the manifest's apparent staleness is cosmetic.

### Row-count reconciliation

| Years | Bronze (decoded) | Summary rows | `all` rows (5b) | PeachCare (5a) | Lack of oxygen (1) | Gold |
|---|---|---|---|---|---|---|
| each of 2000-2005 | 128,961 | 21,441 | 13,440 | 13,440 | 0 | 80,640 (160 x 84 x 6) |
| each of 2006-2015 | 128,961 | 21,441 | 13,440 | 0 | 0 | 94,080 (160 x 84 x 7) |
| each of 2016-2025 | 128,961 | 21,441 | 13,440 | 0 | 1,120 | 92,960 (160 x 83 x 7) |
| total | 3,352,986 | 557,466 | 349,440 | 80,640 | 11,200 | 2,354,240 |

Bronze minus filtered equals gold every year, with each reason named on the manifest (`filtered_explicit_by_reason`: 557,466 + 349,440 + 80,640 + 11,200 = 998,746). **3b:** a lazy scan of every gold file gives 2,354,240 rows = manifest `total_gold` = the contract's per-year `full_grid_every_year` counts. No `read_loss`, `masked_values` or `reclassified` sections.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography (county name / `Georgia`) | county_fips (NULL on Georgia) | MAPPED (`unmapped_geo: []`) |
| request `Times` | year | MAPPED (`Times` = folder year asserted on all 130 files) |
| Cause (OASIS Detailed) | cause | MAPPED |
| Payor | payer | MAPPED (All Payors now only as the denominator) |
| Hospital Discharges | num_discharges; All Payors' value as num_discharges_all_payers | MAPPED |
| (derived) | pct_of_discharges | DERIVED (our calculation, as decided) |
| Payer crude and age-adjusted rates, SDR flags, percents, deduplicated measures | not in gold | CORRECTLY EXCLUDED (unchanged from the prior review: the payer rates divide by the whole place's population) |
| tract_geoid | tract_geoid (always NULL) | Structural (asserted on all 26 years) |

No gold column lacks a bronze source.

**Contract prose fidelity.** No served sentence contradicts bronze or gold. Each figure that moved with the decisions was checked against executed output. The PeachCare sentence now says the payer "has no rows" before 2006 (gold: first year 2006). `lack_of_oxygen_to_the_fetus` "has no rows from 2016" (gold: last year 2015). "There is no payer total row" (0 rows). `null_meaning` gives 78,885 / 534,230 (matches). Usage: "peachcare has rows from 2006". The unchanged figures re-derive from gold:
- unknown payer 0.4%-2.9% before 2012 and at most 0.35% after;
- Dougherty 2015 and 2017 Medicare 24.9% and 42.1%;
- Medicaid 20.0% in 2023 and 16.8% in 2024.

**Data Talk cut** (executed `_truncate_at_sentence(limitations, 500)`, 483 characters), ending "...Causes nest: never add them. Some county-years reflect a hospital's payer coding." It still carries our calculation, stays not people, unknown in the denominator, the cause topic for rates, and the coding caveat. PASS.

## Value-Level Spot Checks

Bronze is quoted from the raw gzipped JSON (`rowHeaders` triple -> value at measure index 0, `Hospital Discharges`; `None` is JSON `null` = 0). Logs: `hospital_discharges_by_payer.claude_trace1.log`, `..._trace2.log` in the review scratch folder.

| # | Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| 1 | Global max count and denominator (2025 Georgia, all causes) | `2025/discharge_2025_detailed_c01_payer` All Payors 1143661; Medicaid 185538; Medicare 479077; Private 342250; Self-Pay 85018; Peachcare 67; All other 49368; Unknown 2343; Selected Payors Total 1143661 | 7 rows, denominator 1,143,661; Medicare 479077/1143661 | medicare 0.418898 / 479077 / 1143661; medicaid 0.162232 / 185538; peachcare 0.000059 / 67; no `all` row | MATCH |
| 2 | 5a boundary (2005 Georgia, all causes) | `2005/..._c01_payer` All Payors 1040448; Medicaid 244112; Medicare 350681; Private 340658; Self-Pay 67018; **Peachcare None**; All other 18914; Unknown 19065 | 6 rows, no peachcare | 6 rows; medicaid 0.234622 / 244112 / 1040448 ... unknown 0.018324 / 19065 | MATCH |
| 3 | Decision 1 dropped (2016 Georgia, lack of oxygen) | `2016/..._c04_payer`: every payor None, Selected Payors Total None | no rows | (no rows) | MATCH |
| 4 | Decision 1 last kept year (2015 Georgia, lack of oxygen) | `2015/..._c04_payer` All 36; Medicaid 23; Private 8; Self-Pay 3; All other 2; the rest None | 7 rows, shares /36 | medicaid 0.638889 / 23 / 36; private 0.222222 / 8; self_pay 0.083333 / 3; other 0.055556 / 2; medicare, peachcare, unknown 0 | MATCH |
| 5 | Max share 1.0 on a payer row | `2011/..._c02_payer` Ware / Alzheimer's: All 73, Medicare 73, the rest None | medicare 1.0 | (2011, 13299, alzheimers_disease, medicare) 1.0 / 73 / 73; others 0.0 | MATCH |
| 6 | Min share 0 on the largest denominator | `2023/..._c03_payer` Georgia / Major Cardiovascular: All 158781, Peachcare None, Medicare 98345 ... | peachcare 0/158781 | peachcare 0.0 / 0 / 158781; medicare 0.619375 / 98345 | MATCH |
| 7 | NULL share (no stays) | `2019/..._c01_payer` Georgia / COVID-19: every payor None | count 0, share NULL | 7 rows, 0 / 0, share NULL (covid_19 rows kept before 2020 as true zeros, as decided) | MATCH |
| 8 | Ordinary, era 2000-2005 | `2003/..._c03_payer` Fulton / Asthma: All 1278; Medicaid 441; Medicare 296; Private 338; Self-Pay 141; Peachcare None; All other 7; Unknown 55 | 441/1278 = 0.345070 ... | medicaid 0.345070; medicare 0.231612; private 0.264476; self_pay 0.110329; other 0.005477; unknown 0.043036; no peachcare row | MATCH |
| 9 | Ordinary, first PeachCare year | `2006/..._c05_payer` Effingham / Drowning: All 1, Peachcare 1, the rest None | peachcare 1.0 | peachcare 1.0 / 1 / 1; the other six 0.0 | MATCH |
| 10 | Coding block (Fix 1, era 2016+) | `2016/..._c01_payer` Dougherty / All Causes: All 10390; Medicaid 1351; Medicare 316; Private 180; Self-Pay 44; All other 8499; Peachcare and Unknown None | as published | medicare 0.030414; other 0.817998; medicaid 0.130029 | MATCH |

- **4c Sentinel year attribution:** N/A. `year` comes from the request (`Times` = folder year, asserted on every file). The year literals in transform.py are pins.
- **4d Aggregate rows:** come from bronze (OASIS's `Georgia` row). `counties_add_to_georgia` passes. The County Summary = Georgia check runs every year (`summary_row_checks` unchanged). No derived rollup, and no averaged percentage. PASS.
- **4e Dedup tie-break:** N/A. One response set per year, and the full outer join gave 0 missing and 0 extra.
- **4f Suppression:** none in this module (`neg_or_frac: 0`; the bronze doc's "Coded (no value) 0"). `null` = 0 is traced in rows 3, 6 and 7.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (23 checks), `grain_uniqueness` and `foreign_keys` all pass. `schema_hash` `c6123840f031a01d76e7137793731e2f17cc4daff8dd69f6169817dd9f308e4c` (was `6d981d97...`), version 1.0.0. Removing the `all` enum value and the payer total is a breaking change by the version policy. The topic is unapproved and unserved, so staying at 1.0.0 is consistent with the pre-approval practice.

- **5b §4b masking audit:** no `_null_*` helper, mask or `strict=False` in the transform or `_payer.py` (grep). The drops are not masks: `hosp.drop_rules` proves each dropped row's count is 0 (and stops otherwise) and records it as filtered. PASS.
- **5c §15b coverage:** the 5b checks moved to the denominator column, as the decision says:
  - `no_total_row`;
  - `denominator_same_on_every_payer`;
  - `payers_add_up_to_all_payers`, with a year-aware payer count of 7, or 6 in 2000-2005;
  - `shares_add_up_to_one`;
  - `share_null_only_without_events`.

  The drops have `no_payer_rows_where_not_recordable`, `no_cause_rows_where_not_recordable` and a per-year `full_grid_every_year`. The cause hierarchy, the counties-to-Georgia check and `covid_19_zero_before_2020` remain. The only cross-topic invariant, denominator = the cause topic, is enforced at run time against the `none` responses (`none_mismatch: 0`) and verified here against the sibling's gold. PASS.
- **5d v1 parity:** `v1 baseline entry: None` -> N/A.
- **Serving surfaces (5b's stated effect):** executed `recommended_query(load_contract(...))`: `"filters": {"cause": ["all"]}`, `"required_choices": [{"column": "payer", ..., "suggested_default": "medicaid"}]`. With no total to pin, payer is now a must-pick column. See Judgment Call 1.

## Cross-Era Consistency

- **3c NULL sweep:** counts are never NULL in any year. `pct_of_discharges` is NULL on 21.7%-24.5% of rows every year, flat across 2000-2005, 2006-2015 and 2016-2025 (zero-stay place-causes). There is no era-localized NULL column. `tract_geoid` is NULL in every row by design.
- **3d continuity (Georgia, all causes, every adjacent pair):** no ratio above 2.5x. The large moves are the pinned and caveated ones:
  - other 2.49x in 2007 and 0.69x in 2023;
  - unknown 0.33x in 2007 and 0.18x in 2012;
  - peachcare 0.20x in 2007;
  - Medicaid 0.92x in 2006 and 0.89x in 2024.

  None reverts in the cumulative-publication pattern. The all-payer total moves at most 7% a year (2020: 0.93x).
- **Era boundaries:** the six-payer era ends at 2005 and the 2016 lack-of-oxygen boundary is checked above. 2015 mixes ICD-9 and ICD-10, as the limitations say.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every bronze measure is accounted for (Column Coverage) |
| Era routing | N/A | One response layout in every year |
| Filter logic logged and justified | PASS | Four reasons on the manifest, each counted and proved |
| Normalization map completeness | PASS | 8 payer and 84 cause labels; an unknown label stops the run |
| `strict=False` casts | PASS | None; counts are checked whole and >= 0 before the Int64 cast |
| Dedup keys and tie-break | PASS | A documented no-op behind `assert_no_natural_key_collisions` |
| Year extraction | PASS | From the request, asserted |
| §4b masks (5b) | PASS | None; the drops are proved and recorded, not masks |

## NEEDS_JUDGMENT

### Judgment Call 1: With no payer total, the Data Explorer charts one payer at a time and default queries pin Medicaid
- **Severity if confirmed**: LOW
- **Suspicion**: Decision 5b removed the flat 100% line, as intended. It also changes what the topic's headline use, the payer mix, looks like on the served surfaces.
  - **Data Explorer:** `payer` is now a `RequiredEnumControl`, "must pick exactly one value" (`web/src/lib/dashboard/deriveControls.ts`). Before 5b, its sentinel toggle broke the seven payers out as series. No view now shows them together.
  - **MCP and Data Talk:** `recommended_query` makes payer a required choice with `suggested_default: "medicaid"`. The Data Talk executor pins that default unless the planner filters or groups by payer (`executor.py`, required single-selects). A "who pays for stays in Fulton County?" answer therefore depends on the planner choosing `group_by: payer`.
- **Evidence available**: the executed `recommended_query` output (Validation Cross-Read), and the control rule quoted above. The decision's stated effect was "the Data Explorer asks for a payer instead of drawing a flat 100%"; the loss of the all-payers chart is not mentioned.
- **Why uncertain**: this follows directly from a decision Shane made, and the data are correct. Whether a one-payer-at-a-time Explorer is acceptable is a product call. I did not test the planner's grouping live (Anthropic API).
- **Location**: no transform change; serving layer (`deriveControls.ts`, `planning.recommended_query`).
- **If confirmed, suggested fix**: (a) Accept: a one-payer series over time or across counties is still useful, and Data Talk can group by payer. (b) Before serving, add a platform rule (for example a contract flag for a no-total column whose key metric partitions to 1) so the Explorer can offer it as a breakdown and `recommended_query` can leave it open. It would apply to all three payer share topics. Recommended: (a) for now, with (b) logged as a platform follow-up beside the other Data Explorer items.

## Notes

- `schema_hash` `c6123840f031a01d76e7137793731e2f17cc4daff8dd69f6169817dd9f308e4c`. Validation: 22 pass, 0 fail, 0 warning.
- Freshness: transform mtime 03:26:17Z <= manifest 03:37:11Z <= validation 03:37:13Z (FRESH). `read_loss` 0. `_hospital.py` (saved 04:00Z) is newer than the run, but it does not change this topic's emitted contract (verified above).
- Nits, not fixes:
  - The transform docstring's decision 8 still says "(all payer rows, ``all`` included)".
  - The `no_total_row` and `no_payer_rows_where_not_recordable` descriptions cite internal decision numbers ("decision 5b", "decision 1's rule") in served contract text.
  - `usage` says "the seven payers" (2000-2005 have six; the same text says peachcare starts in 2006).
  - The bronze structure doc's Gold Schema Classification still says payer goes to gold "with an `all` total", which 5b supersedes. Refresh it at the next `/bronze-data-structure` run.
- Carried, not re-raised: stays cluster within people, so a binomial test over the `metric_component` counts is too confident (prior Judgment Call 3). It is now a tracked platform item in Shane's 2026-10-29 decision list (statistical tests on clustered counts). The prior Judgment Calls 1 and 2 (PeachCare zeros, the share of 1 on the `all` row) are resolved by 5a and 5b.
- Scripts (scratch, not checked in): `data/_scratch/health/decisions/reviews/payer.claude_verify.py`, `payer.claude_trace.py`, `payer.claude_prose_fresh.py`. Peak memory 460 MB.
- Risk hypotheses:
  1. Asian/PI conflation: N/A (no demographic).
  2. Column-rename typo: no era-localized NULL column.
  3. Sentinel year attribution: N/A (the year comes from the request).
  4. Derived aggregation: N/A (from bronze; exact).
  5. Dedup tie-break: N/A (no overlaps).
  6. Mutual exclusivity: the payer partition is exact with no rollup.
  7. Semantic mapping: all 92 entries are correct.
