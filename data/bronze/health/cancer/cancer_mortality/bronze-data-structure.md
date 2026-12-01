# cancer_mortality — Bronze Data Structure

## Overview

- Topic: cancer_mortality
- Source: cancer (NCI / CDC State Cancer Profiles, Death Rate Report for Georgia by County; deaths from the NCHS National Vital Statistics System public-use file, rates by NCI with SEER*Stat)
- Files: 336 CSV files, one per form-valid cancer site × race/ethnicity × sex combination, all for the single pooled window 2020–2024 (the only county window the site serves)
- Unreadable files: none (each has the title, a `County,FIPS,...` header, 161 data rows, footnotes)
- Year representation: not a column; the window is in the second title line (`"Lung & Bronchus, 2020-2024"`). File names carry codes only.
- Filename-to-data year offset: no year in file names; data window 2020–2024 (retrieved 2026-10-24)
- Detail levels: state (Georgia, `13000`), county (159), plus a US row (`00000`, named `United States`) in every file
- Percentage scale: trend columns are annual percent changes (signed, 0–100 scale); rates per 100,000
- Checksums generated: 2026-10-24

## Source Provenance

(copied from `_provenance.md`)

- **Source URL**: one request per file, template (shown with the codes of `death_c001_r00_s0_a001.csv`): https://statecancerprofiles.cancer.gov/deathrates/index.php?stateFIPS=13&areatype=county&cancer=001&race=00&sex=0&age=001&year=0&type=death&output=1 — each file's codes are in its name. Listed on https://statecancerprofiles.cancer.gov/deathrates/index.php
- **Retrieved**: 2026-10-24 (UTC)
- **Method**: scripted fetch, `src/etl/health/cancer/download.py`, paced 1 request/second; only form-valid combinations (checked against `/j/deathratesDefines.js` and `/j/deathrates.js`); every title/subtitle pair unique (no coerced requests).

File-name legend: `death_c{site}_r{race}_s{sex}_a{age}.csv`; codes as in `cancer_incidence` except: the mortality form has no `400` (female breast in situ), so 22 sites; no stage. Sex-specific sites: female 055, 057, 058, 061; male 066. Childhood: 516 → age 016 (<15), 515 → age 015 (<20); all other sites age 001.

Counts: 17 sites × 6 races × 3 sexes + 5 sex-specific sites × 6 races = 336.

## File Checksums

Generated: 2026-10-24 (all 336 files)

| File | SHA-256 |
|------|---------|
| death_c001_r00_s0_a001.csv | dacda243ca9ea60d007ebd41b41d2868aa090fa42d9dfef82ce6dec7d3d6d565 |
| death_c001_r00_s1_a001.csv | 8005683fd1bfc579c08ac2c1ecdd47be5a00e759c9a523babcddd655af4987f4 |
| death_c001_r00_s2_a001.csv | f2dc30571c7fb8051111939a6ee4b3025353ea475105a234d474b5f523cbd09b |
| death_c001_r05_s0_a001.csv | 2ee61dfa730ea022bce94793e43e191c857a71fe9f9eb97118c5eb7aa55c92f7 |
| death_c001_r05_s1_a001.csv | 5c3a5f595acc988c2a09e1be62681086fac323346165f3cf9c0128223d8bdafb |
| death_c001_r05_s2_a001.csv | cc07794218f5ad848e4ec8765b63e4ced2157d0bca18e4aa8efb86564c535f24 |
| death_c001_r07_s0_a001.csv | 6bdd426ec93be44ff29a1f3594f97fddd50c74fead4ef54af2986bb136d261da |
| death_c001_r07_s1_a001.csv | 6b02daaee9b7a383226aeebf8983df865ee73ce34d4de21fbe954287d3a9da99 |
| death_c001_r07_s2_a001.csv | 7bb0a8619ce99a1a94d18ef09e3e13d9fae027fa390890946d26bdc33ee0c2cc |
| death_c001_r28_s0_a001.csv | a2d94f201983faa65513da244ed4bbcc5ee74a00c7915911531d4991fd3b59ae |
| death_c001_r28_s1_a001.csv | 9bb09e1d152647a7df44fb1bd9d1ea838508aeec4f499a29e184ec572d81ef46 |
| death_c001_r28_s2_a001.csv | e99753dc103882128fd01444178175e572702327b622211ec6efb618aa9bba18 |
| death_c001_r38_s0_a001.csv | 07546e78478291c9350c5fe335c1e065f9f2a6d65ecca2d4ecd2972efbfd2195 |
| death_c001_r38_s1_a001.csv | bd26bb21d5ba2fabfb9536e488981fc20bbaa8281174dd908750b09ee5b49e94 |
| death_c001_r38_s2_a001.csv | a24798156c47090d63cddc6de4531ed6a391f4e45e3e1d1ceafccee3ba7e1fc4 |
| death_c001_r48_s0_a001.csv | 6f5cb01242a8dfe80fd6531ff4a84f0c95605690089ba633404c51998799e6f6 |
| death_c001_r48_s1_a001.csv | f4c5c8158aa8693c67e800217f6593ab963d9a0cad0de02148f8841acb3b96ee |
| death_c001_r48_s2_a001.csv | f52130f6b44be5ac68782564b56ba3c0819d7d6c732fe1ac0703d25926e0a48c |
| death_c003_r00_s0_a001.csv | 231e06c08d35ffecea10e975c42de6810377ed0ffeae1f87131ee8dd6fb792ef |
| death_c003_r00_s1_a001.csv | eeba796bcf28219c6aacba7d78e8ef9999f4d6bce9fb73012ecdb24daf636f55 |
| death_c003_r00_s2_a001.csv | 1e3fd778665e15d6187065f590c692ffb4956b80a324ecd6daddc7c410e0f7d3 |
| death_c003_r05_s0_a001.csv | 601d5ee11df54fe708c9565d6195dea4a9c259202dc964a536048ed1c569290b |
| death_c003_r05_s1_a001.csv | 9916fe8ba3cf96221250999fd0588471cd911fef7edadaf7a03d4ce02ce09708 |
| death_c003_r05_s2_a001.csv | 16a771b02ad7e863332531c362b88992d6f8f518d2942fbb2e0cc44b9e2a5b2e |
| death_c003_r07_s0_a001.csv | 5a4289e9d1738d6d4f96b70f64064aa757d0de035489226b5c936704ac35e34c |
| death_c003_r07_s1_a001.csv | f943e405f5be2517644ecd573f0c9f3d0c8b31a58df80c77d7727438a3d84aac |
| death_c003_r07_s2_a001.csv | 1aa9c42f5d9e37940a22ca1168f974acf2e8fb0f4f881f395c5a170b87a0b474 |
| death_c003_r28_s0_a001.csv | 05838ec0cbf0e6773fc75099c2ee4159d3b09942b35ada5715586f579c64022c |
| death_c003_r28_s1_a001.csv | 328443d83a8da7911d8e67157fe4987aff77a27515ced047b33e92ed40b624d6 |
| death_c003_r28_s2_a001.csv | 7e3b6ac3439793903861ee7c70c011a9379ed8f5da5abb221c578ede51a93dcb |
| death_c003_r38_s0_a001.csv | af564310af3b6e7b66f69093d0ba12ebe730404a0515130061f3b7fc4c77c9a7 |
| death_c003_r38_s1_a001.csv | d9fda61a7daefa3c42ddbe07efcb44035e22d78280a4c94c0fc219f03594e099 |
| death_c003_r38_s2_a001.csv | cde3b19f1e886934d9cdd4d4ca5fc1c4679299c8f8633fd87cac4cdf6c267ba1 |
| death_c003_r48_s0_a001.csv | 59dd697d58b06540ac9334633ebbc556939215f495284ef36ccd538582bde5f1 |
| death_c003_r48_s1_a001.csv | b89fb866e8e4f18c468c1aa9f6d6c34c7b0870183aebf41f3639c0089f7b8f06 |
| death_c003_r48_s2_a001.csv | 6e357a8af924a46bde5701edc8b7620d17fe1d71feff0ef9fd6ba11190bf9b27 |
| death_c017_r00_s0_a001.csv | b8046c2704588e01a6e5e11173c99086ca39b273ca8984d8976af76598cbdbc3 |
| death_c017_r00_s1_a001.csv | 841095fb5763d8014237ad540cd313fd46dfadf2636ab3594b881c86aa355b35 |
| death_c017_r00_s2_a001.csv | 41c649200c248321e9429cff0e3c3a8ebfd5256b51c8838e53b1615a1516f7c7 |
| death_c017_r05_s0_a001.csv | 0209ce385e73361ae951b1ce4c436b6c943458a59a8528eacdb405a2035dc9f6 |
| death_c017_r05_s1_a001.csv | 5ecb49ded3d9d8b102f9012bd6c9bc5819b6e6c18a0c0552988079bb1eb1f9f8 |
| death_c017_r05_s2_a001.csv | 26a79afff9a381ff01e47fa8bc81518bef1e545aa4a28a5f5ce01dfb04ebfdb6 |
| death_c017_r07_s0_a001.csv | 52cbf2990a6f89219b6e717ada48b95120786ab7ce1259e83839102db3455865 |
| death_c017_r07_s1_a001.csv | a323d23fdc673afa2c0d601c00ed4a4f4546c2cd95ac7300bce1a1e706fff5d8 |
| death_c017_r07_s2_a001.csv | 569120c96b4aef6fdc280d026ccddd8e92b2679f627625c12de35ff7cb5820aa |
| death_c017_r28_s0_a001.csv | ddc6ad868faf89cef70fb294eae18762b737df3d5f3ff8c97abf6bb8f6976f92 |
| death_c017_r28_s1_a001.csv | c1cf5af4b2a3b93228b65b6bbff514e16432e9678a1f6aee4f417c68b743b415 |
| death_c017_r28_s2_a001.csv | 317e804f67afcec5067d5ff321406587cb047bdb785bb1a7105dec8d34df5a73 |
| death_c017_r38_s0_a001.csv | 6f6f1203460ac7c54a93064e63de4102e59ad9912c6a6dac1159ad1fea6a79d1 |
| death_c017_r38_s1_a001.csv | 6715225166fa7314fc1439d1d1d3d226abcf46bab5961b822320661565a3a295 |
| death_c017_r38_s2_a001.csv | 516e3d70ce8f30dba3e38b7f3f0ec53cfece9d9db5b7d92aa2f570a0251fd88c |
| death_c017_r48_s0_a001.csv | 56f78df7e084b5af2f4b4a49cd0f084a02ef56e38e19eb0d78f07d146530ed93 |
| death_c017_r48_s1_a001.csv | 38fdb631007813f72b67fc21d15d8b7a674c260f93297c5cf6960ebced11828c |
| death_c017_r48_s2_a001.csv | 6d4cc776fc5ef4da767aaf7138b97b9be01680034582ecb08bd48fa6917357e0 |
| death_c018_r00_s0_a001.csv | d03f9a75d925ffbc116b611206ab90928497272dcb16fad85ea743dc45955bed |
| death_c018_r00_s1_a001.csv | 5f2b63a9a95b44977072f45930f30a017152c06a8d7f6430fda2787279f984f9 |
| death_c018_r00_s2_a001.csv | 101cd7b40b3c6cdcee8263f68ef3fd69bd314065f44b2f3ab75ce227fffb7f37 |
| death_c018_r05_s0_a001.csv | 3e856856600f36a1e4e83bc656a16ea9aeda21552992368573a5fa5ea9a72e64 |
| death_c018_r05_s1_a001.csv | 8551570ca6e7e9b43c9ff7aead604f7440e141782f3f3fb20ec8b1389924a347 |
| death_c018_r05_s2_a001.csv | 21f2fe22fb7866d9a0e5a10d34dce38db21bd13ff216b62bd880c330d095c853 |
| death_c018_r07_s0_a001.csv | 237636809b7f064f20b68ddf4ada709e29cae4b56eec810242f551765ac9ec43 |
| death_c018_r07_s1_a001.csv | 9c4b99522a9da9bbde083f078cd511d936403044c5f3fecd17d2701b853fccf6 |
| death_c018_r07_s2_a001.csv | 82648e3fa83c04c1169b9b52a83abf7e0d22b33f65e0ae46e81e536a56802da4 |
| death_c018_r28_s0_a001.csv | 393bf42ae69f69c670e923860832b1cbd526dc5f14f72c2ae5422bd9bdf18daf |
| death_c018_r28_s1_a001.csv | 507bb75df1977af6f3613f504484d1f1b8b9ed6f05a287f0fb57301f22834921 |
| death_c018_r28_s2_a001.csv | b3ba1411a519b6d46ff4f74e52a5034bb11ba48a2c3bbceacf839447cc4c9f53 |
| death_c018_r38_s0_a001.csv | b7f14551829fed3aef4d329eee701b5b80b5764c43b620d2b6ec04b5848eefd3 |
| death_c018_r38_s1_a001.csv | 857492d4de83eb040bc3ddd0d23e147cc2e2f0c7a30fbae5f1a964de81b86374 |
| death_c018_r38_s2_a001.csv | 58e637aec74ae2d11789d60030d63f48ac138586653105d7a581d714916ac4ce |
| death_c018_r48_s0_a001.csv | 2d5b7f778434e2d892803ac1ef76335e0dfb3b5d400006c36dbf1dfab34b3933 |
| death_c018_r48_s1_a001.csv | bf9bb43109551dd980cccf412b4abb82738c08316ee8e9554115f9407f27944c |
| death_c018_r48_s2_a001.csv | 4da712ee2b87e6354f9484c27144d324dab9bb1222f6ecf11eb86cd578e8a698 |
| death_c020_r00_s0_a001.csv | 86549fef28d68f6fe3c90be9eadd44245734517789ee892717cf7e6c8de2389d |
| death_c020_r00_s1_a001.csv | c8cc831947c3bfb3d1b80179566c36b393ae60ee2e6ebffe4d7ee8f6bb6f243b |
| death_c020_r00_s2_a001.csv | 3794850e3e245b9746430dfa7997d2b1030b2b08ad79f368288280e3d66060cd |
| death_c020_r05_s0_a001.csv | fff9127770fbb03768e9c2b8bd6e9f424395ba36d4871ef85409a4f455edfebc |
| death_c020_r05_s1_a001.csv | 9062fab84bb73f20c0d89a14fee5d154de078929a1703e95de0dc015c0d3f8f4 |
| death_c020_r05_s2_a001.csv | 39f4de5ced9645a945a48ef9f6fdfb029c2b0ba5d554acf3de5b74b6582f9780 |
| death_c020_r07_s0_a001.csv | d650811686b76286ff17f3fb1acc6e08927626f1f6d126f8696f69bb6a490ff3 |
| death_c020_r07_s1_a001.csv | af7b07996830b53b056d333e446b6997b1ea3b3754863577b05fde0986923b54 |
| death_c020_r07_s2_a001.csv | ce8ccdeef64f5a87ebec33d271900098cb22e06e913d24de38a68b4dfaabbefd |
| death_c020_r28_s0_a001.csv | 6e41f25d66382e562f137b3cf17c29a32f0b5c1b76fe585d981d2cc4e70ba13e |
| death_c020_r28_s1_a001.csv | b6277d3f005bea55afa700e54342d3100c998457e0f7f5d735d124a96d923409 |
| death_c020_r28_s2_a001.csv | 9fe7566689c5eaf6bfe473c061d1207b14616fb267a6ccfdc7abe089f3d8fc68 |
| death_c020_r38_s0_a001.csv | b5cab65f556d335b1b6ab5494fdf5843ab0fe386ea3667bc0a7db98a13bcbbaa |
| death_c020_r38_s1_a001.csv | b3e2d664bad65572a210727264be5bc460b0e08f91f51a4915817e0c7b121266 |
| death_c020_r38_s2_a001.csv | d2e8e51457e265ae0b8b144ed2ed914a15a824a35bb9fdb4488beb212867d2cf |
| death_c020_r48_s0_a001.csv | 1aba9cd83fc4522411535cdc1e73bc6b8374811b50059a14857e3643a3e2abac |
| death_c020_r48_s1_a001.csv | d76fb713056cedbb165c3e6bae1b9508f3230545706438ad07738928ab4051c0 |
| death_c020_r48_s2_a001.csv | 5ef0632ebbd6775d057f7d8f3f17fa8010e4277e54198f4369760775b031241c |
| death_c035_r00_s0_a001.csv | 9cf1ceaa5cdbfec8f14a0d9233f531b5b0a2222200bcf5ae145d5873fa3a3e8f |
| death_c035_r00_s1_a001.csv | 6dfcb8ceb703e089b719da3c174026510808c27aaadd54b1460d36ab1fa28d61 |
| death_c035_r00_s2_a001.csv | 185f25dc96c8b18061f2313640a7ef3665a07aeaa29989bb3e1f206fd446b78e |
| death_c035_r05_s0_a001.csv | 0981eac559c3c53aa11902c1434bfe091a4ed9a15b040fd674b4926955f8fef7 |
| death_c035_r05_s1_a001.csv | 0ff863aa56deb40c4a76c34cadbec747924b6d7cdd1a1f2e299aaf4b675587e1 |
| death_c035_r05_s2_a001.csv | c35de721d5d1a2510cb13bf023d9ea12ab90efddafdfa1d98c5e11bc2aed9fa0 |
| death_c035_r07_s0_a001.csv | 0f6ff1f1daf7e67ac27d88e0d2d292776c63c2ac2d0f5983840ccbc9fd45915b |
| death_c035_r07_s1_a001.csv | 751ccec6950e8de39158679abd95902885b47acf2b1beef62a2d9e55089b40ff |
| death_c035_r07_s2_a001.csv | 25a60e172b13ab9b40852644bc91851349a9e5c7e3cad46c6d78cb76a5682f4f |
| death_c035_r28_s0_a001.csv | f75d2b460a7b2c140652f7ca562bb9b93c1d403de264fa18bd9c243062f9c998 |
| death_c035_r28_s1_a001.csv | 8449c542efec301568c6a85c060f292e128076f33877e7f043d1cc12b5598961 |
| death_c035_r28_s2_a001.csv | 2f21108e187a795c2fafe4445e0ec23ee67c29952e92bac13a142855aa9eec68 |
| death_c035_r38_s0_a001.csv | 21aac5194070878be1bace91fb0c3a9caf5d5ddb7bc1477415a0b3ac8c62d9d2 |
| death_c035_r38_s1_a001.csv | 9cefce15358ae45a0aa6bd93a42b3d38037d99da5e6afd5b96be6f9a3724a9e0 |
| death_c035_r38_s2_a001.csv | 393d7714c172d6634590390a9bcadb760982308d90ef4d2b6eaf0f678e536ea9 |
| death_c035_r48_s0_a001.csv | e54d880dd89331b0aa02ea71195fa8fbd27a713c664a983be5caef11a42da090 |
| death_c035_r48_s1_a001.csv | 486c5506605af286be45bdcffa10d2f59aae6eafb297f62137110b9f88002cb9 |
| death_c035_r48_s2_a001.csv | e5659572dc980a2749379b4c98aa6cbfa760433b42783ff46f96ff1687354f92 |
| death_c040_r00_s0_a001.csv | 618266aa6b4ecd4882ba9b4e1d52c6f61d7226493ba5eceb1bfd2295e631cad1 |
| death_c040_r00_s1_a001.csv | 59c95096fc0876d45aa127c315c8213647e54f82de8d5193c13ff0e15185fcc2 |
| death_c040_r00_s2_a001.csv | 6f01f8fa29695ed82fc02b4566de6b3e94baeca527ad99ff590dd384490756f4 |
| death_c040_r05_s0_a001.csv | c8471fd1a7860d7352d991bdd7ca9fd1294e5dd9e81c4c584f476b9e1bf70c09 |
| death_c040_r05_s1_a001.csv | 653181ee79b4210676a4ce8444a6a49c93361b492da22bd9ae4bdcb57d7d5153 |
| death_c040_r05_s2_a001.csv | 9d38658f6ee8cd716db330148e5a5a8f1068a02e75d7ceae46ededab2d7b753c |
| death_c040_r07_s0_a001.csv | 24fe59eefe55d81730f1538a14f8c0feb049c8975f82b87d26c46e0a2eec69d7 |
| death_c040_r07_s1_a001.csv | 4fb323812e1998b4d5c66ce83fcf92acbd1a422e2885c304085dee5d8421a87c |
| death_c040_r07_s2_a001.csv | d407522827c7dc101ceb596e95a90ed26d72a4dbd229e1ade8d3c088d6ecf354 |
| death_c040_r28_s0_a001.csv | 5f5e7beddd7565febe06ab17bdef0491d3cdeafd87f14b7e6dd1c7e1859df68c |
| death_c040_r28_s1_a001.csv | d87e3914c260c9e1c9f87057dfe4a45007b3a0e211c0945e1e0c62efcc1397b4 |
| death_c040_r28_s2_a001.csv | 8b99509a61ace702868c21eb8e9c2b0b9b930f6a90e128c0dc4ff8e9c098cbc6 |
| death_c040_r38_s0_a001.csv | e794e7d7e3de6d5ac36d57218c2dc71c370c1c9022bb8508c37b0e8f17d3ac19 |
| death_c040_r38_s1_a001.csv | d48ff0f49534edfcd70fc21702a024e434687f66b16a9bc73cc430a17c07c0ef |
| death_c040_r38_s2_a001.csv | ce6596f20ea47ee81f3fc13f9817fdaec2a863794001c702ece4556eeb870308 |
| death_c040_r48_s0_a001.csv | ca5c01cf2d47878cb3e84ba3eabac916dd16492de2286b21fd690714b764eab3 |
| death_c040_r48_s1_a001.csv | bb55ce2a279453d2fa9598bb1ac6eca6ae06af6c2d22ef0f747aba43d109016a |
| death_c040_r48_s2_a001.csv | 1bbba15e813ad486df86cd46b0cc78f3f29c4a38633ae571ab9802e669e9e81a |
| death_c047_r00_s0_a001.csv | bdf95288ca1fd91d789f26a14f966fa9e5dd62492c7110748423a2cb6f335b42 |
| death_c047_r00_s1_a001.csv | 3c33a5b5fdf820ddb5b657a20fe3ac1fd6e8dfd84a49d894584708ea9d79bf6b |
| death_c047_r00_s2_a001.csv | b319d257ad942b55b1bc0bb791fb40ae5fd861466751f41f48cf21c06c6d9cf9 |
| death_c047_r05_s0_a001.csv | a020101d85b22e152db8f37ac6f02ff3319c468a2fe8695597213bd566409ac2 |
| death_c047_r05_s1_a001.csv | a2b9299d56f812de445eec7c978c0ab4d69bbccc898b02014c94125cfc8e46ba |
| death_c047_r05_s2_a001.csv | cea4648bd11b58d560133bf3a1461be4cc15faa97818829e4b9fa99369fb3754 |
| death_c047_r07_s0_a001.csv | a66201df763ab9144e26b4b087601005e9f54708a2f951522deef9350ca760ee |
| death_c047_r07_s1_a001.csv | f15109c8c5440095af0d3736509757bf39a7eb51a3408488d8f2bb93cc94efcb |
| death_c047_r07_s2_a001.csv | 7d72d9c39be6fcd7846ac692c935b1b9966c21cccd96223c757cd11fc0ab82b0 |
| death_c047_r28_s0_a001.csv | 6054c481a4cb52b86f02d195ab4a83461b4653989d6b0d07f33c3a92b47c70dd |
| death_c047_r28_s1_a001.csv | 87e963277012b74907290bef457ec9073380b68e25ec92f01934409675bb65fd |
| death_c047_r28_s2_a001.csv | 07d9218bd0f4de44162e6cdfe9e20ecfb2531d267cebaa790e16db2a5e4ed6d8 |
| death_c047_r38_s0_a001.csv | b8a4ef8f3aa1c3e8c0d3ecedbfbd3b6e8c1b76027746ea84c789c97f684d88d6 |
| death_c047_r38_s1_a001.csv | 069a4e645a052f2dd3fa67601076970337cacc3b2bca942c7cb9d0eef1014b24 |
| death_c047_r38_s2_a001.csv | 73a96af7dd66656b962df8e32a355843928765ad56ba0bb3374c71419e728112 |
| death_c047_r48_s0_a001.csv | 3173e1bda9a0b833aa70814a1c7a85814fe0aa1fa6a50c61504ed2fbb4b9e48f |
| death_c047_r48_s1_a001.csv | 2901cd059a02c0c97b394cdddd5bb8b4bfc7f20aab85f3e403b81c8a54994292 |
| death_c047_r48_s2_a001.csv | 63e31093e2b0b5b15a1099d599a7d8fb558a81f2bafd820d89d3bf66520a19f2 |
| death_c053_r00_s0_a001.csv | f45f8702097d55bcccd73bd4e6d6d2d1b3cd5def7738594759a9effb21bbbb99 |
| death_c053_r00_s1_a001.csv | b3d7eea91103df7501c342ceed7c4f0352a05aef6fa6722136c69a35231b568a |
| death_c053_r00_s2_a001.csv | 5a5124787eee267e058a670b202300dffab1ed62e6299d6494acbc0ef8e6fd9c |
| death_c053_r05_s0_a001.csv | d5089b0cf9cc856a8eb2b3b1e32e76de48bbc773ebd2d98de99d422b38f05147 |
| death_c053_r05_s1_a001.csv | e32b0b467c6f1aa0394203329860edcb0109cb0dbba73cbd71d00e93618241f2 |
| death_c053_r05_s2_a001.csv | 4264cdc637d0f073a4711b5f761a151e94c73c9ee2a7a1a45ea626264ea52542 |
| death_c053_r07_s0_a001.csv | 82680f8299d87f885d6945dcf2ce1a8de9407e8ae9a75e4aa700b6cfca588d30 |
| death_c053_r07_s1_a001.csv | 55c6454891e6e212b25c85bffeb9a848ebe76fa1a36f76729bd4fd559fad1ee5 |
| death_c053_r07_s2_a001.csv | 3aff444ab7b19714d53aaa8912267065a3097ded829d2435d2926e3cd45bb02a |
| death_c053_r28_s0_a001.csv | c9ba2c56415ba8e99271d0bc00397ca5160652e7bc3795ce8552f59820f9e6d1 |
| death_c053_r28_s1_a001.csv | 8ffdb2cd59d647c3e757abf3e143158401b8e05caa6f8022528780913f5b505b |
| death_c053_r28_s2_a001.csv | 6caaae5def2bd55ff990556e61f4248f0f8c8fb6ff0fc852ef6f76afaa78ac62 |
| death_c053_r38_s0_a001.csv | a33331de34434190e2198e0897274985954a91dc0197d37967ef7869e406c676 |
| death_c053_r38_s1_a001.csv | 5488fce3090d9968eaa8b39029a8227ae1a47de6ba0e39407cc2da427674b93a |
| death_c053_r38_s2_a001.csv | db4735707473e99f948f702c9860ed4d267e149e9c23cfbfc0f77ff94820c7ac |
| death_c053_r48_s0_a001.csv | 35f853647cdc8f86e171cf44644d3f8385faaa464825926c0bcdc862b2a10474 |
| death_c053_r48_s1_a001.csv | e52ffb6ebd912ab8f8cb5c8f48bd1a79efe38dbea2d8756fc1c82eb930a7b424 |
| death_c053_r48_s2_a001.csv | 9833e31a15dfcfd217b16c4dea9f0cb1be68bfd2ddeabc689055f9806cbc540d |
| death_c055_r00_s2_a001.csv | b4bc4df190b84f88c2b50af97cce03d330b509fb06cc60a3e7de6caf570a907b |
| death_c055_r05_s2_a001.csv | 1915a0a105f83de0cce099cfd6ee335320c0c95d8cba7caa7623b00bc6332a10 |
| death_c055_r07_s2_a001.csv | 8a1b5ce052c8c1d6b09831473ee47ee89a62c9bced6ee473e33c04bb92f86081 |
| death_c055_r28_s2_a001.csv | f4b671369dedae1659a10732f870085dafed3dcac1f6a3ea2e3c608d8859aecd |
| death_c055_r38_s2_a001.csv | d7f9463a904f63039b02ce5bece1c48573a2af13f8b07a506d5e9f0a4e5a1bae |
| death_c055_r48_s2_a001.csv | 0eca1e1806cd0673c8230e3ad0bbadf6245b4ca73e413d8ea7c29a6289713a94 |
| death_c057_r00_s2_a001.csv | 729334257adfc9fc19c09c9ef02d48ea5ac423cfa74e6ad511013ce1e940aba1 |
| death_c057_r05_s2_a001.csv | c3aeba80600a6fe07edfd97d5adb4ece67b795c3a4558b05b01b72934c1d3a2e |
| death_c057_r07_s2_a001.csv | 24c8a5609c5c78263cc9863a14988abe6c8ff22e186fc0faaaf1381675a5a935 |
| death_c057_r28_s2_a001.csv | df2074d54d4762c9ad8498716d6b835ee3d5df6e2efb9ec0f33d2d622e2ec35d |
| death_c057_r38_s2_a001.csv | 1f60de8995346d4e60d188043ca396216eb2229b10515c14c5d4fc6d7a40e623 |
| death_c057_r48_s2_a001.csv | 9c950028537ac9c74664fcd3ddb3b14f50d7ee77819fcb4508ba4149313d4b22 |
| death_c058_r00_s2_a001.csv | 0011e592dbdcea3a983468bcf85e0aedbc13cfac7ed7e318a18cbb0e78ff5c9f |
| death_c058_r05_s2_a001.csv | 47a77ba0c0225e68a6745396fc933748d0689678351cb8c3325859a9d5f1de32 |
| death_c058_r07_s2_a001.csv | bdfe90b5673b26d8ee532eb8bdc90786648a564b17535e4bb7f38b5db78eda71 |
| death_c058_r28_s2_a001.csv | 774879754b58ec598f90e3e39fed192844bf5999a3296cc114d79debb3c69697 |
| death_c058_r38_s2_a001.csv | b45f23a7d66f514ad2121fc8b5ffa859351b92ad102ee210d964f152efdb8b09 |
| death_c058_r48_s2_a001.csv | 777a519669816c15b7037ed10b64d3810674034568bafce257cea110ea6b12d7 |
| death_c061_r00_s2_a001.csv | dd01a4e8e5c9ce513f696a83363d7057d8a7c99724f6f9b97999c31795b6b978 |
| death_c061_r05_s2_a001.csv | 9716c2e3a801a90e602ae153b0e0ee43a4b4c461de09b185699173d856e14b61 |
| death_c061_r07_s2_a001.csv | 3f7184a006e6554ac8fae7d855b7c40430a323f9bcd5df039589dd3055d8e3ee |
| death_c061_r28_s2_a001.csv | 2320d9831c3d9ca39168d9de9db27b7c4878c00ec1a3ca756d03bd4ca90b95af |
| death_c061_r38_s2_a001.csv | 78dee9d58f886842ac7b67c600702af2c580d3266473be8fddbb5cc2d9bf49c7 |
| death_c061_r48_s2_a001.csv | cd23f544ec1f4bcce2c20f57851ad13645e2ada2b655db6bd3f3e2105eecc9dc |
| death_c066_r00_s1_a001.csv | a34845b36f1850c583e15171bf0a515b56aa5e3ae6f54c7469d07e386442b133 |
| death_c066_r05_s1_a001.csv | 46c82c77055b6ef09602185b96aa9bc407742a5eb4bb81b93c6852fbf610c320 |
| death_c066_r07_s1_a001.csv | 8def77aad2d155d4761dbca663523ff2bd8c64035b13009a568fe7ed59040666 |
| death_c066_r28_s1_a001.csv | 2070e23a94e4dee199da88637da8e6abc168f1f232d4282ced3a74f21bc66836 |
| death_c066_r38_s1_a001.csv | dbf306bbd55627d2170d2369c62f07b04763402f76b0e5e12298eb570c8b287c |
| death_c066_r48_s1_a001.csv | 0b2937f66d4484812ab6780977f6c67c09b15c7f1f85d627842b49396b919e1e |
| death_c071_r00_s0_a001.csv | 968157eec7799199ead1071db48557b4a596f6a0a48270321692ab8ac0feca60 |
| death_c071_r00_s1_a001.csv | ef8bca447a4599fcedf270794262232b48800fb5ca8238388c23c796087a6e76 |
| death_c071_r00_s2_a001.csv | 1c6aefe215948d4530bc51e5c86913d7c261ba30c4e69dd52f2651cee81f2fe4 |
| death_c071_r05_s0_a001.csv | 1f2931e55962a5fe97404f57ee4fc95d7211f8bfea0e299273ad6f205050ad57 |
| death_c071_r05_s1_a001.csv | 3606feaefe438ce16942e420d5c80e6e715be94210391a15d7630c825783ca26 |
| death_c071_r05_s2_a001.csv | d444faf17b22d823c85d86132d15cbe6202a7502a21b6e179229d89f6a2ba7b0 |
| death_c071_r07_s0_a001.csv | a0e43bc3e96402059ad57d105b396ef10351e0d4dd8036bd87fda751ac0cb07a |
| death_c071_r07_s1_a001.csv | cb533df4bef9aeaa4391d44a11f8dd324fcf8d06e4d9330fa3d381b3a89ce298 |
| death_c071_r07_s2_a001.csv | 9eb895f4dbf361b764c383c6cb2c9df42ea8f676134aa5d2b34434081f32b0b6 |
| death_c071_r28_s0_a001.csv | 112a491797b736c1b89350be25c89468745012ab2557c91b065714254dfcc21d |
| death_c071_r28_s1_a001.csv | b3ee3ca5adacf8c6582b3d64ef5d6ad98cbb27cdd87788f10f474a3bea7a9b44 |
| death_c071_r28_s2_a001.csv | cfa722fed1f5a9fd4f2a7c79ee332f6f3da7bb3178aee55caca580b9e8ee7896 |
| death_c071_r38_s0_a001.csv | 31a11da1b2d825489e7ff89917a9d5c83a4bc6506aa9b5e76b56d0c9d9b79dc9 |
| death_c071_r38_s1_a001.csv | 7c5661d77237124ae897939379a4f0553f866ff524cff5b73afcc48e43c59bb1 |
| death_c071_r38_s2_a001.csv | f02034acec7dc0086dac26b5db24ce3991072d11541a356ffd14c5b5d164265a |
| death_c071_r48_s0_a001.csv | 9c8200c5a0c5bf8f907bfeb7f88b90069bfaeb1135db5633b42c023a97fa219b |
| death_c071_r48_s1_a001.csv | a88787f965eec9e15c6830567c128a0a8b34243a24b53fb0b9b19da67b0cb94e |
| death_c071_r48_s2_a001.csv | a95e1fddb6b534a3192b8f0965b3d2f6fabffae9bdeffd304cf3878c2c8bc297 |
| death_c072_r00_s0_a001.csv | 628aa5a1435a181e7d2e70f2093ef1626f34f53f6da150da84f57d25301aa8b1 |
| death_c072_r00_s1_a001.csv | e1bcb6882694bad407572374caa801c00fd4d2edb75b5ca57602140668bf2679 |
| death_c072_r00_s2_a001.csv | 49f39b2ab4dba64e13c473a9c063405df284fdd6ef524b8fefdb340d681ab66b |
| death_c072_r05_s0_a001.csv | b6f160d08ea9a7ae1bd73669a2a58111d019c90236d1da61e036adaa394871bd |
| death_c072_r05_s1_a001.csv | 852109c20e100a96330262f21e0018e73164fbff4be9c89abf66f1322a735e47 |
| death_c072_r05_s2_a001.csv | 68ca53b071e727b05846b81024ee3e7d8792d486a6bff1c6129f444c58a2f770 |
| death_c072_r07_s0_a001.csv | 94a9ea6def84a71b39f4215c0f9f62b47fbb633b43ea6b69e22cc9df2983bce7 |
| death_c072_r07_s1_a001.csv | d61390e82beb2d0847ba4f18c4c6f9145c124ee068f56df38ec9488b3f75c2f2 |
| death_c072_r07_s2_a001.csv | d08df97d3041b4a0eb4973354f06492ed5fd6a6c24723d58dd1f5e38966f92b3 |
| death_c072_r28_s0_a001.csv | 1783afb923d0785070310cd3d909f0d4eb04c781140f248945fb4132cfe5b85c |
| death_c072_r28_s1_a001.csv | ea5060d5c1122daa1b4ad69e18a1b77f9d87c3f053c4dea198da18c69b73beee |
| death_c072_r28_s2_a001.csv | c24dd3fb6eeae065c7732804536cae26db6599bcf82116944f4c14d50eb217b4 |
| death_c072_r38_s0_a001.csv | 392353721823d85f58b06f6cece199aec949401821e8dfce72a52684b3d87baf |
| death_c072_r38_s1_a001.csv | 6e4d0ce3164220b80467a8d37ad6699dab82a58cbdc5db87be5baea498635b3e |
| death_c072_r38_s2_a001.csv | 4a3df136b14dd4390365e60310f1ac2bf27d4f6496f47167d6accd4e01af9fa1 |
| death_c072_r48_s0_a001.csv | 7ffb8ca08834fd98d5ec8ab798a189dda76d854d416040d365abc7af0c5d54b5 |
| death_c072_r48_s1_a001.csv | d14eeced1041de1db4c6f949376d7f1a10ecbf5a5d3ca6c5d38571681c7b3d0b |
| death_c072_r48_s2_a001.csv | 9ab7bdfd6555ffa42a9262a36f6a8d840b4c8927f4fd18040829d9e512490f4b |
| death_c076_r00_s0_a001.csv | 8d095023efaa70e6aa09b77913a94da5bce39b1aafa0316cce22d592be013186 |
| death_c076_r00_s1_a001.csv | 1b859dd065d1ce5ebbfe111e8e296fdaa0a01dcb95d967caec385320bde22ccd |
| death_c076_r00_s2_a001.csv | a5e9950897ef9d21e3a8031203600cd13e7a9d7e58866cccb127e37bb49c6d3c |
| death_c076_r05_s0_a001.csv | 22c241081bda69a6240cbba7706e1b1776f6d9e11b06649fce75338db26551c2 |
| death_c076_r05_s1_a001.csv | 862a7e2129c1455d530fa50d685ad07c0ab4a71cd427aed9f6b0a1325913b951 |
| death_c076_r05_s2_a001.csv | e2f160f258d622a9056b1f81fa4bb6032a67b0bb3aacaf65fab7a5d5f1f75839 |
| death_c076_r07_s0_a001.csv | 8f71643496ad6ce7153720463ad7e50c3bdf359e1d278ad4bbf419a91cc8105f |
| death_c076_r07_s1_a001.csv | 807cbf39015e5bdb8c15e16a65741bdb7b8e4d0dc9dd5910214f51f9224f4efd |
| death_c076_r07_s2_a001.csv | f0e3030a29c20e7e6c0103914b9143da0db004ae30dea61650c638b6addac9a8 |
| death_c076_r28_s0_a001.csv | 63290b6e8c22eefa3a182c203b40a7d6f1a2a4dae8a8476443f8df147deb89f2 |
| death_c076_r28_s1_a001.csv | 3c4f6a34e7c645b227dd285106c0b7cc11db47eccd4b6ce1124dc8f6cb8b48e1 |
| death_c076_r28_s2_a001.csv | 668baca7648ebf0a1c791c14286e438896f6a8e0979a9d425dd6ec1b9c7f7793 |
| death_c076_r38_s0_a001.csv | 74e022979889ef6c6ca9bc709590d73ed08dd5baf04a69b660966df35e6bedc3 |
| death_c076_r38_s1_a001.csv | 13ff3511b0ddd932c0fa4d99502e2d566e07feea401f43aa9fb594a6e833b29e |
| death_c076_r38_s2_a001.csv | 7f2384fa9f07e30ce4384b650baeb0fae6d7a86081bb23479b79cdc5f1eb8eb8 |
| death_c076_r48_s0_a001.csv | a630d748bce5986eb3a4d9cf78c87f279a68962743807b69991e1fa46b3790c4 |
| death_c076_r48_s1_a001.csv | 4ea9293c389ceb42f8b3c470daa769dbb4f9ef1bce533c81932c6550c417e125 |
| death_c076_r48_s2_a001.csv | 91d0bd31000557034b036f54b6f0f474bc3909eb8a37e9f6efd3ef1dbbc14b5b |
| death_c080_r00_s0_a001.csv | 082f21fbc9625978a003115b84975a973dd4304145179fe293b7b919c943af92 |
| death_c080_r00_s1_a001.csv | f20db905c54f3056648bda21cb30f82503e2832dad09d4ea5ee26808a580effe |
| death_c080_r00_s2_a001.csv | 7b53236cb61fbf5a96d72f1395a0e95b4964129713d4f7c55a1e5cdb3defb392 |
| death_c080_r05_s0_a001.csv | 8e8b32a22653c79e5ec7f62cb6a7424fb1d178e3086ae85b1486f43e82e89453 |
| death_c080_r05_s1_a001.csv | 15d248a17b5d996669d1de2d7ee01d1a2e1a9aa8903e4cadd2d706f14d0ec9f4 |
| death_c080_r05_s2_a001.csv | 832c767e71bec70de0cb5488d94886e8426371eca981e65ceb68ad86eb20c622 |
| death_c080_r07_s0_a001.csv | 6ab431cf5cacc3f6ceaef03257843cac7108ff1cc69f70d0414c29f6631a2706 |
| death_c080_r07_s1_a001.csv | 3a9dc7cdd0bc6b1f9d00ce3e1ca49e4ae56c8c7f3d31804c9a3e6113645da567 |
| death_c080_r07_s2_a001.csv | 453aa8d8a56839895a6c4739d2b8d7380ec9c6be15f5a310353147edb735f5c4 |
| death_c080_r28_s0_a001.csv | 85d74d1e2382c6d6a5b32413b5e845751c1257bfc654d7609905ca129c27476d |
| death_c080_r28_s1_a001.csv | 0040992c689af8751cf5b53af38599072ac75c3d8a52a7f0dda0be2daca4e524 |
| death_c080_r28_s2_a001.csv | 20097e3b7d7fd105df2bcb865629891785f97e1d851149874268cc052e1a58ba |
| death_c080_r38_s0_a001.csv | ef04e0af634e4b16ef75be76acb6a96100ab5435cb442154591159cbd4f607ca |
| death_c080_r38_s1_a001.csv | 36d55f0a82e6cd6b2dfe49e47cf0d5671a9380acdb2182a6d364c86b399fec66 |
| death_c080_r38_s2_a001.csv | 47ab1b71dd41085171465d67b9f7c831927d8267c00a5a3d42e57c96c6cfc5bb |
| death_c080_r48_s0_a001.csv | cd3d5951d9b45bf6cc25deb9510aebc2648ca50d8eb253308fbbf2b397020197 |
| death_c080_r48_s1_a001.csv | de1fd0c5c695d08bf2337a5f92b264997a04a93bc12543f02a4c64d843cd0afc |
| death_c080_r48_s2_a001.csv | f93f5ad3c2218808ca2ea150b8e18d558cdf63bc0c1875bf1488c8ebd571b2b1 |
| death_c086_r00_s0_a001.csv | 9e5862f519f1adf6b7cf246b8692e06aa17e0b032539612140a4c18bb9cf8d1c |
| death_c086_r00_s1_a001.csv | b9110506a819b797b610c970afa8843f0dc3534e2b98da0c8dbda7693b705a29 |
| death_c086_r00_s2_a001.csv | b0156752f26a4184972135811e836e1a6b1b5ad496e9e9cec56f22068de9efd0 |
| death_c086_r05_s0_a001.csv | 9cd14f15ca46a85913f524e5bedeebfb5d798a3c31dfa64d553c813a36ec5244 |
| death_c086_r05_s1_a001.csv | 8b7eef93cc8aac69074ff8c5ffcad62dbb9dc96d39ffa4cd8d1a15896e6622b6 |
| death_c086_r05_s2_a001.csv | bd08b26a2a8109820e8584579d5a173b6998c9ebfbde157db028790f2aa57b7f |
| death_c086_r07_s0_a001.csv | 89e43d4e4d7b6c34c492227eb137cde4cdd63a0f41aaa2aac25ca9f28bb90db0 |
| death_c086_r07_s1_a001.csv | e018a9ce8a4e66f69bacbdaa35f2218e7d25352c0d3bb29f731373847bbca20c |
| death_c086_r07_s2_a001.csv | 8e328a9ef755964785758c3c82cadf9007b5602850f589af9255a304fd79c25e |
| death_c086_r28_s0_a001.csv | c994e0e0b51285c135edd8ce07c576a8bf6a2fea6f45c27704f1a5d8d37d0675 |
| death_c086_r28_s1_a001.csv | 85bbc916bedf23644e676a81ef8a7ddc52e3f3422beaaf1979a3a3152087b246 |
| death_c086_r28_s2_a001.csv | 9b1d9a3087a4055c7fe2401bdbfb01fd1a1f18a784a8ea460fcd7bcae01e4d75 |
| death_c086_r38_s0_a001.csv | 508cbe13050e3bcd964d865bf449210cc2c9e933eabc48043d0cf96598f770c4 |
| death_c086_r38_s1_a001.csv | 76d92af488669b5d6010c03ab8ad23b0445ce890b859570b21d09a340ae10396 |
| death_c086_r38_s2_a001.csv | 18d93329a58a3b1b85e1d5bc9c938741b531d58ff188cdb014fd40308d4dfb30 |
| death_c086_r48_s0_a001.csv | 937ddf304cab8421910eb6936d4a90880a86a530bd822738a8542d10aaa26b93 |
| death_c086_r48_s1_a001.csv | e9872de2a64e35d073276704c96306727313f9bf247865f8a74365b9fb1595fc |
| death_c086_r48_s2_a001.csv | 900f73be89f574eba411cca089e7e372aab93c652bae1a4baa513252f2791f32 |
| death_c090_r00_s0_a001.csv | a47396bddf6382c1cf78735758a438a7007b35e3454093cf3fca67cae9152371 |
| death_c090_r00_s1_a001.csv | 7c3e0a28a0bca574e8f752231e1ebbfdf6dc7550bb96e6eb4c9fabf25ff8ebeb |
| death_c090_r00_s2_a001.csv | f550e7bbcf5ae61b8b7bfa6de334d71282c4e344c4f047fada95b352c1494b65 |
| death_c090_r05_s0_a001.csv | 52dc9aceec7bc61eab1270c06d836d3d750d5aa7d49dc9eb83e1c9668fdb7dd7 |
| death_c090_r05_s1_a001.csv | 319bbbf3861b89390522e8fae1a6d23ebe32226709c9a0f4fada2528bcea2cad |
| death_c090_r05_s2_a001.csv | 6e608e861136edd35b329739b7c29c505b5c2e18a4931ee5361b886501b41e73 |
| death_c090_r07_s0_a001.csv | 4be983e96f87ea5d6354ed808083c73f5b3d6829660788913767329221adcf6c |
| death_c090_r07_s1_a001.csv | 5460d3878264b5e663277ee7a15db6b31d2779d2248fbaf524f22bf66df07b88 |
| death_c090_r07_s2_a001.csv | 3b5e4e72dca022ba1eb4ae583a5da5b245b300c70b6d67c6f9e2ccdcded315ef |
| death_c090_r28_s0_a001.csv | 2bcd87d764e3bc7c51cb21df7f57de49983147905a2510a769ee7e995de56061 |
| death_c090_r28_s1_a001.csv | 9d3890a051c8c3c80dddbb87b37c6f700bee3d3a395e3c2afccb18874088fa41 |
| death_c090_r28_s2_a001.csv | ab0c373be873ef1558b74e298a65e2409d04b5a066b21b1a023d24968ce3ccd6 |
| death_c090_r38_s0_a001.csv | eecc880d2af0eb5b6f668031f96a28a3069bc5cc1eea0d096394ce947d15ec3c |
| death_c090_r38_s1_a001.csv | 88ee34a25a26766d7cb8e33dd1d287fc5a051842dc7b552f5575e90f46c26f4d |
| death_c090_r38_s2_a001.csv | 29b115469a229caa11e576da91917d80888712a833d508109da09821e5f81de3 |
| death_c090_r48_s0_a001.csv | 8b2cc94dc9eb90f566c2cd29e002a3a10a377a8fdb607fe47f09e7cd62b02905 |
| death_c090_r48_s1_a001.csv | 62e211e7537cf7e122573ea6aafedd36bda81c4ebf5ae6ffa49f18ebfaf41ddd |
| death_c090_r48_s2_a001.csv | bfb791fd620626de2bd299c726acb8fc970fd2a7724eda8d546e5b006fbe01f7 |
| death_c515_r00_s0_a015.csv | 1564ac93695b69fc8f6e5086f7e26c586379d9a2b884b5e5689ece4c0b992684 |
| death_c515_r00_s1_a015.csv | aba1cca15cfa386ede179b9d1c7663d87439faed73795fa6e51bd6404c01b4de |
| death_c515_r00_s2_a015.csv | 168a74d71e67d842adb26ebc85ac2546a58b1aedbca9a222e6e41c35f9d38b4b |
| death_c515_r05_s0_a015.csv | e8d15f8835774cee23f1d6be8dab13767db2d3cb291e2be233542873ef20b075 |
| death_c515_r05_s1_a015.csv | bc35621e3c37fe8c4fccc8720a3dd1d098d3d1d8cd7c685c857637261b948ab3 |
| death_c515_r05_s2_a015.csv | fd344374c87674aab429fdf1cd90c642c7f7b3088c2bbe8ff22adbb76de264a2 |
| death_c515_r07_s0_a015.csv | dd5aed11310b98fe2e61d7dc0273492bfc82cfdd5fa5ec16830544884f960029 |
| death_c515_r07_s1_a015.csv | f7c78d2834059c04a1531a8fff7177e265eabaa5445127577b4a21397964a6c1 |
| death_c515_r07_s2_a015.csv | 1f49ee1c62f249da936c27b79d22c0c208e01ad2cff044f69d67111897af55d3 |
| death_c515_r28_s0_a015.csv | 49bf2042dac2c7ccfd072f87d80eec5422a03497e87aa05362c83fff1f79a1c7 |
| death_c515_r28_s1_a015.csv | 396135e2af1995734ab0fecc400d0be619f65b61199da0889a6aa9b96af69723 |
| death_c515_r28_s2_a015.csv | eae008208f3911dfc43df88826bfd9d19e00457a6cb4633ae9b5266078a290a2 |
| death_c515_r38_s0_a015.csv | 637d8b51971809cf3b55a0812b57e3d05fca0b8166100292a6dd037f3c4581a1 |
| death_c515_r38_s1_a015.csv | c231ceff0ec4471dfa6e69aca16c02cc136bc098117cb79e8ec87848768cfdf3 |
| death_c515_r38_s2_a015.csv | 0454f6c9cf411428b215729c4cfd4dfae06bc9a5c082a78db164c2228d8b0c20 |
| death_c515_r48_s0_a015.csv | 85d8159945b7cd79fa2a8c16a454a175cbd59427a470705e02db4b9cda8449ce |
| death_c515_r48_s1_a015.csv | 0baa471c199509f22418da42e204a638d1f89d2a7d2708dc43eea163f8f72699 |
| death_c515_r48_s2_a015.csv | 399ea5c34762961e465ae554f03e5983db92abe8f796ef312520f6ebd7621372 |
| death_c516_r00_s0_a016.csv | d51c6f0ec0b114951a3ef512fb36ba5fda8e4f737e84d590ef2811d04f7ea160 |
| death_c516_r00_s1_a016.csv | d584828f8ac60055a7511fb231430075bc9062917750e88a9fddb541cb3b94dd |
| death_c516_r00_s2_a016.csv | 25844a89e54322dcd3551611968f99906a61b6ae036525caad1f5ef73770c499 |
| death_c516_r05_s0_a016.csv | caea1364bf81b6b6682bae6537baa29399274394f03f51a15247a8d522a1260e |
| death_c516_r05_s1_a016.csv | b723e2f14e3d7d8e0bc87cf06bb1685b2d3d2002d54580412309ffc86ac7b639 |
| death_c516_r05_s2_a016.csv | c01c4962b680d4ede282cf9c8ddf28473fae132b2f7ad0e1304876b7fe55199e |
| death_c516_r07_s0_a016.csv | fb0cdc3c874037e05cda190776fd7f85b84ccd5c07d8d58bf81d0a647cd4f6d8 |
| death_c516_r07_s1_a016.csv | 06e678ba19a15bfc7f87f4ec5778ff0fea0f7a805511826b0dc2789a4404e59d |
| death_c516_r07_s2_a016.csv | 73abbf3f7004b83db41eae97eaae76279a6af0da5105e67ac44a0bd7925ebff7 |
| death_c516_r28_s0_a016.csv | 27f56f023e1c28e8d547efc684df7b1957ba3253be5b648ca28c43352b4ef6a0 |
| death_c516_r28_s1_a016.csv | 82dce3a6d785b9677e213c0c944e50ffdd1dde94b17cec0cb55667e3f486458d |
| death_c516_r28_s2_a016.csv | e4f33fdbc6efe5b056c29925483dc47d32e94855c2568391bac1d981877f4d24 |
| death_c516_r38_s0_a016.csv | 9e12f086f7aadca0b949deec8b949602b9a10761182da65edefd03792adfc8f9 |
| death_c516_r38_s1_a016.csv | 6351f00aa57e6e2839a4c40f116be08bdece8d51f9d2a750fd6a3ac3b19561d0 |
| death_c516_r38_s2_a016.csv | e21dba0db059689b6289fd42cdf059f50fa4398404aca2ae3e49ef4db53b2e28 |
| death_c516_r48_s0_a016.csv | a0564cf99d2c7977ed78631b34b1ea76e2a90b221cc979f941167cdfbdb52920 |
| death_c516_r48_s1_a016.csv | 01af4377a2b447ac41352e64c5d5609febf793814add66c87409d29fb56b80fd |
| death_c516_r48_s2_a016.csv | e5ddb91dc104b2021c105dd70d494b70c3536ef14c13abe11cc54b1012fc4d9e |


## Summary

County cancer death rates for 2020–2024 (pooled): age-adjusted death rate per 100,000 (2000 US standard, 20 age groups) with 95% CI, average annual death count, CI*Rank (rank among Georgia counties; for the state row, Georgia's rank among states), whether the area met the Healthy People 2030 objective, and the recent 5-year trend (rising / stable / falling, AAPC with CI). One file per site × race/ethnicity × sex.

## Measure-Family Assessment

- **Families found**: 1 (cancer death)
- **Verdict**: SINGLE TOPIC (`health/cancer/cancer_mortality`, cancer site as a categorical)

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | death with cancer as the underlying cause | age-adjusted death rate, its 95% CI, average annual count, CI*Rank (+ CI), Healthy People objective flag, recent trend AAPC (+ CI, category) | age-adjusted death rate per 100,000 | `cancer_mortality` |

Average annual count is the rate's numerator (no denominator served); CI, ranks, objective flag and trend are same-event statistics (criterion 4). Cancer site is non-additive (`001` ⊇ the others; 515 ⊇ 516). Sibling: `cancer_incidence` (diagnoses: a different event).

## Eras

One column set in all 336 files (15 columns). The 4th column's NAME varies by site because it embeds the objective value: `Met Healthy People Objective of 122.7?` (001), `15.3?` (055 breast), `8.9?` (020 colorectal), `25.1?` (047 lung), `16.9?` (066 prostate), and `***?` (no objective) for the other 17 sites.

### File layout

Title lines 1–8 (`Death Rate Report for Georgia by County`, `"Lung & Bronchus, 2020-2024"`, `"All Races (includes Hispanic), Both Sexes, All Ages"`, `Sorted by Rate`), header on line 9, 161 data rows (Georgia, United States, 159 counties sorted by rate), blank line, ~35 footnote lines. Area names have no footnote suffix (unlike incidence): `"Georgia"`, `"United States"`, `"Treutlen County"`.

### Era 1: 2020–2024 — representative file `death_c047_r00_s0_a001.csv` (Lung & Bronchus, all races, both sexes)

| Column | Description |
|--------|-------------|
| County | Area name |
| FIPS | `13000` state, `00000` US, else 5-digit county FIPS |
| 2023 Rural-Urban Continuum Codes([rural urban note]) | `Rural` / `Urban` / `N/A` |
| Met Healthy People Objective of {value}? | `Yes` / `No` / `*` (suppressed) / `***` (no objective for this site) |
| Age-Adjusted Death Rate([rate note]) - deaths per 100,000 | rate (trailing space) |
| Lower CI (Rate) / Upper CI (Rate) | 95% CI of the rate |
| CI*Rank([rank note]) / Lower CI (CI*Rank) / Upper CI (CI*Rank) | county rank among Georgia counties; for the Georgia row, its rank among states (e.g. 21, CI 18–25 for all sites); `N/A` for the US row |
| Average Annual Count | deaths per year; `3 or fewer` when suppressed |
| Recent Trend | `rising` / `stable` / `falling` / `*` |
| Recent 5-Year Trend ([trend note]) in Death Rates | AAPC, percent |
| Lower 95% Confidence Interval / Upper 95% Confidence Interval | AAPC CI |

#### Sample Data

| County           | FIPS  | RUCC  | Met HP | Rate  | Lower | Upper  | CI*Rank | Lower | Upper | Avg count | Trend   | AAPC  | Lower | Upper |
|------------------|-------|-------|-----|-------|------|--------|------|-------|------|--------|---------|-------|-------|-------|
| Georgia          | 13000 | N/A   | No  | 31.1  | 30.7 |  31.6  | 23   |  21   |  28  | 3978   | falling | -4.7  | -5.5  |  -4.2 |
| United States    | 00000 | N/A   | No  | 30.2  | 30.2 |  30.3  | N/A  |  N/A  |  N/A | 132544 | falling | -3.9  | -4.0  |  -3.6 |
| Treutlen County  | 13283 | Rural | No  | 74.6  | 51.4 |  105.9 | 1    |  1    |  84  | 7      | stable  | 1.2   | -1.3  |  4.2  |
| Paulding County  | 13223 | Urban | No  | 34.1  | 30.1 |  38.6  | 102  |  58   |  129 | 57     | falling | -3.8  | -4.5  |  -2.9 |
| Cherokee County  | 13057 | Urban | Yes | 24.8  | 22.4 |  27.5  | 137  |  117  |  146 | 82     | falling | -9.6  | -16.9 |  -4.1 |
| Irwin County     | 13155 | Rural | No  | 26.3  | 15.5 |  42.6  | 135  |  25   |  148 | 4      | falling | -3.0  | -6.2  |  -0.1 |

#### Statistics (161 rows)

| statistic | Rate  | Lower | Upper | CI*Rank | Avg count | AAPC  | AAPC lower | AAPC upper |
|-----------|-------|-------|-------|---------|-----------|-------|------------|------------|
| count     | 150   | 150   | 150   | 149     | 150       | 146   | 146        | 146        |
| null      | 11    | 11    | 11    | 12      | 11        | 15    | 15         | 15         |
| mean      | 38.86 | 29.94 | 50.47 | 74.2    | 936.5 (incl. US) | -3.09 | -6.16 | -0.68 |
| min       | 18.2  | 13.4  | 22.5  | 1       | 3         | -17.8 | -29.7      | -5.8       |
| median    | 39.5  | 29.5  | 50.5  | 74      | 15        | -2.7  | -4.5       | -0.8       |
| max       | 74.6  | 51.4  | 105.9 | 148     | 132,544 (US) | 15.4 | 0.2     | 29.0       |

Met HP objective (25.1): Yes 12, No 138, `*` 11.

#### Null Counts

No empty cells; markers below.

#### Categorical Columns (all 336 files)

| Column | Distinct Values (cell counts) |
|--------|----------------|
| 2023 Rural-Urban Continuum Codes | Rural 28,560; Urban 24,864; N/A 672 (state + US) |
| Met Healthy People Objective | No 2,842; Yes 401; `*` 48,342 (suppressed); `***` 2,511 (no objective for the site, only where a rate is shown) |
| Recent Trend | stable 2,499; falling 1,622; rising 128; `*` 49,847 |

#### Suppression Markers (all 336 files)

| Column | Non-Numeric Values (cell counts) |
|--------|-------------------|
| Age-Adjusted Death Rate, Lower CI (Rate), Upper CI (Rate) | `*` 48,342 |
| CI*Rank, Lower CI (CI*Rank), Upper CI (CI*Rank) | `*` 48,342; `N/A` 393 (336 US rows + 57 county rows that show a rate but no rank) |
| Average Annual Count | `3 or fewer` 48,342 |
| Recent 5-Year Trend, Lower/Upper 95% CI | `*` 49,847 |

Footnotes: "Counts are suppressed if fewer than 16 records were reported in a specific area-sex-race category." and "If an average count of 3 is shown, the total number of cases for the time period is 16 or more which exceeds suppression threshold (but is rounded to 3)."

## Summary of all 336 files

Every file has exactly 161 data rows; none is empty or a "data not available" page. 151 files have every county suppressed; in 76 of those the Georgia row is suppressed too (only the US row has data). Across all files 5,158 of 53,424 county cells (9.7%) carry a rate.

Counties with a published rate, per file (rows: site; columns: race `r` × sex `s`; `-` = not offered by the form; 0 = every county suppressed). Last column: the Georgia rate for all races, first sex offered.

| site | r00 s0 | r00 s1 | r00 s2 | r07 s0 | r07 s1 | r07 s2 | r28 s0 | r28 s1 | r28 s2 | r38 s0 | r38 s1 | r38 s2 | r48 s0 | r48 s1 | r48 s2 | r05 s0 | r05 s1 | r05 s2 | state rate (r00) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 001 | 159 | 158 | 154 | 159 | 153 | 149 | 131 | 108 | 97 | 0 | 0 | 0 | 17 | 11 | 13 | 30 | 14 | 15 | 148.5 |
| 071 | 43 | 34 | 6 | 32 | 26 | 3 | 5 | 2 | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 4.2 |
| 076 | 40 | 24 | 24 | 35 | 16 | 16 | 8 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 4.3 |
| 055 | - | - | 85 | - | - | 70 | - | - | 26 | - | - | 0 | - | - | 2 | - | - | 3 | 21 |
| 057 | - | - | 9 | - | - | 3 | - | - | 2 | - | - | 0 | - | - | 0 | - | - | 0 | 2.4 |
| 516 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1.9 |
| 515 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2.1 |
| 020 | 111 | 79 | 60 | 91 | 61 | 42 | 31 | 18 | 15 | 0 | 0 | 0 | 3 | 1 | 1 | 4 | 3 | 1 | 13.7 |
| 017 | 39 | 29 | 7 | 32 | 23 | 2 | 7 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3.3 |
| 072 | 38 | 24 | 7 | 29 | 15 | 3 | 9 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 3.5 |
| 090 | 54 | 29 | 27 | 41 | 22 | 15 | 12 | 6 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 5.7 |
| 035 | 65 | 46 | 27 | 54 | 38 | 15 | 14 | 10 | 6 | 0 | 0 | 0 | 2 | 1 | 1 | 2 | 1 | 1 | 6.6 |
| 047 | 148 | 138 | 111 | 136 | 120 | 101 | 53 | 33 | 27 | 0 | 0 | 0 | 5 | 3 | 1 | 3 | 1 | 1 | 31.1 |
| 053 | 12 | 9 | 4 | 11 | 8 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1.8 |
| 086 | 46 | 22 | 18 | 37 | 16 | 11 | 9 | 4 | 3 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 4.3 |
| 003 | 31 | 19 | 4 | 22 | 15 | 2 | 6 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2.8 |
| 061 | - | - | 29 | - | - | 21 | - | - | 9 | - | - | 0 | - | - | 1 | - | - | 0 | 5.5 |
| 040 | 98 | 52 | 46 | 75 | 41 | 34 | 25 | 12 | 15 | 0 | 0 | 0 | 2 | 1 | 1 | 2 | 1 | 0 | 11 |
| 066 | - | 81 | - | - | 56 | - | - | 24 | - | - | 0 | - | - | 1 | - | - | 1 | - | 21.6 |
| 018 | 26 | 16 | 9 | 10 | 5 | 4 | 10 | 3 | 4 | 0 | 0 | 0 | 1 | 1 | 1 | 2 | 0 | 0 | 2.9 |
| 080 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.5 |
| 058 | - | - | 28 | - | - | 13 | - | - | 10 | - | - | 0 | - | - | 0 | - | - | 0 | 5.6 |

Notes on the table:
- AIAN (`r38`) has no county with a rate for any site (and the Georgia row suppressed for most sites); Asian/Pacific Islander and Hispanic have rates in at most 30 counties (all sites) and usually 0–3.
- Childhood (516, 515): only Gwinnett (516) and 3 counties (515) have a rate, all races both sexes; the Georgia rate is 1.9 (<15) and 2.1 (<20). Unlike incidence, the 515 and 516 mortality files differ (Georgia 39 vs 60 deaths per year), so the incidence anomaly does not occur here.
- Thyroid (080) has a rate in only 4 counties; melanoma (053) 12.

## ETL Considerations

- **Parsing:** as for incidence: skip the title lines (find the `County,FIPS` header), read to the first blank line, read as UTF-8, strip spaces before casting.
- **The 4th column's header varies by site** (`Met Healthy People Objective of 25.1?` vs `...of ***?`): select by position or by prefix; the objective value is in the header text, not the cells.
- **Site, race, sex, age come from the file name**; the window `2020-2024` only from the title line.
- **Geography:** `13000` state row (geography nulling), `00000` US row (drop or comparator). The Georgia row's CI*Rank is a rank among states (not comparable with county ranks): do not store it as a county-style rank.
- **Suppression:** `*` (rate, CIs, ranks, objective flag, trend), `3 or fewer` (count), `N/A` (not applicable), `***` (no Healthy People objective). All → NULL with the reason recorded. No zeros.
- **Average Annual Count** is an average per year, rounded; a shown `3` can mean 16+ deaths over 5 years.
- **Race groups:** non-Hispanic White/Black/AIAN/API, Hispanic any race, all races; API combined → `asian_pacific_islander` (§5b).
- **Sex-specific sites** carry one sex only; childhood sites are their own age band.
- **Pooled window:** one window per release; `year_meaning` must name 2020–2024. Note incidence (2019–2023) and mortality (2020–2024) windows differ.
- The Healthy People objective flag is a comparison against a national target (rates "adjusted using different methods"): optional companion column at most.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| (file name `c`) | fact_categorical | cancer_site | non-additive; same vocabulary as `cancer_incidence` |
| (file name `r`) | fact_key | demographic (race/ethnicity) | as incidence |
| (file name `s`) | fact_key / fact_categorical | sex | `all`/`male`/`female` |
| (file name `a`) | not_in_gold | — | implied by site |
| (title window) | fact_key | year | 2024 (or per domain rule) + `year_meaning` "2020–2024 average" |
| County | dimension_attribute | — | counties dimension |
| FIPS | fact_key | county_fips | NULL for state row; US row dropped |
| 2023 Rural-Urban Continuum Codes | dimension_attribute | — | county attribute |
| Met Healthy People Objective of …? | fact_categorical (optional) / not_in_gold | met_hp2030_objective | Yes/No; NULL for `*`/`***` |
| Age-Adjusted Death Rate | fact_metric | deaths_per_100k (key metric) | `rate_per_population` |
| Lower CI (Rate) / Upper CI (Rate) | fact_metric | deaths_per_100k_ci_low / _ci_high | |
| CI*Rank, Lower/Upper CI (CI*Rank) | not_in_gold | — | ranks; the state row's is a rank among states |
| Average Annual Count | fact_metric | avg_annual_deaths | `count` (average per year); `3 or fewer` → NULL |
| Recent Trend | fact_categorical (optional) | trend_direction | |
| Recent 5-Year Trend + CI | fact_metric (optional) | trend_aapc, _ci_low, _ci_high | signed percent |
