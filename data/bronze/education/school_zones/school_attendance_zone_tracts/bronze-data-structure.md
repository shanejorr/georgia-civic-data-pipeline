# education/school_zones/school_attendance_zone_tracts — Bronze Data Structure

> **No bronze of its own.** This crosswalk is derived from two inputs, neither
> fetched into this folder:
>
> 1. The zones of the `school_attendance_zones` geometry topic
>    (`data/gold/education/school_attendance_zones/year=2027/zones.parquet`).
>    Their bronze and checksums live in
>    `../school_attendance_zones/bronze-data-structure.md`. The transform
>    refuses to run unless the zones' last validation passed and is newer than
>    the zones file, and it pins the zones' sha256 in `_transform_manifest.json`.
> 2. The 2020 Census reference bronze in `../../../census/reference/`
>    (`blocks/`: TIGER/Line 2020 blocks, P.L. 94-171 block populations and the
>    2020 block assignment file; `tract_boundaries/`: TIGER/Line 2020 tracts),
>    through the reference layers under `data/gold/education/_geometries/`.
>    The checksum table below lists those files by their path from this folder,
>    so the freshness gate covers them.

## Overview

- Rows produced: one per (zone row, 2020 tract it covers).
- Population weights: 2020 P.L. 94-171 `P1_001N` per block (232,717 blocks,
  10,711,908 people), placed by the block's 2020 interior point; blocks a zone
  line crosses are split by area (in whole persons).
- Tract totals: sums over all of a tract's blocks (2,796 tracts, the tracts
  dimension's 2020 GEOIDs).

## Source Provenance

See `../../../census/reference/blocks/_provenance.md`,
`../../../census/reference/tract_boundaries/_provenance.md`, and the zones'
bronze documentation. License: U.S. public domain (U.S. Census Bureau) for the
census inputs; the zones' per-source terms are in the zones' `sources.yaml`.

## File Checksums

Generated: 2026-09-28

| File | SHA-256 |
|------|---------|
| ../../../census/reference/blocks/BlockAssign_ST13_GA.zip | 97fee9eee9eb0b338e9f8ea937c2d667c5293a4c1e38182bfe1c4786c4dbd111 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_001.json | 1cb5f53d504c794297833724d9e646fa317425b30df2efe9eeb2a978a57f5076 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_003.json | a72f9be0328ff9e7f1631a0048739aeb5cdd90f018110688721b2afa9979d7ff |
| ../../../census/reference/blocks/dec_pl_2020_blocks_005.json | 92a4673ba4a26641bd3f1f6d165173dafc33dcd8515cfa170ac72b953aeb3ed7 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_007.json | eaaa0f54e49b67f394049a9a412df2a57c7416660a891957a520560059723b2d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_009.json | f9e6f165b7d92dbd2dc8ef3292d0b8738621b2dd506256fdc1572379952cf33c |
| ../../../census/reference/blocks/dec_pl_2020_blocks_011.json | a198e968f1d5a2854874b3c192345371d705f601f1f3959781b5ff38c727d19e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_013.json | f7f5d127a63d8808711a28883bda5a159a7a5b8b52358af52f3724ced9068912 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_015.json | 27389d3abafb8cca06353eb9c8479e9d9d1980a636d4e40a7b9b7907728a0ac0 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_017.json | 4770d2f344fed7d0c366af428cea7aa9d66da1248ad0bfa6c5b8eaf7d82e2d41 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_019.json | 355a5b527b525778fa1dddc2b5b9d805e2ee61661183848b5d6f7e4bf40c239b |
| ../../../census/reference/blocks/dec_pl_2020_blocks_021.json | e68b6a81cdaa6cda54dcedf6b29a0585faec970a3b679330e15e9890f3324bec |
| ../../../census/reference/blocks/dec_pl_2020_blocks_023.json | 796cc10ad7808c8b77eba7e3a130017fdeeea952c214e0a621a828ba06182c57 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_025.json | c9333f8728b1934e86549df96aeac1c3b02ebf777ce0c75f4fb04b3d0f7ee657 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_027.json | 13081bd8a0555afa2ef42496067ccae292f22147c680e401ed6c7efb03fe92de |
| ../../../census/reference/blocks/dec_pl_2020_blocks_029.json | 350e1598304d6ce5284c08130d3fc677d95fcd181916130529db2ae7cce53b88 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_031.json | e299ab344ebe785e1ccebfc7c7a9ac44271aca187804ef999aaeb0ba334074b8 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_033.json | dfde34ef4326c909ea7a84a7a0c30ed3074ed4ff5340109968b7ad1bb62dabe1 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_035.json | 9e5d5f930ea2ca2d94c28849e4b788da66513aa78d31fc9eac732327c182e5f8 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_037.json | 3a53849b6b31ab1f88b11bbf9d967be3ec1daa96d4d7e41a726b0769ee94cf22 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_039.json | bbc0ade26068a66296269a2671b170050f9ec88400458ae6fb623d54a7d03e6c |
| ../../../census/reference/blocks/dec_pl_2020_blocks_043.json | e25c2040a1f0c903c5e08e21616eb77516784c23021d2311e700d4f8ff73b30b |
| ../../../census/reference/blocks/dec_pl_2020_blocks_045.json | 900b1bbf21337b5ac796647d4aaad66d75edef411bc5c1e33a53d1c88f4f1e1f |
| ../../../census/reference/blocks/dec_pl_2020_blocks_047.json | e7bdd7e874979fc746398b0f185f6b27eae2e376c6d6417d095d488142bb485c |
| ../../../census/reference/blocks/dec_pl_2020_blocks_049.json | 0fb35ed66c737cd804d852858f76ac9aee05ba662dd662233c46471bd9981d94 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_051.json | f3b2faba99b7d7c24cda1a4f6e91dca7e08f8ff540241cca7f7d9a0300a637ef |
| ../../../census/reference/blocks/dec_pl_2020_blocks_053.json | 9cd0b590e6883a2a54dca357476368282cc60122574041c1646187a29657c2d2 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_055.json | 04da2c9482d4f886c15fe928cc635dea651afe10576b64d0df125e9cc58fdbd5 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_057.json | 2a8008279e95ee495cfc7dc2aed2411a985a86e09f81ff2d06f479e9162ae8f4 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_059.json | 29effaeb1f1424cd76a04c3f6e73aadc430ef7a7262bd0329b0324cae26a3ce7 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_061.json | 17db02f2513cbad8e951d6d535d00aa33142398f50d65df7676528a351ccccbb |
| ../../../census/reference/blocks/dec_pl_2020_blocks_063.json | 4f0038f3e1961ef47dc5df218fa461a997c7ecb3242d1935f1155c7877613ae3 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_065.json | c34a6952dac476c39b746e7ffd874dba66c0a938c4c2fe4db4216f7716b2c80b |
| ../../../census/reference/blocks/dec_pl_2020_blocks_067.json | ac7ae89e8cc237574adb2dbc318cd35de7d369f7f8a5269050f0742451cd4ab5 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_069.json | 8899f5143ba09dcfb06dd116097837d5102e2a5e794c43e86a94aaf64dcf5ae0 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_071.json | d0ec3a91635699f77f470c2b065d3cfc8ae8980da5eaa46854afc46554aca3ee |
| ../../../census/reference/blocks/dec_pl_2020_blocks_073.json | e33c04a9304b321e6d3677638e6b7cdb1b90b420e0e032b2a8924fdea8ed237d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_075.json | 111f470c38b12eed3cac6ac976073370aaf1348c548e92d280e81b2e252d078f |
| ../../../census/reference/blocks/dec_pl_2020_blocks_077.json | 591154fc57c7ad337120356675d0318b6ed7723465802e2fbfc8341a9d9e9ea0 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_079.json | 78bbb90ad6230d62c0f47590c6d042ca2f5c78ddc80dda4ffede7b7638f34cf4 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_081.json | 64c9c00dad85bbcb744a514610d92449bdf50817f7fb1142668eb070d796a721 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_083.json | bcdc4aa5c928a8c33b217df63fb06ad49334998357feb2a33549ce959555842d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_085.json | 6fc89bc7607cd4dd6a0bb5a4cc4ed9f12d0e9df5aeb3f248e1bc0cc214e32124 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_087.json | 3fcff92f85b920b48c02450423b26810d82330677de56bb41f1c445ee6be0ca6 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_089.json | 1ba55ef3375a9ade02030599d995d8c3b17db5f7f49aeff968e7aed1e826a05b |
| ../../../census/reference/blocks/dec_pl_2020_blocks_091.json | 1b69da811d9585369aee0f40e5017326aa9662f8309ca7f93e717886075b23fc |
| ../../../census/reference/blocks/dec_pl_2020_blocks_093.json | 323092c23729c473ade723196339f5c7cbd7c3f3af546fd5dfc2f2316742b6b2 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_095.json | db7215de50118196ad73b200278b8dca75245c6ddb6b3898479c848cb4465b43 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_097.json | 9704ee8c9effef6bdf39bb99fecd4b5db2d434ee51deae6c594feaed0ad7f6a6 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_099.json | d78648ad8ea9fac8ebf18e788b5787a5ccae8cb2547974a4d0d8769af543a00e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_101.json | f570606a986b1d905f394977cee9848bb0072cdbbe3eb5a9b11398ea195c86f9 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_103.json | dba2385c4e5528ba3c75f7cea289ccaa70fe9e6e0f50d41d42d5cb680e4de439 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_105.json | adce91972cbd91f7ebe641267cbf0f1d0d7bf7d08b2aae47f8095e5734f36214 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_107.json | 73115cdc08efa350b6b75fe632a4fabb3ce88a33ae451867345b89710dd540b9 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_109.json | 653eaf9999db3aa3614fbc12e9266e6d3ffb43254f8bd3f0b93b015c66ea9b5d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_111.json | 5423744510cefc33d57d6ab435eab639d4e4b31a726a263358c6946777e5bcdf |
| ../../../census/reference/blocks/dec_pl_2020_blocks_113.json | 5dc736489bfc07c0d068b202657e4e46fb630a0026935a795fcd806b07d6341e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_115.json | 4e25dbab0472fcf14f7834f2056ab937e5ec4e341dd880ee19450eff618a571d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_117.json | 0869a240707b1cb99031034dbae47193fad2951b3a6a7fc8a9e8bb1475b6b8db |
| ../../../census/reference/blocks/dec_pl_2020_blocks_119.json | 239b5eee50074b48ee5ca40f98a7a14f559be43b4e3e5d20872a1225a03f9498 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_121.json | 9e7568cdd680da52f54464adbca4bdd1861d57125946b245168a646f284dfa9b |
| ../../../census/reference/blocks/dec_pl_2020_blocks_123.json | 9f724870f3268f46486c6a06b407a00e328d194cbfb9d86ae17a6405193d4f25 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_125.json | 57a7284abf646cbb52add309152081f687a1f66bc8aed18728880f97dfabd95c |
| ../../../census/reference/blocks/dec_pl_2020_blocks_127.json | c922959a80052c92eb016d0d3efdce41aadea48bf2980494483a2c5c6cfd9440 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_129.json | a8dfbd32a720b7bd47bbd552d77fcec07a86a76da72c54cdd1617df34dce114b |
| ../../../census/reference/blocks/dec_pl_2020_blocks_131.json | 956f8f61e831a167a428fb5faa687e48fe18d1ad9ca0931d97e944b833125e05 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_133.json | f05eccfe6a99922b5c806dfd1d3b3d8e337b030de52e5e3735bd038c5107efd9 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_135.json | 207180f7f9173496498b72cc0f42e43e175bdc5293ba0895483d5bd619f5c791 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_137.json | 0e843ff57831f549a212c470b79420e4a30f3719c648a52f8d1b2f6e760cd495 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_139.json | 0516c0ef61bf52bc9cd7ce71003c47a220f0f7a94d7b71c2aa9c0c84765781f8 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_141.json | bd4194610380cd2fd73cd53c0ea29fac9d3d9d95329b5bebb62e8cb1dc932cb0 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_143.json | f82b3d59550c3486766564189a0f2db147373cb4a4092e06da3cbdd34f229dc4 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_145.json | 563407f68067ddf89ddc7086114e0e08b1e1f3a397f015b9b7aa1e48b9b26817 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_147.json | 8299ff67cf9f34003f1af45406f4408e88d5f17f41f19b660bfb6aac9ce9df41 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_149.json | 80763acf935f2ac6539627ea11faaf5c9b3a76bd2504b186a2d3ca44c419f311 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_151.json | 5d0f747abb6ae31c2f2eea24c0d3dc8721ddc67863808f46e6ac83a3bd60aab9 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_153.json | 659ef87d90a5512c29be3adbc8af398ea498f15da0316354de46da17e2fcccc3 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_155.json | 6084d2b820ecf248e43e62add6c77adf99ad15a374857a35e2fa1a04842553ac |
| ../../../census/reference/blocks/dec_pl_2020_blocks_157.json | 18be10f39f6cd2c566a75483f363c8d6fd2c836c90209a3a1e24bff46a8c1d55 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_159.json | 266058a29d72f6bf11c62c45d4b5c03e1f573ade6449b872ec65ec6952d91b66 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_161.json | 9f8b3ade5e3f229aa3a017bc0608fa37070e45bf0ef9df1258e8dd7701da9838 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_163.json | 9b319adebee235dff0e4484e35ca86ede0dedad3339f904b38c94958401366c2 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_165.json | 846e409194c5afd17a2ce4df461832812e8f72d257d14b29611481fd5199a373 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_167.json | f43adb91c0bee3d654795b3536b6a490438161b8be881becf6ba7ea6f52c4d03 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_169.json | 598001c0108aa531636b78f80b6cd0ceebc4c952cd2273dcb28ae479b340a81e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_171.json | 933a0893bbf45064cf5c33a293a2305a9232dbcc2b42f34ce470be2e7c013bdb |
| ../../../census/reference/blocks/dec_pl_2020_blocks_173.json | dfc618cb62dce41a8edefb96d9c6bdeaa7c62aaf34ac6404c5d6c76e30e6d740 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_175.json | be76dd37ec695ddf44bd94c26021ce690ff8a422fc1ff15d83cb81349e3911db |
| ../../../census/reference/blocks/dec_pl_2020_blocks_177.json | f958cd5cc028b2bc6827421a828e30cc019fcfc228b3f8589f7f50dd538b2b62 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_179.json | a0e73c2e435df45508b2671925ecf202e62952fd020ca0b4cb71aa51ea3f90c4 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_181.json | 5e8acf66f3ecc9e6015e221f0a2a2673b22b0a50d117aefc102c3315a5ce3489 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_183.json | 69f476192dc6508dcd9218b4b7f72170cc55d8356b16d28532ace7b116165ae9 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_185.json | 91eb40bd9dce5e6cc22670aafa62f190b0853968d371e410bccabee7f245ee21 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_187.json | 0a45742fb29226d5372be44cd8aeef74e1e015ac808099264142c0295252a741 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_189.json | 52c7407d780d6be085751d3557f8b3a917fd54029a9ca58bcb960344a420fb91 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_191.json | cd11295f4d67a3f08e8f0b7920b73f0bc501c971838dcabfc231525031c864cf |
| ../../../census/reference/blocks/dec_pl_2020_blocks_193.json | a05ecdd20c21f5b7b019029ce5d725591c42d724639608b87a0b0a47e6a347f2 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_195.json | d3f0b110847849c780bdbd4ca02cbcf445ada13a913f28e704ede09da0a2353c |
| ../../../census/reference/blocks/dec_pl_2020_blocks_197.json | c5712e66f6fbbaa303cf304a6dac3bcf9cd27b98090544040101da6cb1ba106d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_199.json | a84ff19974e21423f8bbb6ca6e0956c38fd982f922a284eec8db507075be86f4 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_201.json | 896dee3da2e155de60f00256ab5f341643743bdf57388d32d3a0945ff8897ea8 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_205.json | 7cbc8fbe493e11ed549bce2f4eb4d57983bd7ef6099f8b1924a4e08202b8b657 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_207.json | 0db9813d13e0b1e7dbecab7bb65e3ee2c5b2bc4a78079595dd798e6f64128ba3 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_209.json | 55aa8b0ca5443179baf0c5a37a80ec34753652c5d07aef1e22d3de45c9052989 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_211.json | 279b8ef3230f35ad9329e89b76e7ec2d72995fb8d0a9738263853eff63ecc392 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_213.json | 610097e8b479e1d4b9fd67c0ae4fd686390ed24e82f080fab6b1c1ca2d02cbe8 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_215.json | 62e82e087716258a72042f6fd6b90e13046aef3e6bbf283a25d58af3c876d633 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_217.json | 7252176e5fae231dd7681b2c85ea67bfc6260af8e8842fc836b53a349bfa5507 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_219.json | effcb89300d39916eaf901af4d880d99c9f076b270e485f7c806bb224a0a2a6e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_221.json | 8d265a3c058309d78937ec85e9b48e43dc86489ca8396fb666e4021ce61aeefc |
| ../../../census/reference/blocks/dec_pl_2020_blocks_223.json | e8edab6b1a4ab4a2ade96039cf7f359a9ae48a1b2a36c748e4fd8388961b1dc8 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_225.json | 477c52e930e9ff73d3dd7ffbd1b4e97c377ad3000506d0477e2c945be5c75b75 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_227.json | f9455fe558bbb64353abb10bd5152555225d99e67e308fc8bdf8b4437ab91320 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_229.json | fce8e514a5c9e1a8178f1965eda8018646d2a49dd29b438d80a7fff94329324a |
| ../../../census/reference/blocks/dec_pl_2020_blocks_231.json | b64eb831f17b08607660203ed507cafdbcb7582833d32263ec2f8cd0458d2351 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_233.json | a6473a95f89c24ad355dbf752422d00fff82cd71c7f184e79f603fbe65c1f772 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_235.json | 6834056e5bda022f6ccecda35ca66dbd201b99d5321fe3408db07dc620a4d41d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_237.json | 2d760458af21f693481a8b18d47d9d70e38b468d8f4ebff4b7fbeada5183f133 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_239.json | 0ca0d15fc9dab8a4ffb00de40b1e38fe91358d156fc65ae7f4bccb46fa65c6ee |
| ../../../census/reference/blocks/dec_pl_2020_blocks_241.json | bc19541b630203392f4d42c157652df8d8044ccfbb0be823b5a286faf4c8644e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_243.json | fbb8fb3c5155133f2e50ed2a25cb9193283e547ea883fc1b8de46137aa33185d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_245.json | 7d2950557e33ac938a83f61e4e4d3197771a021d080e8b88def746c74a9ec0a5 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_247.json | e4d931390114295332cde8e6beae3d0db256a81a100e7cc66c4338d374c7ad28 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_249.json | 285d9ed4040b847b0bf7c398a30451456f6cda3db0afe132f54446c84eaa292d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_251.json | 18c81b6b4f838debe3a0032d6189aa73f2166e811efa30e3c4d7b42d9d666361 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_253.json | 31e81f86f036c58dd4c001ef3ffef362191bb9a174c3359b3add60cb0237015e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_255.json | fcb6cc4e5147392b80c8dcde47cd0f923faaf17ccb42a28986f0aa3e2c2f7bb6 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_257.json | be05686bf75ab51838fa61bd727f4beab2edec13e414884ea79c4274b70b9d65 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_259.json | c867c3025b94e6d62ccfbf2e4e01d9aaf07402dca52509683c0b18ac648db6db |
| ../../../census/reference/blocks/dec_pl_2020_blocks_261.json | ba8620531e5ff93e91609791421c31a7e17d518a6a785be9bcfe0fe5f78d11f2 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_263.json | 3d480e7b20be0c44a2c00ad314265c38fadfd7f694b4d5cec350fc139b38a64b |
| ../../../census/reference/blocks/dec_pl_2020_blocks_265.json | 3f798cabeab922ffcdd59bdf8c67e4711b1e2fb7cae321ab97b86da75da7b2ae |
| ../../../census/reference/blocks/dec_pl_2020_blocks_267.json | ad0ff9ea4d4c18e3a0ad8564e0b289786549abdcaef78184a66544562aec89e7 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_269.json | 03ccc64ce842c6dd3506cadc6380ba808125d451783594831cfcfe47e6c41ae6 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_271.json | f3379dd0cca82d678eb067e72be122d33c21af8b6ce57f2fa79f06d3af1ceae3 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_273.json | c98e80e0b939a40bc14a109575542d4ee0649ea3ee43778956528d2796c80adc |
| ../../../census/reference/blocks/dec_pl_2020_blocks_275.json | 4b4cff2dc11a186ad5f60d40cc84c8f0d3fb07c1660e12d8b080ea68b64f87ee |
| ../../../census/reference/blocks/dec_pl_2020_blocks_277.json | c1ca0fa48180bfc32e164a96f5ad39b0f9ed11e93f0347ad9c80baf0901a8561 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_279.json | 4fbbcd54d07126d0f388107f53f7f99268abe0be7d7d0e6ba1226b1899fc7bfc |
| ../../../census/reference/blocks/dec_pl_2020_blocks_281.json | b1766dd7aa3a246ff80592d0134fc76e92c85f3150d8b5001a1d7a01fb0dd511 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_283.json | 700ccb7cfe311b55432d0159a4c56b6a19e702159d83b52d391d50d1d378baac |
| ../../../census/reference/blocks/dec_pl_2020_blocks_285.json | d4f705844dac6748ea7932f151c6246d31431357d85442cdc6c4ee7cd1dc9e59 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_287.json | 585f5d31a9fe9f87a8d78fa85dc44e7723e33adc17c192893a74c6fe50700ee7 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_289.json | db144c207231349f483facec2841703e847c044a8579535b73411681d6e2d36a |
| ../../../census/reference/blocks/dec_pl_2020_blocks_291.json | 6c38236a7575d574860bf1b426d0661d33c809178a26d89d62c098a7c94ce4a3 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_293.json | da0e18691f594ac858cd944d8425764b54b680ca1d2b3001cf05a536b181a1ae |
| ../../../census/reference/blocks/dec_pl_2020_blocks_295.json | 36037759ad6a4bd4476c4a5c303fa4f61b2717e29f67be8074b7246bd1a6db10 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_297.json | 078931430b787b1be7003da474036cd9b73eb713f9e35eff2d2890ec34d14599 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_299.json | 909e3f603ea4f0ee34712d27646dca759f0c4b773457ab4f75f46c835960880d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_301.json | 8a544ca4e5a751e5c889b8f63912072a778c3cef9488bdbaa9fab8de5b5f5702 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_303.json | 3caf6b4d40b46dd41a5b94e616f48698aec6fa88f24f0732d702450381a9744e |
| ../../../census/reference/blocks/dec_pl_2020_blocks_305.json | 04594f4b6c50a093da145b83e527c685a8cb2024c4882beeb042aea7a86e324d |
| ../../../census/reference/blocks/dec_pl_2020_blocks_307.json | 412a160ed2e3f1ef26d208d149096417c8202f04bd441e0211c9b513609247bc |
| ../../../census/reference/blocks/dec_pl_2020_blocks_309.json | 937c6db4523233056472f9d079e7d27f55ab14f9efe0896efaa40841f675796c |
| ../../../census/reference/blocks/dec_pl_2020_blocks_311.json | 9e8d1b27f4408dd0c3d42fe96ce32d88210255e207cf0cdafbec38a39c58eb42 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_313.json | 2c1e7bdd6d197044afc9f2923f044b8866b4fe509e4ab36dd5ab30a44c4e8e08 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_315.json | 1062757c5429a6e89dce1862432ba128c782736e4d828a39f490c2e8db7ccd3a |
| ../../../census/reference/blocks/dec_pl_2020_blocks_317.json | 8ee41f875ab658b91dd74660177bd3a288eb965d0fb5e8f2707acefe8b9567e3 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_319.json | ee83234c44f149d8063bcbadd64236aaef600c067ed374395435f398132f8d71 |
| ../../../census/reference/blocks/dec_pl_2020_blocks_321.json | 00bb82deceb17b572fddf9990795965dac646b629faaa8a3e3efdf7539a23569 |
| ../../../census/reference/blocks/tl_2020_13_tabblock20.zip | 089bf2763209a553aa3e8223dd2529d6fbbb319e2e115fcc32a8094179d362ac |
| ../../../census/reference/tract_boundaries/tl_2020_13_tract.zip | f792710a3e2955c6fb9a486e00df08a9761c57a9d5d2f418dcf1650ac1e71c87 |
