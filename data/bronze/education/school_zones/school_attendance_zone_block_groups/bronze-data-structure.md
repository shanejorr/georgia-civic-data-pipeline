# education/school_zones/school_attendance_zone_block_groups — Bronze Data Structure

> **Mostly derived inputs.** This crosswalk is built from three inputs:
>
> 1. The zones of the `school_attendance_zones` geometry topic
>    (`data/gold/education/school_attendance_zones/year=2027/zones.parquet`;
>    their bronze and checksums are in `../school_attendance_zones/bronze-data-structure.md`).
>    The transform refuses to run unless the zones' last validation passed and is
>    newer than the zones file, and pins the zones' sha256 in the manifest.
> 2. The 2020 Census reference bronze in `../../../census/reference/` (TIGER/Line
>    2020 blocks, P.L. 94-171 block populations, the 2020 block assignment file,
>    TIGER/Line 2020 tracts), through the reference layers under
>    `data/gold/education/_geometries/`, exactly as the tract crosswalk uses them.
>    Listed below by path from this folder so the freshness gate covers them.
> 3. **This folder:** 2020 P.L. 94-171 block counts of occupied housing units
>    (households), one file per county, fetched by this topic's `download.py`.

## Overview

- Rows produced: one per (zone row, grade, 2020 block group it covers).
- Population weights: 2020 P.L. 94-171 `P1_001N` per block (232,717 blocks,
  10,711,908 people), assigned to zones by the tract crosswalk's block rule
  (interior point; blocks a zone line crosses split by area in whole persons).
- Household weights: 2020 P.L. 94-171 `H1_002N` per block (this folder),
  apportioned with the same block weights in whole households.
- Block-group totals: sums over all of a block group's blocks (7,446 block
  groups; equal to the block_groups dimension's `population_2020` and
  `households_2020`, asserted by the transform).
- Year representation: the zones' school year (2027 = 2026-27); the weights are
  the 2020 census.

## Source Provenance

`_provenance.md` (this folder, written by `download.py`):

- **Source URL**: `https://api.census.gov/data/2020/dec/pl`
  (`get=H1_002N&for=block:*&in=state:13&in=county:{county}&in=tract:*`, one
  request per county)
- **Retrieved**: 2026-10-03 (UTC)
- **Method**: scripted fetch (`CENSUS_API_KEY` from `.env`; existing files skipped
  unless `--force`)
- **License**: U.S. public domain (U.S. Census Bureau)

The reference inputs' provenance: `../../../census/reference/blocks/_provenance.md`
and `../../../census/reference/tract_boundaries/_provenance.md`.

## File Checksums

Generated: 2026-10-03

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
| dec_pl_2020_block_households_001.json | ca614617522590cbbb265bc422ea13faa19b8e8408f6b73a3559e5c902fe5801 |
| dec_pl_2020_block_households_003.json | 65644a19afe3b98cd3083671940f3080439dddb810211d28247dbf15661da0b8 |
| dec_pl_2020_block_households_005.json | 097899dcba71be9d075daf1dfb4dfd3874df072a61d178c6084731162f366061 |
| dec_pl_2020_block_households_007.json | 60980051ed085bb7dbfa31413189ba4a3e9989faa16b2922641f959f50505192 |
| dec_pl_2020_block_households_009.json | 2df2da083212353ac21625551c62eabbce31fc76a1dbf74d57497ceba7db6eea |
| dec_pl_2020_block_households_011.json | 34b7c9bf2a605294af3b63780c7ef67d67979cdddd1c8ea5826d709da5d175e0 |
| dec_pl_2020_block_households_013.json | 4815376e78adb09986494d8b478343b9177b531ac5108292f6ed9c8fbc2d3f11 |
| dec_pl_2020_block_households_015.json | 060f5b8ff42536afc77aca7a6355902f24524afcc088bbbd09769dbf11a87660 |
| dec_pl_2020_block_households_017.json | 354e313a3abfc480bc439ac84b64a7759dc42af60378e13cc813a21859a6e591 |
| dec_pl_2020_block_households_019.json | bc5cab213ca8536571ee0599fce865523617e95e67c5756f92402fd51013582a |
| dec_pl_2020_block_households_021.json | d65944e30296cfb152a816a8238ab413bddae869f1bc0b922cd008487e3c7a74 |
| dec_pl_2020_block_households_023.json | b9412eebcfda57dc2667c9f0824cd333b93d2414a90c1d7aa74179828a493204 |
| dec_pl_2020_block_households_025.json | 42f83f7329f13491b71270f488b5a2b57b1733dad8c03c972efd2b7b30377516 |
| dec_pl_2020_block_households_027.json | 915ed1584a23800b984ee4d994c7899b7a0e15b13e21125a01114fa1251a2b7f |
| dec_pl_2020_block_households_029.json | bebf38162d08164f764a5bca52942be17c9f24deb580aed2a4961f9a357ef5e8 |
| dec_pl_2020_block_households_031.json | f1721c7ef7ea80360b645129c6d08339071154ed79151fcceae58bce6ef885ac |
| dec_pl_2020_block_households_033.json | 87d22e0af5f4cbcda2b6fb0e68a3439c7a2b4235abc6b2a07f920f4cde394e87 |
| dec_pl_2020_block_households_035.json | f9e833fa857bdd89e794313e6229e80b6226c2422a073ab45929fdde437313f3 |
| dec_pl_2020_block_households_037.json | f35eb20310655d4019155b3cb43da1fb3dde2bfe22b484c03ac8457d34dc9314 |
| dec_pl_2020_block_households_039.json | 83cce5d595055308121f3922ceea61a19eec789cb86df3c87c7c6bad041fde73 |
| dec_pl_2020_block_households_043.json | 70b2971395fa279c247b45bf809dd4d162768581e63a26fb855de8d0d699b06f |
| dec_pl_2020_block_households_045.json | fc34e882ee3625b00579846114fd06970522dc61dc4417ea2666024d6a18986d |
| dec_pl_2020_block_households_047.json | 6649da94d1a003c3170acb4775d26bb24fbff2e54c3c5f978f3de408e2aef2fb |
| dec_pl_2020_block_households_049.json | bdc08e11e437ea59a1c4c2a72ce7de4c165bb12ef0d68dbd322656e4214b119c |
| dec_pl_2020_block_households_051.json | 10e58974ade37b5eac74b5f7da8ad49482298f54e57bdf238b945c9c9839d1b4 |
| dec_pl_2020_block_households_053.json | da257bf07793f240c1dc21d3bff63d761fc677e5b968e039b8192795973332c9 |
| dec_pl_2020_block_households_055.json | ee00ede5a56da1c578360b79e1e1424167aaeebb69df09e7cf601cc00ab2dfb1 |
| dec_pl_2020_block_households_057.json | 9eee626ac39b4835dc271006682a07ea1445a4e1a62b276c5ea9a67479bdd844 |
| dec_pl_2020_block_households_059.json | 54df47f0971a3be72b17b7ae79a632517df40f5ba38ebdbb0af5ab6101498ff6 |
| dec_pl_2020_block_households_061.json | 664c3dc4812d8cebd55f72060bf71f3c350ca6d199f7239de509ea8e2a09dc58 |
| dec_pl_2020_block_households_063.json | 33520b8784dab82d54b44e8797970d60f7340323540016c62e2a4850a3c78916 |
| dec_pl_2020_block_households_065.json | c53cd5b6d3638f51b7ec931acd443855c781011a0e684d331562b669c19f10ac |
| dec_pl_2020_block_households_067.json | a945209cdd24e9333308f95376175991b184124052fa50584143a68262599e86 |
| dec_pl_2020_block_households_069.json | 10c0ceacbcc2fe58f207287d8fd7a8b050eafe7bb4c5d6154d288fd28e7c6015 |
| dec_pl_2020_block_households_071.json | acff0e483110fd9977d971be39a8c7be4e9dbc6a63bf01779dec55b038062555 |
| dec_pl_2020_block_households_073.json | 86c2866cbfa1d0f2d66d7289b55af6f5eaefee0e1179a329edb8d4b0c3f5e6ab |
| dec_pl_2020_block_households_075.json | d2bb838dc3fb92806a29dc8442369b72677e623d09b6e4777d9bf5d8a28f3f51 |
| dec_pl_2020_block_households_077.json | 949198ff843b20c9f2884799b81b5ebf4ada879aba47785da1a4dc1694e28caf |
| dec_pl_2020_block_households_079.json | 811da2d6b1af6f6ef1282a1c589cc172ea9afb40242ee733c5be2ebbfbfebd4b |
| dec_pl_2020_block_households_081.json | 973a3f5f807a042f0efd1782dcf69598f24547eb5abe7b2ff31ca5ad2d971c0f |
| dec_pl_2020_block_households_083.json | cc5c22eaedb66ec510b8b7bf84c70b90762f902f6f05403251ebfd5c2408910f |
| dec_pl_2020_block_households_085.json | 4c7fb68bdf9c140a32dc61275a5c38400ada13cd4b392983b361e691072a5a2e |
| dec_pl_2020_block_households_087.json | dc9b6bf1d929777e33768ee220d147592c312294d4a5e01cb703535dd97a138e |
| dec_pl_2020_block_households_089.json | 8c0a7dcd612d0e7cee6486401918b1696391aa45f32f46a9d7a11e4701ff7c47 |
| dec_pl_2020_block_households_091.json | 0f1ecf7bd569ab1451ef1a2f928e08a36b1ceace96b293a808b99659ba110d15 |
| dec_pl_2020_block_households_093.json | c8f40a078a7496431e5d73349fbc3712294ce9c83fec532fccba33ea85aca98c |
| dec_pl_2020_block_households_095.json | 91da7e854e72b87b03b900c528e36f26295e2663b84920399db4e022cb8e4c26 |
| dec_pl_2020_block_households_097.json | 2876631760f61fdf4b09288e3fe7647e070dcad4f3b0320c19a2a67e575cc531 |
| dec_pl_2020_block_households_099.json | 305c6e974d6822548a750ebd0e9f9f1bfecdd88349032a7fccd0c8e997ec4744 |
| dec_pl_2020_block_households_101.json | 9eabf950cec64d89a13831dbc0b2ee3daac68a769117d76e7edd47a69016aa0b |
| dec_pl_2020_block_households_103.json | 1cee160338ef2859d6854f6db44f7be8a5d6a1d22e5424976d6c9ebf319c8b02 |
| dec_pl_2020_block_households_105.json | 51158a841c24a982f0c52fd4b3a2495005f05c657a62b7f9d834d957c5e1d086 |
| dec_pl_2020_block_households_107.json | bb389463a3592b5fe127f2cb113b7a7b4df04480aee5a5b053ab40023297ab9e |
| dec_pl_2020_block_households_109.json | a202507c79e57df9efae3f1af019d41eed00ccf6afeeb40952515391b7c5e25c |
| dec_pl_2020_block_households_111.json | 46dcb2b5525afa38dea0364bb8d7d0cc09358e377bdd894c55aae3caec31c480 |
| dec_pl_2020_block_households_113.json | 71247376d8e4f4e3adc8fbb14b7c0889f1133582937a0ec037ed35c314267d4f |
| dec_pl_2020_block_households_115.json | 997a6d4f4f61ba9f666c4f91baf8f51bc427cae9af4405961e47ee941956aad0 |
| dec_pl_2020_block_households_117.json | fbd6bbd3d5e089c1e235be09812674f714382447d931c4fc0fcc0e6d5bdff865 |
| dec_pl_2020_block_households_119.json | 988d012ce4357157e3f4cfd74342874341218aa1971bf5ae527f6d0bf6913408 |
| dec_pl_2020_block_households_121.json | 3761161a0508f1c835ebc845742e5edc54d45ee2ff112d0e29c5acc0e60bf1d1 |
| dec_pl_2020_block_households_123.json | 343ba20cf0600f0b954e16aed5b3db17a2bb9c79b5d77be1cb37e2e3ce4e4732 |
| dec_pl_2020_block_households_125.json | 0f518b47759907e6615493a589b38354456b35abd734ab8f48d4006a70d1fa4d |
| dec_pl_2020_block_households_127.json | 531023354d147c2df8f9a086e5c230b21b21c4f8574dbeed0936b2ade25abd89 |
| dec_pl_2020_block_households_129.json | 35225679b3819b4a131de8ab427b6e33231195d74903361142c973bffa85db2c |
| dec_pl_2020_block_households_131.json | 28b43ef0c8b58424e0c4ef058f91979666ca6a53becbdfca7f67465e201b581b |
| dec_pl_2020_block_households_133.json | dc706c26a40c33f301d17f33d519fa5e1aff3650ed52f90b17c538ab9edcb378 |
| dec_pl_2020_block_households_135.json | e7481f7393372266abbbd5b37898e9a73d7d7b4ec9cb85727862f8b031c6f68c |
| dec_pl_2020_block_households_137.json | a018166620eb0cee4412544b14cf520eb2e928315e1bcbdf0d3cf3421c7b5d84 |
| dec_pl_2020_block_households_139.json | 9034f8ce8f036c21110f7c3c629c798c61a536c447e532ba085098ecf461f5bb |
| dec_pl_2020_block_households_141.json | dc439f7f289224d2fabe7d3efee3b4962357dfde7dbf0912fd9fa61702b98eea |
| dec_pl_2020_block_households_143.json | 1b6c7a719bbbfa5ed488f4eb002443d957771ebd6a02a6b4772acf8b127e7c12 |
| dec_pl_2020_block_households_145.json | ee16988493098dad9984c32fdb782d5a12403b7fe32f518d65c27dc0177cf01c |
| dec_pl_2020_block_households_147.json | decfba5110784fb8d521dea2da6baa6bff232d90c39cc1ceb5b13b994684e0fa |
| dec_pl_2020_block_households_149.json | 6b8c12f156781a2ad902cf8f17af54dbe610a210873965bcf91bc8dd741b5f8e |
| dec_pl_2020_block_households_151.json | dc9727a271568869ac7748be8774c6206eb6d63e88e0e36236d4bc10d9580888 |
| dec_pl_2020_block_households_153.json | a2eeca823f5ad735b163a7ab71ee01f7df4107fd322cf7e8359610208ae636aa |
| dec_pl_2020_block_households_155.json | 6a4d2d1e096ddff0351b5e1439a8a17775ff3074e3289bf6c0bd64097c69f6fd |
| dec_pl_2020_block_households_157.json | 598daffbfddd1b73e4d03b8a52442b261f667952a5db2fd793cdacf802cfef6c |
| dec_pl_2020_block_households_159.json | 6320eb71cd59b1c6d5fb5cd56e466429bcf9d603062ec2ce33a4f19a59f5f879 |
| dec_pl_2020_block_households_161.json | 1ca0a255ff124184cde8c9cea9c7b5d002ccaa997857543086914ebb2305ee06 |
| dec_pl_2020_block_households_163.json | fdfbe744e4f770da015263b8cb78bffc75405f256619104efbb0fe643ca3592d |
| dec_pl_2020_block_households_165.json | 8e4174e7f99cc9f8902b8601b3b3090a2d5f54c1943ea22bfaebc65e74d495b6 |
| dec_pl_2020_block_households_167.json | 4d117c8321d8df1971f9619751735e466599e0db6b5e39a735c0d7de8c4707ae |
| dec_pl_2020_block_households_169.json | dd54e50449a22da27eb9621f374f2f9d25dd2c0d0bf560351ed7296d577328e1 |
| dec_pl_2020_block_households_171.json | 9341cba075d69006c608d18ab1ffc1d02f0b951e0245d41cb5dcc6e9cbf87b5f |
| dec_pl_2020_block_households_173.json | 6606341e7c732958a1083e7c09af5ce03cb5b98b0016676fefa16c646aed6aaa |
| dec_pl_2020_block_households_175.json | 171a391d6488d7fe8863e9079e9c0cd51e849b3d032a751f61343d51dd5703fd |
| dec_pl_2020_block_households_177.json | ab481ab0d6da5010435687c0c26fd889766bd74cad35d57ac552a3c5d2059587 |
| dec_pl_2020_block_households_179.json | bd59dcfb3b12ff7a70bbecf3145b18ba8cf5ef079b63c47f596183996ca5716d |
| dec_pl_2020_block_households_181.json | 7ba78729a3c7d22d1c6bb5be773bd4d9109b3ad6a46609c1e0e5d37f49981dba |
| dec_pl_2020_block_households_183.json | 1243cf97e0c110a354f75e9d28745062229d8f97864fbaa8079b84beb8b8b7c3 |
| dec_pl_2020_block_households_185.json | 8c8bb3a21cc361096bbaee7d07d385eebb13b99313fd818f14f16264a8a34222 |
| dec_pl_2020_block_households_187.json | 8e60e83ddcf57d9ade53e1cdaf43f81dcfdd5c61cc3fb1fa8fe6325549afd733 |
| dec_pl_2020_block_households_189.json | 29cbb964d799bd476d2a502a8eedd98d3885f70158c05c629aef92a4898c9d13 |
| dec_pl_2020_block_households_191.json | 3f727cb18d6c5955c78695f6a672c2ecd53e5621fc601366d993f3ead6160c06 |
| dec_pl_2020_block_households_193.json | 7135bb8e2128c6172660f39d64edc414530c03eafcf3102b3e81b2168102ce9b |
| dec_pl_2020_block_households_195.json | 3cfd43be92b1808e56f703aef1186045e286af36422bf3ff822b30e4b4fd31a2 |
| dec_pl_2020_block_households_197.json | 66852e94ef1d1a39491a0e77601a61bba0af0ee3981bd2d554833bc984af0af2 |
| dec_pl_2020_block_households_199.json | f0d1120510ca118f86cd462ccd07c1f993d34eddf4703efef7733b6a7471f4e8 |
| dec_pl_2020_block_households_201.json | b338c625a9e15df4b9d683b4b07cdc143047d3c1782a10b5e77919567c8435b3 |
| dec_pl_2020_block_households_205.json | 980762b86a63dda644cf7a14d6420fc48c8fd8b80cda8ce85edc2459e1e7313d |
| dec_pl_2020_block_households_207.json | 76ed0cd8be557a66c0d7f6caab52233d865f1e328830c300c41be55bbd3ee4a8 |
| dec_pl_2020_block_households_209.json | 9951e569cf563cbbac872b25bc1276837c44d5a7b4295cbf8f77260f217ada69 |
| dec_pl_2020_block_households_211.json | 7bff2421da521c97adc0a1bb5009bfae7caeb083035a09179d7988d45697739b |
| dec_pl_2020_block_households_213.json | eeb5d5618b706bedbd22ee2229067b153c1b6e09ca94ad0928028c816aafcfa3 |
| dec_pl_2020_block_households_215.json | 893485f52724015b639c192e1319b90d5766b72daa1d1a884ab3ab470dfeed00 |
| dec_pl_2020_block_households_217.json | 79d1434bb2815c1c31087884a78c866bf16613a42c1eb9c46dd5be36e65806b3 |
| dec_pl_2020_block_households_219.json | 91bb00da42d4d7f52167e0317b4ee76b3b4c792528da9b7979178fc8ea236e94 |
| dec_pl_2020_block_households_221.json | c5a3cc995bc61967493410224d91479fda5998fbaa040c3be082683f37eae3ad |
| dec_pl_2020_block_households_223.json | bedda039f011b9851cacc21a33fda66b7863faea64b759897eef872e771f4661 |
| dec_pl_2020_block_households_225.json | 599e699647645f4366b28444c50ee6035a80da495879a06db489d68934ade798 |
| dec_pl_2020_block_households_227.json | b18b904197cd11e14ab7bbe09c4c3e565a732d535e771f8c0113c70b3053eb04 |
| dec_pl_2020_block_households_229.json | 7184a4948fd15651ba2327f4dac85cd015a19cedc0c7e25ffbebe4e050883abf |
| dec_pl_2020_block_households_231.json | 2515c461ce9c3915db05bc8081f3e76a35d40427b7e6b83f149bb9c3d07cd36e |
| dec_pl_2020_block_households_233.json | 9bea0f7dedcbb674ba18b4edf8bbf6e9deeb0109b03f9d4ecc50f9b3c7fb9a9e |
| dec_pl_2020_block_households_235.json | 764b5cc3249ccbf29194752c4d06bb8dbfebe0c5304e372302603146af934939 |
| dec_pl_2020_block_households_237.json | d4ed65e643b4eaafc659bcf22d72f089cdcf1b411c6687a75c19e03754b67fa6 |
| dec_pl_2020_block_households_239.json | 1003ba035adcaaa1112356c56e174e6fe720eec0b9ef62fd0c41cc4af8ac8599 |
| dec_pl_2020_block_households_241.json | 6b1421e7b0f06dc43d9c2eea7cf1b3a4e72d8278fc8d91889e71e8a0e67ed50f |
| dec_pl_2020_block_households_243.json | bae0f55e4a99d90caa844cebaa64f7e95546f225ac2431a57049d392fe60d460 |
| dec_pl_2020_block_households_245.json | 862386e35e640f232731751c022595a22af64e7740fbf5d37e185ae26f61ba02 |
| dec_pl_2020_block_households_247.json | 5b3a8a25f3dc7c11d08314a2d541ef598a344ba0f9ed1c72cf427f98f96f8a26 |
| dec_pl_2020_block_households_249.json | 3aeb0beb76ff55930563a02073c465badafb334cdec064f030819e576eab614c |
| dec_pl_2020_block_households_251.json | 297d26b704ece341000d21860f29f0d86946c8a8f7c8fe2cdec36c1b5d9a961d |
| dec_pl_2020_block_households_253.json | e341ed1a10fd989eb4901efa3d35abd4853cc9902de7d3bca53c77081d8c4693 |
| dec_pl_2020_block_households_255.json | 7fda5e6fedaa3599d6d2cbee0ecc189e0a06b360a25612e24d5932016e9680fb |
| dec_pl_2020_block_households_257.json | e2e0cb57cf178b5be1dc20c8c28c899bb1d562956a075bca3ad9741284780f79 |
| dec_pl_2020_block_households_259.json | b3df8beb907a0e0a6a3018e1d107c518e9e9e9ecb513a9179a879ea0f409a0d9 |
| dec_pl_2020_block_households_261.json | af6d71c959f064f17dd70ee5ca7136d64a5e5a5a50e93ac3f2df81e1a66ed488 |
| dec_pl_2020_block_households_263.json | d7dd31713b99dfafa0f7dac9bfb25b83aca66b91699ce321a67ead928ce38811 |
| dec_pl_2020_block_households_265.json | 0f98144a9ea11fa6318ea601c983cfc384c976fdffd6b3f2f68193376d44d627 |
| dec_pl_2020_block_households_267.json | cb20ab65cd7b81bbade169483efcb127b24b536f9013a3e57e8f26012812ceeb |
| dec_pl_2020_block_households_269.json | e0914f87bc640be727e9d6a6132572f94e006dad3239d7afe287104408ef0cb3 |
| dec_pl_2020_block_households_271.json | a5878042bcadf5f9d5fe98be023d8621073e085943b62d7688d148b6444baab6 |
| dec_pl_2020_block_households_273.json | ea02839df69d8a4a34e87ca02e8572859dfe61a864778ad3a1981132be8f3add |
| dec_pl_2020_block_households_275.json | 686d6c34ebfce9f2c966a22bfc851524179e219ad47a3080b781632177eea727 |
| dec_pl_2020_block_households_277.json | 53dd2aea5d5b4e8cbaba972f8b7e0ae05fb7603650494b674e59fe68b89b9540 |
| dec_pl_2020_block_households_279.json | 8ac89203e4108691c9664f57bae06c7e86394ec02ea83143cb3d675ba01693c1 |
| dec_pl_2020_block_households_281.json | 68655bdcb70cbb3fe5713feae70def6c179864eb8f41a58e8fc94831480b796d |
| dec_pl_2020_block_households_283.json | 3aa1f09e42c5c07d46f671d831b81016b285e3d9917e69d97c1b0d7827f1ffb8 |
| dec_pl_2020_block_households_285.json | d2c8a874610adfd77d217e5312e8ebf9ca03e5209614ebc24615acf6e3738328 |
| dec_pl_2020_block_households_287.json | cd4007f652892b6bc04707eed9efb2d4bf0f6a254ec8b5b21cfb3270346ecf7b |
| dec_pl_2020_block_households_289.json | 602ba03a5fefb445b9a6401aaf833203d22266bd70fad426c233ac35ed810a61 |
| dec_pl_2020_block_households_291.json | 137cca70ef13f77654ac73820be40f0929311f59c8a8e26fd4b43adf771ca0e4 |
| dec_pl_2020_block_households_293.json | 8bcd4e6919b49285ec039d313e452bf97a05d0293866e2f9c5f6f31073218035 |
| dec_pl_2020_block_households_295.json | 6cc0b08c89f122b24a7bcefff72ac05f91e86f2193e04cb3bde1a786cc3567ac |
| dec_pl_2020_block_households_297.json | 77354e0670eff2b8d4b05cea1925cf2d7b467bb283149c854962e21d12fbf44e |
| dec_pl_2020_block_households_299.json | 2b2aa94e4e2befb82a9037a73644f9f9cd29d22c439a6d81d3de83cb60aa794b |
| dec_pl_2020_block_households_301.json | 4b0833d0c385f8da8395910923f8e78d6944775123c794df72f98d82a6a8eb22 |
| dec_pl_2020_block_households_303.json | 0d2fb5424329ba73364228f420632cd76e8c5779164e76555b3bac8fe4968b72 |
| dec_pl_2020_block_households_305.json | 1b97f2b3db937d44aa3c055ef40ab1343cf574257789dfd92d3d1ea5d33dcb74 |
| dec_pl_2020_block_households_307.json | 6b143ea929b2484d6a300ff796b33836f386276273557481aeb1ff1b795a7161 |
| dec_pl_2020_block_households_309.json | 1c25cb08736f39f1da801e3f2222c9e424a1eda16c45eb39ffa7b2c7298bf742 |
| dec_pl_2020_block_households_311.json | 740f63c0f20c1908162d4e88a2f90eb295afac6cfcb822f8f01d65f8779575f2 |
| dec_pl_2020_block_households_313.json | 489e6cddbbb13e4238f0053c96aba31347ee5000e9cf1f4ea0343621b07f6b3c |
| dec_pl_2020_block_households_315.json | cd3dc470723cb42f69f1ed873b770a227e3ca8c37e206b86957ceabcff6c7c95 |
| dec_pl_2020_block_households_317.json | bd73836d6344c5d7eb45c5fefb4385dff0e3fa487c0496208bd0c63d1c6bba89 |
| dec_pl_2020_block_households_319.json | d7e460881e80e3c004024178c4c2a6670fde893721192c98c625172a6d943700 |
| dec_pl_2020_block_households_321.json | 94c5e72ba2e1cb3fdcd8e8408212c79bcdaac20e6b89e67e5b52ad3813321dca |

## Summary

2020 census household counts for every Georgia block, the second weight of the
zone x block group crosswalk: they let household data (ACS household income
and other household tables) be rolled up to zones by where households, not
people, lived. A dorm, prison or barracks block has people and no households.

## Measure-Family Assessment

- **Families found**: 1
- **Verdict**: SINGLE TOPIC

| Family | Event measured | Metric columns | Proposed key metric | Proposed topic name |
|--------|----------------|----------------|--------------------|--------------------|
| 1 | Where a 2020 block group's residents and households live relative to a school's zone | num_population, num_block_group_population, pct_of_block_group_population, pct_of_block_group_area, pct_of_zone_population, num_households, num_block_group_households, pct_of_block_group_households | pct_of_block_group_population | school_attendance_zone_block_groups |

Same structure as the tract crosswalk: one allocation of a block group to zones,
expressed in persons, households and land (the same block weights); counts are
the shares' numerators and denominators.

## Eras

Single era (2020 census).

### Era 1: `dec_pl_2020_block_households_{county}.json` (159 files)

5 columns, 232,717 rows in all (one per 2020 block; the set equals the block layer
exactly).

| Column | Description |
|--------|-------------|
| H1_002N | Occupied housing units (households), 2020 P.L. 94-171 |
| state, county, tract, block | Block GEOID parts (2 + 3 + 6 + 4 digits, zero-padded strings) |

#### Data Profile

- H1_002N: integer strings, no nulls, no sentinels; sum 4,020,808 (Georgia's 2020
  households); 79,042 blocks with none; max 1,454.
- Summed by block group, equal to the P.L. block-group `H1_002N` in the
  block_groups dimension on all 7,446 block groups.

#### Categorical Columns / Suppression Markers

Geography parts only. No suppression markers.

## ETL Considerations

- Join to the block layer on the 15-digit block GEOID: every block must match
  once.
- Apportion households with the crosswalk's block weights in whole units (largest
  remainder), like persons, so a split block's households still add up.
- Counts carry the 2020 disclosure-avoidance noise (some blocks show households
  and no people): use them as weights summed over blocks, never as block facts.

## Gold Schema Classification

| Bronze Column | Gold Role | Gold Name | Notes |
|---------------|-----------|-----------|-------|
| H1_002N | fact_metric | num_households, num_block_group_households | Zone part (apportioned) and block-group total |
| (derived) | fact_metric | pct_of_block_group_households | num_households / num_block_group_households |
| state + county + tract + block | not_in_gold | — | Block GEOID; its first 12 digits are `block_group_geoid` (fact_key, FK to block_groups) |
| (zones gold) district_code, school_code, zone_level, grade_level | fact_key / fact_categorical | same | From the zones topic |
