# Data Review: foreign_born_by_country_of_birth

**Date**: 2026-09-23
**Reviewer**: Claude (automated data review)
**Status**: NEEDS FIXES

## Summary

The gold values are correct. An independent full reconciliation matched all 2,712,640 gold rows to their bronze cells, estimate and margin, with zero mismatches and zero orphans on either side. That check used id-to-label maps taken fresh from the live Census `groups/B05006.json` for every vintage, not from `download.py`. The pinned maps in `download.py` agree with the live Census metadata for all 168 / 178 cells in every vintage (0 mismatches). The era-2020 and era-2022 cells for the same label map to identical 4-axis tuples, and the six region rows equal the sibling `foreign_born_population` region rows at every geography and year (94,080 rows, 0 differences).

One MEDIUM prose fix is required. The contract calls `micronesia` a residual bucket and says it held `marshall_islands` before 2022. Census data shows otherwise: Marshall Islands came out of "Oceania, n.e.c.", and "Micronesia" is a country entry that is continuous across the 2022 break. v1 parity: N/A, because the census domain has no v1 baseline entry.

## Manifest Verification

| Column | Map entries (id+label keys, both eras) | Bronze keys seen | Gold values | Unmapped | Contract enum match | Status |
|---|---|---|---|---|---|---|
| region_of_birth | 286 | 286 | 7 (`all` + 6) | 0 | yes (7) | PASS |
| sub_region_of_birth | 286 | 286 | 18 (`all` + 17) | 0 | yes (18) | PASS |
| country_of_birth | 286 | 286 | 147 (`all` + 146) | 0 | yes (147) | PASS |
| country_of_birth_detail | 286 | 286 | 8 (`all` + 7) | 0 | yes (8) | PASS |

The 286 keys are the 167 served cells of the 2020 era plus the 177 of the 2022 era, minus the 58 keys the eras share (`_001`–`_058` carry the same id and label). Keys are `cell|raw label`, so a reused id (for example `_059` = India in 2020–21 and Bhutan in 2022+) never collides.

**2a completeness.** Every pinned cell of both eras appears in `bronze_values_seen`: 167 + 177 − 58 = 286. The Americas subtotal (`_129` / `_138`) is deliberately absent and is recorded under `filtered_explicit_by_reason`.

**2b semantic correctness: every entry reviewed.** The table below has one row per Census label, with both eras' cell ids side by side. The transform uses the 2022 wording. A scripted assertion confirmed that each label's 2020-era key and 2022-era key map to the identical (region, sub_region, country, detail) tuple, so a single row covers both eras.

Independent label check: the live `https://api.census.gov/data/{v}/acs/acs5/groups/B05006.json` was fetched for v = 2020…2024 and compared cell by cell with `ERA_BY_VINTAGE[v]`. The printed result was `2020 pinned 168 api 168 mismatches 0 … 2024 pinned 178 api 178 mismatches 0 extra []`.

Naming hazards were all checked:
- `georgia_country` is the nation of Georgia (`_082`, Western Asia); bare `georgia` is never produced.
- Burma (2020–21 `_068` "Burma") and Burma (Myanmar) (2022+ `_069`) both map to `burma_myanmar`.
- `congo` and `democratic_republic_of_congo` are distinct.
- `united_kingdom` and `china` are the published subtotals, with their parts on the detail axis.
- `azores_islands` sits under `portugal` on the detail axis, so `country_of_birth` stays mutually exclusive.
- "Australia and New Zealand Subregion" maps to `australia_and_new_zealand`, and its residual to `other_australia_and_new_zealand`.
- Latin America and Northern America are promoted from under `Americas:` to region level, matching the sibling's six regions.

| Cell 2020-21 | Cell 2022-24 | Census label (after `Total:!!`) | region / sub_region / country / detail | Verdict |
|---|---|---|---|---|
| `001` | `001` | (total) | all / all / all / all | correct |
| `002` | `002` | Europe: | europe / all / all / all | correct |
| `003` | `003` | Europe:!!Northern Europe: | europe / northern_europe / all / all | correct |
| `004` | `004` | Europe:!!Northern Europe:!!Denmark | europe / all / denmark / all | correct |
| `005` | `005` | Europe:!!Northern Europe:!!Ireland | europe / all / ireland / all | correct |
| `006` | `006` | Europe:!!Northern Europe:!!Norway | europe / all / norway / all | correct |
| `007` | `007` | Europe:!!Northern Europe:!!Sweden | europe / all / sweden / all | correct |
| `008` | `008` | Europe:!!Northern Europe:!!United Kingdom (inc. Crown Dependencies): | europe / all / united_kingdom / all | correct |
| `009` | `009` | Europe:!!Northern Europe:!!United Kingdom (inc. Crown Dependencies):!!United Kingdom, excluding England and Scotland | europe / all / united_kingdom / united_kingdom_excluding_england_and_scotland | correct |
| `010` | `010` | Europe:!!Northern Europe:!!United Kingdom (inc. Crown Dependencies):!!England | europe / all / united_kingdom / england | correct |
| `011` | `011` | Europe:!!Northern Europe:!!United Kingdom (inc. Crown Dependencies):!!Scotland | europe / all / united_kingdom / scotland | correct |
| `012` | `012` | Europe:!!Northern Europe:!!Other Northern Europe | europe / all / other_northern_europe / all | correct |
| `013` | `013` | Europe:!!Western Europe: | europe / western_europe / all / all | correct |
| `014` | `014` | Europe:!!Western Europe:!!Austria | europe / all / austria / all | correct |
| `015` | `015` | Europe:!!Western Europe:!!Belgium | europe / all / belgium / all | correct |
| `016` | `016` | Europe:!!Western Europe:!!France | europe / all / france / all | correct |
| `017` | `017` | Europe:!!Western Europe:!!Germany | europe / all / germany / all | correct |
| `018` | `018` | Europe:!!Western Europe:!!Netherlands | europe / all / netherlands / all | correct |
| `019` | `019` | Europe:!!Western Europe:!!Switzerland | europe / all / switzerland / all | correct |
| `020` | `020` | Europe:!!Western Europe:!!Other Western Europe | europe / all / other_western_europe / all | correct |
| `021` | `021` | Europe:!!Southern Europe: | europe / southern_europe / all / all | correct |
| `022` | `022` | Europe:!!Southern Europe:!!Greece | europe / all / greece / all | correct |
| `023` | `023` | Europe:!!Southern Europe:!!Italy | europe / all / italy / all | correct |
| `024` | `024` | Europe:!!Southern Europe:!!Portugal | europe / all / portugal / all | correct |
| `025` | `025` | Europe:!!Southern Europe:!!Portugal!!Azores Islands | europe / all / portugal / azores_islands | correct |
| `026` | `026` | Europe:!!Southern Europe:!!Spain | europe / all / spain / all | correct |
| `027` | `027` | Europe:!!Southern Europe:!!Other Southern Europe | europe / all / other_southern_europe / all | correct |
| `028` | `028` | Europe:!!Eastern Europe: | europe / eastern_europe / all / all | correct |
| `029` | `029` | Europe:!!Eastern Europe:!!Albania | europe / all / albania / all | correct |
| `030` | `030` | Europe:!!Eastern Europe:!!Belarus | europe / all / belarus / all | correct |
| `031` | `031` | Europe:!!Eastern Europe:!!Bosnia and Herzegovina | europe / all / bosnia_and_herzegovina / all | correct |
| `032` | `032` | Europe:!!Eastern Europe:!!Bulgaria | europe / all / bulgaria / all | correct |
| `033` | `033` | Europe:!!Eastern Europe:!!Croatia | europe / all / croatia / all | correct |
| `034` | `034` | Europe:!!Eastern Europe:!!Czechoslovakia (includes Czech Republic and Slovakia) | europe / all / czechoslovakia / all | correct |
| `035` | `035` | Europe:!!Eastern Europe:!!Hungary | europe / all / hungary / all | correct |
| `036` | `036` | Europe:!!Eastern Europe:!!Latvia | europe / all / latvia / all | correct |
| `037` | `037` | Europe:!!Eastern Europe:!!Lithuania | europe / all / lithuania / all | correct |
| `038` | `038` | Europe:!!Eastern Europe:!!Moldova | europe / all / moldova / all | correct |
| `039` | `039` | Europe:!!Eastern Europe:!!North Macedonia (Macedonia) | europe / all / north_macedonia / all | correct |
| `040` | `040` | Europe:!!Eastern Europe:!!Poland | europe / all / poland / all | correct |
| `041` | `041` | Europe:!!Eastern Europe:!!Romania | europe / all / romania / all | correct |
| `042` | `042` | Europe:!!Eastern Europe:!!Russia | europe / all / russia / all | correct |
| `043` | `043` | Europe:!!Eastern Europe:!!Serbia | europe / all / serbia / all | correct |
| `044` | `044` | Europe:!!Eastern Europe:!!Ukraine | europe / all / ukraine / all | correct |
| `045` | `045` | Europe:!!Eastern Europe:!!Other Eastern Europe | europe / all / other_eastern_europe / all | correct |
| `046` | `046` | Europe:!!Europe, n.e.c. | europe / all / europe_nec / all | correct |
| `047` | `047` | Asia: | asia / all / all / all | correct |
| `048` | `048` | Asia:!!Eastern Asia: | asia / eastern_asia / all / all | correct |
| `049` | `049` | Asia:!!Eastern Asia:!!China: | asia / all / china / all | correct |
| `050` | `050` | Asia:!!Eastern Asia:!!China:!!China, excluding Hong Kong and Taiwan | asia / all / china / china_excluding_hong_kong_and_taiwan | correct |
| `051` | `051` | Asia:!!Eastern Asia:!!China:!!Hong Kong | asia / all / china / hong_kong | correct |
| `052` | `052` | Asia:!!Eastern Asia:!!China:!!Taiwan | asia / all / china / taiwan | correct |
| `053` | `053` | Asia:!!Eastern Asia:!!Japan | asia / all / japan / all | correct |
| `054` | `054` | Asia:!!Eastern Asia:!!Korea | asia / all / korea / all | correct |
| `055` | `055` | Asia:!!Eastern Asia:!!Other Eastern Asia | asia / all / other_eastern_asia / all | correct |
| `056` | `056` | Asia:!!South Central Asia: | asia / south_central_asia / all / all | correct |
| `057` | `057` | Asia:!!South Central Asia:!!Afghanistan | asia / all / afghanistan / all | correct |
| `058` | `058` | Asia:!!South Central Asia:!!Bangladesh | asia / all / bangladesh / all | correct |
| — (added 2022) | `059` | Asia:!!South Central Asia:!!Bhutan | asia / all / bhutan / all | correct |
| `059` | `060` | Asia:!!South Central Asia:!!India | asia / all / india / all | correct |
| `060` | `061` | Asia:!!South Central Asia:!!Iran | asia / all / iran / all | correct |
| `061` | `062` | Asia:!!South Central Asia:!!Kazakhstan | asia / all / kazakhstan / all | correct |
| `062` | `063` | Asia:!!South Central Asia:!!Nepal | asia / all / nepal / all | correct |
| `063` | `064` | Asia:!!South Central Asia:!!Pakistan | asia / all / pakistan / all | correct |
| `064` | `065` | Asia:!!South Central Asia:!!Sri Lanka | asia / all / sri_lanka / all | correct |
| `065` | `066` | Asia:!!South Central Asia:!!Uzbekistan | asia / all / uzbekistan / all | correct |
| `066` | `067` | Asia:!!South Central Asia:!!Other South Central Asia | asia / all / other_south_central_asia / all | correct |
| `067` | `068` | Asia:!!South Eastern Asia: | asia / south_eastern_asia / all / all | correct |
| `068` | `069` | Asia:!!South Eastern Asia:!!Burma (Myanmar) (2020-21 label "Burma") | asia / all / burma_myanmar / all | correct |
| `069` | `070` | Asia:!!South Eastern Asia:!!Cambodia | asia / all / cambodia / all | correct |
| `070` | `071` | Asia:!!South Eastern Asia:!!Indonesia | asia / all / indonesia / all | correct |
| `071` | `072` | Asia:!!South Eastern Asia:!!Laos | asia / all / laos / all | correct |
| `072` | `073` | Asia:!!South Eastern Asia:!!Malaysia | asia / all / malaysia / all | correct |
| `073` | `074` | Asia:!!South Eastern Asia:!!Philippines | asia / all / philippines / all | correct |
| `074` | `075` | Asia:!!South Eastern Asia:!!Singapore | asia / all / singapore / all | correct |
| `075` | `076` | Asia:!!South Eastern Asia:!!Thailand | asia / all / thailand / all | correct |
| `076` | `077` | Asia:!!South Eastern Asia:!!Vietnam | asia / all / vietnam / all | correct |
| `077` | `078` | Asia:!!South Eastern Asia:!!Other South Eastern Asia | asia / all / other_south_eastern_asia / all | correct |
| `078` | `079` | Asia:!!Western Asia: | asia / western_asia / all / all | correct |
| `079` | `080` | Asia:!!Western Asia:!!Armenia | asia / all / armenia / all | correct |
| — (added 2022) | `081` | Asia:!!Western Asia:!!Azerbaijan | asia / all / azerbaijan / all | correct |
| — (added 2022) | `082` | Asia:!!Western Asia:!!Georgia | asia / all / georgia_country / all | correct |
| `080` | `083` | Asia:!!Western Asia:!!Iraq | asia / all / iraq / all | correct |
| `081` | `084` | Asia:!!Western Asia:!!Israel | asia / all / israel / all | correct |
| `082` | `085` | Asia:!!Western Asia:!!Jordan | asia / all / jordan / all | correct |
| `083` | `086` | Asia:!!Western Asia:!!Kuwait | asia / all / kuwait / all | correct |
| `084` | `087` | Asia:!!Western Asia:!!Lebanon | asia / all / lebanon / all | correct |
| `085` | `088` | Asia:!!Western Asia:!!Saudi Arabia | asia / all / saudi_arabia / all | correct |
| `086` | `089` | Asia:!!Western Asia:!!Syria | asia / all / syria / all | correct |
| `087` | `090` | Asia:!!Western Asia:!!Turkey | asia / all / turkey / all | correct |
| — (added 2022) | `091` | Asia:!!Western Asia:!!United Arab Emirates | asia / all / united_arab_emirates / all | correct |
| `088` | `092` | Asia:!!Western Asia:!!Yemen | asia / all / yemen / all | correct |
| `089` | `093` | Asia:!!Western Asia:!!Other Western Asia | asia / all / other_western_asia / all | correct |
| `090` | `094` | Asia:!!Asia, n.e.c. | asia / all / asia_nec / all | correct |
| `091` | `095` | Africa: | africa / all / all / all | correct |
| `092` | `096` | Africa:!!Eastern Africa: | africa / eastern_africa / all / all | correct |
| `093` | `097` | Africa:!!Eastern Africa:!!Eritrea | africa / all / eritrea / all | correct |
| `094` | `098` | Africa:!!Eastern Africa:!!Ethiopia | africa / all / ethiopia / all | correct |
| `095` | `099` | Africa:!!Eastern Africa:!!Kenya | africa / all / kenya / all | correct |
| `096` | `100` | Africa:!!Eastern Africa:!!Somalia | africa / all / somalia / all | correct |
| — (added 2022) | `101` | Africa:!!Eastern Africa:!!Tanzania | africa / all / tanzania / all | correct |
| `097` | `102` | Africa:!!Eastern Africa:!!Uganda | africa / all / uganda / all | correct |
| `098` | `103` | Africa:!!Eastern Africa:!!Zimbabwe | africa / all / zimbabwe / all | correct |
| `099` | `104` | Africa:!!Eastern Africa:!!Other Eastern Africa | africa / all / other_eastern_africa / all | correct |
| `100` | `105` | Africa:!!Middle Africa: | africa / middle_africa / all / all | correct |
| `101` | `106` | Africa:!!Middle Africa:!!Cameroon | africa / all / cameroon / all | correct |
| `102` | `107` | Africa:!!Middle Africa:!!Congo | africa / all / congo / all | correct |
| `103` | `108` | Africa:!!Middle Africa:!!Democratic Republic of Congo (Zaire) | africa / all / democratic_republic_of_congo / all | correct |
| `104` | `109` | Africa:!!Middle Africa:!!Other Middle Africa | africa / all / other_middle_africa / all | correct |
| `105` | `110` | Africa:!!Northern Africa: | africa / northern_africa / all / all | correct |
| — (added 2022) | `111` | Africa:!!Northern Africa:!!Algeria | africa / all / algeria / all | correct |
| `106` | `112` | Africa:!!Northern Africa:!!Egypt | africa / all / egypt / all | correct |
| `107` | `113` | Africa:!!Northern Africa:!!Morocco | africa / all / morocco / all | correct |
| `108` | `114` | Africa:!!Northern Africa:!!Sudan | africa / all / sudan / all | correct |
| `109` | `115` | Africa:!!Northern Africa:!!Other Northern Africa | africa / all / other_northern_africa / all | correct |
| `110` | `116` | Africa:!!Southern Africa: | africa / southern_africa / all / all | correct |
| `111` | `117` | Africa:!!Southern Africa:!!South Africa | africa / all / south_africa / all | correct |
| `112` | `118` | Africa:!!Southern Africa:!!Other Southern Africa | africa / all / other_southern_africa / all | correct |
| `113` | `119` | Africa:!!Western Africa: | africa / western_africa / all / all | correct |
| `114` | `120` | Africa:!!Western Africa:!!Cabo Verde | africa / all / cabo_verde / all | correct |
| `115` | `121` | Africa:!!Western Africa:!!Ghana | africa / all / ghana / all | correct |
| — (added 2022) | `122` | Africa:!!Western Africa:!!Ivory Coast | africa / all / ivory_coast / all | correct |
| `116` | `123` | Africa:!!Western Africa:!!Liberia | africa / all / liberia / all | correct |
| `117` | `124` | Africa:!!Western Africa:!!Nigeria | africa / all / nigeria / all | correct |
| `118` | `125` | Africa:!!Western Africa:!!Senegal | africa / all / senegal / all | correct |
| `119` | `126` | Africa:!!Western Africa:!!Sierra Leone | africa / all / sierra_leone / all | correct |
| — (added 2022) | `127` | Africa:!!Western Africa:!!Togo | africa / all / togo / all | correct |
| `120` | `128` | Africa:!!Western Africa:!!Other Western Africa | africa / all / other_western_africa / all | correct |
| `121` | `129` | Africa:!!Africa, n.e.c. | africa / all / africa_nec / all | correct |
| `122` | `130` | Oceania: | oceania / all / all / all | correct |
| `123` | `131` | Oceania:!!Australia and New Zealand Subregion: | oceania / australia_and_new_zealand / all / all | correct |
| `124` | `132` | Oceania:!!Australia and New Zealand Subregion:!!Australia | oceania / all / australia / all | correct |
| `125` | `133` | Oceania:!!Australia and New Zealand Subregion:!!Other Australian and New Zealand Subregion | oceania / all / other_australia_and_new_zealand / all | correct |
| `126` | `134` | Oceania:!!Fiji | oceania / all / fiji / all | correct |
| — (added 2022) | `135` | Oceania:!!Marshall Islands | oceania / all / marshall_islands / all | correct |
| `127` | `136` | Oceania:!!Micronesia | oceania / all / micronesia / all | correct |
| `128` | `137` | Oceania:!!Oceania, n.e.c. | oceania / all / oceania_nec / all | correct |
| `129` | `138` | Americas: | not served (= latin_america + northern_america; 0 violations over 15,690 bronze geos) | correct (filtered, recorded) |
| `130` | `139` | Americas:!!Latin America: | latin_america / all / all / all | correct |
| `131` | `140` | Americas:!!Latin America:!!Caribbean: | latin_america / caribbean / all / all | correct |
| `132` | `141` | Americas:!!Latin America:!!Caribbean:!!Bahamas | latin_america / all / bahamas / all | correct |
| `133` | `142` | Americas:!!Latin America:!!Caribbean:!!Barbados | latin_america / all / barbados / all | correct |
| `134` | `143` | Americas:!!Latin America:!!Caribbean:!!Cuba | latin_america / all / cuba / all | correct |
| `135` | `144` | Americas:!!Latin America:!!Caribbean:!!Dominica | latin_america / all / dominica / all | correct |
| `136` | `145` | Americas:!!Latin America:!!Caribbean:!!Dominican Republic | latin_america / all / dominican_republic / all | correct |
| `137` | `146` | Americas:!!Latin America:!!Caribbean:!!Grenada | latin_america / all / grenada / all | correct |
| `138` | `147` | Americas:!!Latin America:!!Caribbean:!!Haiti | latin_america / all / haiti / all | correct |
| `139` | `148` | Americas:!!Latin America:!!Caribbean:!!Jamaica | latin_america / all / jamaica / all | correct |
| — (added 2022) | `149` | Americas:!!Latin America:!!Caribbean:!!St. Lucia | latin_america / all / st_lucia / all | correct |
| `140` | `150` | Americas:!!Latin America:!!Caribbean:!!St. Vincent and the Grenadines | latin_america / all / st_vincent_and_the_grenadines / all | correct |
| `141` | `151` | Americas:!!Latin America:!!Caribbean:!!Trinidad and Tobago | latin_america / all / trinidad_and_tobago / all | correct |
| `142` | `152` | Americas:!!Latin America:!!Caribbean:!!West Indies | latin_america / all / west_indies / all | correct |
| `143` | `153` | Americas:!!Latin America:!!Caribbean:!!Other Caribbean | latin_america / all / other_caribbean / all | correct |
| `144` | `154` | Americas:!!Latin America:!!Central America: | latin_america / central_america / all / all | correct |
| `145` | `155` | Americas:!!Latin America:!!Central America:!!Belize | latin_america / all / belize / all | correct |
| `146` | `156` | Americas:!!Latin America:!!Central America:!!Costa Rica | latin_america / all / costa_rica / all | correct |
| `147` | `157` | Americas:!!Latin America:!!Central America:!!El Salvador | latin_america / all / el_salvador / all | correct |
| `148` | `158` | Americas:!!Latin America:!!Central America:!!Guatemala | latin_america / all / guatemala / all | correct |
| `149` | `159` | Americas:!!Latin America:!!Central America:!!Honduras | latin_america / all / honduras / all | correct |
| `150` | `160` | Americas:!!Latin America:!!Central America:!!Mexico | latin_america / all / mexico / all | correct |
| `151` | `161` | Americas:!!Latin America:!!Central America:!!Nicaragua | latin_america / all / nicaragua / all | correct |
| `152` | `162` | Americas:!!Latin America:!!Central America:!!Panama | latin_america / all / panama / all | correct |
| `153` | `163` | Americas:!!Latin America:!!Central America:!!Other Central America | latin_america / all / other_central_america / all | correct |
| `154` | `164` | Americas:!!Latin America:!!South America: | latin_america / south_america / all / all | correct |
| `155` | `165` | Americas:!!Latin America:!!South America:!!Argentina | latin_america / all / argentina / all | correct |
| `156` | `166` | Americas:!!Latin America:!!South America:!!Bolivia | latin_america / all / bolivia / all | correct |
| `157` | `167` | Americas:!!Latin America:!!South America:!!Brazil | latin_america / all / brazil / all | correct |
| `158` | `168` | Americas:!!Latin America:!!South America:!!Chile | latin_america / all / chile / all | correct |
| `159` | `169` | Americas:!!Latin America:!!South America:!!Colombia | latin_america / all / colombia / all | correct |
| `160` | `170` | Americas:!!Latin America:!!South America:!!Ecuador | latin_america / all / ecuador / all | correct |
| `161` | `171` | Americas:!!Latin America:!!South America:!!Guyana | latin_america / all / guyana / all | correct |
| `162` | `172` | Americas:!!Latin America:!!South America:!!Peru | latin_america / all / peru / all | correct |
| `163` | `173` | Americas:!!Latin America:!!South America:!!Uruguay | latin_america / all / uruguay / all | correct |
| `164` | `174` | Americas:!!Latin America:!!South America:!!Venezuela | latin_america / all / venezuela / all | correct |
| `165` | `175` | Americas:!!Latin America:!!South America:!!Other South America | latin_america / all / other_south_america / all | correct |
| `166` | `176` | Americas:!!Northern America: | northern_america / all / all / all | correct |
| `167` | `177` | Americas:!!Northern America:!!Canada | northern_america / all / canada / all | correct |
| `168` | `178` | Americas:!!Northern America:!!Other Northern America | northern_america / all / other_northern_america / all | correct |

**2c.** `gold_values_produced` equals the contract `enum` for all four columns (7 / 18 / 147 / 8, same values). **2d.** `unmapped_count` = 0 for all four.

**2e Asian/PI conflation (Risk 1): N/A.** The topic has no `demographic` column (validator: "No demographic column (skipped)"). "Asia" here is a world region of birth, not a race bucket.

**2f mutual exclusivity (Risk 6): PASS, single convention.** There is no demographic axis. For the place-of-birth axes, the only-`all`-overlaps design holds:
- `country_of_birth` partitions its region. At the 2024 state level, Asia `all` = 368,869 = the sum of its 40 country values.
- The UK and China parts partition their parent. China: 43,238 + 2,677 + 6,170 = 52,085. UK: 9,354 + 1,237 + 10,249 = 20,840.
- The Azores subset lives only on the detail axis.
- The contract checks `countries_partition_their_region`, `uk_and_china_details_partition_their_country`, `azores_within_portugal` and `sparse_axes_follow_the_hierarchy_design` all pass.

### Row-count reconciliation

| Year | Bronze geos (1+159+182+2,796) | Filtered: SDU drop | Filtered: Americas cell (1 per served geo) | Served geos | Cells/geo | Gold rows (manifest = parquet) |
|---|---|---|---|---|---|---|
| 2020 | 3,138 | 2 (`00003` Fort Stewart, `99999` Remainder) | 3,136 | 3,136 | 167 | 523,712 |
| 2021 | 3,138 | 2 | 3,136 | 3,136 | 167 | 523,712 |
| 2022 | 3,138 | 2 | 3,136 | 3,136 | 177 | 555,072 |
| 2023 | 3,138 | 2 | 3,136 | 3,136 | 177 | 555,072 |
| 2024 | 3,138 | 2 | 3,136 | 3,136 | 177 | 555,072 |

3,136 × 167 = 523,712 and 3,136 × 177 = 555,072, so the arithmetic is exact. The expansion factor steps from 166.9 to 176.9 at 2022, which is the ten added cells. **3b:** the parquet sum is 2,712,640, equal to the manifest `total_gold`. Per-level gold geography counts are 1 / 159 / 180 / 2,796 in every year.

## Column Coverage

| Bronze column | Gold column | Status |
|---|---|---|
| (filename vintage) | year | MAPPED (Int32; gold year = file vintage in all 152 files) |
| state + county | county_fips | MAPPED (county rows only) |
| school district (unified) | district_code | MAPPED via standard-district `district_census_id` (180 of 182; `00003`, `99999` dropped + recorded) |
| state + county + tract | tract_geoid | MAPPED (tract rows only) |
| B05006_XXXE id → label (depth 1, Americas children promoted) | region_of_birth | MAPPED (structure doc's `world_region`, renamed to match the sibling's `region_of_birth`, as the doc recommends) |
| B05006_XXXE id → label (sub-region subtotals) | sub_region_of_birth | MAPPED |
| B05006_XXXE id → label (countries / residuals) | country_of_birth | MAPPED |
| B05006_XXXE id → label (UK / China parts, Azores) | country_of_birth_detail | MAPPED (structure doc: "Azores excluded" from the partition categorical — honoured by putting it on this axis) |
| B05006_XXXE value | population_count | MAPPED (Int64, key metric) |
| B05006_XXXM value | population_count_moe | MAPPED (Int64, published margin) |
| B05006_129E/M, _138E/M (Americas:) | — | CORRECTLY EXCLUDED (= latin_america + northern_america; verified 0 violations over all 15,690 bronze (vintage, geo) rows) |
| NAME | — | CORRECTLY EXCLUDED (dimension attribute) |
| state (alone) | — | CORRECTLY EXCLUDED (constant "13") |

Every gold column traces back to bronze, and nothing is fabricated. `_verify_columns` hard-fails in both directions: a missing pinned column or an unexpected `B05006_*` column. No rename-map typos are possible, because categoricals come from the pinned label maps (verified above), not from hand-written renames.

**Contract prose fidelity.** Every served claim was audited against the bronze doc and the data. They hold:
- year range 2020–2024
- no suppression markers
- count unit
- 146 / 136 country values (gold distinct non-`all` countries: 136, 136, 146, 146, 146)
- the born-at-sea gap of 32 (2023) and 29 (2024), from the manifest notes: state `13` gap 32 / 29; county `13/067`; district `13/01290`; tract `13/067/030245`
- the Americas subtotal equals the sum of its two regions
- the Fort Stewart SDU drop
- korea undivided, czechoslovakia, united_kingdom inc. Crown Dependencies, china incl. Hong Kong/Taiwan
- sub-regions sum exactly for latin_america (2024: 129,903 + 355,082 + 118,385 = 603,370)

The one claim that fails is the **micronesia** claim. See Fix 1.

## Value-Level Spot Checks

**Global full reconciliation (every row).** An independent script read each (vintage, level) batch set one at a time and joined the batches on geography. It unpivoted estimate and margin, labelled each cell from the live Census group metadata, keyed it through the manifest map, and full-joined it to that year's gold parquet. Results:

```
2020 states    bronze_cells=167    gold_rows=167    only_bronze=0 only_gold=0 value_mismatch=0
2020 districts bronze_cells=30060  gold_rows=30060  ... value_mismatch=0 dropped_sdus=['00003', '99999']
2021 tracts    bronze_cells=466932 gold_rows=466932 ... value_mismatch=0
2022 counties  bronze_cells=28143  gold_rows=28143  ... value_mismatch=0
2024 tracts    bronze_cells=494892 gold_rows=494892 ... value_mismatch=0
TOTAL bronze served cells 2712640 gold rows 2712640
```

All 20 (vintage, level) groups printed `only_bronze=0 only_gold=0 value_mismatch=0`. Peak RSS was 1.16 GB.

**4a Extreme-row traces (from manifest metric_stats), then ordinary traces.** The raw bronze value is quoted first in each row.

| Trace | Bronze file / NAME / raw cell | Expected | Gold | Verdict |
|---|---|---|---|---|
| Global max E & M (2024 state total) | `acs5_2024_states_b1.json` "Georgia" `B05006_001E=1222749`, `_001M=12758` | as published | 1,222,749 / 12,758 | MATCH |
| 2020 max E & M | `acs5_2020_states_b1.json` "Georgia" `_001E=1068027`, `_001M=12154` | as published | 1,068,027 / 12,154 | MATCH |
| Min E = 0 (2024, era 2022 id) | `acs5_2024_counties_b6.json` "Appling County, Georgia" `B05006_129E=0`, `_129M=23` (Africa, n.e.c.) | africa / all / africa_nec | 0 / 23 | MATCH |
| Min E = 0 (2020, era 2020 id) | `acs5_2020_counties_b6.json` "Appling County, Georgia" `B05006_121E=0`, `_121M=22` (Africa, n.e.c.) | africa / all / africa_nec | 0 / 22 | MATCH |
| Min MOE = 1 (2024) | `acs5_2024_counties_b7.json` "Brantley County, Georgia" `B05006_161E=2`, `_161M=1` (Nicaragua) | latin_america / nicaragua | 2 / 1 | MATCH |
| Min MOE = 1 (2023, district) | `acs5_2023_districts_b3.json` "Laurens County School District, Georgia" `B05006_060E=2`, `_060M=1` (India) | district 687, asia / india | 2 / 1 | MATCH |
| Min MOE = 2 (2020) | `acs5_2020_counties_b5.json` "Barrow County, Georgia" `B05006_099E=1`, `_099M=2` (2020-era Other Eastern Africa) | africa / other_eastern_africa | 1 / 2 | MATCH |
| Max tract country cell | `acs5_2024_tracts_b3.json` "Census Tract 1306.07; Forsyth County; Georgia" `B05006_060E=3318`, `_060M=826` (India) | tract 13117130607, asia / india | 3,318 / 826 | MATCH |
| Era 2020 ordinary (Gwinnett, Mexico `_150`) | `acs5_2020_counties_b7.json` "Gwinnett County, Georgia" `B05006_150E=38910`, `_150M=3269` | latin_america / mexico | 38,910 / 3,269 | MATCH |
| Era 2022 ordinary (Gwinnett, Mexico `_160`) | `acs5_2024_counties_b7.json` "Gwinnett County, Georgia" `B05006_160E=42754`, `_160M=2648` | latin_america / mexico | 42,754 / 2,648 | MATCH |
| Renumbered id, era 2020 (India `_059`) | `acs5_2021_states_b3.json` `B05006_059E=101033`, `_059M=3119` | asia / india | 101,033 / 3,119 | MATCH |
| Same id reused, era 2022 (`_059` = Bhutan) | `acs5_2022_states_b3.json` `B05006_059E=2325`, `_059M=665` | asia / bhutan (not india) | 2,325 / 665 | MATCH |
| India under its 2022 id `_060` | `acs5_2022_states_b3.json` `B05006_060E=103325`, `_060M=3295` | asia / india | 103,325 / 3,295 | MATCH |
| Relabel (Burma, 2021 `_068`) | `acs5_2021_states_b3.json` `B05006_068E=5660`, `_068M=1103` | asia / burma_myanmar | 5,660 / 1,103 | MATCH |
| Relabel (Burma (Myanmar), 2022 `_069`) | `acs5_2022_states_b3.json` `B05006_069E=5046`, `_069M=1104` | asia / burma_myanmar | 5,046 / 1,104 | MATCH |
| Naming hazard (country Georgia `_082`) | `acs5_2024_states_b4.json` `B05006_082E=472`, `_082M=186` | asia / georgia_country | 472 / 186 | MATCH |
| Portugal / Azores subset | `acs5_2024_states_b1.json` `_024E=841`/`_024M=276`; `acs5_2024_states_b2.json` `_025E=31`/`_025M=30` | portugal/all; portugal/azores_islands | 841 / 276; 31 / 30 | MATCH |
| China detail (Hong Kong `_051`) | `acs5_2024_states_b3.json` `_051E=2677`, `_051M=451` | asia / china / hong_kong | 2,677 / 451 | MATCH |
| Promoted region (Latin America `_139`) | `acs5_2024_states_b6.json` `_139E=603370`, `_139M=8933` | latin_america / all | 603,370 / 8,933 | MATCH |
| Promoted region (Northern America 2020 `_166`) | `acs5_2020_states_b7.json` `_166E=18955`, `_166M=1424` | northern_america / all | 18,955 / 1,424 | MATCH |
| Sub-region subtotal (Central America 2024 `_154`) | `acs5_2024_states_b7.json` `_154E=355082`, `_154M=6658` | latin_america / central_america | 355,082 / 6,658 | MATCH |
| Sub-region subtotal (Western Africa 2020 `_113`) | `acs5_2020_states_b5.json` `_113E=47952`, `_113M=3335` | africa / western_africa | 47,952 / 3,335 | MATCH |
| District (SDU `02550` → `667`) | `acs5_2021_districts_b1.json` "Gwinnett County School District, Georgia" `_001E=241576`, `_001M=5403` | district 667 (standard; the charter sharing `02550` gets nothing) | 241,576 / 5,403 | MATCH |

**4c Sentinel year-attribution (Risk 3): N/A.** The year comes only from the filename regex `acs5_(?P<vintage>\d{4})_…`. Bronze carries no year-bearing strings. The only year literals in `transform.py` are in docstrings and the era-signature constants.

**4d Aggregate rows (Risk 4): PASS.** Every level is published by the Census; nothing is derived or summed. The contract checks `county_rows_sum_to_state` and `tract_rows_sum_to_state` pass exactly. District variant: the 182 bronze SDUs sum exactly to the state in every year, for example 2024 `sum182 bronze 1222749` = state `1222749`. The 180 served districts sum to 1,221,067, short by exactly Fort Stewart (933) plus "Remainder of Georgia" (749). The shortfall is documented in `limitations` and in the quality-check description ("districts are not additive to the state"). No `.mean()` is used anywhere.

**4e Dedup tie-break (Risk 5): N/A.** Each vintage belongs to exactly one era: `files_processed` gives (2020, era_2020) 28 files, (2021, era_2020) 28, (2022–2024, era_2022) 32 each. No year has two sources. `assert_no_natural_key_collisions` passed.

**4f Suppression: N/A (none in source).** Gold minimum `population_count` = 0 and minimum MOE = 1, with no negatives. Because gold equals bronze cell for cell, bronze holds no ≤ −222,222,222 sentinel. The manifest has no `masked_values` section, which means zero events.

## Validation Cross-Read

`_validation.json`: `passed: true`, 26 pass / 0 fail / 0 warning. The checks `contract_parquet_schema` ("All 20 parquet file(s) match the contract"), `contract_quality_sql` ("All 21 contract quality checks pass"), `grain_uniqueness`, and `foreign_keys` (180 districts, 159 counties, 2,796 tracts resolve) all pass. `null_rate_spikes` passes, so there are no warnings to explain. Contract `schema_hash`: `be44c147f2191c299bfd3ea5557e5d3dc272ac2ffa9dc5295699c3cc308c735a`.

**5b §4b masking audit: PASS.** The only mask helper is `_acs.null_sentinels`, run on the raw cells. It recorded zero events because none exist. The contract `null_meaning` on both metrics documents what a future NULL would mean. The range guards `population_count_non_negative` and `population_count_moe_non_negative` are present, and `no_null_estimates_or_margins` forces any future sentinel to be looked at.

**5c §15b coverage: PASS.** The authored checks cover:
- region partition of the total
- country partition of each region
- sub-region = sum of member countries (VALUES membership map)
- sub-regions + direct leaves = region
- UK/China detail partitions
- Azores ≤ Portugal
- the sparse-axis design
- one-parent nesting
- added countries absent before 2022
- rows per geography by era with exactly one non-NULL total
- no NULL estimates or margins
- county→state and tract→state additivity
- at most one geography FK per row

The Americas identity is the one structural invariant with no row in gold; I verified it on bronze (0 violations). I see no missing invariant.

**5d v1 parity:**

```
entry present: False
DIFFERS from v1
  v1:  None
  now: e4ab6133a621f55039cd31c318a3a3a2e006d24f4041c3e2d2e4d6def6d64fc5
```

The verdict is **N/A (no v1 baseline)**. The census domain postdates `docs/rebuild/v1-baseline.yaml`, which has no entry for this topic, so the "DIFFERS" line only reflects `None`.

## Cross-Era Consistency

- **Overlap years:** none (see 4e).
- **Label join across the 2021→2022 renumbering:** the scripted assertion found identical axis tuples for every shared label. Traced `_059` (India in 2021, Bhutan in 2022) and `_068`/`_069` (Burma) above. The `added_2022_countries_absent_before_2022` check passes.
- **Cross-year NULL sweep (3c / Risk 2):** every column has 0 NULLs in every year (`ok population_count [0, 0, 0, 0, 0]`, etc.), so there is no era-localized rename signature.
- **3d level continuity, state level, all adjacent pairs:**
  - Only one jump exceeds 10x: `other_south_central_asia` 2,917 (2021) → 153 (2022). That is the documented split-out of Bhutan (2,325 in 2022), and the contract already flags the bucket as non-comparable.
  - The other residuals move as documented: `other_western_asia` 1,973 → 432, `other_western_africa` 8,279 → 4,565, `other_caribbean` 6,025 → 4,066, `other_northern_africa` 886 → 570, `oceania_nec` 338 → 325. Region and sub-region subtotals are smooth; the total runs 1,068,027 → 1,093,655 → 1,119,366 → 1,172,456 → 1,222,749.
  - The remaining 1.5–2x swings are small cells (≤ ~2,000 people) with wide margins: congo, sudan, singapore, lithuania, afghanistan. Sudan is continuous at the U.S. level (54,762 → 55,115 across 2021 → 2022, from a live API query), so the Georgia swing is sampling noise, not a coding change.
  - Gold equals bronze for every cell, so none of these swings is a transform artifact.
- **Cross-topic:** the six `region_of_birth` rows equal `foreign_born_population` (citizenship_status = foreign_born, place_of_birth = all) at every year and geography: `rows 94080 missing either side 0 value diffs 0`.
- **Era-break residual attribution:** this is where Fix 1 comes from. `micronesia` is continuous across 2021→2022 in Georgia (809 → 841), Hawaii and the U.S., while `oceania_nec` absorbs the drop.

## Transform Logic Risks

| Risk | Severity | Details |
|---|---|---|
| Silent column drops | PASS | `_verify_columns` hard-fails on a missing pinned column or an unexpected `B05006_*` column; the Americas cell is the only deliberate drop (recorded). |
| Era routing correctness | PASS | Column-signature detection (`_178` vs `_168`) cross-checked against `ERA_BY_VINTAGE`; manifest shows 2020–21 → era_2020, 2022–24 → era_2022; pinned labels = live Census metadata in all 5 vintages. |
| Filter logic logged + justified | PASS | Americas subtotal (15,680 rows = 3,136 × 5) and SDU drops (10 = 2 × 5) both in `filtered_explicit_by_reason`. |
| Normalization map completeness | PASS | 286 keys, 0 unmapped, 0 read-loss; Burma relabel is the only normalisation (and the only label difference between eras, asserted in code). |
| `strict=False` casts | PASS | none; metric casts are `strict=True` by design. |
| Dedup keys + tie-break | N/A | one row per key; collision guard passes; no overlap years. |
| Year extraction | PASS | filename vintage; gold year = file vintage for every file (full reconciliation). |
| §4b masking (5b) | PASS | `null_sentinels` recorded 0 events; documented `null_meaning`; range guards present. |
| Residual-comparability prose | MEDIUM | `NON_COMPARABLE_RESIDUALS` and the `country_of_birth` description misclassify `micronesia` — Fix 1. |

## Required Fixes

### Fix 1: `micronesia` is wrongly described as a residual bucket that held `marshall_islands` before 2022
- **Severity**: MEDIUM
- **Issue**: The served contract text says the wrong thing in two places. First, the `country_of_birth` description says "Residual buckets are not countries: … west_indies …, and micronesia." Second, the `limitations` and the `country_of_birth` description both list `micronesia` among the buckets that "held those countries before" 2022 and call them "not comparable across 2021-2022". Census data refutes both claims. The Marshall Islands were counted inside **"Oceania, n.e.c."** before 2022, not inside "Micronesia", and "Micronesia" continues across the break. It is the Census place-of-birth entry for the country, the Federated States of Micronesia: Census S0201's iteration note lists the Micronesia region as "Kiribati, Marshall Islands, Micronesia, Nauru, and Palau", naming Micronesia as one country alongside the others. Data Talk and MCP would repeat both errors with a citation: that micronesia "is not a country", and that its 2021→2022 comparison is invalid.
- **Evidence**: Live Census API B05006 values, queried through the repo's keyed `_api.fetch`:
  - U.S. (`for=us:1`), 2021: Micronesia `30920`, Oceania n.e.c. `82553`. 2022: Marshall Islands `24878`, Micronesia `32739`, Oceania n.e.c. `63154`. Micronesia rose while Oceania n.e.c. fell by 19,399 as Marshall Islands (24,878) appeared.
  - Hawaii (`state:15`), 2021: Micronesia `10558`, Oceania n.e.c. `14910`. 2022: Marshall Islands `6146`, Micronesia `10430`, Oceania n.e.c. `9622`. Micronesia is flat while Oceania n.e.c. drops by 5,288 ≈ Marshall Islands.
  - Georgia gold `micronesia` 2020–2024: 824, 809, 841, 826, 808, with no break.
  - `bronze-data-structure.md` only claimed "Micronesia or Oceania, n.e.c. (9 persons; not determinable)". The contract turned that uncertainty into an assertion, and the data refutes it.
- **Location**: `transform.py`: `NON_COMPARABLE_RESIDUALS` (feeds `LIMITATIONS` and the `country_of_birth` description), the `country_of_birth` description in `_contract_columns()` ("…west_indies (West Indies, country not specified), and micronesia."), and the module docstring ("micronesia / oceania_nec").
- **Suggested fix**:
  1. Remove `"micronesia"` from `NON_COMPARABLE_RESIDUALS`. `oceania_nec` stays, because it held marshall_islands.
  2. Drop "and micronesia" from the residual-bucket sentence. Optionally add "micronesia is the Federated States of Micronesia" to the Naming list.
  3. Update the docstring to say Marshall Islands came from `oceania_nec`.
  4. Also correct the bronze doc's absorbed-by row for `B05006_135` to "Oceania, n.e.c." and its ETL-considerations list (`oceania_nec`/`micronesia` → `oceania_nec`).
  5. Re-run the transform. Prose sits outside `schema_hash`, so the version does not bump.

## Notes

- `schema_hash`: `be44c147f2191c299bfd3ea5557e5d3dc272ac2ffa9dc5295699c3cc308c735a`. Validation: 26 pass / 0 fail / 0 warning; 21/21 contract quality checks pass. Manifest `generated_at` is 2026-09-23T23:09:36Z; `transform.py` mtime and `_validation.json` timestamp are fresh.
- Independent verification sources beyond the repo, both read-only and neither written to the repo:
  - live Census `groups/B05006.json`, 2020–2024, saved to the session scratchpad
  - live keyed API values for the U.S. and Hawaii, used only for the Micronesia / Marshall Islands attribution and the Sudan continuity check
- The "Remainder of Georgia" pseudo-SDU (`99999`) that is dropped with Fort Stewart holds 749–909 foreign-born people per vintage. The shared `limitations` wording ("its few Census-only districts (e.g. the Fort Stewart military district) … are dropped") covers it adequately.
- Serving-shape observation, not a finding: with the default `all` pins, a `country_of_birth` breakdown returns only the `all` row until `region_of_birth` is pinned, and a sub-region pin never reaches countries. The contract states both in the column descriptions and in `dependent_filter` hints.
