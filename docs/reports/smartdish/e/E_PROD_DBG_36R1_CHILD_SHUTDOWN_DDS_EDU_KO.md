# DBG-36R1 — 실제 post-plan 검수 성공, 종료 및 DDS 회귀 실패 대응
## 원본 검수
기능 PIN af2b7b5f90b2472da93ab94bbba0447775052410, actual Run 46281589240: prepare-runtime PASS, 실제 세 세션의 최종 정지 및 9/9 leg SUCCEEDED, 두 세션 최종 PASS, cold1 FORCED_CHILD_CLEANUP, 독립 QA 2/3, aggregate skipped. E L0 117 passed (baseline RED 확인), B adapter 2 passed. 13 workflows 중 11 success, actual 및 Owner L1 failure.
실제 원본 세 ZIP/TAR 재해시 및 exact 내부 집합 110/110씩 검증:
|Slot|Artifact|ZIP SHA256|TAR SHA256|post-plan dwell s|
|---|---|---|---|---|
|1|15318981645|f2a2b6def59e55dd812c999da2232907fe9f664b5f7516eb40cd375adb262ff1|c2d48e2e798cea5f537a9e0e72d941bad30c99f9eeabe82557987ba1c4170552|1.002271715|
|2|15318733272|0905241db6ebd02c756189b40d415fa554b6d2e92093612485c727e7ae4704ec|b8e40172bbb6ebde51bd12a597b04562df714dc3b155720f4553da9c260067ce|1.018069900|
|3|15318294013|607550d2f51a5b965f21cfb3cf35df58d1769d07fc6d8dfbece9abee215fccef|add8e50a773b7537018c41090296a38175c44c4718c5b3a7ab5c281a4693376f|1.021762867|
기존 사용자 실패 유형의 실제 물리 정상 세션 검수는 3/3 증명했지만 stale/복구 실제 주입은 미검증. Cold1 RSP PID887 SIGINT 처리 로그 2회(1795968931.155670160/.304160885), 5초 뒤 SIGTERM, 10초 뒤 SIGKILL -9. Lifecycle ACK3/3, pause/clock quiescent, launch parent exit0, supervisor process exit1 clean, no orphan. 기존 killpg(SIGINT)와 noninteractive launch의 자식 SIGINT 전달 중복 가능성: Jazzy ros2/launch execute_local.py _on_shutdown send_sigint=not due_to_sigint or context.noninteractive, ros2launch command '-n/--noninteractive' 확인. RSP 내부 hang 원인은 미확정. E만 명시적 --noninteractive 및 launch parent SIGINT 1회, 기존 20s parent budget/응급 SIGKILL fail 유지, 개별 start/exit/PID/signal/segfault/abort audit 추가. QA가 raw launch log를 다시 파싱. A 비제품 종료 unchanged. -2/-15는 해당 신호가 launch 기록에 존재할 때만 승인, -9/-6/-11 불승인. nested process의 로그에 나타나지 않은 exit는 아직 별도 GUI/OS 추적 필요. 
Owner L1 Run 46281596115 job141404928981: apt/build/import byte match, C .65/.90 ack 및 invalid atomic reject PASS, request 후 5s status=[]; 기존 probe는 request subscriber 발견만 확인, 응답 publisher matched 미확인. VOLATILE one-shot 응답 유실 가설. 실제 D 수신 여부는 기존 TemporaryDirectory가 예외 전에 삭제되어 로그 없으므로 미확정. 변경: request/status/nav_goal 양방향 local matched counts 및 D endpoint identity 1초 안정, 발송 직전 재확인, 1회 request 및 5초 응답 유지; 실패 진단/실제 D 로그 보존, 재발 시 근거 확보. No Goal admission/threshold policy unchanged. 
DBG37 진행 전 이 회귀를 먼저 해결. 신규 L0/actual 및 Owner L1 CI 완료 전 출고 HOLD. 다음 단계 실제 DDS 장애 주입은 별도 구현/검수 필요. 기존 증거 수정 금지.
