# SmartDish MVP 경량화 — 제품·개발 자동화 통합 실행 인계문서

작성일: 2026-12-04 KST. 문서 성격: 실행 인계 및 개발 지시. 문서의 커밋은 실행 claim, 안전 계약 변경 승인, Copilot 수정 권한 추가, 자동화 활성화, 제품 인수 또는 병합 완료를 의미하지 않는다.

## 1. 역할 및 최종 목표
20년 경력 ROS 2 Jazzy/Gazebo Harmonic/WSL2/rclpy/rclcpp/DDS/CI/CD 로봇 시스템 통합 책임자로 작업한다. SmartDish의 MVP 제품 실행 경량화와 기존 Level 5 개발 오케스트레이터를 한 개발 사이클에서 결합한다. 제품 개발을 자동화 완성 이후로 연기하지 않는다. 사용자에게 단계별 재개 지시를 요구하는 방식을 피하고, 실제 종료 증거에 따라 승인 범위 내 다음 작업을 연결한다. 자동화 장애가 있을 때에도 현재 세션에서 가능한 결정론적 구현, 테스트, 검수 및 다음 단계를 진행한다. 실행되지 않은 작업을 완료 또는 자동 실행으로 표시하지 않는다.

최종 목표: HOME → T03 → LOAD → CAPTURE/AI_CHECK/STAFF_CONFIRM(AI ON) → DISH_RETURN → UNLOAD → HOME, 실제 동적 접시 3개, GUI 유지, Native RTF 80% 지향, 기존 주행/STOP 안전과 적재·반납 정확성, 사용자 WSL2 최종 인수. 불필요한 관측 자체를 줄이는 것이 Python→C++ 전환보다 우선이다.

## 2. 분기 및 재개 기준
| 항목 | 작성 직전 실제 확인값 |
|---|---|
| 저장소 | silverbjin/samsung_AXI |
| MVP 제품 브랜치 | feat/smartdish-mvp-runtime-lightweight |
| 신규 브랜치의 G00 PIN | 2cfbdb3890299f0a7fbc19aea811007e6b0819d5 |
| 분기 기준 / 기존 PR94 HEAD | 50c5ecffd304e5489740e34240a1e122d65dd48f |
| 자동화 브랜치 / PR95 | feat/smartdish-qw-copilot-continuation |
| 자동화 기준 PIN | 9c192b1435deb0896c08d78445d7a1d977140116 |
| MVP 원장 next | READY_MVP_G01_CAMERA_POLICY_AND_PHASE_CONTRACT |
| MVP 원장 claim/job | null/null (작성 시 관측; 실제 호스트 잠금 재확인 필요) |
| 자동화 원장 next | U04 / READY_P4_OWNER_RUNTIME_STEP_DIRECT_JOIN (기존 P4용) |
| 자동화 activation / 승인 repair contracts | false / 0 |
| 실제 AI repair / event-driven cycles | 0 / 0 of 3 |
| 제품 및 사용자 인수 | false / HOLD |

최초 실행에서 원격 최신 HEAD, ancestry, 양쪽 원장, CI/run attempt/artifact, Local terminal/미JOIN, SentinelX 접속 및 delegated-d.lock을 조회한다. 이미 진척된 경우 가장 최근 유효한 상태를 계승한다. 위 PIN으로 임의 reset하지 않는다. 신규 MVP 브랜치에 제품 소스/검수/제품 원장만 기록한다. PR94는 그대로 보존; PR95는 기존 자동화 개발 자산의 기준으로 사용하고 신규 MVP 연결은 독립된 명시적 scope와 인터페이스로 개발한다. 기존 PR95 수정이 필요한 경우 현재 HEAD와 충돌 범위를 확인한 뒤 자동화 담당 경로에 제한한다. MVP 쪽에는 별도 검토 가능한 최소 연결 패치만 반영하고 PR95 전체를 임의 병합하지 않는다. main, PR94, PR95의 제품 병합/활성화는 별도 승인. Non-force push, HEAD CAS 및 충돌 검사. 공유 호스트는 동시에 1개 job만. 활성 claim/job 존재 시 결과 회수 및 안전한 JOIN부터 한다.

## 3. 반드시 직접 열람할 자료
제품 G00 고정 PIN 2cfbdb3890299f0a7fbc19aea811007e6b0819d5:
- docs/plans/SMARTDISH_MVP_RUNTIME_LIGHTWEIGHT_KO.md
- docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json

기존 제품 기준 PIN 50c5ecffd304e5489740e34240a1e122d65dd48f:
- docs/reports/smartdish/e/performance/QW_STAGE_STATE.json
- docs/reports/smartdish/e/performance/QW02_R03_FRONT_CAMERA_REMOVAL_EDU_KO.md
- docs/reports/smartdish/e/performance/QW_R08_640_TRIGGER_CONTRACT_CYCLE1_EDU_KO.md
- docs/reports/smartdish/e/performance/QW_R08_PHASE_RUNTIME_CYCLE3_EDU_KO.md
- docs/reports/smartdish/e/performance/QW02_R08_BAAB_TERMINAL_JOIN_EDU_KO.md
- docs/reports/smartdish/e/performance/QW_TO_RETURN_P3_BAAB_FINAL_COMPARISON_EDU_KO.md
- docs/reports/smartdish/e/performance/QW_P4_NATIVE_DDS_TARGETED_RTF_PRIORITY_EDU_KO.md
- docs/reports/smartdish/e/performance/QW_TO_RETURN_P4_GUI_VIEWPORT_COST_SCREEN_EDU_KO.md
- docs/reports/smartdish/e/performance/evidence/p4_native_route/A_PYTHON.review.json

자동화 기준 PIN 9c192b1435deb0896c08d78445d7a1d977140116:
- docs/plans/QW_P4_AUTOMATION_INTEGRATION_HANDOVER_KO.md (기존 P4 내용 중 운영/권한/증거 계약 계승, P4 개발 순서 자체는 본 인계로 대체)
- docs/plans/qw_copilot_continuation/QW_COPILOT_CONTINUATION_DEVELOPMENT_SPEC_KO.md
- docs/plans/qw_copilot_continuation/PLAN_STATE.json
- .github/smartdish/qw_copilot/scope_registry.json
- .github/smartdish/qw_copilot/repair_contracts.json

정확한 PIN에서 git show PIN:path 또는 GitHub blob을 직접 읽는다. 브랜치 최신 HEAD의 관련 변경도 검토한다. 보고서만 믿지 말고 실제 코드/원본을 확인한다.

## 4. 설계 결정 및 불변 조건
QA_FULL: 기존 P3/P4 baseline 및 실제 모든 물리 검수 성과를 보존한다. MVP_LIGHT: 신규 별도 opt-in 실행 계약, 미검수 시 기본 제품 활성화 금지. 별도 manifest에 실행 profile, sensor policy, safety contract, source/run/claim/goal UUID, evidence schema를 기록한다. QA_FULL 미실행을 MVP PASS 또는 전체 물리 PASS로 표시하지 않는다.

- 실제 동적 접시 3개(각 0.22kg, 기존 cylinder/마찰/중력), 기존 로봇 및 환경 geometry, LiDAR/IMU/Odom/Clock/TF/AMCL/Nav2/CM, 속도 제한, 정지 dwell, UUID cancel, STOP, 실제 LOAD/UNLOAD identity와 fail-closed 유지. 고정 joint/visual-only나 직접 cmd_vel 주행으로 변경하지 않는다.
- 카메라: 전방 30Hz RGB는 생성 SDF에서 제거. 트레이 640x480 검사 요청 시 정확히 1장, 이동/idle/UNLOAD 중 0장. AI OFF 실제 제품에는 AI용 촬영/추론 요청 없음; 별도 OFF 카메라 검수에서만 1장 허용. AI ON의 capture ID, stack/transfer/request, 실제 T03 도착 UUID, LOAD ACK, STOP, nav inactive, fresh stamp, RGB hash, 기존 승인 유지.
- 이동 중 접시별 상대 위치·높이·기울기 계산은 QA 분리 후보. LOAD/UNLOAD 경계 물리 검증 유지; 기존 live safety authority를 분석하고 동등하거나 명시적으로 승인된 최소 대체 안전 계약과 실제 부정 검수 전 삭제 금지. 낙하/예상외 접촉의 최소 Fault 감지와 오류/관측 중단 fail-closed를 검증.
- Contact: 물리 solver 유지. 정상 support 원본의 고빈도 ROS DDS 전달과 다중 분석을 Gazebo 현장 분류/집계, 비정상 접촉 즉시 이벤트와 freshness/heartbeat/identity로 대체할 후보. 단순 downsample/queue drop 금지. 실제 1kHz 대 SDF 50Hz 차이는 필요한 범위만 확인. 원본 parity, 짧은 위험 이벤트, overflow, epoch, child exit, STOP 검수.
- ECM/Raw Recorder/Safety Shadow: QA 상세 증거와 최소 제품 안전 경로를 분리. 기존 per-step QA 원장은 그대로 보존하고 신규 MVP evidence schema와 별도 독립 reviewer를 설계. 독립 검수 기능과 실시간 fault gate의 차이를 먼저 식별한다. 불필요한 로그를 끄는 대신 필수 안전 근거를 삭제하지 않는다.
- GUI: Gazebo GUI 유지, 기존 RTX3060 WSLg D3D12 가속, 640x480 유지. 편집 전용 plugin 최소화는 별도 요인. 실제 화면/RTF 표시 유지.
- P3 formal BAAB HOLD, B2 추가 반복 동결, MPPI1500 PARK, Native full route HOLD, ECM shutdown RED 보존. 과거 103건 부족 원인 재조사 금지. historical B1/A 및 camera R08 재실행은 신규 목적에 필요할 때만 별도 범위. 기존 diagnostic RED를 제품 정상 종료 PASS로 표시하지 않는다.

카메라 회귀 방지: 3ab4146 FRONT_OFF 이후 ad35cd1에서 all-sensor baseline으로 변경, 3aae4c6 Trigger는 OFF 진단 opt-in, 4b883d2 P3 BASELINE_CAMERA 강제. R08 연속 45.9386%, Trigger 45.7368%, 수신 1102/1112 대비 1/1. 기능 목표와 성능 gate 혼용을 재발시키지 않는다. 3pp RTF 효과 선별 기준은 필수 기능 채택 조건이 아니다. 신규 manifest/회귀 테스트가 제품 카메라 재활성화를 검출하도록 한다.

## 5. 제품 G01~G07 및 자동화 연결
| 단계 | 제품 작업 및 완료 증거 | 자동화 작업 |
|---|---|---|
| G01 | 실제 front consumer/bridge audit, generated SDF front off + tray Trigger640, startup endpoint/quiet, capture identity/LOAD/STOP, OFF/ON fixture, negative tests, Native CI, 필요한 Local camera qualification | U04: 신규 MVP scope/ledger read-only adapter 및 admission, U02/U03 실제 CI/Local terminal envelope와 독립 JOIN |
| G02 | LOAD/UNLOAD boundary 유지, 이동 중 dish pose 분리 설계/구현, 기존 robot guard 유지 및 동적 plate 안전 QA | U04/U06: 단계별 claim, terminal→next, 중복·late ACK·restart reconcile |
| G03 | Contact 정상 집계/즉시 위험 이벤트, actual ROS/Gazebo parity 및 fault/STOP tests | U05/U07: 실제 발생한 범위 내 결함에 한해 승인된 repair candidate 및 독립 테스트 |
| G04 | ECM/Recorder/Shadow/Owner 경계 분리, 필수 증거와 QA_FULL 유지, startup 및 failure gate negative qualification | U06/U08: 실제 종료 이벤트로 다음 단계 재개, receipt/report commit |
| G05 | GUI-only config/plugin 검수, 시각화 및 기존 센서/물리 불변 | U08: 동일 사이클 자동 연결, 실패/효과 미미하면 PARK |
| G06 | GUI AI OFF matched actual full route A/B, 필요 시 반복, 3 goal/STOP, 경로 및 fingerprint, RTF/CPU/메시지/bytes, 독립 QA | U08: 실제 연속 3사이클, Local terminal 최소 1회, 증거 JOIN과 다음 작업 연결 |
| G07 | AI ON fixture 및 승인 범위 실제 모델/사용자 인수, 제품 release/rollback, 기존 QA_FULL 보존 | U09: 별도 자동화 최종 판정, 사용자 승인 이전 자동 활성화/병합 금지 |

G01 즉시 실행: 관련 파일 scripts/smartdish_qw02_camera_policy.py, smartdish_qw08_runtime.py, smartdish_a04_no_goal.py, smartdish_e_product_session.py, src/smartdish_robot/smartdish_robot/product_runtime.py, product_physics.py, product_capture.py, product_capture_node.py, src/smartdish_service/smartdish_service/product_recovery_fsm.py 및 대응 tests. QW08 이미 구현된 phase-aware trigger와 독립 verifier를 재사용한다. 기존 P3 validate_scope의 baseline 검사 우회 금지; 별도 MVP scope를 정식 구현하고 신규 launcher/admission으로 연결. R08 PRODUCT_CANDIDATE는 320x280이므로 그대로 사용 금지. 640x480, 921600 packed RGB bytes, strict frame identity, request idempotency 및 actual GZ+ROS quiet evidence 검증. AI ON fixture는 실제 모델 검수가 아님을 표시. 불필요한 runtime 전체 재개발 금지.

## 6. 오케스트레이터 실제 실행 계약
기존 assets:
- scripts/smartdish_qw_terminal.py, smartdish_qw_ci_collect.py, smartdish_qw_local_spool.py, smartdish_qw_local_receipt.py, smartdish_qw_local_relay.py, smartdish_qw_local_dispatch.py, smartdish_qw_local_recover.py, smartdish_qw_product_admission.py, smartdish_qw_copilot_reconcile.py, smartdish_qw_copilot_scope.py, smartdish_qw_copilot_worker.py, smartdish_qw_copilot_publish.py
- .github/workflows/smartdish-qw-terminal-relay.yml, smartdish-qw-copilot-worker.yml, smartdish-qw-qualification.yml, 기존 PERF Level5 relay. 실제 존재·등록·권한 확인 후 재사용. 404인 경로를 활성화됐다고 표시하거나 우회하지 않는다.

현재 scope_registry의 product_branch는 기존 QW 브랜치, 유일한 scope는 P3_REVIEWER_SCHEMA_ONLY이고 repair_contracts 승인 0, activation=false. MVP 전용 단계/경로/원장/claim/reviewer 계약을 별도 등록·검수하되 문서만으로 기존 repair allowlist의 권한을 확장하지 않는다. 새 scope 명칭은 계획이며 실제 등록/실행 증거 이후에만 완료 처리. 독립 read-only admission → 실제 owner-authorized dispatch를 분리. 기존 P3 또는 inert 이벤트로 위장하지 않는다.

```mermaid
flowchart TD
 A[최신 HEAD 및 MVP 원장 확인] --> B[실행 계약 및 exclusive claim]
 B --> C[필요한 구현과 Native CI]
 C --> D[실제 CI terminal 및 원본 JOIN]
 D --> E{검수 필요 여부}
 E -->|필요| F[SentinelX Local 1200초]
 E -->|불필요| G[독립 QA 및 결과 판정]
 F --> G
 G --> H{실제 결과}
 H -->|PASS 또는 PARK| I[보고서 및 원장 커밋]
 H -->|원인 확정 최소 수정| J[결정론적 수정 또는 승인 Copilot 후보]
 J --> C
 H -->|안전 권한 차단| K[해당 단계 HOLD 및 원인 기록]
 K --> I
 I --> L[실제 terminal ACK 및 다음 작업]
 L --> A
```

한 단계의 완료는 실제 source SHA, ledger HEAD, stage/scope/claim/run/job/attempt, result/exit/first_fault, start/end, artifact SHA256 및 receipt SHA256, reviewer SHA, evidence summary를 대조한다. CI ZIP SHA/CRC/내용, Local archive sidecar 및 내부 인덱스/원본을 독립 검증한다. Atomic spool/ACK, duplicate event no-op, stale HEAD rejection, late terminal을 새 claim에 연결하지 않기, crash/restart 회수. 실제 진행 중 job에 중복 실행 금지. 개발/검수/디버깅/재검수/보고서 커밋/다음 단계가 하나의 사이클이다. Report 및 원장 커밋 100% 목표. 성공하지 못한 결과도 보존. 자동화 판정과 제품 판정은 별도.

SentinelX는 실제 Local 검수 job마다 timeout=1200, 필요한 경우 지원되는 bounded background job을 사용. 단일 arm을 독립 job으로 구성, 내부 launcher 제한과 외부 제한을 사전 대조하고 1200초 안에 종료/cleanup/receipt 여유 확보. 한 실행이 끝나야 lock/소유권/미JOIN 상태를 검증하고 다음 실행 진입. 내부 안전 타이밍 완화, root/새 권한, 호스트 전체 kill, lock 탈취 금지. 실제 1200초 초과 시 terminal/cleanup/evidence를 확인하여 해당 단계만 최소 복구; 전체 실험 재시작 금지. 외부 실제 작업이 동작 중이면 job ID와 상태를 정확히 명시하고 완료를 주장하지 않는다.

Copilot Free 사용: 추가 예산 USD0, 유료 fallback/PAT/권한 확대/결제 설정 변경 없음. 기존 사용자 비용 확인은 역사 증거이고 정확한 현재 잔여량은 별도 확인 필요. CLI timeout240초, soft credits30, event별 최대2회는 기존 상한이며 무료 제공량/정책 우선. 실제 unresolved fault, 승인된 repair contract, trusted tests/immutable baseline, path allowlist 및 diff validation이 있을 때만 candidate 수정. 수정 agent는 안전 기준/테스트/원장/권한을 임의 변경하지 않는다. 실제 오류가 없으면 Copilot 호출 불필요; 자동화 성공 횟수 확보 목적의 가짜 결함 금지. 비용/권한/도구 차단 시 우회 금지, 가능한 수동 결정론적 개발 계속.

## 7. 검수, 판정, 중단 정책
- L0: static/diff/config/contract; L1: 실제 Native ROS2 unit/integration 및 CI 원본; L2: WSL2 GUI 실제 제품 경로 및 fault/STOP/동일 조건 RTF; L3: Owner 실제 인수/자동화 운영 증거. 단계 특성에 필요한 검수만 수행한다. CI 통과만으로 제품 인수 금지.
- 동일 Runtime SHA, 실제 fingerprint, 가능한 동일 경로/속도/물리, Native RTF simulation/steady와 /clock provenance, TO_TABLE/TO_RETURN/TO_HOME/ALL_ACTIVE, CPU normalized per wall/sim, message 및 bytes를 비교. 기존 QA의 경로 허용오차(시작/끝 0.10m, 최대 0.25m, 길이 5%, 101 resample, Native samples>=80, real/steady 0.95~1.05)를 필요한 동일 경로 검수에 계승. Formal BAAB 재개가 아님. WSL2 non-RT 특성을 고려하되 안전·freshness·STOP을 임의 완화하지 않는다.
- 필수 기능은 성능 개선 없이도 기능/안전 QA 충족 시 승격 후보. 선택 최적화의 효과가 작거나 재현되지 않으면 PARK하고 다음 후보. 80% 미달은 정확히 보고하고 미승인 변경으로 달성한 것으로 표시하지 않는다.
- 자동화 인수 목표: 실제 event-driven 연속 3 cycles, actual AI repair>=1(자연 발생 승인 결함에 한함), Local terminal>=1, resume 목표60초, report commit100%, duplicate dispatch0. Chat 직접 실행, inert fixture, 단일 batch 내부 successor를 독립 event-driven cycle로 계산 금지. 현재 U07/U08/U09 HOLD; 이를 완성했다고 주장하지 않는다.
- 사용자 개입은 실제 권한·비용 확인, 안전 계약의 실질 변경, 최종 인수/병합 등 필수일 때만. 현재 실행할 수 있는 독립 작업이 있으면 해당 HOLD와 구분하여 수행. 실행 환경이 지원하지 않는 비동기·지속 실행을 약속하지 않는다. 기존 시간 기반 자동화는 신규 브랜치로 실제 변경/검증되기 전 신규 MVP를 관리한다고 가정하지 않는다. 과거 차단된 자동 finalizer 실행을 우회하지 않는다.

## 8. 산출물 및 정확한 재개 지점
신규 원장 docs/reports/smartdish/e/performance/MVP_RUNTIME_LIGHTWEIGHT_STATE.json에 G별 상태/claim/job/receipt/commit/next 기록. 기존 QW_STAGE_STATE.json 수정 금지. 자동화 쪽 PLAN_STATE는 기존 P4 기록 보존 및 신규 MVP 별도 scope 상태를 연결. 각 단계 교육용 보고서는 docs/reports/smartdish/e/performance/ 아래 MVP_Gxx_*_EDU_KO.md, 실제 evidence는 별도 신규 디렉터리로 관리. 변경 이유/기대 효과/실제 측정/부정 시험/원본 hash/판정/다음 단계 및 실제 자동화 여부 기록. 비밀/원본 모델/토큰 커밋 금지.

정확한 최초 재개: READY_MVP_G01_CAMERA_POLICY_AND_PHASE_CONTRACT. 최신 상태 및 원본을 읽은 뒤 G01 source/contract/CI/local을 실제로 구현하고 동시에 MVP 오케스트레이터 연결을 시작한다. 보고서 작성만으로 종료하지 말고 현재 가능한 다음 개발로 연결한다. G00과 본 인계는 문서 완료이며 코드 구현 및 제품/자동화 인수는 미완료이다.
