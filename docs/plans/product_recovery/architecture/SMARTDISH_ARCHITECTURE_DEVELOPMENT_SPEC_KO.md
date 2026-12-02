# SmartDish E ARCH-G00~G06 개발 명세 v2 — 기존 성과 계승 및 변경 영향 중심 검수
- 적용일: 2026-11-30 KST, 사용자 지시에 따른 개정.
- 적용: Draft PR #72, feat/smartdish-e-architecture-refactor (상위 PR #66).
- 개정 전 기준: e56715ba08077737344f69ba1e1e09f18da6d1d3. 원래 명세 및 RED/GREEN 기록은 Git history에 보존.
- 이 문서는 ARCH-G02~G06의 개발·검수 순서를 개정한다. 상위 00_COMMON_CONTRACT_KO.md, 07_E_ACCEPTANCE_SCOPE_KO.md, 기존 안전 수치, 권리/인수/병합 정책은 변경하지 않는다. 충돌 시 상위 계약과 더 엄격한 안전 요구를 적용한다.

## 1. 목적과 금지 범위
기존에 성공한 SmartDish 제품을 재개발하지 않는다. A/B/C/D 기능, 기존 AI OFF/ON, 기존 지도와 실제 물리 환경, 독립 QA를 재사용하고 E의 실행·관측 결합에서 발생한 문제에 한정하여 수정한다. AI OFF/ON은 하나의 Product Core와 mode-aware E session/QA adapter를 공유한다. 차이는 C/capture/AI/staff 및 해당 모드 FSM 전이뿐이다. 기존 Legacy Restaurant Robot은 별도 회귀 대상으로 유지한다.
- 기존 안전 guard는 동등성 입증 및 승인 전 제거/우회하지 않는다. 동등성 미확정이라면 기존 guard를 유지한 상태에서 통합 후보를 만들 수 있으나, 변경된 기능의 요구를 미충족 상태로 PASS 처리하지 않는다.
- safety threshold, freshness, timeout, dwell, contact completeness, UUID/ID, physical ACK, model scope 완화 금지. 허용시간만 늘리는 디버깅, WSL2 환경 자체의 연구, 동일 원인의 반복 전체 미션, 무조건 3-cold/stress 추가 금지.
- 사용자 승인된 제품 통합 검수와 추가 물리 연구 분리(../07_E_ACCEPTANCE_SCOPE_KO.md). 실제 session의 누락된 필수 증거는 FAIL/HOLD이며 별도 연구 분리를 이유로 면제하지 않는다.

## 2. 기존 성과 등록 및 계승 계약
상세 원장: [SMARTDISH_CHANGE_IMPACT_VERIFICATION_KO.md](SMARTDISH_CHANGE_IMPACT_VERIFICATION_KO.md).
기존 PASS는 원 source/run/환경/모드/요구사항 범위 그대로 보존한다. 새 SHA라고 전부 재실행하지 않으며, source byte 동일만으로 실행 동등성을 단정하지 않는다. 각 R1~R10 요구사항 및 세부 predicate별로 baseline evidence, candidate SHA, transitive dependencies/config/runtime, impact, 필요한 수준, result를 등록한다. 계승은 원 증거의 무결성/범위와 관련 코드·의존성·실행 설정·스케줄링·관측 경로 동등성을 입증한 경우에만 INHERITED_PASS로 기록한다. 기존 PASS를 삭제하지 않고 candidate qualification과 분리한다.
검수 분류: DOC_ONLY → 문서 및 manifest diff; UNCHANGED_PROVEN → 원 검수 계승; CHANGED_LOCAL → L0 및 필요한 L1; CHANGED_RUNTIME → 영향 경계 L1/L2 실제 회귀; UNKNOWN → HOLD, 근거 확보 또는 관련 검수; FAILED → RED 유지. L0/L1, 실제 L2, Owner L3 및 model double/synthetic/private는 상호 대체 불가. 전체 미션은 경계 간 물리·제어·인과 또는 모드 공통성 검증에 필요한 경우에만 실행한다.

## 3. ARCH-G00/G01 (기존 상태 유지)
G00 source audit / original artifact/config 확인 기록 및 한계 유지. G01 design candidate 유지. Owner raw 및 legacy generated config 한계는 관련 요구사항에 매핑하고, 검수 수준을 과장하지 않는다. 새로운 개발 단계로 처음부터 재시작하지 않는다.

## 4. ARCH-G02 — 변경 영향이 있는 안전·관측 경계 및 공통 Core 연결
목표: 제품 기능 재구현 없이 independent latest Safety / Recorder / Verification의 경계가 기존 제어 계약을 보존함을 증명하고 공통 E 실행 기반을 마련한다.

| 단위 | 재사용 및 변경 범위 | 완료 기준 |
|---|---|---|
| G02-01~04 | 이미 수행된 raw DDS recorder, fault classification, TF edge, safety shadow, live nominal 및 기존 regression 결과 | 원 증거를 원장에 연결; 영향 없으면 계승, 영향 있으면 해당 경계만 검수 |
| G02-05 | 기존 safety predicate와 actual Nav2 handle/cancel 재사용. 새 observer/health/registration/preaccept 경로의 영향 및 기존 안전 의존성 차이 분석 | 모든 필수 predicate를 traceability에 매핑; 변경된 안전 판단·권한·취소·시점 경계는 위험별 근거 및 요구되는 실제 증거; 기존 live guard에 남는 unchanged predicate는 동등성 증명 시 계승 |
| G02-06 | historical TF join, queue, disk/writer 오류 분리. 기존 raw strict B와 최초 fault 보존 | RED/GREEN replay 및 실제 DDS/IPC 경계에서 필요한 대표 장애 검수; independent current safety가 검증·승인되지 않으면 기존 fail-closed 유지; evidence failure sticky FAIL/HOLD |
| G02-07 | 기존 ProductRuntime, NavigationBoundary, ProductTransferController, PhysicalOperations, D recovery FSM 재사용. E의 ON 고정 session, hooks 및 QA mode 경계만 개선 | OFF/ON 동일 core entry/ownership, explicit mode, no concurrent spin, 원 계약 L0/L1 회귀, mode manifest 및 변경 영향표 작성. 물리 모드 검수는 G03/G04에서 수행하고 중복하지 않는다 |

G02-05 우선순위: 이미 검증된 stationary CM, observer-loss exact cancel, DDS 15-case input 및 Action fixture, nominal shadow, request withdraw 증거를 범위별 계승 후보로 등록한다. 진행 중인 loaded dish actual negative Run 46418573879의 종료 및 independent QA를 먼저 확인한다. 취소/실패/진행 중은 PASS 아님. 이후 safety hazard 목록을 무조건 actual mission으로 한 건씩 반복하지 말고, 기존과 달라진 predicate/authority/IO/freshness/identity별로 검수 공백을 결정한다. 기존 guard에 남겨둔 predicate는 정확한 소스·실행 경로 동일성 확인 후 계승할 수 있다. 안전 판단을 대체하거나 guard를 분리 활성화할 경우 모든 영향 predicate의 독립 최신 입력·동등성 및 실제 취소/정지 요구를 입증하고 승인받아야 하며, 합성 DDS를 실제 물리 위험 검수로 표기하지 않는다. 부족한 필수 실제 물리 증거는 목표 지향적 격리 CI에서만 보완한다.
G02 exit: 영향표와 요구사항별 근거 완성, G02-06/07 변경 경계 검수 완료, 필수 safety 공백 없음 또는 기존 권한 유지로 해당 변경을 채택하지 않음(미채택 기능 명시), 기존 안전 동작 보존, 필요한 회귀 PASS, 원장에 잔여 위험/후속 L2 의무 명시. G02 PASS 전 G03으로 진행하지 않는다. 미채택 안전 분리를 구현완료로 표시하거나 후속 G03/G04 실제 gate를 면제하지 않는다.

## 5. ARCH-G03 — 기존 Product AI OFF 계승 및 변경 영향 회귀
기존 AI OFF 성공을 출발점으로 한다. S7 legacy AI OFF, A 물리 3-leg 검수, D OFF FSM 지원, Product OFF 실제 통합 증거를 정확한 범위로 구별하며 하나로 혼용하지 않는다. E-PROD-03이라는 단계명만으로 실제 E OFF 통합 PASS를 단정하지 않는다. G02-07 공통 session에서 기존 OFF 경로를 연결하고 기존 E/B 검수 adapter에 OFF 분기만 반영한다. 새 OFF 전용 주행/물리 FSM 복제 금지.
- 입력: G02 release candidate, 해당 OFF baseline 원 SHA/run/artifact, 실제 공통 core 및 runtime manifest. baseline 불명확한 항목은 UNKNOWN/HOLD로 등록.
- 변경 영향 검수: OFF에서 C process/AI/CAPTURE/staff 요청 없음, D의 기존 3-leg 순서와 wait/LOAD/UNLOAD, 동일 제품 world/SDF/map/params/CM/sensor/core/observer, exact IDs 및 terminal/stop, GUI·child exit.
- 새 공통 실행 경로가 실제 물리 미션과 증거 경로에 영향을 주므로 해당 후보에 대한 실제 OFF L2 + 독립 strict B를 최소 1회 확보(동일 후보/환경/모드의 이미 확보한 동등 실제 증거가 있는 경우 재실행 대신 계승). 기존 개별 A/D 기능 단위는 영향 없으면 계승.
- 완료: 공통 경로 OFF 실제 미션 증거, B strict per-session PASS, 모드 금지 경로 0, manifest 및 source provenance 일치. 별도 OFF 재개발·추가 cold 반복 없음.

## 6. ARCH-G04 — 기존 Product AI ON 계승 및 모드 차이 검수
G03에서 검증한 A/core/world/physics/control/observation을 그대로 사용. 기존 C verified interpreter, exact RGB/hash, single predictor, D threshold lock/approval/hard fail을 재사용한다. 공통 코드 변경은 반드시 G03 영향 재평가를 동반한다.
- OFF/ON 동일 runtime manifest를 원본 bytes/semantic fields로 대조한다. 허용 차이: mode, C/capture/AI/staff 관련 설정 및 명시된 run-specific paths/IDs. 나머지 drift는 FAIL.
- C double/synthetic/private를 구분. 기존 double/실제 synthetic C runtime 증거를 관련 경로 동일 시 계승하되 actual torch 검증 범위 미충족이면 focused 검수. private 모델 미사용 CI.
- 공통 실행 경로의 ON 실제 L2 + 독립 strict B를 최소 1회 확보(동일 후보/환경/모드의 동등 기존 실제 증거 가능). 신규 RGB, C 1회, 승인 후 TO_RETURN, 세 leg/정지/LOAD/UNLOAD/종료까지 실제 증거. 기존 ON 부정 시나리오 중 변경 영향 있는 항목만 회귀. OFF 성공을 ON의 실제 물리 인과 증거로 대체하지 않는다.
- 완료: 모드 차이만 존재하는 동일 core/구성 증명, ON 실제 PASS, B strict, 영향표 완결, CI model scope 명시.

## 7. ARCH-G05 — 최종 변경 영향 회귀·릴리스 후보
G03/G04의 동일 후보 또는 입증된 동등 후보 결과를 다시 실행하지 않고 집계한다. G05에서 새 코드/설정/설치 변경이 없다면 artifact와 source/run/config provenance/결과를 검증하고 release candidate manifest를 생성한다. 변경된 경계는 해당 L0/L1 또는 대표 실제 L2만 수행한다. Legacy는 변경 없음 증거 및 기존 승인된 smoke 범위 확인; 실제 영향 발생 또는 동일성 미확정 시 해당 regression 실행. Legacy smoke를 full mission PASS로 표기 금지.
- 필수: R1~R10 결과, G02 변경 위험 근거, OFF/ON 독립 B, 실제 shutdown, 설치 origin, 고정 SHA one-shot script, package/dependency hashes, candidate GUI 및 실행 scope 검토. 미확정 요구, 필수 RED, 누락 원본이 있으면 HOLD.
- 완료: release candidate SHA 및 증거 ledger 동결, 관련 CI 완료, 기존 승인 기준 충족. 새 필수 3-cold/stress 연구를 추가하지 않는다. G03/G04 결과를 동일한 이유로 반복하지 않는다. 브랜치 보호/required checks 자체는 변경하지 않는다.

## 8. ARCH-G06 — Owner WSL2 최종 인수
CI PASS와 Owner 실제 인수는 별개. Windows WSL2 Ubuntu 24.04, ROS 2 Jazzy/Gazebo Harmonic, GUI 기본, 기존 승인된 C 환경 및 immutable SHA one-shot으로 사용자 로컬에서 진행한다. G05 L2 전 인수 실행 명령 배포 금지.
- 기존 로컬 OFF/ON 이력은 보존하되 최신 후보/호스트/실행 설정/모드와 동등하고 상위 인수 계약이 허용하는 경우에만 계승한다. 신규 후보의 변경된 경계는 실제 OFF→synthetic ON 순서의 해당 검수, private ON은 별도 모델 권리/가중치/해시 admission 및 실제 수동 승인·물리·B QA·종료 증거를 확인한다. 필요한 Owner 실제 세션과 사용자 시각 검수는 생략하지 않는다.
- synthetic/double은 private/model performance 인정 불가. 실제 사용자 PC raw archive/필수 증거 미확보 또는 승인 미확정은 HOLD. 사유 기반으로 영향 범위만 재실행. 새 OS 시간/그래픽 정책 변경은 별도 승인.
- 완료: 원 계약의 실제 L3 및 사용자 명시 승인, private 권리 및 실제 scope 준수, clean exit/strict B/원본 해시/설치 provenance. 사용자 승인 이전 PR #72/#66 draft 및 main HOLD.

## 9. 개발-디버깅-검수 규칙
각 작업 전 원장과 remote HEAD/실행 중 run 확인 → 변경 영향표 → 최소 필요 검수 → 최초 원인과 증거 분석 → 필요한 수정 → 해당 gate 검수 → WHAT/WHY/HOW/TEST/RESULT/LIMITATION 교육용 보고서와 commit. 동일 가설로 전체 미션 반복 금지. 환경 apt/network/cancelled와 제품 실패 구분. 성공 원 SHA 및 artifact를 보존하며 문서만 달라진 HEAD는 기능 PIN과 별도 기록한다. 상태 판정은 실제 CI/job/artifact 결과 이후에만 갱신한다.

## 10. G06-PERF 성능 회귀 보완 (2026-12-01 Owner 승인)
기존 v2 기능·안전 및 인수 계약 유지. 현재 Owner OFF RED(6841b481..., run 20261201T004411Z-4415)에서 성능 저하가 관측되어 [G06-PERF 개발 명세](SMARTDISH_G06_PERF_DEVELOPMENT_SPEC_KO.md) 및 [관측 프로파일·성능 계약](SMARTDISH_OBSERVATION_PERFORMANCE_CONTRACT_KO.md) 적용. G06-PERF-01~08 순서로 기능 보존형 최적화 후 G06 재개. Impact v3를 적용하고 기존 G00~G05 성과는 변경 영향으로 계승. 기존 safety authority/strict B/Owner 승인/branch protection 불변. Legacy 소스 롤백 및 무조건 재실행 금지. 현재 OFF FAIL, synthetic/private ON HOLD. 문서 승인은 구현 PASS 아님.
