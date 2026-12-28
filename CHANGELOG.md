# Changelog

## [1.18.3](https://github.com/judoscale/judoscale-python/compare/v1.18.2...v1.18.3) (2026-12-28)


### Bug Fixes

* detect redundant instances of any process name ([#167](https://github.com/judoscale/judoscale-python/issues/167)) ([703f3c7](https://github.com/judoscale/judoscale-python/commit/703f3c7791aec40050ac526725dd3604ce2042ac))
* measure Dramatiq queue time from the oldest message ([#166](https://github.com/judoscale/judoscale-python/issues/166)) ([44249d8](https://github.com/judoscale/judoscale-python/commit/44249d8a6e650b11884bea080a8a5bcea3aed6c7))
* read Dramatiq queues from the broker's configured namespace ([44249d8](https://github.com/judoscale/judoscale-python/commit/44249d8a6e650b11884bea080a8a5bcea3aed6c7))
* report 0 queue time for empty queues ([#164](https://github.com/judoscale/judoscale-python/issues/164)) ([c21038b](https://github.com/judoscale/judoscale-python/commit/c21038b8f812590a4783824f28a1d4e907f01563))

## [1.18.2](https://github.com/judoscale/judoscale-python/compare/v1.18.1...v1.18.2) (2026-12-21)


### Bug Fixes

* include booted_at metadata with every report ([#161](https://github.com/judoscale/judoscale-python/issues/161)) ([aaba283](https://github.com/judoscale/judoscale-python/commit/aaba2831aeee8ae995345d5b0ef278d853cac802))

## [1.18.1](https://github.com/judoscale/judoscale-python/compare/v1.18.0...v1.18.1) (2026-12-19)


### Bug Fixes

* don't crash on an unknown LOG_LEVEL ([#159](https://github.com/judoscale/judoscale-python/issues/159)) ([7a3a361](https://github.com/judoscale/judoscale-python/commit/7a3a361399a606fb78f8980c28863ed4ed4418e1))

## [1.18.0](https://github.com/judoscale/judoscale-python/compare/v1.17.0...v1.18.0) (2026-12-01)


### Features

* allow RQ 3 ([#155](https://github.com/judoscale/judoscale-python/issues/155)) ([2ef9d09](https://github.com/judoscale/judoscale-python/commit/2ef9d0982d2c7f76a44a7f26149bf3d92f13bc1b))
* ignore queue time for requests with large bodies ([#157](https://github.com/judoscale/judoscale-python/issues/157)) ([a00afd7](https://github.com/judoscale/judoscale-python/commit/a00afd7f1fc730796e80e61ce42564a2c106de09))


### Documentation

* correct the default log level in the README ([#156](https://github.com/judoscale/judoscale-python/issues/156)) ([77bc5bd](https://github.com/judoscale/judoscale-python/commit/77bc5bd47381039c3c812360ac26b13bdf47eefc))

## [1.17.0](https://github.com/judoscale/judoscale-python/compare/v1.16.0...v1.17.0) (2026-11-18)


### Features

* report how long the longest-running job in each queue has been running ([#153](https://github.com/judoscale/judoscale-python/issues/153)) ([aa1a767](https://github.com/judoscale/judoscale-python/commit/aa1a7670738a35069929ac43387300d1aa439590))

## [1.16.0](https://github.com/judoscale/judoscale-python/compare/v1.15.0...v1.16.0) (2026-11-17)


### Features

* report busy jobs by default for RQ and Celery ([#148](https://github.com/judoscale/judoscale-python/issues/148)) ([5330168](https://github.com/judoscale/judoscale-python/commit/5330168688d020c787862df45c24076cae712f45))


### Bug Fixes

* Only install the SIGTERM handler from the main thread ([#152](https://github.com/judoscale/judoscale-python/issues/152)) ([66ac575](https://github.com/judoscale/judoscale-python/commit/66ac575df578704c9a65a24fb0786f36669c5226))

## [1.15.0](https://github.com/judoscale/judoscale-python/compare/v1.14.0...v1.15.0) (2026-11-13)


### Features

* report Hatchbox and Northflank instance names as the container ([#146](https://github.com/judoscale/judoscale-python/issues/146)) ([5cb115d](https://github.com/judoscale/judoscale-python/commit/5cb115d83f5011b13e17b37de44c168c2d50ffd6))

## [1.14.0](https://github.com/judoscale/judoscale-python/compare/v1.13.5...v1.14.0) (2026-10-17)


### Features

* report Celery and RQ queue depth ([#144](https://github.com/judoscale/judoscale-python/issues/144)) ([c90a9c8](https://github.com/judoscale/judoscale-python/commit/c90a9c88f283f69d0085224a340049d7f104c58f))

## [1.13.5](https://github.com/judoscale/judoscale-python/compare/v1.13.4...v1.13.5) (2026-10-15)


### Bug Fixes

* Allow judoscale.rq without settings.JUDOSCALE ([#143](https://github.com/judoscale/judoscale-python/issues/143)) ([bfa2be4](https://github.com/judoscale/judoscale-python/commit/bfa2be45c02593b720df1fc045dd0e0c8a71de6e))
* Skip reporter in ephemeral containers ([#139](https://github.com/judoscale/judoscale-python/issues/139)) ([fb33242](https://github.com/judoscale/judoscale-python/commit/fb3324287c9f9be11885d6b190418abb42a6e46c))

## [1.13.4](https://github.com/judoscale/judoscale-python/compare/v1.13.3...v1.13.4) (2026-06-03)


### Bug Fixes

* Read Scalingo container identity from CONTAINER env var ([#136](https://github.com/judoscale/judoscale-python/issues/136)) ([7ed2975](https://github.com/judoscale/judoscale-python/commit/7ed2975ade397dc6d940faf7c9a1ff6e3ac812c8))

## [1.13.3](https://github.com/judoscale/judoscale-python/compare/v1.13.2...v1.13.3) (2026-05-13)


### Bug Fixes

* Include broker connection stats in adapter report payload ([#134](https://github.com/judoscale/judoscale-python/issues/134)) ([2b7afdf](https://github.com/judoscale/judoscale-python/commit/2b7afdfb1b240a1468d97001d315278fd449abe4))
* Keep reporter thread alive when a collector raises ([#133](https://github.com/judoscale/judoscale-python/issues/133)) ([ece7ea1](https://github.com/judoscale/judoscale-python/commit/ece7ea1bbe8ec5cedbe64407c3bffe3aebbb4fee))

## [1.13.2](https://github.com/judoscale/judoscale-python/compare/v1.13.1...v1.13.2) (2026-03-05)


### Bug Fixes

* Prevent scanning for worker queues on init ([#131](https://github.com/judoscale/judoscale-python/issues/131)) ([7840a62](https://github.com/judoscale/judoscale-python/commit/7840a62bf5d6582c0a13cf595123f5d03aac8908))

## [1.13.1](https://github.com/judoscale/judoscale-python/compare/v1.13.0...v1.13.1) (2026-02-26)


### Bug Fixes

* Retry transient API errors with exponential backoff ([#129](https://github.com/judoscale/judoscale-python/issues/129)) ([80a1b05](https://github.com/judoscale/judoscale-python/commit/80a1b05d5f38ea16547f4ad98b19ec7d3da58a58))

## [1.13.0](https://github.com/judoscale/judoscale-python/compare/v1.12.0...v1.13.0) (2026-02-16)


### Features

* Add support for Python Dramatiq background task / job library ([#127](https://github.com/judoscale/judoscale-python/issues/127)) ([4d36e72](https://github.com/judoscale/judoscale-python/commit/4d36e727ecad0f767ef6ef192877a494d3e1779c))

## [1.12.0](https://github.com/judoscale/judoscale-python/compare/v1.11.0...v1.12.0) (2026-02-09)


### Features

* Add support to JUDOSCALE_CONTAINER ENV var for custom containers ([#122](https://github.com/judoscale/judoscale-python/issues/122)) ([203891b](https://github.com/judoscale/judoscale-python/commit/203891bcf041cbc62fef0dbe1a52e237cc51fd14))
* Add support to Python 3.14, drop Python &lt; 3.10 ([#115](https://github.com/judoscale/judoscale-python/issues/115)) ([d3d1764](https://github.com/judoscale/judoscale-python/commit/d3d17645cb7781d284a4c48faa351e2c6ba7aa6d))


### Bug Fixes

* Switch to reporting `runtime_version` across the board for consistency ([#125](https://github.com/judoscale/judoscale-python/issues/125)) ([e43f694](https://github.com/judoscale/judoscale-python/commit/e43f69423f1c0cc350132f2e79b62b640402b0c9))

## [1.11.0](https://github.com/judoscale/judoscale-python/compare/v1.10.2...v1.11.0) (2026-01-12)


### Features

* Enable support to Django v6.x ([#121](https://github.com/judoscale/judoscale-python/issues/121)) ([0e07e54](https://github.com/judoscale/judoscale-python/commit/0e07e54f627df10a47a090a47155b679839e5502))
* Enable support to RQ v2+ ([#117](https://github.com/judoscale/judoscale-python/issues/117)) ([b2818ea](https://github.com/judoscale/judoscale-python/commit/b2818ea07c636767a642044957d1da59e7394234))

## [1.10.2](https://github.com/judoscale/judoscale-python/compare/v1.10.1...v1.10.2) (2025-11-05)


### Bug Fixes

* Accept JUDOSCALE_URL when we cannot identify the runtime container ([#112](https://github.com/judoscale/judoscale-python/issues/112)) ([44d4565](https://github.com/judoscale/judoscale-python/commit/44d4565b66c7ceac6fc5294bd4178d98f304cf44))

## [1.10.1](https://github.com/judoscale/judoscale-python/compare/v1.10.0...v1.10.1) (2025-10-06)


### Bug Fixes

* Handle Celery `eta`/`countdown` by skipping future dates and using past dates ([#110](https://github.com/judoscale/judoscale-python/issues/110)) ([c2c515d](https://github.com/judoscale/judoscale-python/commit/c2c515de16503a8f1e8fb153cc2807b9e3dfa38a))

## [1.10.0](https://github.com/judoscale/judoscale-python/compare/v1.9.0...v1.10.0) (2025-09-26)


### Features

* Collect & report app time for Django/FastAPI/Flask ([#104](https://github.com/judoscale/judoscale-python/issues/104)) ([958de13](https://github.com/judoscale/judoscale-python/commit/958de138f2872b14ce229258c0f006fa592e4e2d))
* Collect & report new utilization metric for Django/FastAPI/Flask ([#106](https://github.com/judoscale/judoscale-python/issues/106)) ([32184a0](https://github.com/judoscale/judoscale-python/commit/32184a0de623504192ab526fb2df8562d5b724cf))


### Bug Fixes

* Ensure reporter thread only starts once per process ([#107](https://github.com/judoscale/judoscale-python/issues/107)) ([b8ef521](https://github.com/judoscale/judoscale-python/commit/b8ef52148fcdb2f49ff5267e31b674e091f8a533))

## [1.9.0](https://github.com/judoscale/judoscale-python/compare/v1.8.0...v1.9.0) (2025-02-17)


### Features

* Configure runtime container for Fly.io ([#100](https://github.com/judoscale/judoscale-python/issues/100)) ([e674184](https://github.com/judoscale/judoscale-python/commit/e674184e3ce47ce1ec27d92f27a0b3e66b704949))

## [1.8.0](https://github.com/judoscale/judoscale-python/compare/v1.7.5...v1.8.0) (2025-01-15)


### Features

* Configure runtime container for Railway ([#98](https://github.com/judoscale/judoscale-python/issues/98)) ([6243c5b](https://github.com/judoscale/judoscale-python/commit/6243c5b0173350eba8401b28709d7b7a0d0c2318))

## [1.7.5](https://github.com/judoscale/judoscale-python/compare/v1.7.4...v1.7.5) (2024-12-05)


### Bug Fixes

* Reuse acquired connection for inspecting active workers / tasks ([#95](https://github.com/judoscale/judoscale-python/issues/95)) ([ee2588a](https://github.com/judoscale/judoscale-python/commit/ee2588a11f5470c22cb724eaf6dd80abecfa35f8))

## [1.7.4](https://github.com/judoscale/judoscale-python/compare/v1.7.3...v1.7.4) (2024-10-09)


### Bug Fixes

* Fix FastAPI auto-reloading by stacking the SIGTERM handler instead of replacing it ([e671d08](https://github.com/judoscale/judoscale-python/commit/e671d08f88890e77cbca5fb888c74e7573a77c95))

## [1.7.3](https://github.com/judoscale/judoscale-python/compare/v1.7.2...v1.7.3) (2024-07-05)


### Bug Fixes

* Bump Flask extra to &lt;4.0.0 ([#91](https://github.com/judoscale/judoscale-python/issues/91)) ([271cbad](https://github.com/judoscale/judoscale-python/commit/271cbad8ae075d13269dca6954dd7cc27868f028))
* Prevent reporter from starting in a build process ([#89](https://github.com/judoscale/judoscale-python/issues/89)) ([4c360d3](https://github.com/judoscale/judoscale-python/commit/4c360d3dfcf7714fc777cc753ab4d55b3a5de377))

## [1.7.2](https://github.com/judoscale/judoscale-python/compare/v1.7.1...v1.7.2) (2024-06-03)


### Bug Fixes

* Improve automatic queue finding for Celery ([#85](https://github.com/judoscale/judoscale-python/issues/85)) ([8662e5b](https://github.com/judoscale/judoscale-python/commit/8662e5b3e869f2568167ffebee25e030b394f9a0))

## [1.7.1](https://github.com/judoscale/judoscale-python/compare/v1.7.0...v1.7.1) (2024-05-29)


### Miscellaneous Chores

* release 1.7.1 ([1f864b8](https://github.com/judoscale/judoscale-python/commit/1f864b815ce1de9ea8fde155b1981abcb0280361))

## [1.7.0](https://github.com/judoscale/judoscale-python/compare/v1.6.2...v1.7.0) (2024-03-18)


### Features

* Expand Django version range to cover 5.x.x ([#81](https://github.com/judoscale/judoscale-python/issues/81)) ([a3e5126](https://github.com/judoscale/judoscale-python/commit/a3e5126d95b197ecd38f8ea20c4948691e0cd17e))

## [1.6.2](https://github.com/judoscale/judoscale-python/compare/v1.6.1...v1.6.2) (2023-12-01)


### Bug Fixes

* Prevent timing issues by sleeping before reporting metrics ([#78](https://github.com/judoscale/judoscale-python/issues/78)) ([56c6d2f](https://github.com/judoscale/judoscale-python/commit/56c6d2f842a6004122c950472be211564ad9e8c7))
* Report busy job metrics for correct queues ([#77](https://github.com/judoscale/judoscale-python/issues/77)) ([f13be08](https://github.com/judoscale/judoscale-python/commit/f13be080c717fe0ee9520a4303d29a3311002474))

## [1.6.1](https://github.com/judoscale/judoscale-python/compare/v1.6.0...v1.6.1) (2023-10-09)


### Bug Fixes

* Redis client configuration for RQ ([#75](https://github.com/judoscale/judoscale-python/issues/75)) ([e961b4d](https://github.com/judoscale/judoscale-python/commit/e961b4daf1eaf0a924ea52e06ec6c4ee07f0aa59))

## [1.6.0](https://github.com/judoscale/judoscale-python/compare/v1.5.1...v1.6.0) (2023-10-02)


### Features

* Allow setting Judoscale log level using an env var ([#72](https://github.com/judoscale/judoscale-python/issues/72)) ([b9e9046](https://github.com/judoscale/judoscale-python/commit/b9e9046f0c64ec7cf6d0e0d7367ab2d263f118d6))


### Bug Fixes

* judoscale.rq not getting registered in Django &lt; 3.2 ([#74](https://github.com/judoscale/judoscale-python/issues/74)) ([59fb8e1](https://github.com/judoscale/judoscale-python/commit/59fb8e1aa5906e09da5710a5e81dca58a38971b5))

## [1.5.1](https://github.com/judoscale/judoscale-python/compare/v1.5.0...v1.5.1) (2023-08-26)


### Bug Fixes

* Gracefully handle missing task ID ([#70](https://github.com/judoscale/judoscale-python/issues/70)) ([8292add](https://github.com/judoscale/judoscale-python/commit/8292add5c7a91b766ed107c38bbffd291425ea5f))

## [1.5.0](https://github.com/judoscale/judoscale-python/compare/v1.4.2...v1.5.0) (2023-07-18)


### Features

* Add support for containers running on AWS ECS ([#65](https://github.com/judoscale/judoscale-python/issues/65)) ([3a6a356](https://github.com/judoscale/judoscale-python/commit/3a6a356597da6bcb25cbb5adf0116ea38f726a0f))

## [1.4.2](https://github.com/judoscale/judoscale-python/compare/v1.4.1...v1.4.2) (2023-06-26)


### Bug Fixes

* Prevent reporter from running if Config.is_enabled is False ([#63](https://github.com/judoscale/judoscale-python/issues/63)) ([daebe4b](https://github.com/judoscale/judoscale-python/commit/daebe4bbbbe0282d8d8bc5b4aef49a3744a81b71))

## [1.4.1](https://github.com/judoscale/judoscale-python/compare/v1.4.0...v1.4.1) (2023-04-28)


### Bug Fixes

* Handle missing API_BASE_URL ([#60](https://github.com/judoscale/judoscale-python/issues/60)) ([79f2753](https://github.com/judoscale/judoscale-python/commit/79f2753f6d25ffbc73da158c5ebddf8c8d561d60))

## [1.4.0](https://github.com/judoscale/judoscale-python/compare/v1.3.0...v1.4.0) (2023-04-19)


### Features

* Generic asgi request queue time middleware ([#57](https://github.com/judoscale/judoscale-python/issues/57)) ([5660ca6](https://github.com/judoscale/judoscale-python/commit/5660ca6a1fd7f65b317a48195380220a07cd4686))

## [1.3.0](https://github.com/judoscale/judoscale-python/compare/v1.2.2...v1.3.0) (2023-04-10)


### Features

* Add FastAPI support as ASGI middleware ([#54](https://github.com/judoscale/judoscale-python/issues/54)) ([1b306a1](https://github.com/judoscale/judoscale-python/commit/1b306a1c357eea876bff30cd02b9bdd5a97b453f))
* Add support for tracking busy jobs ([#48](https://github.com/judoscale/judoscale-python/issues/48)) ([ad7b3ad](https://github.com/judoscale/judoscale-python/commit/ad7b3adf4c9c3e8b90735fa3498e25c3f6c6b0b6))

## [1.2.2](https://github.com/judoscale/judoscale-python/compare/v1.2.1...v1.2.2) (2023-04-03)


### Bug Fixes

* Fix accessing missing Celery task properties ([#52](https://github.com/judoscale/judoscale-python/issues/52)) ([1efd53e](https://github.com/judoscale/judoscale-python/commit/1efd53e0c345dd2e79760f6ac2ff22973a99b614))

## [1.2.1](https://github.com/judoscale/judoscale-python/compare/v1.2.0...v1.2.1) (2023-03-28)


### Bug Fixes

* Fix pulling incorrect configuration values for Celery ([2b6cbc1](https://github.com/judoscale/judoscale-python/commit/2b6cbc199e7744f801033b6536cc4375d58c8562))

## [1.2.0](https://github.com/judoscale/judoscale-python/compare/v1.1.0...v1.2.0) (2023-03-27)


### Features

* Handle ambiguous timestamp values in X-Request-Start ([ed56895](https://github.com/judoscale/judoscale-python/commit/ed56895c95269fafbb54c914d588787081458937))
* Job backend configuration options ([e2d3262](https://github.com/judoscale/judoscale-python/commit/e2d3262fa0b61acc69235a31cff42ec630514509))
* Render integration ([cd62c24](https://github.com/judoscale/judoscale-python/commit/cd62c24c06a0edce942162a1edd8e6229a5c2216))


### Bug Fixes

* Handle minimum Redis version ([a35a38a](https://github.com/judoscale/judoscale-python/commit/a35a38ac4a95615beaf6ac88a0a429b644b86051))

## [1.1.0](https://github.com/judoscale/judoscale-python/compare/v1.0.0...v1.1.0) (2023-03-08)


### Features

* Add RQ support ([d30ba24](https://github.com/judoscale/judoscale-python/commit/d30ba247de26c6f60a2755087513a1890c2cd1a5))


### Documentation

* Improve README ([b493359](https://github.com/judoscale/judoscale-python/commit/b4933597e8cc45ede5d1664a323a477229af9922))

## [1.0.0](https://github.com/judoscale/judoscale-python/compare/v0.1.1...v1.0.0) (2023-02-20)


### Features

* Add Celery support ([09502ab](https://github.com/judoscale/judoscale-python/commit/09502abdfd27b20ee289e52947a2478e10d2fd8d))
* Include adapter metadata in report payload ([2e8cf9a](https://github.com/judoscale/judoscale-python/commit/2e8cf9a50638d4115c1038e9db0688b3a8332034))
* Installable as extras ([6078e79](https://github.com/judoscale/judoscale-python/commit/6078e799a4e4dccfea487ba4055fecef2cebadef))
* Introduce collector abstraction ([eb88b9f](https://github.com/judoscale/judoscale-python/commit/eb88b9f95a25993a44c784f93da2200c30f4d5c1))

## [0.1.1](https://github.com/judoscale/judoscale-python/compare/v0.1.0...v0.1.1) (2023-01-09)


### Miscellaneous Chores

* Update release action to publish to PyPI ([c278b10](https://github.com/judoscale/judoscale-python/commit/c278b10defe661d09bd67adf0fd0359afd602ba9))

## 0.1.0 (2023-01-05)


### Features

* Introduce Judoscale support for Flask as a Flask extension ([d5091eb](https://github.com/judoscale/judoscale-python/commit/d5091eb4865c024110af7584d233c32c511f7349))


### Bug Fixes

* Update API path for posting metrics ([#24](https://github.com/judoscale/judoscale-python/issues/24)) ([fe5e90d](https://github.com/judoscale/judoscale-python/commit/fe5e90d679b9658652863e1e852a264b3d467741))
