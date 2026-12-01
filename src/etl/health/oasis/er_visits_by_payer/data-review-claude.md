# Data Review: er_visits_by_payer

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Decisions 1, 5a and 5b landed exactly as stated, and nothing else moved. An independent re-decode of all 96 ER payer responses (24 years x 4 cause batches) (raw `rowHeaders` and row-major `values`, without the project decoder), with the new rules applied, matches every one of the 2,192,960 gold rows on count, all-payer count and share, with 0 missing and 0 extra rows. Every dropped row is 0 in bronze. The payers' shares sum to 1 in all 211,556 place-year-causes that have visits, and the denominator equals `er_visits_by_cause` (`demographic = 'all'`) on all 320,960 place-year-causes. Every prose fact other than the two the decisions change is identical to the pre-decision manifest. The contract the run emitted is what today's code (with the later `_hospital.py` edits) emits, field for field. There are no required fixes. One LOW judgment call concerns a serving effect of 5b, shared with the discharge topic: the Data Explorer can no longer chart the seven payers together. v1 parity: N/A (no v1 baseline; health domain).

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Gold values | Status |
|---|---|---|---|---|---|
| payer | 8 (`All Payors` -> `all` mapped, then dropped by 5b) | 8 (plus `Selected Payors Total`, a summary row) | 0 | 7 = contract enum (7) | PASS |
| cause | 84 | 84 (plus `Selected Causes Total`, a summary row) | 0 | 84 = contract enum (84) | PASS |

**2b, every entry.** The payer map is unchanged from the pre-decision manifest (executed: `payer map same: True`). Each label means what its gold code says: Medicaid payors -> medicaid; Medicare payors -> medicare; Private Insurance -> private_insurance; Self-Pay payors -> self_pay; Peachcare payors -> peachcare; All other payors -> other; Unknown payors -> unknown. The column description glosses each one from OASIS DefMorb "Payor". `All Payors` -> `all` is now used only to find the denominator before the row is dropped. The cause map is unchanged from the pre-decision run (`cause map same: True`, 84 entries, the hospital Detailed list shared with `er_visits_by_cause`), and no entry changed meaning.

**2c.** Payer `gold_values_produced` = {medicaid, medicare, other, peachcare, private_insurance, self_pay, unknown} = the contract `enum` (7), with `has_total: false`. Cause: 84 = the authored enum. **2d:** unmapped 0 for both. **2e Asian/PI:** N/A (no `demographic` column). **2f:** PASS. Payer has no rollup beside its parts.

### Decisions 1, 5a and 5b: verified on bronze and gold

The independent check (`data/_scratch/health/decisions/reviews/payer.claude_verify.py er_visits_by_payer`; 10 s, 428 MB peak) printed:

`{'years': 24, 'bronze_rows': 3060288, 'summary_rows': 479808, 'all_rows_dropped': 322560, 'rule_rows_dropped': 64960, 'rule_rows_nonzero': 0, 'gold_rows': 2192960, 'missing_in_gold': 0, 'extra_in_gold': 0, 'count_mismatch': 0, 'total_mismatch': 0, 'share_mismatch': 0, 'share_null_mismatch': 0, 'neg_or_frac': 0, 'partition_bad': 0, 'none_mismatch': 0, 'payer_sum_ne_total': 0, 'share_sum_ne_1': 0, 'share_groups': 211556, 'null_share_groups_with_nonnull': 0, 'sibling_rows': 320960, 'sibling_mismatch': 0, 'all_payer_value_in_gold': 0, 'unmapped_geo': [], 'payer_sets': {'medicaid, medicare, other, private_insurance, self_pay, unknown': '2002-2005 (4 yrs)', 'medicaid, medicare, other, peachcare, private_insurance, self_pay, unknown': '2006-2025 (20 yrs)'}}`

- **5b (no `all` row):** 0 `payer = 'all'` rows in gold, and 322,560 All Payors rows dropped (24 x 160 x 84). Each one's count is the `num_er_visits_all_payers` on its payer rows (`total_mismatch: 0`). That column is the same on every payer row of a place-year-cause, and the payers sum to it (`payer_sum_ne_total: 0`). Shares sum to 1 within 1e-9 wherever there are visits (`share_sum_ne_1: 0` over 211,556 groups). In the other 109,404 groups every share is NULL, which matches `null_meaning` (109,404 place-cause-years, 745,212 rows).
- **5a (PeachCare 2002-2005):** 53,760 rows dropped (4 x 160 x 84), each with a PeachCare count of 0 in bronze. Gold has six payers in 2002-2005 and seven from 2006, and `value_coverage` gives peachcare `first_year: 2006`.
- **Decision 1 (`lack_of_oxygen_to_the_fetus` from 2016):** 11,200 rows dropped (10 x 160 x 7). Count and all-payer count are both 0 in bronze on every one. `value_coverage` gives the cause `last_year: 2015` (with `missing_years` 2010 and 2012, where no place had a visit: unchanged rows that are 0 in bronze). `sids`, also 0 from 2016, keeps its rows as decided (R95 exists in ICD-10-CM), with NULL shares and `sids_zero_from_2016` intact.
- **Nothing else moved:** the old gold matched bronze under the old rules (prior review), bronze is unchanged (`check_bronze_freshness`: "all 1595 bronze file checksums match; no unanalyzed files"), and the new gold matches bronze under the new rules exactly. Every `prose_facts` entry is identical to the pre-decision manifest except `first_year_with_visits` (the `all` key gone) and `zero_denominator` (888,032 rows / 111,004 groups -> 745,212 / 109,404: 1,600 lack-of-oxygen groups gone, and 8 rows per group now 7, or 6 before 2006). So are `coding_blocks` (154 county-years), `state_shares_2024`, `state_shares_quoted`, the unknown-share facts, the county ranges, and the notes `summary_row_checks`, `none_rows_read_for_cross_check`, `page_payer_labels` and `cause_groups`. No metric min or max moved except the `num_er_visits` maximum (now the largest payer, private insurance 1,406,529 in 2025).
- **Hashes:** all 48 gold files differ from `gold_sha_before.txt` (expected: every year lost its `all` rows), with no file added or removed. The helper pass's byte-identical run is on record in the orchestrator's step-1 log (`er_visits_by_payer: IDENTICAL (48 files)`). I did not reproduce it.
- **Contract vs today's code:** `_hospital.py` (which holds the ER glosses after the helper pass) was saved at 00:00, after this run (23:38). Rebuilding the prose from the manifest's `prose_facts` with today's code reproduces `purpose`, `limitations`, `usage`, every column description (including the ER `cause` description) and every authored quality check exactly (`payer.claude_prose_fresh.py`: all SAME). The late edits do not change this topic's contract.

### Row-count reconciliation

| Years | Bronze (decoded) | Summary rows | `all` rows (5b) | PeachCare (5a) | Lack of oxygen (1) | Gold |
|---|---|---|---|---|---|---|
| each of 2002-2005 | 127,512 | 19,992 | 13,440 | 13,440 | 0 | 80,640 (160 x 84 x 6) |
| each of 2006-2015 | 127,512 | 19,992 | 13,440 | 0 | 0 | 94,080 (160 x 84 x 7) |
| each of 2016-2025 | 127,512 | 19,992 | 13,440 | 0 | 1,120 | 92,960 (160 x 83 x 7) |
| total | 3,060,288 | 479,808 | 322,560 | 53,760 | 11,200 | 2,192,960 |

Bronze per year is 161 geographies x 88 cause rows (84 + 4 `Selected Causes Total`) x 9 payer rows. Every filtered row is named on the manifest (`filtered_explicit_by_reason` sums to 867,328). **3b:** a lazy scan of every gold file gives 2,192,960 rows = manifest `total_gold` (was 2,580,480 = 24 x 107,520). No `read_loss`, `masked_values` or `reclassified` sections.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography | county_fips (NULL on Georgia) | MAPPED (`unmapped_geo: []`) |
| request `Times` | year | MAPPED (asserted on all 96 files) |
| Cause (OASIS Detailed) | cause | MAPPED |
| Payor | payer | MAPPED (All Payors now only as the denominator) |
| Emergency Room Visits | num_er_visits; All Payors' value as num_er_visits_all_payers | MAPPED |
| (derived) | pct_of_er_visits | DERIVED (our calculation, as decided) |
| Payer rates, significance flags, percents, deduplicated measures | not in gold | CORRECTLY EXCLUDED (unchanged) |
| tract_geoid | always NULL | Structural (asserted every year) |

**Contract prose fidelity.** No served sentence contradicts bronze or gold. Each figure that moved with the decisions was checked against executed output. PeachCare "has no rows" before 2006. `lack_of_oxygen_to_the_fetus` "has no rows from 2016", and sids "is 0 in every place from 2016 ... so its shares from 2016 are NULL" (traced below). "There is no payer total row". `null_meaning` gives 109,404 / 745,212. Usage: "peachcare has rows from 2006". The pinned statewide figures re-derive from bronze; for example 2006: Medicaid 774,819 and PeachCare 24,113 of 3,237,317 (below).

**Data Talk cut** (executed, 485 characters), ending "...never add the two. Some county-years reflect a hospital's payer coding." It still carries our calculation, the admission exclusion and where admitted visits are, visits not people, unknown in the denominator, the cause topic for rates, and the coding caveat. "Causes nest" falls after the cut, as it did before the decisions. PASS.

## Value-Level Spot Checks

Raw gzipped JSON, `rowHeaders` triple -> value at measure index 0 (`Emergency Room Visits`); `None` = 0. Logs: `er_visits_by_payer.claude_trace1.log`, `..._trace2.log` in the review scratch folder.

| # | Trace | Bronze | Expected | Gold | Verdict |
|---|---|---|---|---|---|
| 1 | Global max count and denominator (2025 Georgia, all causes) | `2025/er_2025_detailed_c01_payer` All Payors 4066803; Medicaid 884106; Medicare 821965; Private 1406529; Self-Pay 721098; Peachcare 789; All other 211499; Unknown 20817 | 7 rows over 4,066,803 | private_insurance 0.345856 / 1406529 / 4066803; medicaid 0.217396 / 884106; peachcare 0.000194 / 789; no `all` row | MATCH |
| 2 | 5a boundary (2005 Georgia, all causes) | `2005/..._c01_payer` All 3139824; Medicaid 873791; Medicare 401851; Private 919485; Self-Pay 751242; **Peachcare None**; All other 97812; Unknown 95643 | 6 rows, no peachcare | medicaid 0.278293 / 873791 / 3139824 ... unknown 0.030461 / 95643; no peachcare row | MATCH |
| 3 | First PeachCare year (2006 Georgia) | `2006/..._c01_payer` All 3237317; Medicaid 774819; Peachcare 24113; Self-Pay 835851; Private 1027525 | 7 rows; pins 24,113 and 835,851 | peachcare 0.007448 / 24113; self_pay 0.258193 / 835851; medicaid 0.239340 | MATCH |
| 4 | Decision 1 dropped (2016 Georgia, lack of oxygen) | `2016/..._c03_payer`: every payor None | no rows | (no rows) | MATCH |
| 5 | Kept zero series (2019 Georgia, SIDS) | `2019/..._c03_payer`: every payor None | 7 rows, 0 / 0, share NULL | 7 rows, 0 / 0, NULL | MATCH |
| 6 | Max share 1.0 (largest count at 1.0) | `2025/..._c02_payer` Calhoun / Sickle Cell Anemia: All 92, Medicaid 92, the rest None | medicaid 1.0 | (2025, 13037, sickle_cell_anemia, medicaid) 1.0 / 92 / 92 | MATCH |
| 7 | Coding block (decision 9 pin) | `2007/..._c01_payer` Cobb / All Causes: All 156158; Self-Pay 127621; Private 18460; Medicaid 5530; Medicare 2625; All other 1298; Unknown 573; Peachcare 51 | self_pay 127621/156158 = 0.817256 | self_pay 0.817256; private 0.118214; peachcare 0.000327 | MATCH |
| 8 | Ordinary, era 2002-2005 | `2003/..._c03_payer` Fulton / Asthma: All 7859; Medicaid 3343; Medicare 569; Private 1447; Self-Pay 2260; Peachcare None; All other 33; Unknown 207 | 3343/7859 = 0.425372 ... | medicaid 0.425372; medicare 0.072401; private 0.184120; self_pay 0.287568; other 0.004199; unknown 0.026339; no peachcare row | MATCH |

- **4c:** N/A (the year comes from the request). **4d:** aggregates from bronze; `counties_add_to_georgia` passes and County Summary = Georgia is checked every year; nothing is averaged. **4e:** N/A (one response set per year; 0 missing and 0 extra). **4f:** no suppression in this module (`neg_or_frac: 0`); `null` = 0 is traced in rows 2, 4 and 5.

## Validation Cross-Read

`_validation.json`: passed, 22 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql`, `grain_uniqueness` and `foreign_keys` pass. `schema_hash` `a8ebd5a61925c168b5f3e47e451a97139612f8ab1e76e01f87d7b9b709e88e2f` (was `f5277f56...`), version 1.0.0. The topic is unapproved, so there is no version bump for the removed `all` value.

- **5b §4b masking audit:** no masks or `strict=False`. The drops are proved 0 by `hosp.drop_rules` and recorded as filtered. PASS.
- **5c §15b coverage:** the checks moved to the denominator column as 5b says:
  - `no_total_row`;
  - `denominator_same_on_every_payer`;
  - `payers_add_up_to_all_payers`, with a payer count of 7, or 6 in 2002-2005;
  - `shares_add_up_to_one`;
  - `share_null_only_without_events`.

  The drops have `no_payer_rows_where_not_recordable`, `no_cause_rows_where_not_recordable` and a per-year `full_grid_every_year`. The cause hierarchy, the counties-to-Georgia check, `sids_zero_from_2016` and `covid_19_zero_before_2020` remain. The denominator = cause topic invariant is run-time (`none_mismatch: 0`) and verified here on the sibling's gold. PASS.
- **5d v1 parity:** `v1 baseline entry: None` -> N/A.
- **Serving:** executed `recommended_query`: `{"filters": {"cause": ["all"]}, "required_choices": [{"column": "payer", ..., "suggested_default": "medicaid"}]}`. See Judgment Call 1.

## Cross-Era Consistency

- **3c NULL sweep:** counts are never NULL. The share is NULL on 27.6%-38.9% of rows a year, falling smoothly as ER coverage of small causes grows, with no era-localized NULL column. `tract_geoid` is NULL in every row.
- **3d continuity (Georgia, all causes, every adjacent pair):** no ratio above 10x. The large moves are pinned and caveated:
  - PeachCare 0.05x in 2007 and 5.48x in 2008 (24,113 -> 1,314 -> about 7,200, inside the stated "660-8,564 a year after");
  - unknown 0.12x in 2012 and 2.12x in 2020;
  - self-pay 1.30x in 2007 and 0.80x in 2008 (the 2007 coding block);
  - other 1.53x in 2007;
  - every payer 0.70-0.84x in 2020 (COVID-19);
  - Medicaid 0.85x in 2024.

  The 2007 self-pay jump and 2008 fall is the one-year revert pattern. It is explained (93% / 90% from the 22 flagged counties) and pinned.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Every bronze measure accounted for |
| Era routing | N/A | One response layout 2002-2025 |
| Filter logic logged and justified | PASS | Four reasons on the manifest, each counted and proved |
| Normalization map completeness | PASS | 8 payer and 84 cause labels; an unknown label stops the run |
| `strict=False` casts | PASS | None |
| Dedup keys and tie-break | PASS | A documented no-op behind the collision guard |
| Year extraction | PASS | From the request, asserted |
| §4b masks (5b) | PASS | None |

## NEEDS_JUDGMENT

### Judgment Call 1: With no payer total, the Data Explorer charts one payer at a time and default queries pin Medicaid
- **Severity if confirmed**: LOW
- **Suspicion**: Decision 5b removed the flat 100% line, as intended. It also means:
  - **Data Explorer:** `payer` is now a `RequiredEnumControl` ("must pick exactly one value", `web/src/lib/dashboard/deriveControls.ts`). The payer mix, the seven payers together and this topic's headline use, has no chart. Before 5b, the sentinel toggle broke them out as series.
  - **MCP and Data Talk:** `recommended_query` makes payer a must-pick with `suggested_default: "medicaid"`. Data Talk's executor pins it unless the planner filters or groups by payer.
- **Evidence available**: the executed `recommended_query` above and the control rule quoted. The decision text names only the "asks for a payer" effect.
- **Why uncertain**: this follows from Shane's decision. The data are right, and whether the effect is acceptable is a product call. The planner's grouping behavior was not tested live.
- **Location**: serving layer (`deriveControls.ts`, `planning.recommended_query`); no transform change.
- **If confirmed, suggested fix**: (a) Accept: one payer over time or across counties still charts, and Data Talk can group by payer. (b) Before serving, add a platform rule (for example a contract flag for a no-total column whose key metric partitions to 1) so the Explorer can offer it as a breakdown. It would cover all three payer share topics. Recommended: (a), with (b) logged beside the other Data Explorer items.

## Notes

- `schema_hash` `a8ebd5a61925c168b5f3e47e451a97139612f8ab1e76e01f87d7b9b709e88e2f`. Validation 22 / 0 / 0.
- Freshness: transform 03:26:17Z <= manifest 03:38:48Z <= validation 03:38:49Z (FRESH). `read_loss` 0. `_hospital.py` (04:00Z) is newer, but it does not change this contract (verified).
- Nits, not fixes:
  - The transform docstring's decision 11 still says "(all payer rows, ``all`` included)".
  - The quality-check descriptions cite internal decision numbers ("decision 5b", "decision 1's rule") in served contract text.
  - `usage` says "the seven payers" (2002-2005 have six).
  - The bronze structure doc's Gold Schema Classification (`dtt_er`, the Payor row) still says payer goes to gold "with an `all` total", which 5b supersedes. Refresh it at the next `/bronze-data-structure` run.
- Carried, not re-raised: the clustering of visits within people (binomial tests too confident) is a tracked platform item in Shane's 2026-10-29 decision list.
- Scripts (scratch): `data/_scratch/health/decisions/reviews/payer.claude_verify.py`, `payer.claude_trace.py`, `payer.claude_prose_fresh.py`.
- Risk hypotheses:
  1. Asian/PI: N/A.
  2. Rename typo: none.
  3. Sentinel year: N/A.
  4. Derived aggregation: N/A (from bronze, exact).
  5. Dedup: N/A.
  6. Mutual exclusivity: the partition is exact, with no rollup.
  7. Semantic mapping: all 92 entries are correct.
