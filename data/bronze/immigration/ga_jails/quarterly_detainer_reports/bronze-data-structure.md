# quarterly_detainer_reports — Bronze Data Structure

## Overview

- Topic: `quarterly_detainer_reports`
- Source: `ga_jails` — the quarterly reports Georgia county jails and municipal
  detention facilities must publish under **O.C.G.A. § 42-4-16** (HB 1105, the
  Georgia Criminal Alien Track and Report Act of 2024)
- Files: **323 report documents** (296 PDF, 14 saved HTML pages, 8 Excel
  workbooks, 4 standalone images, 1 Word document) from **91 of Georgia's 159
  counties**, plus `report_index.csv`, the machine-readable acquisition manifest
- Unreadable files: none. 162 of the 296 PDFs are **scans with no text layer**;
  those and all 4 standalone images were read by OCR (see ETL consideration 2)
- Year representation: **inside the document**, not in a filename or a column —
  a "Calendar Year: YYYY" field (190 files), a printed date range (66), or a
  heading. Bronze filenames carry the resolved year, but they were *derived*;
  `report_index.csv` records which field each came from
- Filename-to-data year offset: none — but the URL path year is frequently the
  **upload** year, not the reporting year (see ETL consideration 4)
- Detail levels: **reporting facility** within county. Most filings are from a
  county jail, but Hartwell Municipal Jail and East Point Police Department
  file separately; Fulton has both county and municipal filings for 2025 Q3
- Percentage scale: no percentages anywhere. Every statutory field is a count
- Checksums generated: 2026-09-08 (report_index.csv corrected; the 323 report documents are unchanged since 2026-09-07)

## Source Provenance

See [`_provenance.md`](_provenance.md) in this directory for the full account.
In brief: there is **no single source URL and no upstream dataset**. The
statute requires each jail's supervisor to post the report on their own
jurisdiction's website; nothing collects them centrally. Every file was found
and downloaded from the publishing jurisdiction's own site by the sweep in
`src/etl/immigration/ga_jails/discovery/`, retrieved 2026-09-07. Per-file URLs
are in `report_index.csv`; the human-readable register is
[`docs/ga-quarterly-detainer-links.md`](../../../../../docs/ga-quarterly-detainer-links.md).

## File Checksums

Generated: 2026-09-08

| File | SHA-256 |
|------|---------|
| appling_2025_q1.jpg | 12455ede2139848365d7185a9664b3b54ffb1b17a22b382e2b2df2dd1ddf23c6 |
| appling_2025_q3.jpg | fa927e586ae45a00dc3d1f9d599d8e0123ab3f2220cb0a4d9dce9e5fcde375b2 |
| atkinson_2026_q2.pdf | 3bcfa7b42bbd3925ce2c6d66afab693818ce6764d1e5350bd1bd63f8300cf82a |
| baldwin_2025_q1.pdf | ab3a02cf304e558cccb851600d72d5d5c7f52558f46d3fd313990257d265023b |
| baldwin_2025_q2.pdf | 25a75ea58aff0f1386a289e06c90cd0029b5463e977b588603966aa7913a7a63 |
| baldwin_2025_q3.pdf | cf241e11fd6cd10891ca26d3db313585f878e4f18d1cfbd2df3150737a6c604f |
| baldwin_2025_q4.pdf | b3a41d0d0287214cb3f07d802a2c11d0e7bbaf4990762d8eb397d45291461e0d |
| baldwin_2026_q1.pdf | a33368bfc9a86ebbfba2455867dd9048e78ea50d5b41bdeb84e9038d36ac0ec5 |
| banks_2025_q1.pdf | afd26e691bc019c30bb136391f9973238a560d7175197889e30182ef56bc4c94 |
| banks_2025_q2.pdf | 7a19be46a516804ff80962edad82c6e05232f035b93a6ea9bb8feb14d3912e72 |
| banks_2025_q3.pdf | 80a7fd7320e7cf7afd8795bf661eed301870f23c575029bc424fc05d0f18f3db |
| banks_2025_q4.pdf | b2e6f223973e560ce2d659abeac075b5cdce8caa68e7b648abaa4cc86a3519c3 |
| banks_2026_q1.pdf | 8a436fe19ee19ac6a393478a1e15c4673f1f341744677e43a195419d56c7cd43 |
| banks_2026_q2.pdf | b6df56c053db6b7f1fa003334d3d526dcf6e961dc86ecaf5bd5dc5ae2e24b885 |
| barrow_2024_q1.pdf | 2caf1af1a062932927149929f8ffa42b87f8a202f0c68d29a573701d6ad89db7 |
| barrow_2024_q2.pdf | a7b130751171897f087cf8c247e1a6fa2c6dcb11c6128412e4e6822dee028798 |
| barrow_2024_q3.pdf | 28a66440746adb1feb4407a917e318b4a7f6e5328ec328fdc5861742834cea35 |
| barrow_2024_q4.pdf | 32c69a4962aff045633e02b5ff5602b6a41e66d3590da778576435cacadeb535 |
| barrow_2025_q1.pdf | 5dc1744a4a076630fd59407414c6b9635be6cb840e88441f9d7642fff7597ecc |
| barrow_2025_q2.pdf | f1f900dfdf6aa917d64601fd079f282ae9487a1c1798542ac767effbdd64160b |
| barrow_2025_q3.pdf | c0f841feb0596eda1ca62004408a413dbd6ecacb786ed6be54c8f427aab1b04f |
| barrow_2025_q4.pdf | 4589e05f07ff436835c81effcdfd92f2cd899e84f4432b99e2eb77b157ad6021 |
| barrow_2026_q1.pdf | 3a9bde6e4ef4e302dac84a4e928cda4bca22fdabcc9b368d57c7e39528a8afdf |
| barrow_2026_q2.pdf | f521c066fafb0b062b9594f97fdee872dc5de62151f61bfb033470e4622f4eb5 |
| bartow_2024_q4.xlsx | fb3efe72f50950929b2902abd070ec02efc483e3dcb944be8f5db7611d8d1377 |
| bartow_2025_q1.xlsx | 2a79a600251113639bc9f608db881095606340660926d024870a99c9085d2203 |
| bartow_2025_q2.xlsx | 0d042f39d383e48d8a3b973c8885f7b26fe99852bb70d4142707d514931b8fb5 |
| bartow_2025_q2_v2.xlsx | b572cee4692da20f9070cecdb0ed807b58dda498b43781aa47cef36458f16677 |
| bartow_2025_q3.xlsx | 5032561ad97eec3f45e9b6ff8c93aa0f0e96a396db21003e2661fed648890bb9 |
| bartow_2025_q4.xlsx | 38b81b54d9e6b0a5d53359398b6dfa57cebac9d5787eba77dca1fcf93a627ffc |
| bartow_2025_q4_v2.xlsx | 83808bb274579a1f671a1ffb7d366e8ea1fc4b0407e1f016ea43c18af073878e |
| bartow_2026_q1.xlsx | bf6fcb46d2355954407b0710968fb34f4fc9f655dbff4fc71bd546f2ddca1b12 |
| bibb_2025_q3.pdf | 24639b2cd00d805bf36a3273873fc65ceb2624caa1228eee4157b30934d95a4a |
| bibb_2025_q4.pdf | dbae25cc0b4a7bf5addec5d1898d57b8e82f3edab72674439f275318fca162a2 |
| bibb_2026_q1.pdf | 4b0ba21b4cc996263bdc58069b05b0736c3e224a467eb9456d28d5b4e7d1e9e2 |
| bibb_2026_q2.pdf | 42b22fbf536bc5fb1152847f1cf7e5912e4029432c725a879a0ab40604c89c6d |
| bleckley_2025_q1.pdf | 77dc2b10539902f2147d98460b28c73f4f8cab47fed1383d7412791ef553993f |
| bleckley_2026_q2.pdf | 0ee5953b373906ee5897113679ea798fb0f786c7953168b7ba5bdedfa19cb73f |
| burke_2025_q1.pdf | f2bf0e7636410757e7f028d8c4de37ab7fa5f36f3067bb6e7742c64355655a86 |
| burke_2025_q3.pdf | ff9482c71cacc473e0b3d492d152afc5c5edccc3e98d5eab7f7c7c2a79427766 |
| burke_2025_q4.pdf | 37e11c462a0800cdf06427652eaba77a3b33edfc0dfe67839bd0a4bb0f6eceaf |
| burke_2026_q2.pdf | ee4ce0dcd8ae383830c39b3c0f71e75beb9220d5c5d45f99e53f12b63b7abfcc |
| camden_2025_q1.pdf | e983f34ba9935953811c8ce36535c7b2d939f7bcba83f503209302fde534f3d8 |
| camden_2025_q2.pdf | a226973a77cd3386e371dbe66a2c607174419fdb1518cb079254fd040d1b40a2 |
| camden_2025_q4.pdf | 5ea8c8d7fdf502ee5ee8cbbc4a7f6e8272f10bc61ea51bfbde9fbfa03f0fde15 |
| camden_2025_q4_v2.pdf | a0fa796fe4105dcb2435c816bb745224e83fa12adaf926d28097bc3f0d8777fa |
| camden_2026_q1.pdf | e83b038f33333ac18ff548f5d2b0805fc963992259dd1ad1057d988cca197cdd |
| camden_2026_q2.pdf | 957cc6a485131d2aad68f251fd8b1d2a4f2eeb47d685af1e523c8f67ebe79b95 |
| candler_2025_q1.pdf | 14160c9187a449e515b48bfdc5d2909ae16fdad947a9cfecde76a14f299543a9 |
| carroll_2025_q4.pdf | ad1fdea8355744b67367abe4255c63271e4b1a7d1f8566e2d040fc044db435b6 |
| carroll_2026_q1.pdf | 5f832a2b69d27efb95a01ed09feeaf51c5ebbe0d9286018d2923b3bf62722fa0 |
| carroll_2026_q2.pdf | 31f8b0640e2c2b753a908600d3b7c90b8b8dc59175f1d86e430c7dcb9765acbb |
| catoosa_2026_qunknown.html | 24c10e70253a8988405ad95ed7aa3b621657b4f282ec86b5408c5bf965bcb13a |
| chatham_2025_q4.pdf | b29ca8ef4e9c0a776feb3c2e7112b4bb33138a99ecdbf64d05c39e68f8b36c46 |
| cherokee_2024_q4.pdf | c27cab2cb496018be87e66776cd6ea193535023f1e47e1052981edf47a023943 |
| cherokee_2025_q1.pdf | 14a9aa03c9e429002b057338960212411f55bae9998c197f9163c7dbf7d7b9e3 |
| cherokee_2025_q2.pdf | 280d34c3be608212d928f955cf7231e1a86c39a0dfbc7c2377856e10fefa863b |
| cherokee_2025_q3.pdf | a0c57c264eeb7e1eb6e1c19afc29a8e92ecb6cdf5b59314d36c6651dc8a34c21 |
| cherokee_2025_q4.pdf | cd79627bb7db424d0bedc9427293b2b62b712e174f34e48b7a88044090fd4ccd |
| cherokee_2026_q2.pdf | 72f83c048df340f1a3901ec98734a30f93833d6b5781cb83325447570932a1de |
| cherokee_2026_q2_v2.pdf | fd9df6d3b375b1087138ef57557f2c21e01f8dcb7dca29dca4337f7389f35cfa |
| clarke_2024_q4.pdf | 0524db2b7418701416d1f555ff760de708f97de8eae42d0d6c950c31363583e9 |
| clarke_2025_q1.pdf | 049b502365a6fed694bb3f0c7a39752ddfd9fb4a566a44b741e40c9012e13767 |
| clarke_2025_q2.pdf | 8cc562b8fb7771ab2f9d375c6d6277591fe10cb797bebdc44fdce1e68284266b |
| clarke_2025_q3.pdf | d2fedaf73c809bdfb8bff0117b82c422b9492341671db2a3cdd9b75896c91f1d |
| clarke_2025_q4.pdf | 9b431f214ea65b61a6c0d969b0a8b96b253a4c42a8e8dc675e7f9b91520ee028 |
| clarke_2026_q1.pdf | 6a94eb90336a7256c2e004d44faac0a7dc12d5827504da5ca95f0b9612a7ed7b |
| clarke_2026_q2.pdf | 0a128f04cf46b5dd5faa1227b13aa6a280fecf1b76ac9cd0ea39490ca1e60013 |
| cobb_2026_q2.pdf | e93def11e7510c5a58ccc367eb3f1525b9b659a3546c5bf2ffe959df05bd9831 |
| coffee_2026_q4.pdf | b0ea1452cb2a4b41121ab030f41648a5fdc70b53658b80c5472257aaef336feb |
| cook_2026_q2.jpg | 7309c02b843dc08ffacbbb728e1628ab05c06e24627ec3c73da3132d6211dcb5 |
| coweta_period_unknown.pdf | 4950d69a2ffcc282e5f47483c772d2d27a1b47c13206720c0f541dcf7b5560e2 |
| crawford_2026_qunknown.html | 21ec1b8a165149e78140171af902dcc0c28dcaef1119506a406e4c1a44cd974b |
| dade_2025_q1.pdf | 6e26ef6b41f8ba2b398f7797c50fa894b1ba4663f92032b6aa724e73ad5c88bb |
| dade_2025_q2.pdf | 44cdddf9fda8b0a315e9b19288dd07b7dc51ca41ff0af7fff393c0941954a028 |
| dade_2025_q3.pdf | 0ff5a20318dd456cb35a92f77542ddb4a14649b6fb3f15c741a4a28431d0a029 |
| dade_2025_q4.pdf | 1f6441fd881287c48b524b05934070840ad730521e55462119122ec222e3a064 |
| dade_2026_q1.pdf | 20b6f90e672be6a84dceddf6b6ea41e4620eddb5f178d855b5133f63171d6010 |
| dade_2026_q2.pdf | 50d801bbd636599bc5a5545d66ee033f05877cf3ec8695dd9d776caf5c6ca77b |
| dawson_2025_q2.pdf | c37e3313b037bdf9651459889ec2af755d06e899f7540d9a2cded524a7bec1bc |
| dawson_2025_q3.pdf | 1e0ee10fe4b34a22cf31d228fd87b88a633d3cde3bd51a438f6f01685394c92c |
| dawson_2025_q4.pdf | d938a3d9d9310101b807e8c3eeaa76107a48f881bcb908ee1ec2000a000b5df7 |
| dawson_2026_q1.pdf | df8571995b804aae2d00fa5791a81a858fb85dc3279a00a9239f1a5beb424a79 |
| decatur_2025_q1.pdf | 8ee271bd1c16cadb3527bd14cd2f8fdf7aa1f73371f60c0679297416c1d9798d |
| decatur_2025_q1_v2.pdf | cbd30595032bb0bac98b72a89bf85d121b3146f01310850b907fce42aaddb94a |
| decatur_2025_q3.pdf | df6512f1ee5991db52b2d08623788b70b9c7fb5e15efcb4b0ca88cf0e09a87bd |
| decatur_2025_q4.pdf | 6b505c65771f41e4c95cfdb72744be255942fa3cdb40f8d57244f1675e0071f9 |
| decatur_2026_q1.pdf | d593be0b3c96788907b3347bd530c1d90658d7608d4fdb3f1c4bbac17050ab12 |
| decatur_2026_q2.pdf | b847d3a7ee89ca09fc07498f0f7bbf14866eaa430b0cdba90f33ed7b5ae45f17 |
| douglas_2025_q1.pdf | 6f37a7d805a4bd88b49830f1483f4a1621a280bd7a0a8409fd1211da2e7555ec |
| douglas_2025_q2.pdf | 0c852584fee73b31c527f1fc144f6ee5fb27ea948477bc20c0c1d83962e8d24e |
| douglas_2025_q2_v2.pdf | d3a9910b2342dcb29e96cba4cfc6cbc698e95a2be3d834163358407bd9560937 |
| douglas_2025_q2_v3.pdf | de6dbbbf62362c87319d727d939219dac087a4ca4bcdef366232e3892efcd6b2 |
| douglas_2025_q2_v4.pdf | def4aba07ce3c4e4d35a62586b82d9e4b77e156b83bc08be036be4f791567b0a |
| douglas_2025_q3.pdf | 1b58450f07b29254e46cd246a616d0c8664b0784dbcd090264a47946b95146ff |
| douglas_2025_q3_v2.pdf | bc0c7a4f54e0bb00e36761792c14a080f096dc8c28b6519831ba782133fffdde |
| douglas_2026_q1.pdf | 4e8338f538d35f9977c1c1831323224ab7a5fddd72074918fb24f372254efda5 |
| douglas_2026_q2.pdf | 58195538d2551ef424b9fd8f2b69d1699adbb878e9ee22f3f2684a6e7225e41f |
| effingham_period_unknown.html | d426218d1da02b3c18732753c2ed96dc02ccdcde677a9124bc74303d6632893f |
| elbert_2025_q1.pdf | 1ed86f74031fd7b68264a3778ede011fe1f650e7e1fcf6b3679aacaaf2973fec |
| elbert_2025_q1_v2.pdf | 33f5895c4e90b704b8853063973a9676aac8cb5498542d5c42be3872f7e56cbd |
| elbert_2025_q3.pdf | 9b3af82c4b5873cb9ea023b28f2baf92edc909e1e2803f0ab9bbe2cdf8c243fc |
| elbert_2026_q2.pdf | 2d4451aa5728342e6524859f0a6530075504c27f2e3b83d462755b99887eb718 |
| elbert_2026_q3.pdf | 5fd520ec3120a0ed2c49d21e0edf8de79dc8474f15b679791829768409b24126 |
| fannin_2025_q1.pdf | 7ded8c112d99dfef3fb7fef1ecf3f2372bfaa283787b4a103c2e9f6da697183e |
| fannin_2025_q2.pdf | eeac8eacc9bbb139c6ff713bf586febce84ac1d52dd2581ff85444521accf383 |
| fannin_2025_q3.pdf | b984d9bad57f93c950f80a30b89b21350e2c93809498b0e978a370e9d00ff8e6 |
| fannin_2025_q4.pdf | 0ab068dc579261924a70928d893b80b3abf28d49c29b06312aad292df24b7aae |
| fannin_2026_q1.pdf | 560e16f704f3d731478a89800592cfc5a7197f9778e4a2d3189d79aeee146412 |
| fannin_2026_q2.pdf | 0ef609a10bb61eabae2fe7bd0d8b503b61fd474d9235e50a79d5605e34f1e168 |
| fayette_2025_q2.pdf | 23a01843d65dc6b78cbca1f8cc911bc88ce22652aab51f6a88e3b5e91e00e8e7 |
| floyd_period_unknown.html | b873a3a5ad1ca6f21dfab1c6ca6507298087a8d0ec8b9c1bb5ffd9d29d50dc95 |
| forsyth_period_unknown.html | 03c96833d7fbbebd15170f2074fd47c742c03e6c280120353a9992e969f47894 |
| forsyth_period_unknown_v2.html | 3ec643a4f50c4d86f3b9020a1a77ee6689fe215ad7fdbbbfaebe80699d31bebe |
| fulton_2025_q1.pdf | b9ec03e76aa8f5f8f3c32629e01638d4110d52866ba8024974932fe1c8264669 |
| fulton_2025_q2.pdf | ecbd4aae302db4d382cdde193d7ed33c4182f2316ce234ec9629299fd298d770 |
| fulton_2025_q3.pdf | 0e053e131b0732c8e0e6911ad5845364c9bea93515cf8cb561712440f8c167d1 |
| fulton_2025_q3_v2.pdf | f242392f75767b12c29bb076bedd78e347c9c9575e9079b78e054d728500a86f |
| fulton_2025_q4.pdf | 1fa97a1e9e1a41031c2920d3694dc341e5269ee09f85d64b44449b41de779944 |
| fulton_2026_q1.pdf | db7e3f8c4e6052709fca8556cbba8cbb1c01129e2368f35affa1af8233aff580 |
| fulton_2026_q2.pdf | 6c2f7ccfcfdc87251393154c798414cb1930656e1f169529655c8ecf38f9175c |
| gilmer_2024_q4.pdf | 7c4c4deb6dcf0e28a612b72ec509d82a4ae9486d9a87d5a6f26eca2bfb02378a |
| gilmer_2025_q2.pdf | 9ca16a72eb92527a7a24931ae06fa5d7d7ef5430a6d2a5ecf629936c4888e2ee |
| glynn_2026_q2.pdf | 4104eaf839bd540977d8764e13b0aa613a94f59930712cc2c5353f23bd4a1525 |
| gordon_2026_q2.pdf | ed951a1a5f85213b73e1fca9969d6ad3206964ef214405900d8cf2aa46af6dea |
| greene_2026_q2.pdf | 4d6321efbb61ce66a17ef6d4c43c4cecad93edb52f4f719d787f0bc343aa9911 |
| gwinnett_2024_q4.pdf | 3e79fdac80149ba2c6fd426d759ff071a752a2ee47811e6ea8195932d6244b4b |
| gwinnett_2025_q1.pdf | 0846ce8e1da83aabb8ff9eacf4b65c59b18cedf5d0a8df7f938f09aee4856691 |
| gwinnett_2025_q2.pdf | 6e84d800f16968120920cf1eaba63c9cdfd521efdabc04a71ec4642b737a43d5 |
| gwinnett_2025_q3.pdf | 7afed06df0b2a1ce1fcf487cf64e10d38599e5ab4e22e051ecaa13b6f304b1db |
| gwinnett_2025_q4.pdf | 662e2eca88b350aae5ac732f960f88dcc4d0ebaf0c8100f0cd66b8681c54c88b |
| gwinnett_2026_q1.pdf | daa03d04db909e345ef9ff4182d0466c4b4195dea5501ad8d23e954a18d76679 |
| gwinnett_2026_q2.pdf | 94a016cfe53e4c5cf8653362b3711a7f27ea972e39b4b71ad268bc8fc9500ccc |
| habersham_2025_q1.pdf | 3aff83042d203435d6246fdf6c3a03805ab6ed51c43cd981d8076a03866265bd |
| habersham_2025_q2.pdf | 21c4dd77df5dcfcd2c80e3fd8a5b7e6576d4ffd4b4c3747f4a29fb5327c6ba66 |
| habersham_2025_q3.pdf | a01ac484abbc8f9e47629cd724d04a02144c6c2b2bd97f40a030ca5f09418c2e |
| habersham_2025_q4.pdf | ac071beedf7fb8a54072ad37aca2886fa9cc0b8d690d1cee9739f788e20e3278 |
| habersham_2026_q1.pdf | 61efa8ff6510e3b3f6eec720e7731f974fa7a510d2e0c8922c2f563d9f26c6d2 |
| habersham_2026_q2.pdf | 532f203aca756beac41e96b05dd8586046961ea286035908abf6bbcce2df6400 |
| hall_2026_q2.pdf | ddff229b26dd365d23f14dc31f2d3ca8afa813ce7a8331ca86e9407fd2d1fa84 |
| hancock_2025_q1.pdf | 7100acc9dcc750dda124c1f11cbcddcba760e2b256d2cb201e13647b4d02c7ca |
| hancock_2025_q2.pdf | 84448b735451b65f3607f24115817fb2097d2911aba8e8e99d1f7934ce5be32c |
| hancock_2025_q3.pdf | 0b0fe28f7114f5eb2c67cd5b1398d747311843f862bafa261e4f9eeaaaf6a521 |
| hancock_2025_q4.pdf | a2e5b289bf96e298d0de4b477f5040572ab2b47d249c4f237cb07e8d504dae10 |
| hancock_2026_q1.pdf | ce3a4b1729bd60fccddee1e49903489e78c1bcf770dcd576443ae732fc103803 |
| haralson_2025_q1.pdf | 536ae963d19829946ac6ef8a55e86773b10365ab0c9d9be4b647b788c8744d48 |
| haralson_2025_q2.pdf | 79b247ebe45b61507548f90ff7b5c19b0d294a9eb396541a1eb5ceb9a3fe6de3 |
| haralson_2025_q3.pdf | 0ac5ad41d2b41baee5ab27bdae9e452685b8878d2ab1dd462bb36893cffa3108 |
| haralson_2025_q4.pdf | 4ed0285b30dd3bd0527f8f2707851dbfe7854fa44bc761710a10fac437fad98f |
| haralson_2026_q1.pdf | 616052cf0f817049264afd573f5751b3b5e0a2d0203a5b8b966e08ecdae3e552 |
| haralson_2026_q2.pdf | 3d5801902a9cfe080c736541358bce46a3b3f97f33cc2ab3eeb216f8c9783861 |
| harris_2025_q1.pdf | a5a38c34a02a76b513c326aa8788d66595af4b444016d2ae875acbc8e1cef48c |
| harris_2025_q2.pdf | 1587415446837342fb189c9e78967e6db619843c7bcdceb7c7ad51de1e0df4fe |
| harris_2025_q3.pdf | c20f5ed0bc579cea12810ca64f23acb5c666b876d60a59c94079b5d718a1f438 |
| harris_2025_q4.pdf | fdb38baf368264f0bb80d79d236619337db35cc0a6198efcb3ca59a89f3e5d83 |
| harris_2026_q1.pdf | 288cb7e4cc7d8ea98e4471853e7faa8a261c46e03f023a10d143d86d1fbc2d89 |
| harris_2026_q2.pdf | 286cd600f501ec6065b760d4701f12bded517115726c7fae67174cb0c483ee14 |
| hart_2026_q2.pdf | ba391d98585c8c0fbe373009079cfe58400f802a3dc0c37bda62fd3ad9650ba2 |
| heard_2025_q1.pdf | 7c62005f4d629e3440fb096e33064d87731dbec7d1cba15f6e91fe03b3cd9328 |
| heard_2025_q2.pdf | 530e8213ab6194fd9ff21cbcda314cb3ec939f3242e14c648eff8260803bdf92 |
| heard_2025_q3.pdf | 934b8a2f9e7d6084c272a89947ee27ac850ff3f83b8762660e7b3bd63b44e303 |
| heard_2026_q1.pdf | 0d5cfe3c64767ea0a4400b1291ec3405ce527079beff20538e72a39e5ab55147 |
| heard_2026_q2.pdf | 6979c8580e10876d2aa9be7c7086c340be154ed06dbb983f9c2337670601d4b2 |
| henry_2025_q1.pdf | 1e20cf6ead194866cb512228314337a73c2a31001a828ff71ea246824c02d476 |
| henry_2025_q2.pdf | 935b9bd137f1ec8b2aff443be2d5aa7dda0ef3c3b1638a38ccb08d59c43b3b9b |
| henry_2025_q3.pdf | 4a5e98091139fdf2ef4504dbe3b14abba1544ccbaf656d66d31828b6ae8069a4 |
| houston_2025_q1.pdf | 6add455974e85c7d4fff238c12428c749eb6742b67d491d359cab6321a2888aa |
| houston_2025_q2.pdf | 725807f0f5045053744fdef793c42fc4c211a4dc338cc27209d4049df96f422d |
| houston_2025_q3.pdf | 7e1dc0c6c791baee4042f4ef0891cce15c426fe6de67cf0524ecf5aac46fa4e2 |
| houston_2025_q4.pdf | 7a9c3a868ce8278ff4a53b6d07e995ec87021fff7cb3318a30a13a27de04bf25 |
| houston_2026_q1.pdf | 59b352b18db42057863b698c809cc0d31f8ba525cea16b99d97b5c2e1ac1d905 |
| houston_2026_q2.pdf | c5414bca2e4988de34b26b7b290c0c46537e0b8d44a2235099a461f7e5489d94 |
| irwin_2025_q1.html | c28e988c8eeeab6a8039e005afd12d9395b7e9dcd71d4505477d29acd228f266 |
| jackson_2025_q1.pdf | ce1d2c4b115d704395b3d94b7966b26d17186b18ae1f1834a2b25254ffd5ef56 |
| jackson_2025_q2.pdf | 2040965a3bfde3ab17949fd13cc05f6f819e9f1646042b264a260db8727e26f5 |
| jasper_2025_q1.pdf | 74facbb5a7cc28f83f777467a4766ff176e65678783abca5c2d6122009ae7e45 |
| jasper_2025_q2.pdf | cdf9eaa9ad25531e5cfe3e9b6db3c672f49f71a9c8993c8ba673774c93e2fd6d |
| jasper_2025_q3.pdf | aeba3cba36a1c4469c759869b2952f377f726a61d6075e2a64dd396d30019e93 |
| jasper_2025_q4.pdf | e9aa9fd8d2d8b673b5354949d792b8d607d3e19917af07f3ceb357a34ad1c998 |
| jeff_davis_2025_q3.html | ea51c67cd70218db9d88d1c7c21bcc76fead63f2488048242ddfc43055a12ee5 |
| jeff_davis_2025_q4.html | 604c42ad99441f24741a7a7cce92c948a0d897a9345e2b62c6f23357c5310bc7 |
| jeff_davis_2026_q1.html | 769814350ed88cd61e38d40f3cfe8d31fb56e19131419bf7a4afea2a5225e425 |
| jeff_davis_2026_q2.html | f03242e2e7e63731e504c2a2282136a92ec6dcea48e164b94d0add0ae291f19d |
| jefferson_2025_q2.pdf | 772a03b0a4469c604fd81e513758cdac95d829e05e8dbead265bd9fbca0a7ada |
| jefferson_2025_q3.pdf | cc67353c4065d224bb5f9ceb5cadec4cbbdbab4672b0acc4cf31be225d021477 |
| jefferson_2025_q4.pdf | 6b4ee00044d7390779e11fb885ba45725abeb9b4e73bb23a284e187a72c39529 |
| jefferson_2026_q1.pdf | 1647e67e5970712b10f19e45ace3135660924c19103ce8c9371f2f24afd2f177 |
| jefferson_2026_q2.pdf | ac8b04f1450b27d755024c28d9a6b9301bc72cbabf1bce629841c6bfee7436d5 |
| johnson_2025_q1.pdf | b77a739a6cfe720e61f348a94cc9a72c39d778ff9ccedff076a95029f4160669 |
| johnson_2025_q2.pdf | 8487846216bd97b780fdb35d5851ec0ed23b61fabba05d43869bada3ad847fe9 |
| johnson_2025_q3.pdf | f1d6215d3f19c595150f0d3abc4d8414ae5475ff3d56479777e85541d93f2e06 |
| johnson_2025_q4.pdf | 70cf11af02a803f41fa641a32e606ec6f3bddbb9b605e79fead5d25515895f8d |
| johnson_2026_q1.pdf | 8c947680313a0c1823777f84c89193b14e601254c51191c9f24b1800b4dc7b1f |
| johnson_2026_q2.pdf | 7befcf54701db8e58ce79c61667b3b6b6a92889843cdf4a6292b413cd1f405c5 |
| laurens_2025_q2.pdf | 892ccc26688466c678f64bcf7eb2c5df18fa93c47e1c0771637bb0fcc0d95fbd |
| laurens_2026_q1.pdf | 863c21f097ed09047ca7e8806078aeacbd62e726474c4f6ce1d771cb5f844b18 |
| laurens_2026_q2.pdf | 6ecd7c8b3ca1fac2f37e0b7ed3e9fa5e4c36cbe88eb6c292e6aa0c586f71bedf |
| liberty_2025_q4.pdf | cea78074ff1f5c0b00fc5023b4964fb3a4a1b7517ae5218f7fba73ad6089934b |
| long_2025_q2.pdf | bf6136339898956218d8d5158b4daaa4d02f9d595a9e528f5a42853ee336baff |
| lowndes_2025_q1.pdf | ed5225d1bec2eb51b990dd8a2b52cc2c4870dc7eadeda0641b35cad02b8fbc25 |
| lowndes_2025_q2.pdf | 216903aa9da8c7b2fdbdd399e1b076844755180d7b06efbb50e1a0d143256bfb |
| lowndes_2025_q3.pdf | 1e3c8b54fd7fb27782e73b82c00730f1c85890c29631e038b1603e524cb9b031 |
| lowndes_2025_q4.pdf | 755dfcc0b37a298f3bd7d817e6a624e0b201736bddf059434d33bfa70b85045b |
| lowndes_2026_q1.pdf | ae407cabaadddc7f0f597e2079c542a3c5477d6c12940ed0932f53aac1116248 |
| lowndes_2026_q2.pdf | c13dd21f87acb19ee2baab6ca6a8fead4189eec0f3209ab5457e7bd61a45e61b |
| lumpkin_2025_q3.pdf | 3336670ed95179cd381ff3657dc7f5eb627d3dde6c38db3e41aab57f6be796a5 |
| lumpkin_2025_q4.pdf | eae47983c785d1d404cae4634ddb649613cdd90de91c4a1b09d67ac6c5505448 |
| lumpkin_2026_q1.pdf | 2b032f8ddb05722ccf2bcb3007e470a392ee22a145064002dfd00205d035acd0 |
| lumpkin_2026_q2.pdf | 9a750d1f271145ddfbe5be8c5969c404fe724d8995d9ca3d5655bd547e369d6d |
| madison_2024_q4.pdf | 7f1f32022eb146759009bfe0ed530cf0dc3230a712296cebc287b6aed26398ba |
| madison_2025_q1.pdf | c1756a8ee80de92f25da2d14d59701a538c6968a32c4b61f6f22a35dc8039919 |
| madison_2025_q2.pdf | d05630cd6700cf641f1b52406c66a2bc77239b4a13a406e5f6bd4b0781c7548e |
| madison_2025_q3.pdf | 81b5b1c5f4b36072738ec2d4be764073d1eb1535897820ede6bdb581c770a01b |
| madison_2025_q4.pdf | 96344c585fe83949fb405395c98bc2a819e20337d4136ee3c68a829c3a699429 |
| madison_2026_q1.pdf | 2f5c1f280f6ebd4813490973874c0385a1695418f273b141c0506599688c1e76 |
| madison_2026_q2.pdf | b98e5f9ded86759ff1dc0c4fc5d68187b240b19cdc71168071ec086ddd64a444 |
| marion_2025_q1.pdf | 19ef56e666e36f3be3e0a40fa7ac851749d06e50d3a2584a0ab3ddbaf6762d70 |
| marion_2026_q1.pdf | 2eaaf7ca63c6e181bee2ea1c02fae989e15e2576d4b27d7937c681bee8b8666b |
| mcduffie_period_unknown.html | 1a73b5ea6066a4e79b18050419ea01507db1aa9b5a6e259acdbe98c137c9116c |
| monroe_2026_q1.pdf | 04ac55dbb9bc8356384340fd89a6cd4957f9e3dab17065c593294e1996e00a94 |
| monroe_2026_q2.pdf | 86f7875ad025cab9e120048b2f50a8094c5f4feed5148dbfcd242267be0804e3 |
| morgan_2025_q1.pdf | 32ef3496e7a1c3be84447f3f4b414969a624891434f7e6ce4a00c6c06d836603 |
| morgan_2025_q2.pdf | 31991f1b975a47d9fc2e79441e7bb46a208de4ac00165b0d23c070aa35b67a44 |
| morgan_2025_q3.pdf | e2d9133fd579ea1da8290137569f5ea15a58ffe08420c79ff5cadd74abe299e3 |
| morgan_2025_q4.pdf | 75daa82134ddde08f1fb294021b4c42f2e5359a458d1a5d8900781328e04fb3b |
| morgan_2026_q1.pdf | ba166f2d8980a7342fe9ad962fada5761dfc09b055dfc5fe89f846e48ccd0bd5 |
| morgan_2026_q2.pdf | 9f52f9e8eca3e9a5dad7de65d95e2a1bf44e8c193614c917fda082685e18a69f |
| murray_2025_q1.pdf | 3d8569aa08c45627994229907067026831fe50ddd8b871294e2403701685df47 |
| murray_2025_q2.pdf | 7772086d8d17d7423004ce4198047b3d28c19e7b5329159c99c96a1f1073d434 |
| murray_2025_q3.pdf | 359a2567f4466642162b9e8155c8031fb6b5e85bff9757871ec66f7496e72102 |
| murray_2025_q4.pdf | ab8a9fb96db1639ded60d5ee11df80815518c73250a60f8293d942324ac6952a |
| murray_2026_q1.pdf | d94d842a2af92f6e14adc0d86ddac8865fc505ce5ba2d53adbd0216e4ae7388f |
| murray_2026_q2.pdf | 121969586f2623782fa7921975104ab341d6340647c4bb3e129a04c1e07cd521 |
| muscogee_2026_q2.png | 167cdb53b9a72d48587956ad0c79e4ca043da6e1b8959d3162b6681087fa9482 |
| newton_2025_q1.pdf | de3101d2e6f2dd5a4b3d9c695bb0670e4e572fbe615c795d4010b4a20511f3f0 |
| newton_2026_q2.docx | 93991c7cd01040b2a7c625d73756b3633f337013420f1e4f4f58275f138b4a78 |
| oconee_2025_q1.pdf | 2e041153a6f9eb453e19dfdc2e44fad061e82a36a4a86e91cdccdf58df826543 |
| oglethorpe_2024_q4.pdf | d65068ca2be1f90f49e78850fd5ca501b7d484e34771cb69304f67d7d8ec4fe1 |
| oglethorpe_2025_q2.pdf | f0f3d4f06ddc438b2e0fa254a7eac51d21d3007a96395d6febddce468bd9dd67 |
| oglethorpe_2025_q3.pdf | c9549a71d177cfba1e1e8c0796b91279b702d7db2935bc748582f8f104e1018a |
| paulding_period_unknown.html | 79efc7dc1d78e476edf03c6db24a19ca794430ab2a483854189e4491c9e63c1f |
| peach_2025_q4.pdf | 61c3d700dc0323f679ef96e8a79f5fd8c69a6a12e69f9c5c144722312f1819ce |
| pickens_2025_q1.pdf | 21377e995b726786182906cb0bb91ae4fb2b3fc65285a3ee3feaef12ecdc79ef |
| pickens_2025_q2.pdf | a780d9043b5f572882182c7c3572525be0d892106b1d00924d1bcae8708128e9 |
| pickens_2025_q3.pdf | 4610a5b01e65849dc7077fe3fcf4ea67d4ab957d56241b4eeca77f91bf6c4379 |
| pickens_2025_q4.pdf | 7abbf1152bf295b06c3a0f1ce80fc0428cd5571bd8d197589c552c630c15456e |
| pickens_2026_q1.pdf | e1a228603574c64977f67510bd234862b8c1b8b155df970f01a480fcbfeb43b6 |
| pickens_2026_q2.pdf | 1f159cb49e985d5fbdda5d56fb73dbdfc0a1c2ddbaccd6465bb8de05ec303960 |
| pike_2025_q1.pdf | c60763d2518545981358228c766391be7a408a5a20a5e55481ab71ffd045b442 |
| pike_2025_q3.pdf | c8a50c441fa2299595266449c729fbdb855cb0c52f26dd9dfeb79c1ca8829527 |
| pike_2025_q4.pdf | 3d01352dc2fee1b3dabf1ddabe2ece81706355e1e33f0cf7555359cfd9644673 |
| pulaski_2025_q1.pdf | 8dac4b3ee2696cd86754c9169f0d0a25e30e8f5f22724daf4b07963231c0d7f5 |
| putnam_2025_q1.html | 50a228d3b4a4629aa22bea3bdcc82da1b0f6d04755400f9917b46e5290ba18be |
| rabun_2025_q1.pdf | 136c5cfda9d0f1071d89a46c7de60bbfeff4e6d0dee556b3c74643524b5b9ed3 |
| rabun_2025_q2.pdf | 39e336c86bcf8de6d7c0dac3ad0f1881b0c59fa95660695d12002f94ea0f5c64 |
| rabun_2025_q3.pdf | 5afc0b8382b741c8144520ff08d7537f5cfff93bf147383cc3518961c089f797 |
| rabun_2026_q1.pdf | 4ef0c17d26fb01fe113c0ac5c42f54b90a4a51e2680b2393095d580549b9cc3c |
| report_index.csv | a98b0b685ff575acb679eed9d8e128520719e2f9b55bc83bbc6f50568cfb0302 |
| richmond_2025_q1.pdf | 85bd16e6802b8fa5a76c48f9e17705b441fc6f50d7307acf7f0f0b8719f3ef6b |
| richmond_2025_q2.pdf | 8a7313dcf98173fc7c22a6a5d7358a308bc094ce70a85d54157da885c91c1664 |
| richmond_2025_q3.pdf | 53c359cf074c5a44144e34d19765f15361f8826d3d071a7f2a332aa1abab18de |
| richmond_2025_q4.pdf | dda6b1ff961b5b911b59b423024a570d52dd554180e17682f337aa9b2606a94a |
| richmond_2026_q1.pdf | 283c40165397243f60edbb102bbbb993b1622ce7f3a83e3b06cdf1b7d04059c9 |
| richmond_2026_q2.pdf | 1e3e06af127858fc26a6949bfe4771432a798974f85fe07024c9dec6b89bf9dd |
| rockdale_2025_q1.pdf | 31f1d6bc1bdead303dce5e0f63fceaea583c96e5ae10d77e342b8ae16c294942 |
| rockdale_2025_q2.pdf | 882e168a5860f7b4b69c95a6823f41a6483de3b41b6b3064319a3c81b521156b |
| rockdale_2025_q3.pdf | 7477c50a417a3c3e0f8304c9b44fb1c45640f2876f2ba722ee9ffddc95b06a8c |
| rockdale_2025_q4.pdf | d85bdd1b03ef459fda52e1e567f5498cf74dde038c47ff42ee865c98cc4e2f41 |
| rockdale_2026_q1.pdf | ba4acd095342ef30b1187ed299d035182d747c145c7c2302389f7c2c4b0c8b3e |
| rockdale_2026_q2.pdf | 99d8986c0beea254e569b2f014f7146d12b23d258808e2e1ac3e9b1059896c46 |
| spalding_2025_q1.pdf | daf574199978b7166b3905b44685de73a69db23de8e2f29d272cb113050ae5a9 |
| spalding_2025_q2.pdf | ed4205c7e55219ee72e7d7f7eec0a0d7e665cb85b3e9264bcf57417c125753b0 |
| spalding_2025_q3.pdf | 3fc948d9ab9d2af4bf72e1b014e00e37b02d4010e8aa51092936c080294d9ffa |
| spalding_2025_q4.pdf | a19a38f56a6c70ddd17da4cd8966a0b0a3bb08aa789100b62292f216fca6d967 |
| spalding_2026_q1.pdf | 8c0fd4ddab889943728050934615968ac081c193294e9c93e771f80ac9baf8d9 |
| spalding_2026_q2.pdf | a9fb0643618b28aecdc034ffd8645f446b5582ce470f8e0a845be121a4230135 |
| stephens_2025_q1.pdf | 73073813438f568a86f05b81d21e21807be76535ada26ae6d70bff12a6020fe8 |
| stephens_2025_q2.pdf | fa647c910a49b1cd6f80acceee5ed400386e0909c039e5377f63156e6e527f3e |
| stephens_2025_q3.pdf | a983ca0c66f7ec76911e1feb6a3afd3530e68f3c63d3643ec0ad7d1ac9fe1dfb |
| stephens_2025_q4.pdf | 7d48ed2743fba65022c2f2f5ad63e024e9b462c324d5c7abc3356af9ad89e908 |
| stephens_2026_q1.pdf | 0f2092eedd4eaff0bc2b59b4e2650b2630780ed9ed13c4af72303403d0e41378 |
| stephens_2026_q2.pdf | 8cc1ed15c2591778b726c9b6c576b69c37aac62e22d15025834f1c9c057afa23 |
| taylor_2025_q1.pdf | 002716663d168c456b8dcf7265858523422f2d9c7bce3c4b952899e70a1ee8f8 |
| tift_2026_q2.pdf | a58f411ffe77fefa61b5d083902ce30727d48859c73b160f18890b8c1764c0a4 |
| troup_2025_q1.pdf | b433f8367182dee2fe59f6591f7ed72dfe881c3b4215165d48080c49134514e4 |
| troup_2025_q4.pdf | 3e994fad543c0941d313e10359a677be6c7c2d41ec4125032c909f24fc6341c9 |
| twiggs_2026_q2.pdf | 4933a7e6b5944f2067babe7865db9111ec2bb26331302aa410031f37c60ceabd |
| union_2025_q3.pdf | 82d99680a05b3516609aa70e37a3b55646b62cb9cf416f3bf5fe9d357cf2e772 |
| union_2025_q3_v2.pdf | 9e356cf1b7b5e8aaf3f78c80dba35730ff99383db50506e3ed9253acd81d48e6 |
| union_2026_q1.pdf | 326abf8b775d09334f7730fe6f3eb470d4582609fecbb8562cc64910cd2f4050 |
| upson_2025_q1.pdf | 6a10561dd316e08aace8465c01bb2f8765c54a6ddca7fad34c10ff6182437b84 |
| upson_2025_q2.pdf | 46b92877f7d10fa743420fe7ab838ed785e8ea34fca7e6ed4cf4424594759561 |
| upson_2025_q2_v2.pdf | 6bf2224e68ffe409ff515ae46d82ed36800c27f0cb66af8ce06bd06393d33b0b |
| upson_2025_q3.pdf | e105681dd3b42623484ba4f0afe57a4bd6306ba1f894225ea1cef5f83354c711 |
| walker_2025_q4.pdf | 8d954ac314077ba3b4c9c3ebeddedea942abc6d9c6d6161efdb11067f43a5007 |
| walker_2026_q2.pdf | 2dc2f68d6606e53db4e8361986c143a034b078a21366e62d48eabd960c27b62d |
| walton_2025_q1.pdf | 3ced9d21bd846173ba68a2649f66c7b0dacadee4b410976b003aea73c4b95118 |
| walton_2025_q2.pdf | 4353fdb440da54e58b29c0a428a49c16b1a5ae661412a5a273bbb050c0d48e51 |
| walton_2025_q3.pdf | 1e1926a18b525f80269680648b3e1ff649f1f526ef6ded429243e6838ca6d4f5 |
| walton_2025_q4.pdf | 1ac5460b0a1ea83fdea9732bc2014012171e298af8c8952d9ab2582bdb978ce3 |
| ware_2025_q1.pdf | d94ee772d69f861da837ef9b24c17e05bcc6706daeec2fa44b84e5ab41747b47 |
| ware_2025_q2.pdf | 35035db8b9d89cb09b33c0d87260fee78b73c4f70e2719cc290c17e80494642d |
| ware_2025_q3.pdf | 597ce708d0238b86500d4cd11fa3cbdbe248251fb4923bc162c6d042bb10b155 |
| ware_2025_q4.pdf | bf3a75f9c01d6c7d4ec5b97c0c2c2946a04e4d0fec0b1e58dde683e9b8264d0d |
| washington_2025_q1.pdf | 2131482aabdb2c7ea593a9d5dd20a22aa73314ebd2b97b435927d5ce96cf1dde |
| washington_2025_q2.pdf | 1c62d3904ad144cfead0eddc6c01c11fdbb03257ddc29c2a836f8298f53add34 |
| washington_2025_q3.pdf | 21d62419ebf651c5de1336d0e38082bad90c31fa8489c1d396292ef153c9d4cf |
| washington_2025_q4.pdf | df0ef044cd5af310b18e89ee3c35b9c3ba7a44e7ee011aa8dfeb012dbf71a3b9 |
| washington_2026_q1.pdf | 9265fd11fc35f05cf85de5f7c2b4131856a1d17052fc5a5ca1ccd8ab36d0a412 |
| washington_2026_q2.pdf | 156ff16ad2db99e12ae3158f470de1373f57dd48658ce4922f516c31ab405a2e |
| wayne_2025_q1.pdf | e9c78de81f405671445ea477a60446a621938f639d95879505b16609436e9931 |
| wayne_2025_q2.pdf | 0307765c583f9e093d12fae7438a523bad7296d8253cda3c1a2be4d380f36b5d |
| wayne_2025_q3.pdf | 465ccd6180f77b2efd8734c3c0796afd0cd9eece3b487454c1514394bcfa7ef8 |
| wayne_2025_q4.pdf | 3fc962e7e8307baecc79afbac4877b3dff2d45ad9ab1b97d6ace366dce314bac |
| wayne_2026_q2.pdf | d2d09a2adc752a18fcefd52fd54da281e5beb9ae71b443a39e8ba9626546b0f2 |
| white_2024_q3.pdf | fd058ab583ba774ffb5eb0f3f91b0319c518eca1887ece5f00e23938d1d63eb3 |
| white_2025_q1.pdf | f9f132d76a4dbd981f7a204f74e4399ccdfc21e212b22df4198e4e02aef67374 |
| white_2025_q2.pdf | 08689fc69e77caa80f3cc1bd7caf8575061f8226e22bd9754b2caf25d14e8b66 |
| worth_2024_q4.pdf | e66d51dca9ff8bf6e1055df45fbcf2cc41dfa4088f0047c86d55c4349bdbfc0e |
| worth_2025_q1.pdf | 655da5e02ad716d435f537b4e4ab8bdbd106624fc3ad24a3992f98f637f20133 |
| worth_2025_q2.pdf | 0719607d55a576e9e031e32035ed937277b1623751ca6736b521df6d74e281f5 |
| worth_2025_q3.pdf | b7db32425ada01bb738036a9941d87fc85ed9aee9d322d27df02c1eeb935e13a |
| worth_2025_q4.pdf | d0f9c4edf25b2f1ffa0850046dfb5205beb329086b1efb99cf0a5305f374a2f1 |
| worth_2026_q1.pdf | f8fd98073b6221d2ef419848f803dbf9381b3292659feee19bff69a55fae0609 |

## Summary

The count of **ICE immigration detainers lodged at each Georgia county jail,
each quarter**, alongside the screening funnel that produces it: inmates
booked, inquiries sent to the DHS Law Enforcement Support Center (LESC) about
foreign-born inmates, responses received, and responses saying an inmate is
unlawfully present.

This is the only recurring, official, **local-facility-level** measure of ICE
detainer volume in Georgia, and the only one that also reports the *screening effort*
behind it. That pairing is what makes it worth having: a detainer count on its
own conflates how many removable people a jail booked with how aggressively it
queried LESC. Fulton ran 89 inquiries against 5,480 bookings in a quarter;
Coffee ran 714 against 714. Without columns (1)–(3), those two jails' detainer
counts are not comparable, and the statute is what forces both to be published.

It is a genuinely different measurement from
`immigration/deportation_data/ice_detainers`, which counts detainers **ICE
says it prepared**, nationally, from a FOIA release. This counts detainers
**the receiving jail says it got**, and it is the only source that carries the
denominators.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | One inmate's passage through a jail's § 42-4-14 immigration screening in a quarter | `num_inmates_booked`, `num_lesc_inquiries`, `num_lesc_responses`, `num_responses_unlawful_presence`, `num_detainers` | `num_detainers` | `quarterly_detainer_reports` |

All five are stages of a **single subset hierarchy** over the same event —
a booking screened under § 42-4-14 — and each is a subset of the one before it
(`data-cleaning-standards` §2a, subset-hierarchy criterion):

```
inmates booked  ⊇  LESC inquiries  ⊇  LESC responses  ⊇  responses saying illegal alien  ⊇  detainers
```

`num_detainers` is the key metric: it is the terminal, most-informative stage
and the reason the series exists. The four upstream counts are its subset
context, not separate measures, and a one-sentence summary needs no "and"
between them. No split is warranted.

## Eras

There are no year-based eras — the series is under two years old and no file
changed shape over time. What varies is **layout across jurisdictions**: the
statute mandates the contents and says nothing about the form, so each sheriff
built or borrowed their own. Eight families account for all 323 documents.

### Family A — the de-facto standard form (210 files, 58 counties)

The layout most counties converged on, apparently copied between offices. One
page:

```
                    <County> County Sheriff's Office
             Georgia Criminal Alien Track and Report Act
                        Quarterly Jail Report

Calendar Year: 2025

  ☐ Quarter 1 (January, February, March)
  ☐ Quarter 2 (April, May, June)
  ☒ Quarter 3 (July, August, September)
  ☐ Quarter 4 (October, November, December)

Compliance with O.C.G.A. § 42-4-16(a)(1) through (5)
Quarterly Information                                                    #
Number of Inmates Booked                                                718
Number of Inquiries made to Law Enforcement Support Center (LESC)        61
Number of Responses Received from LESC                                   33
Number of Responses from LESC indicating Inmate is an Illegal Alien      33
Total Number of Immigration Detainers issued by USDHS                    16

Compliance with O.C.G.A. § 42-4-14, pursuant to O.C.G.A. § 42-4-16(a)(6).
Under penalty of law, I do hereby certify compliance with O.C.G.A. § 42-4-14.
Name:  M. McDade
Position/Rank: TAC
Date:  10/1/2025
```

Counties: Baldwin, Banks, Bibb, Bleckley, Burke, Camden, Coffee, Dade, and 50
more. **116 of the 210 are scans or standalone images** and were OCR'd.

### Family B — jail-management-system printout (6 files, 4 counties)

Atkinson, Jasper, Tift, Ware. Machine-generated from the JMS, headed
`Inmate Totals for House Bill 1105`, with an **explicit date range** rather
than a quarter checkbox — the most reliably parsed family:

```
Inmate Totals for House Bill 1105   ATKINSON COUNTY SHERIFF'S OFFICE
Immigration Status                  GA0020000
For date range from 04/01/2026 to 06/30/2026
Total number of inmates booked during the date range: 203
Total number of inquiries made to LESC: 23
Total number of responses received from LESC: 5
Total number of ICE Detainers issued: 5
```

**This family omits § 42-4-16(a)(4)** — responses indicating an illegal alien
— entirely. It reports four of the five counts, not five.

### Family C — free-text affidavit (34 files, 7 counties)

Barrow, Clarke, Dawson, Liberty, Murray, Richmond and one other. Prose rather
than a table; the five numbers appear as a bulleted or inline list, with the
supervisor's attestation in the first person. Barrow's is the fullest example
and the one that shows the risk: its labels are `Inquires` (sic),
`Responses`, `Detainers / Confirmations` and `Total inmates booked 4th
quarter`, and it appends an annual total and countries of citizenship that no
other county reports.

### Family D — agency letterhead memo (31 files, 8 counties)

Carroll, Cherokee, Fannin, Gwinnett, Hall, Henry, Madison, Oconee. Printed on
the office's letterhead with the numbers in a bare list. Gwinnett's states its
period as **`The report period is from March 31, 2025, through June 28, 2025`**
— month names, and a window that is not the calendar quarter. 23 of the 31 are
scans.

### Family E — HTML table on the web page itself (14 files, 10 counties)

Catoosa, Crawford, Effingham, Floyd, Forsyth, Irwin, Jeff Davis, McDuffie,
Paulding and Putnam. **No document is published at all** — the numbers live in
the page. Three saved pages accumulate several quarters; the others hold one
period or serve as an undated current report. Paulding's shape is typical:

| Quarterly Information | Q1: 2025 | Q2: 2025 | Q3: 2025 | Q4: 2025 |
|---|---|---|---|---|
| Number of Inmates Booked | 931 | 947 | 901 | 907 |
| Number of Inquiries Made to LESC | 41 | 31 | 35 | 907 |
| Number of Responses Received from LESC | 34 | 30 | 34 | 13 |
| Number of Responses from LESC Indicated Inmate is an Illegal Alien | 24 | 22 | 32 | 12 |
| Total Number of Immigration Detainers Issued by the USDHS | 9 | 17 | 32 | 12 |

The saved HTML is the bronze artifact. The four accumulated pages — Forsyth's
past-reports page, Irwin, Paulding and Floyd — are flagged
`covers_multiple_periods = yes` in `report_index.csv`. An accumulating page
has no single artifact-level period, so `stated_year`/`stated_quarter` are
left unread for them; each must still emit every displayed period. (Irwin
predates that convention and still carries its first displayed quarter.)

Forsyth's page is the same idea with **different fields**: `Immigration Alien
Queries`, `Warrants for Removal`, `Immigration Alien Queries Response as
Illegal Alien` — its own vocabulary, and one column (`Warrants for Removal`)
the statute does not ask for.

### Family F — unclassified (18 files, 7 counties)

Camden, Clarke, Cobb, Douglas, Gordon, Twiggs and one other. 12 of the 18 are
OCR output too degraded for the layout to be identified automatically; they are
almost certainly Family A or D. They are kept and must be read by hand or with
a per-file rule.

### Family G — Excel statutory report (8 files, 1 county)

Bartow publishes `.xlsx` workbooks rather than PDFs. Seven use a prose-heavy
worksheet with an explicit date range and the five statutory totals; the
current workbook uses the standard checkbox form in cells. The headline totals
are stored values; three older workbooks also contain `SUM` formulas in
non-statutory detail sections. The current workbook is internally contradictory:
it is signed 2026-07-01 while its form still says 2025 Q2.

All eight workbooks have one sheet named `Sheet1`. They are presentation
worksheets, not rectangular tables: the used ranges vary from 29×9 to 230×13,
with merged cells, blank spacer rows, the report prose, statutory totals,
signature metadata, and—in several versions—additional detail below. Parse
label/value cells, not fixed row numbers, and load with `data_only=True` so the
cached results of the few detail formulas are visible.

### Family H — alternate partial statistical report (2 files, 2 counties)

Chatham and Glynn use short statistical summaries instead of the standard
form. Both report bookings, LESC inquiries, responses and ICE holds/detainers,
but omit the count of responses indicating an inmate is an illegal alien.
Glynn's `Foreign National Statistical Report` also omits the compliance
affidavit. These absences are source omissions, so the corresponding gold
values must be NULL rather than zero.

## Fields

The statutory fields, and how often each is actually present across all 323
documents.

| § 42-4-16 | Field | Present | Notes |
|---|---|---|---|
| (a)(1) | Total inmates booked | 94% | The denominator for everything below |
| (a)(2) | Inquiries to the DHS LESC about foreign-born inmates | 97% | |
| (a)(3) | Responses received from LESC | 100% | 322 of 323 files matched the field |
| (a)(4) | Responses indicating an inmate is an illegal alien | 81% | Absent from Family B and the Chatham/Glynn alternate reports |
| (a)(5) | **Immigration detainers issued by ICE** | 99% | The key metric |
| (a)(6) | Sworn affidavit of compliance | 82% | Prose, not a number — not a gold column |

### Label wording, by frequency

The same field is written many ways. A transform must match on all of them.

| Field | Wordings seen (files) |
|---|---|
| (a)(1) booked | `Number of Inmates Booked` (262) · `Total Number of Inmates Booked` (67) · `Total Number of Inmates` (75) · `Booked into FCJ` (1) · `Total inmates booked` (10) |
| (a)(2) inquiries | `Number of Inquiries made to Law Enforcement Support Center (LESC)` (181) · `Total Number of LESC Inquires` (25) · `Inquires` (64) · `Immigration Alien Queries` (2) · `Inquiries to LESC-ICE` (1) |
| (a)(4) illegal alien | `…indicating/indicated Inmate is an Illegal Alien` (173) · `Responses from LESC-ICE (Illegal)` (1) · `Immigration Alien Queries Response as Illegal Alien` (2) |
| (a)(5) detainers | `Total Number of Immigration Detainers issued by USDHS` (197) · `Total Number of ICE Detainers issued` (7) · `Detainers placed by ICE` (1) · `Holds placed by ICE` (1) · `Detainers for Immigration & Customs Enforcement` (2) · `Detainers / Confirmations` (4) |

Note `Inquires` — the misspelling is in the source forms, not a transcription
error, and appears in 64 files.

### Fields some counties add, which the statute does not require

**These do not go to gold.** They come from a handful of counties, are
defined differently by each, and publishing them would imply a statewide
series that does not exist.

| Extra field | Reported by | Files |
|---|---|---|
| Total foreign-born inmates booked | Cherokee and a few others | 28 |
| Country of citizenship / home country | Barrow, Gwinnett | 35 |
| Warrants for removal | Forsyth | 9 |
| Immigration status and offense breakdowns | Gwinnett | — |
| People ICE actually took custody of | Barrow | — |

## `report_index.csv`

The acquisition manifest, one row per bronze file. It is bronze data, not
documentation: the transform reads it to learn which county and quarter each
document belongs to, because **nothing inside most documents' filenames says
so**.

| Column | Description |
|---|---|
| `file` | Bronze filename in this directory |
| `county_name` | Georgia county the filing jurisdiction sits in |
| `county_fips` | 5-digit FIPS, FK to the global counties dimension |
| `county_source` | `report_text` (read from the document — 281 files), `hostname` (34), or a confirmed `index_page` (8) for generic CDN URLs |
| `facility_name_in_report` | The agency name exactly as printed, OCR errors and all |
| `stated_year` / `stated_quarter` | The reporting period resolved from the document or official source context — known source contradictions are not silently corrected |
| `year_source` / `quarter_source` | Which field the period was read from: `calendar_year_field`, `date_range`, `checkbox`, `filename`, `heading`, `spelled_out_heading`, `signature_date` (the certification date, where the form states no year), `url_path`, `unknown` |
| `statutory_row_repeats` | How many times the "inmates booked" row appears; this is diagnostic only because statutory prose and page sidebars can repeat the phrase |
| `covers_multiple_periods` | `yes` for 9 artifacts: 4 accumulated HTML pages and 5 PDFs that bundle 2 or more forms |
| `file_format` | `pdf` (296), `html` (14), `xlsx` (8), `image` (4), `docx` (1) |
| `text_extraction` | `pdftotext` (134), `ocr` (166), `html` (14), `xlsx` (8), `docx` (1) |
| `source_url` | Where the file was downloaded from |
| `alternate_urls` | Other URLs serving byte-identical content |
| `found_on_page` | The index page that linked it |
| `sha256`, `bytes` | Retrieval integrity |

## ETL Considerations

1. **There are no columns to read — the transform is a document parser.**
   This one is 323 reports across eight layout families and five file formats.
   The transform's first job is to turn each filing period into one row of five
   nullable integers. Budget for per-family extractors plus a hand-verification
   pass, not a `read_csv`.

2. **Just over half the PDFs (162 of 296), plus four image reports, are read by
   OCR.** Their text is *approximate*. Observed damage: `Wauarter 3` for `Quarter 3`,
   `JGapne County` for `Wayne County`, `001/06/2025` for `01/06/2025`, and —
   the dangerous one — **values landing on different lines from their labels**,
   so a naive label-then-next-number parse silently pairs the wrong number with
   the wrong field. Gwinnett's Q2 2025 OCR shows `Total Number of Inmates 6543`
   followed by three label lines with no values at all. Every OCR-derived
   figure must be verified against the rendered page before it reaches gold;
   `text_extraction = ocr` in `report_index.csv` marks the 166 artifacts this
   applies to. Consider re-OCR-ing at higher DPI, or a vision model, rather
   than trusting the stored text.

3. **The reporting period must be taken from the document, and the document is
   sometimes wrong.** `report_index.csv` records what the form says,
   deliberately uncorrected, so the transform must reconcile a
   self-contradicting form against its certification date and either override
   it explicitly or drop it. **Two** filings genuinely contradict themselves:
   Coffee prints `Calendar Year: 2026` with Quarter 4 ticked but is certified
   `001/06/2025` (January 2025), and Bartow's current workbook is certified
   2026-07-01 while retaining `Calendar Year: 2025` with Q2 checked. Neither
   period had occurred when the sweep ran; both are resolved in the
   transform's `PERIOD_OVERRIDES` with the evidence recorded on the manifest.
   Jackson is a third case, but the defect is in the publisher's *link text*
   ("2026 Second Quarter") rather than the form, which says 2025 Q2 and is
   signed in July 2025 — the form wins and no override is needed.

   Elbert was previously listed here as claiming 2026 Q3. It does not: its
   forms tick Q4 2025, Q1 2026 and Q2 2026 respectively, and the 2026 Q3 claim
   was the classifier reading the quarter off the *filename* rather than the
   ticked box. Corrected in `report_index.csv` on 2026-09-08.

4. **Never take the year from the URL path.** WordPress serves reports from
   `/wp-content/uploads/YYYY/MM/`, which is the **upload** month: Baldwin's
   Q4-2025 report lives under `/2026/02/`. An early version of the classifier
   did exactly this and mislabelled a run of filings by a full year. Prefer, in
   order: a printed date range → the `Calendar Year` field → the filename →
   a heading. `year_source` records which was used for each file.

5. **County attribution comes from the document, not from where it was
   found.** The per-county web search returns the same well-indexed pages for
   every county queried, so attributing by discovery path is worthless — it
   labelled Fulton's filings "Bacon". Read the county off the report header.
   Two traps in doing so: DeKalb's affidavit carries a notary seal reading
   `GWINNETT COUNTY`, and `thomastonupsonrecreation.com` is **Upson** county
   (Thomaston is its seat), not Thomas.

6. **9 artifacts cover several quarters at once and cannot be one gold row.**
   Four HTML publishers accumulate quarters in one page — Forsyth, Irwin,
   Paulding and Floyd, the last of which stacks a 2026 and a 2025 table under
   year tabs and was mis-flagged `no` until 2026-09-08 — while five PDFs
   bundle two or more standard forms (Burke, two Decatur files, Newton, and
   Upson). Decatur's bundle carries all four 2025 quarters and Newton's
   carries six pages. The transform must emit one row per displayed (facility,
   year, quarter), not one row per file. `covers_multiple_periods` flags them.

7. **Family B omits § 42-4-16(a)(4) entirely.** Atkinson, Jasper, Tift and
   Ware publish four of the five counts. That column is NULL for them, meaning
   "not reported", not zero — it needs a `null_meaning`.

8. **The counts are not comparable across counties without the denominators.**
   A jail that queries LESC on every booking will show more detainers than one
   that queries almost none, at identical underlying population. That is why
   all five counts belong in the fact table and why `num_detainers` alone would
   be misleading as a published figure. Say so in the contract's
   `limitations`.

9. **Watch for step changes in the inquiry rate; they may be policy, not
   error.** Paulding reports 41, 31 and 35 LESC inquiries for 2025 Q1–Q3
   against ~900 bookings a quarter — then 907 inquiries against 907 bookings in
   Q4 2025, and 912/912 and 901/901 in 2026 Q1–Q2. Read alone, Q4 2025 looks
   like the bookings figure copied into the wrong row; read against 2026, it
   looks like the quarter the jail began querying LESC on every booking, as
   Coffee does. The responses row does not settle it (13 responses from 907
   inquiries, against 34 from 35 the quarter before). **Do not "correct" it.**
   Preserve the published values (`data-cleaning-standards` §4b) and record the
   discontinuity — consideration 8 is why it matters, since the inquiry rate is
   the interpretive key to the detainer count. Nothing validates these forms
   before publication, so expect more of these and resist smoothing them.

10. **Coverage is partial and uneven, and the gold contract must say so.** 91
    of 159 counties, 323 reports, and few counties have a complete run from 2025 Q1
    to 2026 Q2 except a handful. A missing county-quarter means "not
    collected", never "zero detainers". A user charting statewide totals over
    time would otherwise read the sweep's reach as a trend.

11. **Barrow filed three quarters before the law required it** (2024 Q1–Q3;
    § 42-4-16 took effect 2024-12-31). Those are real filings and are kept,
    but they make Barrow the only county with 2024 data for those quarters —
    do not let them create a phantom statewide 2024 series.

12. **`report_index.csv` is bronze the transform depends on.** It is
    checksummed with the reports. If the sweep is re-run and it changes,
    re-run `/bronze-data-structure` so the checksum table matches.

13. **Municipal facilities file too, and county-only grain already collides.**
    § 42-4-16 binds "a county jail **or municipal detention facility**". The
    corpus contains Hartwell Municipal Jail (`hart_2026_q2.pdf`) and East Point
    Police Department (`fulton_2025_q3_v2.pdf`). Fulton also has a county-sheriff
    filing for 2025 Q3, so `(county_fips, year, quarter)` is not unique. Prefer a
    facility-grain table with a manually canonicalized reporting-facility key;
    if county grain is chosen instead, the transform must deliberately sum every
    facility in the county rather than pick one.

14. **Hartwell also shows how far a form can drift from the statute.** Its
    first row reads `Number of Criminal Aliens Booked: 1` — not total inmates
    booked, which is what § 42-4-16(a)(1) asks for, and a completely different
    denominator. It also omits (a)(3), responses received. A parser keyed on
    "booked" would read `1` as this jail's quarterly booking total. Fields must
    be matched on their full label, not a keyword, and a per-file sanity check
    (bookings ≥ inquiries ≥ responses ≥ illegal-alien responses ≥ detainers)
    should be an authored quality check, not an assumption.


## Gold Schema Classification

There are no bronze columns; the table below maps the **document fields** to
their gold role.

| Document field | Gold Role | Gold Name | Notes |
|---|---|---|---|
| County of the filing jail (from `report_index.csv`) | fact_key | `county_fips` | FK to the global counties dimension |
| Reporting calendar year | fact_key | `year` | `pl.Int32`; calendar, not fiscal |
| Reporting quarter | fact_key | `quarter` | `"q1"`–`"q4"`; the domain's `month` key does not apply — these are quarterly by statute |
| § 42-4-16(a)(1) inmates booked | fact_metric | `num_inmates_booked` | `unit: count`; the funnel's denominator |
| § 42-4-16(a)(2) LESC inquiries | fact_metric | `num_lesc_inquiries` | `unit: count` |
| § 42-4-16(a)(3) LESC responses | fact_metric | `num_lesc_responses` | `unit: count` |
| § 42-4-16(a)(4) responses indicating unlawful presence | fact_metric | `num_responses_unlawful_presence` (the transcription record `readings.csv` keeps the identifier `num_responses_illegal_alien`; the transform renames it on load) | `unit: count`; NULL for Family B — `null_meaning`: "not reported by this facility's form" |
| § 42-4-16(a)(5) **immigration detainers issued by ICE** | fact_metric | `num_detainers` | `unit: count`, **`key_metric: True`** |
| § 42-4-16(a)(6) sworn affidavit | not_in_gold | — | Prose attestation, not a measurement |
| Canonical reporting facility | fact_key | `reporting_facility` (proposed) | Required to distinguish county and municipal filings; derive through a reviewed mapping because `facility_name_in_report` is OCR-noisy |
| Facility name as printed | not_in_gold | — | Preserve as source evidence in `report_index.csv`; do not use the raw OCR string as a key |
| Signer name, rank, signature date | not_in_gold | — | Named individuals; also the only evidence for reconciling a misdated form, so it stays in bronze |
| Total foreign-born inmates booked | not_in_gold | — | **Not required by § 42-4-16**; 28 files, ~10% of counties |
| Country of citizenship / home country | not_in_gold | — | **Not required by § 42-4-16**; Barrow and Gwinnett only |
| Warrants for removal | not_in_gold | — | **Not required by § 42-4-16**; Forsyth only |
| Immigration status / offense breakdown | not_in_gold | — | **Not required by § 42-4-16**; Gwinnett only |
| Annual totals printed alongside the quarter | not_in_gold | — | Derivable by summing quarters; Barrow only |

The defensible gold grain is **`year` × `quarter` × `county_fips` ×
`reporting_facility`**, one row per filing period, five count metrics, no
demographic. A county-only derivative may aggregate facilities, but the raw
fact table cannot use county-only grain because Fulton has two facilities in
2025 Q3.

### Note on the domain's `month` key

`src/etl/immigration/CLAUDE.md` gives immigration fact tables a `month` key
after `year`. It does not apply here: § 42-4-16 is a **quarterly** duty and no
filing reports a month. This topic carries `quarter` instead, and adding it to
`IMMIGRATION_DOMAIN_CONFIG`'s key order is a prerequisite for the transform.
