# Data Review: births_by_payer

**Date**: 2026-10-30
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Decisions 5a and 5b and the helper pass landed exactly as stated, and nothing else moved. An independent re-decode of the 26 payer responses (raw `rowHeaders` and the first copy of the row-major `values`, without the project decoder) rebuilds all 15,200 gold rows with the new rules: 0 missing, 0 extra, and 0 mismatches on count, all-payer count or share. The same decode with the old rules (the `all` row kept, every payer in every year), written with `export_to_parquet`, is **byte-identical to all 36 files in `gold_sha_before.txt`**. So the only change is the 2,880 `all` rows and the 4,960 Medicare and PeachCare rows dropped, every one of them 0 in bronze. `num_births_all_payers` equals the `births` gold on all 2,880 place-years. There are no required fixes. One LOW judgment call is the family-wide serving effect of 5b, already raised on the hospital payer topics. v1 parity: N/A (health domain, no baseline).

## Manifest Verification

| Column | Map entries | Bronze values seen | Unmapped | Gold values | Status |
|---|---|---|---|---|---|
| payer | 8 (`All Payors` -> `all` is mapped, then dropped by 5b) | 8 (the structure doc lists the same 8, plus `Selected Payors Total`, a summary row) | 0 | 7 = contract enum (7) | PASS |

**2b, every entry** (OASIS `payor.json` labels against DefBirth.html "Payor"):

| Bronze | Gold | Correct? |
|---|---|---|
| All Payors | all (denominator only; row dropped) | yes |
| Medicaid payors | medicaid | yes |
| Medicare payors | medicare | yes |
| Private Insurance | private_insurance | yes |
| Self-Pay payors | self_pay | yes |
| Peachcare payors | peachcare | yes |
| All other payors | other | yes |
| Unknown payors | unknown | yes |

**2c.** `gold_values_produced` = {medicaid, medicare, other, peachcare, private_insurance, self_pay, unknown}. That is the contract `enum`, with `has_total: false` and no `total_value`. **2d.** `unmapped_count` 0.

**2e Asian/PI:** N/A (no `demographic` column). **2f mutual exclusivity:** PASS. No rollup sits beside its parts, and the payers partition `num_births_all_payers` exactly (`payer_sum_ne_all: 0` on bronze, all 26 years x 161 geographies).

### Decisions 5a and 5b, and "nothing else moved"

Script: `data/_scratch/health/decisions/reviews/births_by_payer.claude_verify.py`. Output, verbatim (`births_by_payer.claude_verify.log`):

```
gold rows 15200 expected 15200
neg_or_frac: 0  payer_sum_ne_all: 0  selected_ne_all: 0  county_summary_ne_ga: 0  none_ne_all: 0
dropped_nonzero: 0  dropped_rows: 4960  all_rows: 2880
missing_in_gold: 0  extra_in_gold: 0  count_mismatch: 0  total_mismatch: 0  share_mismatch: 0  share_null_mismatch: 0
births_gold_place_years: 2880  births_gold_mismatch: 0
old reconstruction rows 23040
old-gold reconstruction: 36/36 files byte-identical to gold_sha_before (36 written); differing: []
Georgia medicare>0 years: {2013: 13, 2014: 4}  peachcare>0 years: {2013: 63, 2014: 33, 2016: 615}
```

- **5b:** gold has no `payer = 'all'` row (the `no_total_row` check passes, and the rebuild agrees). The 2,880 All Payors values (18 x 160) are now `num_births_all_payers` on every payer row (`total_mismatch: 0`).
- **5a:** Medicare has rows only in 2013 and 2014, and PeachCare only in 2013, 2014 and 2016. The 4,960 dropped rows (Medicare: 16 years x 160; PeachCare: 15 x 160) are each 0 in bronze, in every place.
- **Before vs now:** 23,040 - 2,880 - 4,960 = 15,200. The old-rule rebuild reproduces the pre-decision hashes byte for byte, so no retained value, row order, type or share changed. The helper pass is byte-identical too, as the run log says (`log_step1`: "births_by_payer: IDENTICAL (36 files)").
- **The contract diff against the pre-decision snapshot** (`hospital/before/births_by_payer.odcs.yaml`) is confined to the decisions:
  - enum `all` removed, and `has_total` true -> false;
  - Medicare and PeachCare `value_coverage` narrowed: PeachCare 2013-2016 with `missing_years: [2015]`;
  - `all_row_is_the_denominator` -> `no_total_row`;
  - the grid and partition checks are now per year, and the two "only in" checks are replaced by `no_payer_rows_where_not_recordable`;
  - the prose reworded to drop the `all` row.

### Row-count reconciliation

| Years | Bronze rows | Summary | All row (5b) | Not recorded (5a) | Era cut (<2008) | Gold | Note |
|---|---|---|---|---|---|---|---|
| 2000-2007, each | 1,449 | - | - | - | 1,449 | 0 | decision 7 |
| 2008-2012, 2015, 2017-2025, each | 1,449 | 169 | 160 | 320 | - | 800 | 160 x 5 |
| 2013, 2014, each | 1,449 | 169 | 160 | 0 | - | 1,120 | 160 x 7 |
| 2016 | 1,449 | 169 | 160 | 160 | - | 960 | 160 x 6 |
| **Total** | 37,674 | 3,042 | 2,880 | 4,960 | 11,592 | **15,200** | |

1,449 = 161 geographies x 9 labels. 169 summary rows = 160 `Selected Payors Total` + 9 `County Summary`. The manifest's `filtered_explicit_by_reason` matches each column above. **3b:** the parquet sums to 15,200 = `total_gold` (36 files, 18 years x 2 detail levels; no stale pre-2008 partitions).

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| Geography (county name; `Georgia`) | county_fips (NULL on the state row) | MAPPED |
| request `Times` | year | MAPPED (all 26 requests' `Times` equal the folder year) |
| Payor | payer | MAPPED (no `all` row, by 5b; the bronze doc's "with an `all` total" is superseded, see Notes) |
| Births | num_births; num_births_all_payers (the All Payors row) | MAPPED |
| Birth Rate | - | CORRECTLY EXCLUDED: invalid by payer (decision 6; 18,020 rates checked, manifest) |
| General Fertility Rate | - | CORRECTLY EXCLUDED: total rows only, in `births` |
| Other measures (birthweight, prenatal care, tobacco, ...) | - | CORRECTLY EXCLUDED: other families and topics |
| Race / Ethnicity / Age / SES | - | CORRECTLY EXCLUDED: one breakdown per request; payer is never crossed |
| (none) | tract_geoid | always NULL (health layout) |

No gold column is fabricated: the share is count / All Payors, recomputed exactly (`share_mismatch: 0`).

**Contract prose fidelity.** I checked `purpose`, `usage`, `limitations` and every column description against the bronze and the rebuild, and found no contradiction:
- 2000-2004 Medicaid 42.5%-52.0% (bronze: 56,171 / 132,286 = 0.4246; 72,048 / 138,561 = 0.5200);
- 2005-2006 all unknown (140,903 of 140,903; 148,403 of 148,403);
- 2007 75.5% unknown (113,837 / 150,804);
- Medicare 2013 (13) and 2014 (4); PeachCare 2013 (63), 2014 (33) and 2016 (615), "0 in every place in every other year" (`dropped_nonzero: 0`; Georgia is 0 in 2000-2007);
- unknown 23.5% (2008), 1.8% (2014), under 1% from 2015;
- "Counties add up to Georgia" holds: there is no mask, and the `counties_add_to_georgia` check passes.

What Data Talk reads of `limitations` (`_truncate_at_sentence`, 434 characters) states our calculation, births not mothers, unknown payer in the denominator, the 2008 start, the coding clause and the pointer to `births`.

## Value-Level Spot Checks

Raw bronze is quoted from `{year}/birth_{year}_payer.json.gz`, measure[0] = `Births`, first value copy; `None` is OASIS's zero. Script: `births_by_payer.claude_trace.py`, log `births_by_payer.claude_trace.log`.

### Extreme rows first

| Trace | Bronze (verbatim) | Gold | Verdict |
|---|---|---|---|
| Max `num_births`: Georgia 2015 medicaid | `('All Payors', 131333), ('Medicaid payors', 63034), ('Medicare payors', None), ... ('Peachcare payors', None), ('Unknown payors', 715)` | medicaid 63034 / 131333 = 0.479956. No medicare or peachcare row (2015) | MATCH |
| Max `num_births_all_payers`: Georgia 2008 | `('All Payors', 146464), ('Medicaid payors', 55053), ... ('Unknown payors', 34430)` | total 146464 on all 5 rows; unknown 0.235075 | MATCH |
| Min `num_births_all_payers`: Taliaferro (13265) 2025 | `('All Payors', 9), ('Medicaid payors', 5), ('Private Insurance', 1), ('Self-Pay payors', 3), ('All other payors', None), ('Unknown payors', None)` | medicaid 5/9 = 0.555556; other 0; unknown 0 | MATCH (`null` -> 0) |
| Max share 1.0: Terrell 2010 unknown | `('All Payors', 144), ('Medicaid payors', None), ..., ('Unknown payors', 144)` | unknown 144/144 = 1.0; four payers 0 | MATCH |
| Max county count: Fulton 2021 private | `('All Payors', 11541), ('Private Insurance', 6444), ...` | 6444 / 11541 = 0.558357 | MATCH |

### Ordinary traces, one per payer-set era

| Era | Trace | Bronze | Gold | Verdict |
|---|---|---|---|---|
| 5 payers (2025) | Georgia | `('All Payors', 125143), ('Medicaid payors', 49852), ('Private Insurance', 57371), ('Self-Pay payors', 10218), ('All other payors', 7533), ('Unknown payors', 169)` | 0.39836 / 0.458444 / 0.081651 / 0.060195 / 0.00135; pins `STATE_NEWEST` equal | MATCH |
| 7 payers (2013) | Chatham | `('All Payors', 3848), ('Medicaid payors', 2025), ('Medicare payors', None), ('Peachcare payors', None), ('All other payors', 471), ('Unknown payors', 31)` | medicare 0 and peachcare 0 rows kept (2013 is a recorded year) | MATCH |
| 6 payers (2016) | Gwinnett | `('All Payors', 11772), ('Peachcare payors', 23), ('Medicare payors', None), ...` | peachcare 23 / 11772 = 0.001954; no medicare row | MATCH |

### Coding-block examples (decision 9; prose figures)

- Sumter 2011: `('All Payors', 414), ('All other payors', 298)`, gold 0.719807 ("72.0% of 414").
- Toombs 2023: `('All Payors', 369), ('All other payors', 11)`, gold 0.02981 ("3.0% of 369").
- Dougherty 2008: `('All Payors', 1601), ('Unknown payors', 1567)`, gold 0.978763 ("97.9% of 1,601").
- Early 2008: `('All Payors', 175), ('Medicaid payors', 117)`, gold 0.668571 ("66.9% of 175").

My own re-run of the screen (per-county median over 2008-2025, more than 25 points, at least 100 births, or 25 for unknown) gives **198 county-payer-years, 129 county-years, 45 counties**, as the manifest says. Dropping the zero Medicare and PeachCare rows changed no median that could flag.

- **4c Sentinel year attribution:** N/A. The year comes from the request `Times`, which `decode_file` checks against the folder year. All 26 payer requests agree (executed: `[]` mismatches).
- **4d Aggregate rows:** N/A as a derivation. Georgia is OASIS's own row, and counties sum to it exactly (`county_summary_ne_ga: 0`, contract `counties_add_to_georgia` passes).
- **4e Dedup tie-break:** N/A (one response per year, no overlap).
- **4f Suppression:** none to trace. Births carry 0 coded cells (bronze doc Statistics: `Births | 37,674 | 13,664 | 0`), and `null` -> 0 is traced above (Taliaferro, Terrell).

## Validation Cross-Read

- `_validation.json`: passed. 22 pass, 0 fail, 0 warning, including `contract_parquet_schema` (36 files), `contract_quality_sql` (19), `grain_uniqueness`, and `foreign_keys` (159 county keys resolve; no tract keys).
- `schema_hash` `73cfc50c43bef88761953bfadde4e9e66b48b4aeca6d62ca7a177a545116f8bd` (before: `465691830b...`; the enum lost `all`). `version` stays 1.0.0 (unapproved, never served).
- **5b masking audit:** no `_null_*` helper and no `masked_values` section. Nothing is masked: counts are published whole, and no share is NULL (no zero denominators).
- **5c quality coverage:** PASS. The checks cover:
  - share = count / all payers; NULL exactly on a zero denominator; no total row;
  - the denominator the same on every payer row;
  - the payers add to it, with the right payer count per year, which with grain uniqueness and `no_payer_rows_where_not_recordable` pins each place's payer set;
  - the shares add to 1; count <= all payers; counties add to Georgia; tract NULL; year >= 2008;
  - the full per-year grid; every place has births; Georgia unknown under 1% from 2015.

  The cross-topic equality with `births` is a run-time check (it cannot be SQL on one object), and the rebuild confirms it.
- **5d v1 parity:** `v1 entry: None`, so N/A (no v1 baseline).
- **Serving (5b's effect):** executed `recommended_query(load_contract(...))`: `{"metric": "pct_of_births", "filters": {}, "required_choices": [{"column": "payer", "values": ["medicaid", "medicare", "private_insurance", "self_pay", "peachcare", "other", "unknown"], "suggested_default": "medicaid"}]}`. See Judgment Call 1.

## Cross-Era Consistency

- No overlap years. Era boundaries: 2007 (75.5% unknown) is cut, and 2008 starts at 23.5% unknown, falling to 0.54% by 2015. That fall is caveated: "from 2008 to 2014 every other payer's share rises partly because fewer births lack a payer".
- **3c NULL sweep:** no column is ~100% NULL in any year (no output).
- **3d continuity:** Georgia's births move at most 5.7% year to year. No payer count other than unknown moves by more than 1.5x or less than 0.67x a year. Unknown falls 0.61x, 0.60x, 0.41x, 0.31x, 0.48x, 0.66x and 0.61x across 2009-2019, as documented. Medicaid 44.9% (2023) -> 39.8% (2025) and private insurance 42.1% -> 45.8% match the pinned shift sentence.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | Only `Births` is projected; `decode_file` stops if it is missing |
| Era routing | PASS | One payer response per year; 2000-2007 decoded, checked, recorded as filtered |
| Filter logic logged and justified | PASS | Four reasons on the manifest; counts match the reconciliation table |
| Map completeness vs structure doc | PASS | 8 of 8 labels; any other label stops the run |
| `strict=False` casts | PASS | none in the transform or `_payer.py` |
| Dedup keys and tie-break | PASS | no-op; the collision guard runs first |
| Year extraction | PASS | from the request `Times`, checked |
| 5a/5b drop rules | PASS | `DropRule` proves each dropped row is 0 (`dropped_nonzero: 0` independently) |
| §4b masks | N/A | none |

## NEEDS_JUDGMENT

### Judgment Call 1: With no payer total, the Data Explorer charts one payer at a time and default queries pin Medicaid
- **Severity if confirmed**: LOW
- **Suspicion**: 5b removed the flat 100% line, as intended. It also means the headline use, the payer mix of a place, is no longer a default view:
  - `payer` is a required single-select in the Data Explorer (no total);
  - `recommended_query` sets `suggested_default: "medicaid"`, and Data Talk pins it unless the planner groups by payer.
- **Evidence available**: the executed `recommended_query` above. Its `values` list also offers medicare and peachcare for 2025, years where they have no rows. `value_coverage` records this, and the suggested default is still medicaid.
- **Why uncertain**: this follows directly from Shane's decision, and the data are correct. It is the same item already raised on `hospital_discharges_by_payer` and `er_visits_by_payer`. It is a product call, not a per-topic fix.
- **Location**: serving layer (`web/src/lib/dashboard/deriveControls.ts`, `src/mcp/planning.recommended_query`); no transform change.
- **If confirmed, suggested fix**: (a) Accept. A one-payer series over time or across counties is still useful, and Data Talk can group by payer. (b) Before serving, add a platform rule so a no-total column whose key metric partitions to 1 can be offered as a breakdown. It would apply to all three payer topics. Recommended: (a), with (b) logged as a platform follow-up.

## Notes

- Freshness: transform mtime 03:26:17Z <= manifest 04:18:36Z <= validation 04:18:36Z (FRESH). `read_loss` 0.
- Nits, not fixes (no data effect):
  - The transform docstring still says "the gold is 23,040 rows" (Memory paragraph; now 15,200).
  - Two served quality-check descriptions cite internal decision numbers: `no_total_row` "(decision 5b)" and `no_payer_rows_where_not_recordable` "(decision 1's rule)". A public reader cannot resolve them. This is the same nit as the hospital payer topics.
  - The bronze structure doc's Gold Schema Classification still says payer goes to gold "with an `all` total", which 5b supersedes. Refresh it at the next `/bronze-data-structure` run.
- Prior judgment calls resolved:
  - JC1 (2000-2007 served): the 2008 start.
  - JC2 (Medicare and PeachCare zeros): 5a.
  - JC3 (the `all` row's share of 1): 5b.
  - JC4 (small-county unknown floor): `SCREEN_MIN_UNKNOWN` 25. Baker, Calhoun, Clay, Echols, Quitman, Randolph and Towns are now named.
- The unscaled `pooled_rates` platform item does not apply here: the topic declares no `pooled_rates`, and its share pools as SUM(count) / SUM(all payers) from `metric_component`s.
- Scratch (not checked in): `data/_scratch/health/decisions/reviews/births_by_payer.claude_verify.py` (+ `.log`), `births_by_payer.claude_trace.py` (+ `.log`), and `births_by_payer.claude_oldgold/` (the old-rule rebuild).
- Risk hypotheses:
  1. Asian/PI conflation: N/A (no demographic).
  2. Column-rename typo: none (NULL sweep clean).
  3. Sentinel year attribution: N/A (request `Times`, checked).
  4. Derived aggregation: N/A (OASIS's own rows; counties sum exactly).
  5. Dedup tie-break: N/A (no overlaps).
  6. Mutual exclusivity: PASS (exact partition, no rollup).
  7. Semantic mapping: all 8 entries correct.
