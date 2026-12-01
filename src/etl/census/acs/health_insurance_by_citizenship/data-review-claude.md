# Data Review: health_insurance_by_citizenship

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS_JUDGMENT

## Summary

Gold is an exact reproduction of bronze. An independent re-derivation from the 20 raw JSON files, written without the transform's helpers, matches all 78,400 rows × 12 metric columns with 0 value mismatches and 0 NULL-pattern mismatches. Checked against a source outside the pipeline, the Census Bureau's own published subject table S2701 (2024, all counties and tracts), the key metric `uninsured_rate` matches on all 14,118 comparable cells within rounding. The derived `all`/`foreign_born` uninsured counts match S2701 exactly on all 5,910 county and tract rows. v1 parity: N/A, because census has no v1 baseline.

There are no required fixes. One MEDIUM judgment call: `uninsured_rate_moe` is derived with the Census ratio approximation. It tracks Census's published direct margin at the median (county 1.007×, tract 0.974×), but has a tail that is understated by up to about 40×. Some subset rows are served with narrower margins than their parent rows (details under NEEDS_JUDGMENT).

## Manifest Verification

**Preconditions:** FRESH (transform mtime 2026-09-23T22:10:12Z < manifest 22:12:14Z < validation 22:15:01Z). Validation `passed: true`. read_loss: 0 events. The section is omitted, so no loss occurred.

| Column | Entries | Bronze seen | Unmapped | Status |
|--------|---------|-------------|----------|--------|
| citizenship_status | 5 | 5 | 0 | PASS |

**Full map review.** Cell semantics were checked against the live Census API (`groups/B27020.json`, vintages 2020 and 2024, plus per-variable labels for 2021-2023):

| Bronze key (source cells) | Gold | Correct? |
|---|---|---|
| `001` (Total:) universe + leaf sums of 003/004/005/006, 009-012, 014-017 | `all` | YES. 001 = "Total:". Coverage cells = native + naturalized + noncitizen leaves. Derived all-uninsured matches S2701_C04_001E exactly (2024 GA: 1,329,511). |
| `002` (Native:) + 003/004/005/006 | `native` | YES. 003 = "Native:!!With health insurance coverage", 004 = "…!!With private health insurance", 005 = "…!!With public coverage", 006 = "Native:!!No health insurance coverage". |
| `007` (Foreign-born:) + 009-012 + 014-017 | `foreign_born` | YES. Derived fb-uninsured matches S2701_C04_032E exactly (2024 GA: 324,224). |
| `008` (Foreign-born:!!Naturalized:) + 009-012 | `naturalized` | YES. The shared `_nativity` spelling is intended; it overrides the structure doc's `naturalized_citizen`. |
| `013` (Foreign-born:!!Noncitizen:) + 014-017 | `noncitizen` | YES |

Within each leaf, the coverage-field order (insured=+1, private=+2, public=+3, uninsured=+4 from the group total) matches the API labels for all three leaves (`LEAF_CELLS`).

- **2a Completeness:** PASS. All 5 structure-doc values were seen. The only doc/gold spelling difference is `naturalized_citizen` → `naturalized`, which is intended.
- **2c Contract cross-check:** PASS. `gold_values_produced` {all, foreign_born, native, naturalized, noncitizen} = contract `enum`.
- **2d Unmapped:** 0.
- **2e Asian/PI conflation (Risk 1):** N/A. The table has no race axis and no `demographic` column (script: `SKIP: no demographic column`). Bronze grep: `NO_NHPI_LABEL_IN_BRONZE`.
- **2f Mutual exclusivity (Risk 6):** N/A for `demographic`. `citizenship_status` is an intended, documented hierarchy (all = native + foreign_born; foreign_born = naturalized + noncitizen). Both identities are enforced exactly by the contract checks `all_equals_native_plus_foreign_born` and `foreign_born_equals_naturalized_plus_noncitizen` (both pass). It is covered in `limitations` and the column description.

**Row-count reconciliation:**

| Year | Bronze rows | Explicit filter (SDU 00003 + 99999) | Gold rows | Expected (bronze − 2) × 5 |
|---|---|---|---|---|
| 2020-2024 (each) | 3,138 (1 + 159 + 182 + 2,796) | 2 | 15,680 | 15,680 ✓ |
| Total | 15,690 | 10 | 78,400 | 78,400 ✓ |

- **3b:** the parquet row count, 78,400, equals manifest `total_gold`.
- The expansion factor is a constant 4.9968 across all years, which is consistent.
- The 5-year district gap equals exactly the two dropped SDUs' published values every year. For example, 2024: state − Σdistricts universe = 13,478, and Fort Stewart 6,079 + Remainder 7,399 = 13,478. The uninsured gap of 791 equals the dropped 791. The gap is 0.125-0.156% of the state, which matches the check description's "about 0.14 percent".
- SDU→district map: all 180 mapped names agree with the bronze `NAME`. The four prefix differences are legitimate: Savannah-Chatham, City Schools of Decatur, Griffin-Spalding, Thomaston-Upson.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| filename vintage | year | MAPPED (end year; verified by re-derivation) |
| state+county | county_fips | MAPPED |
| school district (unified) | district_code | MAPPED (SDU→standard district; 00003/99999 dropped + documented) |
| state+county+tract | tract_geoid | MAPPED |
| cell position (citizenship) | citizenship_status | MAPPED |
| B27020_001/002/007/008/013 E/M | num_insurance_universe / _moe | MAPPED (published on every row) |
| B27020_006/012/017 E/M (+ derived all/fb) | num_uninsured / _moe | MAPPED (the guidance name replaces the doc's `uninsured_count`) |
| B27020_003/009/014 E/M (+ derived) | num_insured / _moe | MAPPED |
| B27020_004/010/015 E/M (+ derived) | num_private_coverage / _moe | MAPPED |
| B27020_005/011/016 E/M (+ derived) | num_public_coverage / _moe | MAPPED |
| derived | uninsured_rate / _moe | MAPPED (key metric) |
| NAME | — | CORRECTLY EXCLUDED (dimension attribute) |
| state (alone) | — | CORRECTLY EXCLUDED (constant 13) |

All 34 pinned cells are consumed (`assert _CELLS_USED == set(B27020_CELLS)`), and `require_columns` hard-fails on drift. No gold column is fabricated.

**Contract prose fidelity:** no contradictions with the structure doc. Checked:
- year range 2020-2024;
- no suppression or sentinels (bronze scan: min value 0, 0 negatives, 0 non-numeric across all 20 files);
- proportion scale;
- the universe definition (civilian noninstitutionalized);
- the "10,746,448 vs 10,940,407 in population_by_race for 2024" claim (verified: population_by_race 2024 state `all` = 10,940,407);
- the private/public overlap;
- the not_in_gold claims.

The `num_insurance_universe_moe` null_meaning ("controlled estimate … -555555555") is phrased as a hypothetical and says every margin is present 2020-2024, so it does not contradict the doc's "001M is a real MOE".

## Value-Level Spot Checks

**4a Extreme rows (global max/min of every metric):**

| Trace | Bronze (quoted) | Expected → Gold | Verdict |
|---|---|---|---|
| Max universe/insured/private/public: state 2024 `all` | `acs5_2024_states_b1.json` Georgia: 001E=10746448 001M=2162; 003E=8526727, 009E=519631, 014E=370579; 004E=6344461, 010E=423264, 015E=320934; 005E=3293518, 011E=152890, 016E=64011 | universe 10,746,448 ±2162; insured 9,416,937; private 7,088,659; public 3,510,419 → gold identical | MATCH |
| Max uninsured: state 2021 `all` | `acs5_2021_states_b1.json`: 006E=1066721 (M 15365), 012E=65538 (M 3026), 017E=238768 (M 7315) | 1,371,027; MOE √(15365²+3026²+7315²)=17,284.36 → gold 1371027 / 17284.360734 | MATCH |
| Max universe MOE: state 2024 `foreign_born` | 007M=12823 | 12823 → gold 12823 | MATCH |
| Rate max = 1.0 (+ MOE mask): tract 13001950100 2020 `noncitizen` | Tract 9501 Appling: 013E=43 013M=99; 017E=43 017M=99 | rate 43/43 = 1.0. Equal margins → addition fallback √(99²+99²)/43 = 3.26 > 1 → NULL. Gold 1.0 / null | MATCH (mask recorded) |
| Rate min = 0.0: same tract `naturalized` | 008E=147 008M=120; 012E=0 012M=14 | 0/147 = 0.0; MOE 14/147 = 0.0952 → gold 0.0 / 0.095238 | MATCH |
| Zero-rule derived margin: same tract `foreign_born` | 012E=0 M=14; 017E=43 M=99; 010E=7 M=13, 015E=0 M=14 | uninsured 43, MOE √(99²+14²)=99.985; private 7, MOE √(13²+14²)=19.105 → gold 43/99.984999, 7/19.104973 | MATCH |
| Rate-MOE max = 1.0 (unmasked boundary): tract 13003960300 2020 `naturalized` | Tract 9603 Atkinson: 008E=14 M=19; 012E=0 M=14 | subtraction √(14²−0)/14 = 1.0 (not > 1, served) → gold 1.0 | MATCH |
| Rate-MOE min: tract 13057090507 2022 `native` | Tract 905.07 Cherokee: 002E=2886 M=1353; 006E=98 M=46 | √(46² − 0.03396²·1353²)/2886 = 0.000787 → gold 0.000787 | MATCH to formula (but see Judgment Call 1: S2701 publishes 3.4 ± **2.4** pp for this cell) |
| Count-MOE min 1.0: tract 13015960403 2022 `naturalized` | Tract 9604.03 Bartow: 012E=4 012M=1 | 1.0 → gold 1.0 | MATCH (published) |
| Universe-MOE min 1: district 723 (Schley, SDU 04470) 2020 `all` | 001E=5215 001M=1 | 5215 ±1 → gold 5215 / 1 | MATCH |
| Zero universe → NULL rate: tract 13057090507 2022 `noncitizen` | 013E=0 013M=14 | rate NULL, MOE NULL → gold null/null | MATCH |

**4b Ordinary traces (single era, one per level):**
- **County, Appling 13001 2024.** Bronze: 002E=17165 006E=2520 006M=419; 013E=664 013M=171 017E=470 017M=193; 004E=8636 010E=143 015E=194. Gold: native rate 2520/17165 = 0.14681; noncitizen 470/664 = 0.707831 with MOE √(193² − 0.708²·171²)/664 = 0.226398; all-private 8,973; fb-public 172+23 = 195, MOE √(99²+36²) = 105.342. All MATCH. The S2701 cross-check agrees: all uninsured 3,053 and fb uninsured 533 / 53.9% equal gold 3053 / 533 / 0.538928.
- **District, Fulton 660 (SDU 02280) 2023.** Bronze: 006E=36962; 012E=3577 M=739; 017E=12489 M=1330 (derived); 001E=606564 M=224. Gold: fb uninsured 3,577+12,489 = 16,066; all rate 53,028/606,564 = 0.087424. MATCH.
- **District, Schley 723 2020.** Bronze: 012E=0 M=20, 017E=0 M=20. Zero rule gives fb uninsured MOE = max(20,20) = 20.0, which equals the gold value. fb insured 19+32 = 51 with MOE √(23²+30²) = 37.802. MATCH.
- **State 2024.** Matches every structure-doc statistic: rates native 10.5%, naturalized 11.5%, noncitizen 40.9%, fb 26.7%.
- **Full-table re-derivation:** 78,400 rows × 12 metrics, 0 mismatches. Independently recomputed masked-MOE counts per year are 712/815/821/855/804, which equal the manifest (e.g. 2024: 35+37+732 = 804).

**External cross-check (Census S2701, published by the Bureau, not in the pipeline):**
- 2024 `uninsured_rate` vs S2701_C05_{001,031,032,033,034}E: counties 789 compared, tracts 13,329 compared. 0 differ beyond rounding (> 0.0006) and 0 NULL-pattern mismatches.
- 2024 derived `all`/`foreign_born` `num_uninsured` vs S2701_C04_001E/032E: 318 county rows + 5,592 tract rows, 0 mismatches.
- State 2020 (1,345,294) and 2022 (1,361,380) also match.
- Derived count MOEs (moe_sum) vs published: median 1.0×, p05-p95 of 0.86-1.22×. The sqrt-sum-of-squares approximation performs as expected.

- **4c Sentinel year-attribution (Risk 3):** N/A. The only year literals in transform.py are docstring prose and the source URL. `year` comes from the filename regex, and the re-derivation confirms it.
- **4d Aggregate reconciliation (Risk 4):**
  - Bronze-published geographies are not derived by summing, so this is a feasibility screen.
  - `county_rows_sum_to_state` and `tract_rows_sum_to_state` pass exactly on all 5 counts.
  - `district_rows_nest_within_state` passes, and the gap equals the dropped SDUs exactly (see above).
  - The within-row derivations (`all`/`foreign_born` = leaf sums) are exact integer sums, confirmed by the hierarchy checks and S2701.
  - No `.mean()` on percentages anywhere. PASS.
- **4e Dedup tie-break (Risk 5):** N/A. One file per (vintage, level), and `assert_no_natural_key_collisions` proves one row per key.
- **4f Suppression semantics:** N/A. There are zero sentinels or annotations in any bronze file (min 0, no negatives). The `null_sentinels` gate is defensive, with 0 events.

## Validation Cross-Read

- `_validation.json`: 26 pass / 0 fail / 0 warning. `contract_parquet_schema`, `contract_quality_sql` (31/31), `grain_uniqueness`, and `foreign_keys` pass: districts 180, counties 159, tracts 2,796 keys resolve. There are no null-rate-spike or tidy warnings to explain.
- schema_hash: `0fc2742c28bfe563f10c55357e67e778b23482dd0f9938d041788b6d67850ca5`.
- **§4b masking audit:**
  - `_acs.null_moe_over_one` on `uninsured_rate_moe` is recorded in manifest `masked_values`: 15 entries, 712/815/821/855/804 per year, verified by independent recomputation. It is documented in the column description and `null_meaning`. The range guard is `uninsured_rate_moe_within_unit_interval` plus `uninsured_rate_moe_reconciles_with_components`, which allows NULL only where the recomputed value is > 1.
  - `_acs.null_sentinels` produced 0 events, which the contract documents.
  - PASS.
- **§15b coverage judgment:** PASS, and the coverage is comprehensive:
  - both hierarchy identities on all 5 counts;
  - the insured + uninsured partition;
  - the subset bound (private, public ≤ insured) and the overlap bound (insured ≤ private + public). There is correctly no partition check here, per the guidance;
  - five rows per geography;
  - rate reconciliation, and co-null in both directions;
  - margin reconciliation with the mask exemption;
  - geographic additivity (county and tract) and district nesting.

  One optional, non-required gap: no check re-verifies the derived `all`/`foreign_born` count margins (moe_sum under the zero rule) at rest. The re-derivation shows they are correct today.
- **v1 parity** (script output verbatim):
  ```
  DIFFERS from v1
    v1:  None
    now: b13ddd13e57a2b06da12c1bf0e7a2a6f15a729883a2355b230f190b8df3d69c3
  ```
  v1 is `None`, meaning this is **N/A — no v1 baseline** (census postdates the v1 baseline). It is not an unexplained difference.

## Cross-Era Consistency

- Single era (pinned cell ids 2020-2024). The live API confirms the ids are identical and that only labels drift.
- No overlap years to dedup. ACS 5-year vintages overlap in sample by design, and the contract says never to difference them.
- **3c cross-year NULL sweep:** no FLAG and no INVESTIGATE lines. No column is era-NULL.
- **3d YoY continuity (state, all 5 statuses × 5 counts):** max adjacent-year factor 1.123 (noncitizen public coverage 2023→2024). No >10× jumps and no one-year level shifts that revert.
  - State `all` uninsured rate: 0.1303 → 0.1313 → 0.1293 → 0.1260 → 0.1237.
  - noncitizen: 0.4214 → 0.4171 → 0.4096 → 0.4156 → 0.4090.
  - Level-mean rates are stable (county 0.261→0.248; tract 0.194→0.189).

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `require_columns` hard-fails, and the import-time assert proves all 17 cells are consumed. |
| Era routing | N/A | Single era. Second-batch files hard-fail. |
| Filter logic | PASS | Only the 2 Census-only SDUs are dropped. They are logged and recorded (`filtered_explicit_by_reason`), documented in `limitations`, and the cap is 5. |
| Normalization map completeness | PASS | 5/5 statuses. Design asserts tie `ROW_DESIGN` to `_nativity.CITIZENSHIP_STATUS_VALUES`. |
| `strict=False` casts | PASS | None. Metric casts are `strict=True`, and bronze is all-numeric. |
| Dedup keys + tie-break | PASS | Moot. The collision guard proves uniqueness. |
| Year extraction | PASS | Filename vintage = end year, confirmed by re-derivation. |
| §4b masks (Step 5b) | PASS | Recorded, documented, range-guarded. |
| Derived rate-MOE fidelity | MEDIUM (judgment) | See Judgment Call 1. |

## NEEDS_JUDGMENT

### Judgment Call 1: derived `uninsured_rate_moe` has a tail far narrower (and occasionally far wider) than the Census's published direct margin, including subset rows narrower than their parent rows
- **Severity if confirmed**: MEDIUM
- **Suspicion**: The Census ratio approximation `√(MOE_num² − p²·MOE_den²)/den` is applied exactly as the domain prescribes (`_acs.moe_ratio`). It collapses toward 0 whenever `p·MOE_den ≈ MOE_num`, and it only falls back when the radicand is ≤ 0. For a minority of cells it serves a falsely precise margin. Data Talk and MCP ground on this column as "the 90 percent margin of error for uninsured_rate".
- **Evidence available**: gold compared with S2701_C05 published direct (replicate-weight) MOEs for the same five groups.
  - 2024 aggregate: the median gold/published ratio is 1.007 (county) and 0.974 (tract). But in tracts, 15 rows are more than 5× too narrow and 1,437 are 2-5× too narrow, while 17 are more than 5× too wide. Counties: 9 rows are 2-5× too narrow; 7 are more than 2× too wide.
  - Tract 13089023114 2024 `noncitizen`: gold 0.4853 ± **0.0084**; published 48.5 ± **33.3** pp (bronze-derived 198 ± 101 / 408 ± 208).
  - Tract 13135050306 2024 `all`: gold 0.3850 ± **0.0053**; published 38.5 ± **10.6** pp. In the same geography, its own `native` row is ± 0.043 and `foreign_born` is ± 0.096, so the parent is narrower than both children.
  - Tract 13089021813 2022 `noncitizen`: gold 0.8390 ± **0.0064** (bronze 017E=323 M=146, 013E=385 M=174); published 83.9 ± **20.9** pp. Its superset row `foreign_born` is 0.6912 ± 0.177.
  - Tract 13057090507 2022 `native`: gold 0.03396 ± **0.00079** (bronze 006E=98 M=46, 002E=2886 M=1353); published 3.4 ± **2.4** pp.
  - Floyd County (13115) 2024 `noncitizen`: gold 0.5309 ± **0.0464**; published 53.1 ± **11.7** pp.
  - **p = 1 derived-row variant** (topic-specific). On `foreign_born` rows where every member is uninsured, the zero-rule `moe_sum` makes the numerator margin exceed the published universe margin by only the zero cell's term. That turns the degenerate p = 1 case, which the helper routes to the fallback when margins are equal, into a tiny positive radicand. 20 served `foreign_born` rows have rate 1.0 with MOE < 0.1. Examples:
    - Tract 13121003900 2022: bronze 007E=45 M=43; 012E=37 M=41; 017E=8 M=13. Derived uninsured MOE is 43.0116 against universe 43, so gold serves 1.0 ± **0.0222**. Published S2701 is 100.0 ± **53.4**, and the leaf rows here are NULL (masked > 1).
    - Tract 13021013101 2023: the same 618 ± 338 noncitizens (naturalized 0 ± 20). The `noncitizen` row serves ± **0.773** (fallback), but the `foreign_born` row serves ± **0.032**. Published is ± 7.4 pp for both.
- **Why uncertain**: The transform faithfully implements the Census-documented formula and the domain convention (`src/etl/census/CLAUDE.md`, shared with approved topics such as `poverty`). The derived rate itself is exact: 0 mismatches vs S2701. The count MOEs agree closely. The median margin agrees. Any remedy is either a domain-wide helper change or a new bronze source, and both are Shane's design calls, not a topic-local bug.
- **Location**: `transform.py::_add_rate` → `src/etl/census/acs/_acs.py::moe_ratio`; contract `uninsured_rate_moe` description + `limitations`.
- **If confirmed, suggested fix** (recommendation first):
  - **(A)** Pull S2701 `C05_{001,031,032,033,034}` E/M as a second bronze batch and serve the Census's published direct margin as `uninsured_rate_moe`. Keep the derived rate, which already equals S2701's. This removes the approximation entirely for this topic.
  - **(B)** If staying derived: add a `limitations` sentence stating that the rate margin is a Census approximation that can be much narrower (or wider) than the Census's published margin in small tract/group cells, especially where the group-total margin is large. Also open a domain-level decision on `moe_ratio`, for example treating `num == den` as the fallback case regardless of float margins, which fixes the p = 1 derived-row variant. Such a change would alter every census topic's rate margins.
  - **(C)** At minimum: the caveat in (B).

## Notes

- schema_hash `0fc2742c28bfe563f10c55357e67e778b23482dd0f9938d041788b6d67850ca5`; validation 26/0/0; 31/31 contract quality checks pass; 78,400 gold rows (15,680 per year × 5).
- The intended choices from Shane's 2026-09-23 guidance were verified as implemented and are not treated as defects:
  - the `num_*` column names;
  - the shared `naturalized` spelling;
  - derived `all`/`foreign_born` coverage counts via `moe_sum`;
  - no private + public partition. Only the bound check `insured_covered_by_private_or_public` is authored, and it passes on every row.
- Doc nit (no action needed for gold): the structure doc and transform docstring say the only label drift is "Foreign Born"/"Foreign-born". The live API shows 2020-2022 also spell "Native Born:" where 2023-2024 use "Native:". The cell ids are unchanged.
- The prose phrase "a zero universe - a true absence" (for NULL rates) is a domain-wide convention shared with `poverty`, `poverty_by_nativity`, and `english_ability_by_nativity`. A zero ACS estimate carries a margin (e.g. 0 ± 14), so "estimated zero" would be more precise. This is not flagged topic-locally.
- Review artifacts (re-derivation and S2701 comparison scripts) live in the session scratchpad only. No project files other than this report were modified.
