# Data Review: salaries_and_benefits

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every published row and metric. The smaller 2025 entity set is present in the source itself.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, prioritizing school year 2024-25
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 15 CSV checksums match the bronze structure inventory; the transform predates the manifest, and validation followed the manifest.
- Limitation: This local audit does not independently verify the publisher's financial definitions or the live online source.

## Files Reviewed

- Transform: src/etl/education/gosa/salaries_and_benefits/transform.py
- Contract: contracts/education/salaries_and_benefits.odcs.yaml
- Bronze files: all 15 CSVs under data/bronze/education/gosa/salaries_and_benefits/, 2011-2025; all were directly reconciled.
- Gold files: all 30 district/state Parquet files under data/gold/education/salaries_and_benefits/, 2011-2025.
- Manifest: data/gold/education/salaries_and_benefits/_transform_manifest.json
- Validation report: data/gold/education/salaries_and_benefits/_validation.json
- Supporting docs: bronze-data-structure.md, docs/codex-review-contract.md, docs/contract-creation.md, education ETL and data-cleaning standards. The sibling 2025 finance bronze file was used only to check the stated coverage change. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all 30 files have the 11 properties in exact contract order and matching types: Int32 year, string keys/category, seven Float64 metrics.
- Column roles and grain: PASS — year, two education geography FKs, staff category, and seven metrics; four primary-key positions describe the natural grain. State rows have NULL district/school codes; district rows have NULL school code.
- Metric units and derived quality checks: PASS — three currency metrics and four decimal ratios; 14 SQL checks include nonnegative ratios, component reconciliation, category completeness, metric nonnullness, and school-code nulling. salaries_and_benefits is the sole key metric.
- Categorical enums: PASS — the three staff-category values equal the transform map, manifest, and actual gold values.
- Detail levels and layout metadata: PASS — districts/states, districts default, year partition, and education/salaries_and_benefits/year={year}/{detail}.parquet match disk. Contract coverage is 2011-2025 without gaps.
- Foreign-key descriptors: PASS — district code joins districts; school code declares the composite (district_code, school_code) schools key, though all fact school codes are NULL.
- Schema hash/version consistency: PASS — recomputing the emitter hash from contract properties and grain gives ffaac60d83b2d20322b3c674737f23db80fbe61eabbf8d3c1b9d39848a5a7629, matching the contract. Version 1.1.0 retains the same schema shape.

## Validator Verification

- _validation.json fresh + passing: PASS — manifest generated 2026-10-25T14:16:19Z; validation ran 2026-10-25T14:17:38Z with 22 passes, zero failures, zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks passed; 254 distinct district keys resolve and the school FK has no populated keys.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS for current data — total/components, subset-base ratio ordering, three categories per entity, all-metric nonnullness, and school-code nullness are checked. A future-year state-row guard weakness is recorded below.

## Manifest Verification

- Files processed coverage: PASS — exactly one record for each current CSV; 2025 is era 2 with 16 columns and 612 rows. No read-loss event exists.
- Categorical and recode coverage: PASS — the three staff labels and era 2 District, State, DOE OTHER exhaust observed values; all map correctly with unmapped_count 0. The 2025 source contains only District and State.
- Row-count reconciliation: PASS — 9,924 bronze and 9,924 gold, no filtered rows, expansion factor 1 each year. Independent key comparison found zero missing, extra, or duplicate gold keys.
- Metric stats sanity: PASS — all seven metrics have zero NULLs every year; 69,468 direct numeric source-to-gold comparisons found zero mismatches. Source-published 2021 ratios above 1 and rare signed currency values retain their documented units.

## Row and Join Accounting

| Year | Bronze | District gold | State gold |
| --- | ---: | ---: | ---: |
| 2011 | 618 | 615 | 3 |
| 2012 | 627 | 624 | 3 |
| 2013 | 636 | 633 | 3 |
| 2014 | 630 | 627 | 3 |
| 2015 | 627 | 624 | 3 |
| 2016 | 651 | 648 | 3 |
| 2017 | 657 | 654 | 3 |
| 2018 | 657 | 654 | 3 |
| 2019 | 672 | 669 | 3 |
| 2020 | 678 | 675 | 3 |
| 2021 | 678 | 675 | 3 |
| 2022 | 711 | 708 | 3 |
| 2023 | 723 | 720 | 3 |
| 2024 | 747 | 744 | 3 |
| **2025** | **612** | **609** | **3** |

- Bronze file/year disposition: PASS — all 15 CSVs processed. The 2025 file has 609 district rows (203 codes × 3 categories) and 3 state rows. It has no RESA row and 29 fewer charter codes than 2024; the sibling finance bronze file has exactly the same 203 district-detail codes. The 135-row decrease is 16 RESAs plus 29 charters, each with three categories.
- Filter accounting: N/A — no row filter. The absent 2025 charter and RESA rows do not exist in the 2025 source; no row was carried forward.
- Join accounting: N/A — no transform merge or lookup. The downstream dimension FK check passed.
- Deduplication accounting: PASS — zero duplicate source grain groups in every year before dedup and zero duplicate gold natural keys. Dedup removed zero rows.
- Aggregation/unpivot accounting: N/A — source already has one row per entity and category. Published state rows pass through; no source rows collapse. Independently, the 2025 state category totals equal sums over the 180 standard district rows within $0.08 source rounding; charters are outside that source rollup.

## Reconciliation Checks

- Artifact freshness: PASS — every current CSV SHA-256 matches the structure report; transform mtime 14:14:38Z precedes manifest 14:16:19Z and validation 14:17:38Z.
- Contract freshness: PASS — transform, emitted contract, manifest, and Parquet schemas agree; no _metadata.json dependency.
- Year coverage: PASS — every LONG_SCHOOL_YEAR ends in its filename year; 2025 contains only 2024-25. Every year has district and state gold files.
- Row preservation: PASS — all 9,924 source keys and rows match gold; no extra, missing, or duplicate key, and no metric NULL introduced by casting.
- Column coverage: PASS — school year and district code supply keys; CATEGORY supplies staff category; all seven numeric fields map to gold. Name, report name, institution sentinel, and grades-served fields are metadata/constant. Era 2 detail decides the output file.
- Recode accuracy: PASS — all explicit maps match source distincts; ALL -> NULL only on state rows, 2023-24 DOE OTHER rows remain RESAs at district detail, and era-specific percentage headers divide by 100.
- Asian-family demographic recodes (§5b): N/A — no demographic axis.
- Demographic mutual exclusivity (§5a): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic axis.
- Fact-table column order (§1): PASS — year, district code, school code, staff category, seven metrics.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, name, grades-served, or crosswalk ID in gold.
- Canonical column vocabulary (§16): PASS — no noncanonical metric/category name; grade, subject, test, and proficiency fields do not apply.
- Shared categorical utilities (§10a): N/A — no grade_level or subject column.
- Tidy long format (§9): PASS — staff categories occupy rows.
- FK keys present in dimension tables (§13): PASS — all 254 district keys resolve; school code is always NULL.
- Contract-driven API semantics: PASS — staff_category is the filterable categorical, and FK join declarations and Parquet grain agree.
- Standards compliance: PASS — string IDs, Int32 year, Float64 currency/ratios, geographic nulling, published zeros, and signed currency values are preserved; source metrics contain no suppression marker.

## Spot Checks

### Check 1 — 2025 leading-dot decimal

- Bronze: salaries_and_benefits_2025.csv row 2, district 601, General Administration: salaries 204384.9, benefits 203032.55, total 407417.45, REV__GF/TITLE/LOTTERY .86.
- Transform path: transform_file() era 2, lines 365-437; category mapping, numeric cast, and /100.
- Gold: year=2025/districts.parquet, 601/general_administration: same dollars and pct_revenue_gf_title_lottery 0.0086.
- Result: MATCH — row preserved and leading-dot percentage parsed.

### Check 2 — 2025 state row

- Bronze: 2025 CSV row 613, ALL/Teachers and Paraprofessionals: salaries 8841707273.6, benefits 5278221143.2, total 14119928416.8, EXP__GF/TITLE/LOTTERY 52.97.
- Transform path: State mapping at lines 321-345; ALL -> NULL at lines 425-434; no rollup computation.
- Gold: year=2025/states.parquet, NULL district, teachers_and_paraprofessionals: same dollars and pct_expense_gf_title_lottery 0.5297.
- Result: MATCH — published state row preserved rather than recomputed.

### Check 3 — zero and discontinued charter

- Bronze: 2025 charter 7830632/General Administration has salaries, benefits, and total all 0. The 2024 CSV has charter 7820121 in rows 530-532, but the 2025 CSV has none.
- Transform path: numeric casts at lines 262-275 and 425-437; file iteration at lines 449-460; no carry-forward fill.
- Gold: 2025 district file retains the 7830632 zero row and has no 7820121; 2024 district file retains that charter's three rows.
- Result: MATCH — source zero preserved; absent 2025 entity not fabricated.

### Check 4 — earlier era and RESA

- Bronze: 2011 CSV row 569, code 850/General Administration: total 168647.38, % Rev- GF/Title/Lottery 2.35; 2023 CSV row 674 has code 850, DOE OTHER, total 245933.96.
- Transform path: era 1 district routing at lines 306-318; era 2 DOE OTHER -> district at lines 321-345; category and percentage normalization at lines 404-437.
- Gold: 2011 and 2023 district files retain code 850 with totals 168647.38 and 245933.96; the 2011 revenue ratio is 0.0235.
- Result: MATCH — consistent RESA facts across both eras.

### Check 5 — ratio above one

- Bronze: 2021 CSV row 679, state Teachers and Paraprofessionals, % Exp- GF/Title/Lottery 107.98, total 20976446517.79.
- Transform path: era 1 percent rename/division at lines 171-176 and 425-434; ratio unit declaration at lines 697-715.
- Gold: 2021 state file has pct_expense_gf_title_lottery 1.0798 and unchanged total.
- Result: MATCH — source-published ratio, not a scale error.

## Needs Follow-up

- The state_rows_present_every_year SQL at transform.py:984-997 groups only rows whose district_code is NULL. If a future year loses all state rows, that year disappears from its subquery and the check returns zero. Current bronze and gold each have three state rows for every year, so this guard weakness creates no current mismatch. Compare against the full year set in a future transform update.

## Notes

- No source rows collapse into one gold row, so there is no transform aggregation formula to recompute. The independent 2025 standard-district-to-state comparison checks the publisher's rollup without treating it as transform output.
