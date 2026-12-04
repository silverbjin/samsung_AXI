# P3 A1 EMPTY — 실제 관측 계약 RED 및 자동화 인계

## 실제 실행
- runtime 52f751b10a0435e3540c2b63858a1cda2cc7f68c, reviewer 0a0687e26811aac5f2ba9d8b8961776f66c14beb, run 20261203T050341Z-300005, claim P3_A1_52f751b_300005, job job_31e04342a9fd.
- claim 2026-12-03T05:03:41.450Z, Local start 2026-12-03T05:04:05.445826+00:00, end 2026-12-03T05:11:03.547386+00:00, elapsed 418.1s exit1. 실제 대화 도구 SentinelX 실행(이벤트 자동화 아님). 원본 tar 110560135 bytes, 실제 Local SHA256 5675781dda31e822427bc244d4ce6a184ab42907710d45106b938954a6531c2a 일치. 원본은 Local 보존.
- route_complete/nav_quiescent true, Nav2 3/3 SUCCEEDED, STOP 3/3, direct velocity0, transfer0, empty waits 10.00125/5.00422s. lifecycle ACK3, pause/clock quiescent true, residual0, known Gazebo shutdown RED. 제품 인수 아님.
- 고정 reviewer checkout 정상 확보, 기존 성공 CI 재실행 없음. 실제 독립 replay 7.35s exit1: P3_QA_OBSERVER_CLOSE. archive intake, terminal scope, raw STOP, safety replay 및 empty transfer wait 검사 통과 후 observer close에서 차단. 이후 metric/ECM/fingerprint full review 미실행, RTF를 JOIN 수치로 주장하지 않음.

## 원인 확정
- architecture_shadow/processes.json: recorder exit0, tf exit1, early_exit null, forced false, errors[]. writer complete 6821/6821 dropped0, projection 164308/164308 failed0, heartbeat sent849 lost0, raw recorder 399001/399001 dropped0. 관측 원본의 일부 완전성은 확인되나 전체 identity 계약 실패.
- safety/identity_events.json: TO_TABLE seq1~3 ACK. TO_RETURN accepted seq4 loaded_ids=[] (UUID efcf29bddc3f419891dda53cfe9f2e4b, steady_ns 177263653051052) REJECTED ARCH_CHANNEL_BIND_REJECTED; seq5~9 ARCH_CHANNEL_ALREADY_FAULTED. first_fault ARCH_CHANNEL_BIND_REJECTED.
- pinned scripts/smartdish_e_arch_safety_inputs.py:156~167 LiveSafetyInputs.bind: if (identity["leg"]=="TO_RETURN")!=(len(ids)==3) → ARCH_SAFETY_LOADED_LEG_MISMATCH. 제품 적재 가정을 P3 EMPTY 진단에 그대로 적용. IdentityInbox latches fault; smartdish_e_arch_safety_process.py returns1 if inbox.fault. 이는 Reviewer의 단순 exit-code 처리 결함이 아니라 실제 runtime observer identity 거부이다. Reviewer gate 완화 금지.

## 후속 수정 계약
- 제품 기본 TO_RETURN 3개 조건 유지. 인증된 P3_ROUTE_ADMISSION_V2의 run/source/arm/claim에 결합된 EMPTY 진단 scope에서만 빈 ID 허용. 임의 환경변수 또는 단순 빈 목록으로 권한 전환 금지. TO_TABLE/TO_HOME 비적재, loaded TO_RETURN 3 unique positive, EMPTY TO_RETURN 0, mismatch/forged scope/duplicate/wrong pin/identity rejection negative tests, all 9 events ACK 및 child clean exit 요구. 기존 STOP/CM/sensor/physical gates unchanged. Shadow fault의 실시간 반영 여부 별도 검토; 무단 safety gate 완화 금지.
- Runtime 수정이 필요하므로 compare() 동일 source_sha 조건을 변경하지 않는다. B1 immutable proof를 보존하고 수정 영향/코호트 정책을 먼저 확정. A1 기존 원본은 실패 arm으로 보존; 성공 JOIN 또는 A2 진입 금지. 필요 시 새 동일 PIN cohort를 명세에 따라 별도 실행, 기존 B1 재실행 여부는 근거와 함께 판단. 실제 신규 실패로 PR95에 인계 가능하나 현재 AI repair 승인/실행을 주장하지 않음.
- evidence docs/reports/smartdish/e/performance/evidence/p3_a1_20261203T050341Z-300005/observer_failure.json. Existing claim logical HOLD, actual job terminal. 신규 dispatch 0, AI calls 0, 기존 RED/RTF80/640x480/sensors 유지. PR95/main 변경 없음. 
