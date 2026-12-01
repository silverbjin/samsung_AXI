# ARCH-G00-03 — 과거 설정 SHA 5종 실제 원본 차이 검수

## WHAT / WHY / AS-IS
두 역사적 실행의 22개 공통 설정 파일 중 17개 동일, 5개 raw SHA 차이가 있었다. 단순 해시 차이를 실제 제어 설정 차이로 오해하면 안 된다.

## PROBLEM / EVIDENCE / ROOT CAUSE
실제 GitHub Artifact ZIP을 내려받아 로컬 SHA-256과 내부 TAR sidecar를 대조했다.

| Artifact | ZIP SHA-256 | TAR SHA-256 |
|---|---|---|
|15345378653|55df964b31155cc554856530b3b903e3c39860cfd608ab4b3e6e6f48b20e7aea|1eddc303526b9e420effcca8473fa1b589fe64874bab45fdf559eb741d5d80d7|
|15346395100|d42e932d74c78aa0fc49dd90d5cb6e47c6cc865e80b94a1eb4268367b24063af|b1034997781e92c9e376d5d039a9ffa1c26da4ab67f7169e63579b130c126ab6|

| Static path | Original SHA synthetic | Original SHA double | Raw diff |
|---|---|---|---|
|world.sdf|31058014663ae498ab123ec041ebba7154eda69401c46ac9657396cef19c57cb|2e1989babaaba4f9228e738cf42216fcd21920b5f610b85934e88495dd75644e|A04Observer output path only|
|live_nav2.yaml|7abbd4464a07e16500e5078db5b19b22c4490ac7832f2f5d594155236f2300dc|f21c0f9695f896128a080b3e163af1939607a69f54b68030fdeaf0f634649233|default_nav_to_pose_bt_xml path only|
|world.manifest.json|355f6465a9aea9d3d34dabcb95b14a075e4b55f20b6496a5ccdb31c77f417044|7ebae9d9c776220ccb683cbd01be90b309780d3863981dbcf81839e006bb03af|run_id, stack_id, world_sha256|
|nav_recovery_manifest.json|f8b48635049f5077036cb88a29fff06f5f7b145935463e8c6bbe326ad650644d|b647109bbb5764aa30d143488680df12de6448c2e7bac1c88ded13dbc28b4b87|generated_path only; same original and generated BT hash|
|launch_overlay/launch_overlay_manifest.json|fc195b2d47cb7aaaa68d443d1c635051514a0939b6f8608cb7fd43f8d6a144d5|eef3ed452c35cb94290e94cb0517fd12a3d8f5dc153edce2e872d6f077803530|nav_bringup and restaurant generated hash; restaurant installed path|

## TO-BE / HOW / TEST
Original bytes remain untouched. For **these historical files only**, compare original lines and replace the known workspace prefix (/__w/samsung_AXI/samsung_AXI vs /work) with @WORKSPACE@ in a derived byte copy. Result equal SHA for world.sdf 4755965774a69559be1f9f62f5c3a026453426c9b25bd4e71a53e65d9dd9e1df, live_nav2.yaml b605c3c214cf8176b4ebbaca91c28bef29c0b05146bb5e492b182c446feda9ca, nav_recovery_manifest.json d11733394b90229bca12a2259f1aa4d217a0fd1c9c276b68d2843401da5ab93d. Actual nav_bringup.launch.py derived SHA a255407c87d3d3e5136d1acbee256fe1a4489e6122156d40dfd3b55ee1798b22 and restaurant.launch.py 0a1eb823578a168c0fe8036beed38f194288d0d934abb3b50bb282f999cc62cb also equal. nav_navigation.launch.py raw hash equal 44202ab5c952e4581e334cedc699cd19f642cb0cebb385692e73a49e6256ee93. All three overlay source hashes equal. World manifest original differences are exactly execution identity and corresponding raw world hash, no field deletion. Other diff files contain only workspace path references; generated pyc bytes also differ and are not treated as source identity.

## RESULT / LIMITATION / LESSON
HISTORICAL_CONFIG_DIFF_EXPLAINED. This is NOT Product AI OFF/ON equivalence; actual new mode comparison remains NOT_RUN. Absolute paths point to execution artifacts and must be validated for referent equality, not blindly stripped in future gates. Runtime binary/package identity and actual physical behavior remain separate concerns. No original archive uploaded or mutated.

### Additional actual evidence relevant to G02-04
Historical synthetic moving_progress.json witness has 28 contact sources. c000 38,312 callbacks, c025 17,376; remaining 26 zero. Contact policy EVENT_ONLY_NOT_NEGATIVE_EVIDENCE. Existing strict B ECM replay is authoritative for negative contact evidence. Requiring every contact topic to have a positive callback in a successful no-collision mission is a wrong QA predicate; if current live diagnostic confirms this, revise independent review against static contact_sources and actual original witness receipts, not the motion criteria. No claim about current run until it terminates.
