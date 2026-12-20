# Changelog

## [0.11.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.10.0...jazzy-v0.11.0) (2026-12-20)


### Neue Features

* bump bringup, robot_state and stepper_driver for the software e-stop ([52c52eb](https://github.com/cme-research/cmexa_install/commit/52c52eba25246b83ba5e5b5ba2453f287db07a91))
* bump bringup, robot_state and stepper_driver for the software e-stop ([3ab7d0b](https://github.com/cme-research/cmexa_install/commit/3ab7d0b35917b621fec485627f7d2e841e685291))
* **mqtt:** accept robot_cmd from the fleet broker ([eacc74c](https://github.com/cme-research/cmexa_install/commit/eacc74c7c89c53fc3b0fffea5b5a3276148aad89))
* **mqtt:** accept robot_cmd from the fleet broker ([2bdedf1](https://github.com/cme-research/cmexa_install/commit/2bdedf1fd33ba884552f9c5eb5768e22ed788f49))
* promote software e-stop and CRA phase A to jazzy ([e730d20](https://github.com/cme-research/cmexa_install/commit/e730d20c88873b32c9a9b54b622ff01f5b9823ad))


### Bug Fixes

* **brickd:** listen on 127.0.0.1 only (S3) ([ec9007c](https://github.com/cme-research/cmexa_install/commit/ec9007c661b382aa32955228d4663c817a7bd3b1))
* **config:** allow-list robot.yaml values, never source them (S5) ([fa98b37](https://github.com/cme-research/cmexa_install/commit/fa98b377d01dada179b378bdf11f270e50918c46))
* **config:** no LAN addresses in the repo; fleet broker and DDS peers from robot.yaml ([a167025](https://github.com/cme-research/cmexa_install/commit/a167025e56eaf375ff4cda319e110deedf52104f))
* **config:** no LAN addresses in the repo; fleet broker and DDS peers from robot.yaml ([e8d8191](https://github.com/cme-research/cmexa_install/commit/e8d81913181717ca8e11d91d66cc6578d0ec8cf9))
* CRA phase A deploy side (web password, brickd, DDS, config injection) ([9253d2b](https://github.com/cme-research/cmexa_install/commit/9253d2bf9504d698954a025da805342864ce9279))
* **dds:** keep ROS 2 discovery on the robot by default (S4) ([8fda3df](https://github.com/cme-research/cmexa_install/commit/8fda3df95de42698915574b52c50e7285c6862b1))
* **deploy:** generate the web login password per robot (S2) ([a708ce6](https://github.com/cme-research/cmexa_install/commit/a708ce6082bccabc96771336c97c5ebea42bfe67))

## [0.10.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.9.0...jazzy-v0.10.0) (2026-12-19)


### Neue Features

* promote CMEXA robot, SI units in the stepper messages, cmexamini odometry to jazzy ([f46f255](https://github.com/cme-research/cmexa_install/commit/f46f2557a4abc1d0f1e1aecfdf56234199f939ae))
* **repos:** CMEXA robot, SI units in the stepper messages, cmexamini odometry ([88cbc3d](https://github.com/cme-research/cmexa_install/commit/88cbc3d16ed653e71862d390619142f7cf83c60d))
* **repos:** CMEXA robot, SI units in the stepper messages, cmexamini odometry ([1320385](https://github.com/cme-research/cmexa_install/commit/1320385eeea0777417d602b6c0b9f09525445c07))


### Bug Fixes

* **docker:** skip the other container's rosdep keys ([31181ac](https://github.com/cme-research/cmexa_install/commit/31181ac0cdb622a5ecd9a77d79e353fe8c131dd8))
* **docker:** skip the other container's rosdep keys ([5e02c10](https://github.com/cme-research/cmexa_install/commit/5e02c103a470b109c899418130547386a49275e9))


### Dokumentation

* CMEXA as a third robot ([a71bcab](https://github.com/cme-research/cmexa_install/commit/a71bcabfb147f20f087652c4c5f70f5e8a7718ed))
* CMEXA as a third robot ([607fb90](https://github.com/cme-research/cmexa_install/commit/607fb9057f9958540b9f82ec03725590ddd63c4d))
* coding conventions with C++/Python split and ROS 2 coding skills ([70b336a](https://github.com/cme-research/cmexa_install/commit/70b336a2a50cad0e891adb841b4fca862683fd22))
* developer guide, Claude skills and nav simulation for the ROS stack ([5f8aeab](https://github.com/cme-research/cmexa_install/commit/5f8aeabd64cd514cc649971dc3d575b853d6a9bc))
* developer guide, Claude skills and nav simulation for the ROS stack ([1232ebc](https://github.com/cme-research/cmexa_install/commit/1232ebcd53fd4231f3ac77521c44867798cfbeaa))
* license rule GPL-3.0-only for own repos ([6bcc937](https://github.com/cme-research/cmexa_install/commit/6bcc9375b54e76a2d65c5302746825d7201732a8))
* tools/sim covers cmexa ([c339141](https://github.com/cme-research/cmexa_install/commit/c33914163f17af90aaf56aeda2f1a969fdceadd1))
* tools/sim covers cmexa ([3a22222](https://github.com/cme-research/cmexa_install/commit/3a2222290d332834e7cf7cbdcadd18f69fbe262b))

## [0.9.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.8.4...jazzy-v0.9.0) (2026-12-11)


### Neue Features

* **config:** choose the saved map in robot.yaml ([e413bcf](https://github.com/cme-research/cmexa_install/commit/e413bcfbefab9fdd2f7a1cfab5160987fe611f42))
* **config:** choose the saved map in robot.yaml ([f23a934](https://github.com/cme-research/cmexa_install/commit/f23a934a96b924a2fab9294d22bbbe5224a4cae4))
* **deploy:** switch nav on or off in robot.yaml ([4886112](https://github.com/cme-research/cmexa_install/commit/4886112a532e3d53b5225cc67dd8b8359bfa8760))
* **deploy:** switch nav on or off in robot.yaml ([64fba5b](https://github.com/cme-research/cmexa_install/commit/64fba5bb601686fa1ae48434a419f54bd8a1c2e4))
* promote map saving, generic wheel topics and deploy checks to jazzy ([12f965c](https://github.com/cme-research/cmexa_install/commit/12f965c8bb76af65d9318c9d878fdace5d8e31c0))
* **repos:** save and load maps ([3b9a079](https://github.com/cme-research/cmexa_install/commit/3b9a0791c6281a56911c449cf8dc687cca10ef82))
* **repos:** save and load maps (bump bringup and stepper driver) ([e8cc76c](https://github.com/cme-research/cmexa_install/commit/e8cc76c0cb3d423dc68e420a839bd28bfa42222c))


### Bug Fixes

* **ci:** smoke test checks that wheel topics match across repos ([7d2f539](https://github.com/cme-research/cmexa_install/commit/7d2f5391130aee48018fb3aae73b9c04fad9293d))
* **ci:** smoke test checks that wheel topics match across repos ([d881edb](https://github.com/cme-research/cmexa_install/commit/d881edb34dc081daef2c6c0d869ddca1354468d7))
* **deploy:** stop when input_gid or domain_id is missing ([59c8170](https://github.com/cme-research/cmexa_install/commit/59c8170dc767964e406934ba39f218406f1a9bec))
* **deploy:** stop when input_gid or domain_id is missing ([e2d528d](https://github.com/cme-research/cmexa_install/commit/e2d528d8bff37fe8810b4e9e6322634de336d870))
* **repos:** bump cmeresearch_bringup and cmeresearch_description ([fa64c86](https://github.com/cme-research/cmexa_install/commit/fa64c8632bcb8a73b2c429151ef00d1f9b9c6405))
* **repos:** bump cmeresearch_bringup and cmeresearch_description together ([ffa117b](https://github.com/cme-research/cmexa_install/commit/ffa117b5b164c7384a218d209240a0be76031c9c))


### Dokumentation

* **config:** bring robot.example.yaml up to date ([01e545c](https://github.com/cme-research/cmexa_install/commit/01e545ca5ce517cbd3f52cb7b66e344823e8664b))
* **config:** bring robot.example.yaml up to date ([a7beb2b](https://github.com/cme-research/cmexa_install/commit/a7beb2bca0599c73c5398f22ae131b4b9e232698))

## [0.8.4](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.8.3...jazzy-v0.8.4) (2026-12-08)


### Bug Fixes

* **config:** robot.example.yaml image tags deploy.sh accepts ([2402be3](https://github.com/cme-research/cmexa_install/commit/2402be3a24aa02ae1f24a8aef36b1db6c20bc9be))
* **config:** robot.example.yaml image tags deploy.sh accepts ([b478847](https://github.com/cme-research/cmexa_install/commit/b47884753485b6cdc928e556a1b7f7ff9366f1f5))
* **repos:** bump cmeresearch_bringup to 0a92fa4 ([7bee511](https://github.com/cme-research/cmexa_install/commit/7bee5118fa8ae8f5fb31679ee01779fb61ab8f23))
* **repos:** bump cmeresearch_bringup to 0a92fa4 ([b9fb551](https://github.com/cme-research/cmexa_install/commit/b9fb551b36b8e623e4fc4922e8f460a257a4ca02))

## [0.8.3](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.8.2...jazzy-v0.8.3) (2026-12-07)


### Bug Fixes

* **deploy:** broker on localhost only, persistent webapp data ([d3c93f1](https://github.com/cme-research/cmexa_install/commit/d3c93f150e0ad220ced3f129050237ac2f1fc4d9))
* **deploy:** broker on localhost only, persistent webapp data ([fede334](https://github.com/cme-research/cmexa_install/commit/fede334c4a6b44f03f584da28088b6d79b0cdd39))

## [0.8.2](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.8.1...jazzy-v0.8.2) (2026-12-06)


### Bug Fixes

* **docker:** install inject explicitly; keep test-only deps out of images ([1df1390](https://github.com/cme-research/cmexa_install/commit/1df1390f77d45b6dbfb8294c431c71d6f7735f38))
* **docker:** install inject; image smoke test; lean images ([0f84728](https://github.com/cme-research/cmexa_install/commit/0f84728fc35c7ca6e6f06dc0d92112a5eb3eccb2))
* **repos:** bump all sub-repos to their current jazzy HEAD ([d5f90db](https://github.com/cme-research/cmexa_install/commit/d5f90dba67298d62aa9bb429c6c39093e180d0f9))
* **repos:** bump all sub-repos to their current jazzy HEAD ([b23f945](https://github.com/cme-research/cmexa_install/commit/b23f945346a7bfca7e47bc5412ac6e805678b77f))

## [0.8.1](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.8.0...jazzy-v0.8.1) (2026-07-21)


### Bug Fixes

* **config:** document robot_env in cmexamini reference block ([0b801ee](https://github.com/cme-research/cmexa_install/commit/0b801ee592a41a5c5ae54f8263f4c8c9a2a7a567))
* **config:** document robot_env in cmexamini reference block ([0e9efa8](https://github.com/cme-research/cmexa_install/commit/0e9efa85233ebbb0a00a95ad1294ac6ae2bb2961))

## [0.8.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.7.4...jazzy-v0.8.0) (2026-07-19)


### Neue Features

* **config:** robot.yaml single source of truth (web-config Phase 0) ([7e842b5](https://github.com/cme-research/cmexa_install/commit/7e842b5cdeff61c97b4ead3f413ed07670a3f970))
* **config:** robot.yaml single source of truth (web-config Phase 0) ([ec947dc](https://github.com/cme-research/cmexa_install/commit/ec947dcd68a5a668c618430c8a797991046e8dc2))
* **config:** socket-proxy + deploy-dir mount for one-click Apply (Phase 3 infra) ([eacbc38](https://github.com/cme-research/cmexa_install/commit/eacbc38fa774442aca77a1d5417d272efea7eff3))
* **config:** socket-proxy + deploy-dir mount for one-click Apply (Phase 3 infra) ([c17ad75](https://github.com/cme-research/cmexa_install/commit/c17ad7567e9946e2d2b192fc2eca6c8f1a05c163))
* **deploy:** parameterize stack on ROBOT/ROBOT_INSTANCE ([1fd52fb](https://github.com/cme-research/cmexa_install/commit/1fd52fbc5b86a8b01d7d593f4e7a7d3f1f8b2e5d))
* **deploy:** parameterize stack on ROBOT/ROBOT_INSTANCE ([84bf062](https://github.com/cme-research/cmexa_install/commit/84bf0623f82e6ff3263226756480a2e3a9288839))
* **deploy:** pass ROBOT_INSTANCE to the webapp container ([7d4957b](https://github.com/cme-research/cmexa_install/commit/7d4957bfbd8e92117c18f9480d416c57e764069e))
* **repos:** bump bringup + description to include cmexamini ([db0fcc3](https://github.com/cme-research/cmexa_install/commit/db0fcc30c9a9ff96ab1e65d5f17ee876d20a03d0))
* **repos:** bump bringup + description to include cmexamini ([2b5626f](https://github.com/cme-research/cmexa_install/commit/2b5626fa6836aa5e5a4e29e79e574e8f26233081))


### Bug Fixes

* **deploy:** make entrypoint honour ROBOT, select hardware launch, configurable ROS_DOMAIN_ID ([a26772c](https://github.com/cme-research/cmexa_install/commit/a26772c10bc3a36c10d7c8570010dcb4e4919d96))

## [0.7.4](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.7.3...jazzy-v0.7.4) (2026-07-17)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to cdcba82 ([c9d47d6](https://github.com/cme-research/cmexa_install/commit/c9d47d619a88891c1de4a5e23ec01e16dee311e8))
* **repos:** bump cmeresearch_bringup to cdcba82 ([5c5e351](https://github.com/cme-research/cmexa_install/commit/5c5e3514a20598c59c8cafb3f0d05e300b313948))
* **repos:** bump cmeresearch_msgs and cmeresearch_bringup alongside robot_state ([a987743](https://github.com/cme-research/cmexa_install/commit/a9877436db5562fc7d504b0d4da6d2173885e5d5))
* **repos:** bump cmeresearch_msgs to 109106a ([8789945](https://github.com/cme-research/cmexa_install/commit/8789945baeda38b81fdd84f3befd05adf8bfabfe))
* **repos:** bump cmeresearch_msgs to 109106a ([63145c3](https://github.com/cme-research/cmexa_install/commit/63145c3bef4094e184529f6f9c5357edb14e4533))
* **repos:** bump cmeresearch_robot_state to b946602 ([029c0bd](https://github.com/cme-research/cmexa_install/commit/029c0bd8ee999cb9218e41d78877bb24ba6e288d))
* **repos:** bump cmeresearch_robot_state to b946602 ([aa04a3f](https://github.com/cme-research/cmexa_install/commit/aa04a3fe2b99b97e12ff56f47fc6a45206ec16ed))
* **repos:** bump cmeresearch_robot_state to b946602 ([a550b97](https://github.com/cme-research/cmexa_install/commit/a550b97f0042c5c0aac350688d278e87dceee711))

## [0.7.3](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.7.2...jazzy-v0.7.3) (2026-07-10)


### Bug Fixes

* **repos:** bump cmeresearch_environments to 8ca9ece ([9073d5a](https://github.com/cme-research/cmexa_install/commit/9073d5a00ea387abde413fef88921a9031bef839))
* **repos:** bump cmeresearch_environments to 8ca9ece ([da303d9](https://github.com/cme-research/cmexa_install/commit/da303d9c88c2983fb4d6622fd79d42b8cb966839))
* **repos:** bump cmeresearch_msgs to 4fe0d11 ([df4a206](https://github.com/cme-research/cmexa_install/commit/df4a206a10e79cfacfdab209eaf884b4589b0457))
* **repos:** bump cmeresearch_msgs to 4fe0d11 ([27cac98](https://github.com/cme-research/cmexa_install/commit/27cac98cf212c839f936f7a127922199fad063c8))
* **repos:** bump cmeresearch_stepper_driver to 58af79c ([4ff9dbb](https://github.com/cme-research/cmexa_install/commit/4ff9dbb18cec5c2af35718694566e748bf1fad69))
* **repos:** bump cmeresearch_stepper_driver to 58af79c ([be851bf](https://github.com/cme-research/cmexa_install/commit/be851bfe4106cd6870fbaebf2bae57a41259c52d))
* **repos:** bump mqtt_bridge to a8a8dbe ([b496f87](https://github.com/cme-research/cmexa_install/commit/b496f8740c0989f224adc32f1d3e61d25b21025a))
* **repos:** bump mqtt_bridge to a8a8dbe ([4625309](https://github.com/cme-research/cmexa_install/commit/46253097b6cc93b06dcfd97505f310459ff33d53))

## [0.7.2](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.7.1...jazzy-v0.7.2) (2026-07-07)


### Bug Fixes

* **repos:** bump cmeresearch_description to def7175 ([432426b](https://github.com/cme-research/cmexa_install/commit/432426b95d3b566ae6d28e0283c6ff6c95c73489))
* **repos:** bump cmeresearch_description to def7175 ([878be1a](https://github.com/cme-research/cmexa_install/commit/878be1a56607874a84fe84f5fd5f5087a2b5022d))
* **repos:** bump cmexa_base to afb76f9 ([99dd57b](https://github.com/cme-research/cmexa_install/commit/99dd57b48cdbe2510d0c05311c83dcb0940f1149))
* **repos:** bump cmexa_base to afb76f9 ([5a27ef5](https://github.com/cme-research/cmexa_install/commit/5a27ef52919700b0f59e8c6d95dd77eb395fbc2e))

## [0.7.1](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.7.0...jazzy-v0.7.1) (2026-06-25)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to f07902c ([83000c7](https://github.com/cme-research/cmexa_install/commit/83000c7923fa92f4ed1591079a65084204ef8fa8))
* **repos:** bump cmeresearch_bringup to f07902c ([c758ea2](https://github.com/cme-research/cmexa_install/commit/c758ea2f1cd7d0481cac7ee087a253b45acfa23c))
* **repos:** bump cmeresearch_stepper_driver to a53e2f3 ([2cd7470](https://github.com/cme-research/cmexa_install/commit/2cd7470539486315c759571cc280cd14cee442ca))
* **repos:** bump cmeresearch_stepper_driver to a53e2f3 ([63c85f8](https://github.com/cme-research/cmexa_install/commit/63c85f87a3bceb08f2442010f74da9e0b97ec7fa))

## [0.7.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.7...jazzy-v0.7.0) (2026-06-25)


### Neue Features

* **build:** add build.sh to build robot images locally ([e2acc1e](https://github.com/cme-research/cmexa_install/commit/e2acc1e2af7c58e7ad2985427a7e27b6c83765e7))
* **build:** add build.sh to build robot images locally ([c2030e8](https://github.com/cme-research/cmexa_install/commit/c2030e8d6a9852ed27bfce2aa6ee42da35f490eb))


### Dokumentation

* **readme:** operate the robot + connect a Linux PC to the ROS 2 graph ([7e855f7](https://github.com/cme-research/cmexa_install/commit/7e855f7a6332f759c1820b4c24aea63b1d02ca49))

## [0.6.7](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.6...jazzy-v0.6.7) (2026-06-25)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to b4f9211 ([9af6e0c](https://github.com/cme-research/cmexa_install/commit/9af6e0c7dea4f4872334b206a169977a47a14328))
* **repos:** bump cmeresearch_bringup to b4f9211 ([93c8b1b](https://github.com/cme-research/cmexa_install/commit/93c8b1b4a603b93bf0df3c32c265ac854c8a6725))
* **repos:** bump cmeresearch_robot_state to 23d2dd1 ([c8f2546](https://github.com/cme-research/cmexa_install/commit/c8f2546b7e9e9f87694fc15b44cfdfbeba48f62a))
* **repos:** bump cmeresearch_robot_state to 23d2dd1 ([f34ddce](https://github.com/cme-research/cmexa_install/commit/f34ddce33797b3e6c87ee96395decf768999f8b2))
* **repos:** bump cmeresearch_stepper_driver to 1ab379e ([8bd1242](https://github.com/cme-research/cmexa_install/commit/8bd12425034952bad3fc2eaf663d05761bf35849))
* **repos:** bump cmeresearch_stepper_driver to 1ab379e ([1933f96](https://github.com/cme-research/cmexa_install/commit/1933f96f7ee3a7b6b2ada7d405dd581b86ca7ebe))

## [0.6.6](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.5...jazzy-v0.6.6) (2026-06-23)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to 24f6644 ([2c1198d](https://github.com/cme-research/cmexa_install/commit/2c1198dc067c3c64bd2efae6c10697b365108c03))
* **repos:** bump cmeresearch_bringup to 24f6644 ([b8802b3](https://github.com/cme-research/cmexa_install/commit/b8802b3351049744f5100c1e980eaa0b46143436))
* **repos:** bump cmeresearch_description to 9eb64bc ([9de9441](https://github.com/cme-research/cmexa_install/commit/9de9441796811c6caad7fdd92501d7c11fec6ed2))
* **repos:** bump cmeresearch_description to 9eb64bc ([b2ae324](https://github.com/cme-research/cmexa_install/commit/b2ae3247626cb4803fc36b5b22936144fc289b53))

## [0.6.5](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.4...jazzy-v0.6.5) (2026-06-19)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to 41b6035 ([ae083ca](https://github.com/cme-research/cmexa_install/commit/ae083ca953fc6627391cfc65fbb28c5824d35c60))
* **repos:** bump cmeresearch_bringup to 41b6035 ([53c2b48](https://github.com/cme-research/cmexa_install/commit/53c2b4889797d0073bd0fa649aeff78fdc568caf))

## [0.6.4](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.3...jazzy-v0.6.4) (2026-06-18)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to a7d1096 ([94c4c5d](https://github.com/cme-research/cmexa_install/commit/94c4c5d889e60baaecbf6876a668af1e3609718d))
* **repos:** bump cmeresearch_bringup to a7d1096 ([e48e182](https://github.com/cme-research/cmexa_install/commit/e48e182bdd89738550543b7414ec2b5d3c3ab11e))

## [0.6.3](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.2...jazzy-v0.6.3) (2026-06-14)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to bed0042 ([d3a562e](https://github.com/cme-research/cmexa_install/commit/d3a562e723f34d3d9165c59f55749fcf0aa2b887))
* **repos:** bump cmeresearch_bringup to bed0042 ([417f620](https://github.com/cme-research/cmexa_install/commit/417f620079d1b653d80602ae0b33323d54afe70c))

## [0.6.2](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.1...jazzy-v0.6.2) (2026-06-14)


### Bug Fixes

* **deploy,healthcheck:** force-recreate mosquitto and probe via eth0 … ([4e83b08](https://github.com/cme-research/cmexa_install/commit/4e83b080f51d007efd2a06d129ae988995360ab7))
* **repos:** bump cmeresearch_msgs to fe4c7f1 ([f225a49](https://github.com/cme-research/cmexa_install/commit/f225a495520f9b14a0f2e444fc77d53e8a7ed457))
* **repos:** bump cmeresearch_msgs to fe4c7f1 in nav.repos ([cce986c](https://github.com/cme-research/cmexa_install/commit/cce986cb4ee53b8822f5d0fa5167c29aa1f5b3df))
* **repos:** bump cmeresearch_robot_state to 93d75f5 ([bfb47e6](https://github.com/cme-research/cmexa_install/commit/bfb47e614762acaebe6f994e7e11e9ac95f1bf96))
* **repos:** bump cmeresearch_robot_state to 93d75f5 ([e54b8fa](https://github.com/cme-research/cmexa_install/commit/e54b8fa02dd1b1b8a0483d9c47949996acf3bbee))

## [0.6.1](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.6.0...jazzy-v0.6.1) (2026-06-12)


### Bug Fixes

* **deploy,healthcheck:** force-recreate mosquitto and probe via eth0 ([#35](https://github.com/cme-research/cmexa_install/issues/35)) ([#40](https://github.com/cme-research/cmexa_install/issues/40)) ([fe6c244](https://github.com/cme-research/cmexa_install/commit/fe6c244b1a286ba932414e56bc7428da0b4b212f))

## [0.6.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.5.2...jazzy-v0.6.0) (2026-06-04)


### Neue Features

* **repos:** bundle cmeresearch_robot_state in hardware image ([#36](https://github.com/cme-research/cmexa_install/issues/36)) ([6640ad7](https://github.com/cme-research/cmexa_install/commit/6640ad701fde9c07ef83b0935353733bddb4bb25))


### Bug Fixes

* **repos:** bump cmeresearch_bringup to c54406d ([#37](https://github.com/cme-research/cmexa_install/issues/37)) ([db38d5b](https://github.com/cme-research/cmexa_install/commit/db38d5ba71a60027e1668a2a9d9586cd2abf21a1))

## [0.5.2](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.5.1...jazzy-v0.5.2) (2026-05-30)


### Bug Fixes

* **repos:** bump cmeresearch_bringup to 7b6e831 ([b8adff5](https://github.com/cme-research/cmexa_install/commit/b8adff5a1a4733ab874130193e7bcfbf765cf346))
* **repos:** bump cmeresearch_bringup to 7b6e831 ([7a3e914](https://github.com/cme-research/cmexa_install/commit/7a3e914aba5606a76030d4e9a6c9c1525e121f7b))
* **repos:** bump cmeresearch_description to 5158b10 ([43ee23f](https://github.com/cme-research/cmexa_install/commit/43ee23f0eabe0485dc3c29a2d6b62c0095c27903))
* **repos:** bump cmeresearch_description to 5158b10 ([17b72cd](https://github.com/cme-research/cmexa_install/commit/17b72cd3a56bbb691c533d667450aeea55433438))

## [0.5.1](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.5.0...jazzy-v0.5.1) (2026-05-29)


### Bug Fixes

* **mosquitto:** bind listener to all interfaces, not just loopback ([70096e3](https://github.com/cme-research/cmexa_install/commit/70096e3140ed022e53026d7e01af7b2bead02d0e))
* **mosquitto:** bind listener to all interfaces, not just loopback ([bc84014](https://github.com/cme-research/cmexa_install/commit/bc8401468fd80d212b975ef1123920057fc0f619))

## [0.5.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.4.1...jazzy-v0.5.0) (2026-05-29)


### Neue Features

* **build:** pin sub-repo versions via SHA and consume through vcs import ([07221c1](https://github.com/cme-research/cmexa_install/commit/07221c19e8902928a7ee1e0c078b6367d0eea32e))
* **build:** pin sub-repo versions via SHA and consume through vcs import ([16a6f9d](https://github.com/cme-research/cmexa_install/commit/16a6f9df54df1d2317f7d523a4abc3fc32405e0d))
* **ci:** auto-bump sub-repo SHAs and open one PR per drifted repo ([39e2969](https://github.com/cme-research/cmexa_install/commit/39e296952376fe1965b76eef1d942bd6bc53731e))
* **ci:** auto-bump sub-repo SHAs and open one PR per drifted repo ([46f9a29](https://github.com/cme-research/cmexa_install/commit/46f9a2966f44b52b9e40fca17377df3aec591639))

## [0.4.1](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.4.0...jazzy-v0.4.1) (2026-05-27)


### Bug Fixes

* **docker:** auto-invalidate cache when source repo HEAD moves ([a9fdfa8](https://github.com/cme-research/cmexa_install/commit/a9fdfa86874fc196652727e47b9d085aa1acda2c))
* **docker:** auto-invalidate cache when source repo HEAD moves ([6bb3454](https://github.com/cme-research/cmexa_install/commit/6bb3454ed05ad2c697a5c3c1d85e8a5db0ca36b9))

## [0.4.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.3.0...jazzy-v0.4.0) (2026-05-27)


### Neue Features

* **deploy:** make nav stack optional via --nav flag ([58d364b](https://github.com/cme-research/cmexa_install/commit/58d364b5e730ccdd6a507be162ed45a2839cedb4))


### Bug Fixes

* **docker:** add localhost peer to cyclonedds config ([b86c454](https://github.com/cme-research/cmexa_install/commit/b86c45466549ca87d603006f2d2e3558f7b0b7e6))

## [0.3.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.2.0...jazzy-v0.3.0) (2026-05-26)


### Neue Features

* **compose:** gate nav on hardware healthcheck ([b5dccdd](https://github.com/cme-research/cmexa_install/commit/b5dccdd3eb05b18b221a9373b71efb315d3273c9))
* **compose:** gate nav startup on hardware healthcheck ([a115c91](https://github.com/cme-research/cmexa_install/commit/a115c91fe2c9d3c0987cb1ceb442cc11fef01a74))


### Bug Fixes

* **docker:** clone source repos from jazzy_dev to match cmexa_robot.repos ([b5a8199](https://github.com/cme-research/cmexa_install/commit/b5a819982a60cfedeb95919063ebd74836efe775))

## [0.2.0](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.1.1...jazzy-v0.2.0) (2026-05-26)


### Neue Features

* **brickd:** build TinkerForge brickd on GHCR ([7d8b2ff](https://github.com/cme-research/cmexa_install/commit/7d8b2ff48c116dc2fee8778a7d7daa5bbf7021f0))
* **brickd:** build TinkerForge brickd on GHCR ([6954594](https://github.com/cme-research/cmexa_install/commit/6954594c401225625ffaa994430b7d5433b336bc))


### Dokumentation

* **readme:** drop GHCR_TOKEN prerequisite (all images are public) ([79dcb62](https://github.com/cme-research/cmexa_install/commit/79dcb62754a91d23c4a2b132bbead7d524fda099))
* **readme:** drop GHCR_TOKEN prerequisite (all images are public) ([3985eb9](https://github.com/cme-research/cmexa_install/commit/3985eb98b50bb23316e5c9e246b783b6376d76b6))

## [0.1.1](https://github.com/cme-research/cmexa_install/compare/jazzy-v0.1.0...jazzy-v0.1.1) (2026-05-24)


### Dokumentation

* add release and CI badges ([5342e98](https://github.com/cme-research/cmexa_install/commit/5342e980e93e01be18add8a791d2211beec51a19))
* add release and CI badges to README ([8d2d93b](https://github.com/cme-research/cmexa_install/commit/8d2d93bc2279ef637b4b80d9634cff8ff94af50e))
