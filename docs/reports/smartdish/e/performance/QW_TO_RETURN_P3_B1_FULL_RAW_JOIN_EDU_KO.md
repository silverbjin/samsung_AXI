# P3 B1 전체 원본 JOIN 및 자동화 담당 인계

## WHY / 기존 장애
B1 최초 startup 실패 수정 후 actual 3/3 Nav2 SUCCEEDED, LOAD/UNLOAD 2/2 ACK. Independent reviewer의 ACK destination_id schema 오류는 이미 수정되어 기존 원본 replay exit0(13/13 tests) 확보. 이전 CI 전체 artifact JOIN PASS에도 full fingerprint/UUID/entity IDs/route/digest 미보존으로 claim HOLD. 이번에는 사용자 승인/실행한 고정 원샷 capture로 동일 archive의 전체 영수증 확보. B1 시뮬레이션/CI/단위 테스트 재실행 0회. 신규 AI 호출 0회.

## J01~J04
- Parent e1e42063d65b598da3a0d53d57b1098ef0543431, PR95 3f12d5810865985dd2ff6ed35e1c1d688a0f265b. 제품 CI 진행중 0, SentinelX running/orphaned 0, owner lock 관측 시점 available; 기존 job_51d5d77a79a1 exit1 558.87s, cleanup clean/remaining0. 관측 시점 이후 신규 실행 금지 조건은 별도 claim 게이트.
- Runtime 52f751b10a0435e3540c2b63858a1cda2cc7f68c; reviewer 0a0687e26811aac5f2ba9d8b8961776f66c14beb; runtime→reviewer ahead3 behind0, reviewer/test/request/docs/ledger 변경만. reviewer→parent ahead3 behind0, docs/ledger/read-only capture script만; runtime unchanged. 기존 release admission reviewer_source_sha baseline 유지.
- CI 47011034000 attempt1, Contract143928637216/DDS143928732751/Terminal143929086000 SUCCESS. 실제 ZIP SHA256/CRC 3/3: 15674053370 c097e6878116b50906e858fb8e878fa3cf3c265ef2646b8d9164bad64d27e9a3; 15673886803 4fa526a5f6fc7b2ab8bae86cbca8b4065c038566b5303f3346d0b88c6c0d6156; 15674757041 cfb97d624bb5c346ecb7629cd34468a0681411a63849e25a8756ab1638decdb6. 21/21 modules, reviewer13/13, DDS event received4/rendered3/duplicate1/file wake1/goals0. 이전 실제 JOIN 계승.
- Owner receipt 파일 2026-12-03T04:00:23Z (13:00:23 KST) 생성 관측. SentinelX approved read-only path에서 11912 byte JSON, 542 byte manifest, 171 byte SHA256SUMS 읽기. Local 실제 SHA256 재계산: archive 13dc685cf3559f1c06220c72daef8102fc93fd4a6d1c3e13f221579d5b14c25f, JSON 104024f8b1f1a09bfa24f1ddcae4584b86b074f017236633caeaf18aa9c5101f, manifest efeb6278236933ad57c7a81a597b045861cb4be14d24fe58e38880bbd9ab5ba8; 조회 원문 바이트의 독립 SHA256 재계산도 일치. 기존 원본 tar 179403545 bytes, 140 내부 파일 및 903161386 expanded bytes, 545800509 native spool bytes.
- Local receipt: ~/.local/state/smartdish-e-product/52f751b10a0435e3540c2b63858a1cda2cc7f68c/runs/20261203T011500Z-300004/p3-b1-full-review-0a0687e26811aac5f2ba9d8b8961776f66c14beb/full_review.json. Repository immutable receipt: docs/reports/smartdish/e/performance/evidence/p3_b1_20261203T011500Z-300004/full_review.json. Capture manifest 및 checksum 동일 디렉터리 보존. 원본 tar 미전송. 전체 결과는 기존 summary 및 single-arm comparator contract와 일치.

## 정량 결과
| Window | Native RTF | Samples | Native real/steady |
|---|---:|---:|---:|
| TO_TABLE | 56.058243% | 761 | 1.0000019552967898 |
| TO_RETURN | 32.810403% | 1964 | 0.9999989049294306 |
| TO_HOME | 53.108838% | 1156 | 1.0000026415557763 |
| ALL_ACTIVE | 44.093952% | 4289 | 1.0000001104955165 |
- TO_RETURN UUID 8297bb905c6140abba66b20293375803; loaded entity IDs 159, 164, 169. Fingerprint 13/13 keys; route 6.972466183280753m, resampled 101/101, start [2.665955702137666,-1.8150396084183835], end [-3.7343665388285108,-0.5914330295039216]. Transfer identity receipts LOAD fdff9efe324515ee4d81e4d4bb0ac7d147f9bf985ecf75b7f0ef6cfa9303a00b, UNLOAD 3e94d5c2c031766838a9b7ab6d3e8dc896883fb94561eac812e93c4e6f4bb7ed; actual B service review preserved.
- STOP/ECM route/safety PASS. 3 phases, total 173377 physical steps; loaded 66158 positive tray steps, ground/tray missing0; max dish center 2.928869mm; 3 legs safety samples 279290. Raw ECM 219331 complete rows, raw SHA f4dcb7126493828a191332f92b5d1261dc88ae50d12ddc1bb0da5c0cdc6e4dad; derivative SHA dce34c6111d0f2b6fb75af7987d5ced2c4c186e2cead52a178a0de13ac2a0dff. One post-route malformed tail line219333 fields14 sha a63ddc36d798d0fbdbd29af9f79c252f76d9896a83d7e74e5baa66cf458d46da, raw preserved.
- Terminal POST_MISSION_SHUTDOWN_RED_DIAGNOSTIC_ONLY, known Gazebo shutdown RED preserved, no product clean-exit PASS. RTF80 not achieved. No new first fault in B1 reviewer; known shutdown fault frozen.

## J05/J06 결론
B1 joined_arms exactly 1, runtime/reviewer separately retained, active arm moved to completed_arms, B1 claim CLOSED_FULL_RAW_JOIN, next claim/job null. Raw comparison-ready single arm PASS only, not BAAB PASS. Next READY_P3_A1_EMPTY_ADMISSION, same runtime PIN, A1→A2→B2 still pending. No A1 dispatch by this change; coordinate PR95 automation before next live claim. RTF80/640×480/retain sensors/safety/ECM frozen, product_acceptance=false, goal_pass=false, owner_acceptance=HOLD. Report/ledger/receipt/manifest/checksums atomic commit, no PR95/main modification. 
