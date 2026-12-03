# SmartDish QW — P4-04 Native Ingress 제품 개발·연속 자동화 통합 인계문서

작성 기준: 2026-12-04 KST. 대상: SmartDish_E_INTEGRATION_S8_12 및 후속 E 제품 담당, Copilot 자동화 담당, 독립 QA 담당.
문서 성격: 사용자 지시를 반영한 실행 인계 및 통합 개발 계획. 이 문서 커밋 자체는 코드 구현, 실행 Claim 발급, 자동화 활성화, 신규 Copilot 수정 권한 부여, 제품 인수 또는 병합 승인이 아니다. 아래 PA 단위와 신규 scope 명칭은 본 인계에서 정의하는 개발 계획이며 기존 구현 또는 PASS 판정이 아니다.

## 1. 최종 목표와 개발 원칙

자동화 개발과 제품 개발을 별개의 선후행 과제로 두지 않는다. 현재 P4-04 Native Ingress 실제 장애 분석부터 결합한다. 제품 개발에 필요한 실험과 구현, 검수, 독립 QA, 보고서 및 다음 작업 연결을 수행하면서 기존 자동화 MVP의 미완료 운영 경로를 실증한다.

최우선 제품 목적은 RTF80에 기여할 수 있는 Native 수신 경로의 실제 적용 가치와 완전성을 검증하는 것이다. 기존 Python 안전 평가 및 Guard를 권위 경로로 유지한다. 자동화 성공 횟수를 채우기 위해 실험을 새로 만들거나 장애를 인위적으로 삽입하지 않는다. 제품 결과가 PARK이면 후보를 보존하고 다음 승인된 병목으로 넘어가며, 해당 실제 개발에서 자동화 검수를 이어간다.

제품 목적과 자동화 목적은 하나의 실행 사이클 안에서 별도 판정한다. 제품 PASS가 자동화 PASS를 뜻하지 않으며, 자동화 PASS도 제품 PASS를 뜻하지 않는다. U09 인수는 기존 U07/U08 실제 증거가 충족된 뒤 준비하되, 그때까지 P4 제품 개발 자체를 막지 않는다.

## 2. 실제 재개 기준과 소유권

| 항목 | 문서 작성 시 확인한 실제 상태 |
|---|---|
| 저장소 | silverbjin/samsung_AXI |
| 제품 브랜치 / PR | feat/smartdish-rtf-qw-recovery / [#94](https://github.com/silverbjin/samsung_AXI/pull/94) Draft |
| 제품 HEAD | ea77157130423fc9a9cf8d671e6001f35a826890 |
| 자동화 브랜치 / PR | feat/smartdish-qw-copilot-continuation / [#95](https://github.com/silverbjin/samsung_AXI/pull/95) Draft |
| 자동화 HEAD (본 문서 커밋 전) | f8c4ae8c22ed9af0a572116bd2e6eae38d36666e |
| 두 브랜치 공통 조상 | 891af6087fbd2d649c9bf3ee93470892cae380ab |
| 자동화 비교 | 제품 대비 ahead 46 / behind 10, 두 조상 대비 수정 경로 직접 중복 0 (읽기 전용 GitHub 비교, 최종 병합 검수 아님) |
| 제품 next.task | P4_SINGLE_FACTOR_OPTIMIZATION |
| 제품 next.status | P4_04_NATIVE_INGRESS_CONTRACT_HOLD_PACED_DDS_INCOMPLETE |
| 제품 next.claim / next.job | null / null (기록 시점 원장 관측값, 호스트 실시간 잠금 보장 아님) |
| P4 owner authorization | OWNER_APPROVED_P3_FREEZE_P4_TRANSITION_20261203 |
| 자동화 next | U04 / WAIT_P4_EXISTING_PRODUCT_CLAIM_TERMINAL_JOIN (이전 MPPI 상태, 최신 제품과 불일치) |
| 자동화 activation | false |
| U07 실제 신규 Copilot Repair / U08 연속 운영 | 0 / 0 of 3 |
| P3 / 제품 / 사용자 인수 | HOLD_INCOMPLETE / false / HOLD |

최초 작업은 위 값을 하드코딩하여 실행하는 것이 아니라 양쪽 최신 HEAD, 원장 및 실제 CI·Local Job, 미JOIN terminal, 현재 호스트/lock을 다시 확인하는 것이다. 새로운 작업이 이미 시작되었다면 결과 회수부터 수행한다. 제품 HEAD를 임의로 이 문서 작성 시점으로 되돌리지 않는다.

제품 원장: [QW_STAGE_STATE.json](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_STAGE_STATE.json). E 제품 담당만 제품 실험 목표, baseline, 승격 기준 및 다음 작업을 결정하고 제품 운영 원장 쓰기 권한을 보유한다. 자동화 원장: [PLAN_STATE.json](https://github.com/silverbjin/samsung_AXI/blob/f8c4ae8c22ed9af0a572116bd2e6eae38d36666e/docs/plans/qw_copilot_continuation/PLAN_STATE.json). 자동화 담당은 event, dispatcher, repair, ACK 및 자동화 운영 증거를 관리한다. 독립 QA는 별도 고정 Reviewer PIN 및 변경되지 않은 신뢰 테스트를 사용하며 후보 개발자가 자신의 결과를 임의 승격하지 않는다. 한 대화창에서 두 개발을 결합 수행하더라도 이 권한 경계를 유지한다.

제품 작업 브랜치에 제품 소스/QA/제품 원장을, 자동화 브랜치에 자동화 연결 및 PLAN을 보존한다. 하나의 제품 단계 ID 및 실행 계약 digest를 공유한다. 공통 단계는 원장 간 참조로 연결하고 서로의 원장을 덮어쓰지 않는다. 최신 제품을 자동화 브랜치에 동기화할 때 merge-base 및 변경 파일 감사, 정확한 parent/HEAD CAS, non-force update를 적용한다. 자동화 PR95 → 제품 QW와 이후 main 병합은 별도 사용자 승인이다. 본 문서는 자동화 브랜치에만 문서로 커밋한다. 자동화의 실제 제품 연동에 필요한 제한된 인터페이스와 권한을 확인하고, 미병합 소스가 이미 제품에 배포된 것으로 가정하지 않는다.

## 3. 필수 원본과 재사용 성과

### 고정 문서 및 원장
- [P4 Native Ingress 인터페이스 검수](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_TO_RETURN_P4_NATIVE_INGRESS_CONTRACT_EDU_KO.md)
- [P4 Native Ingress 비용 비교](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_TO_RETURN_P4_NATIVE_INGRESS_COST_CONTRAST_EDU_KO.md)
- [P4 Safety Hotpath 함수 비용](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_TO_RETURN_P4_SAFETY_HOTPATH_FUNCTION_COST_EDU_KO.md)
- [P4 Owner Persistent Executor](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_TO_RETURN_P4_OWNER_PERSISTENT_EXECUTOR_EDU_KO.md)
- [P4 GUI viewport](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_TO_RETURN_P4_GUI_VIEWPORT_COST_SCREEN_EDU_KO.md)
- [MPPI 반복 검수 HOLD](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_TO_RETURN_P4_MPPI_REPLICATION_HOLD_NEXT_FACTOR_EDU_KO.md)
- [P3 BAAB 최종 진단](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/QW_TO_RETURN_P3_BAAB_FINAL_COMPARISON_EDU_KO.md)
- [실험 목표 중심 오류 대응 지침](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/plans/QW_EXPERIMENT_GOAL_FIRST_ERROR_RESPONSE_KO.md)
- [기존 자동화 MVP 개발 명세](https://github.com/silverbjin/samsung_AXI/blob/f8c4ae8c22ed9af0a572116bd2e6eae38d36666e/docs/plans/qw_copilot_continuation/QW_COPILOT_CONTINUATION_DEVELOPMENT_SPEC_KO.md)

위 링크는 인계 작성 시 읽은 원장과 보고서의 기준 PIN이다. 실제 개발 시 최신 원장과 관련 문서를 우선하며 변경 영향만 재검수한다. S8_12 대화창의 종합 보고서 전문을 별도 파일로 확보한 것은 아니므로 이 인계는 실제 GitHub 세부 보고서 및 원장에 근거한다.

### 원본 및 현재 기술 증거
- B1 기준 Runtime/Reviewer: 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6, run 20261203T065106Z-300006. 실제 Local 원본 archive와 native spool은 Owner PC에 보존.
- native spool SHA256: 7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063. 479327 records. 기존 선택 범위 126458..130554에서 관련 4096 CDR, 36 subscriptions, ROS_DOMAIN_ID=231 LOCALHOST, 동일 SensorDataQoS.
- 기존 one-outstanding 비교: A receiver+consumer main CPU 1.682029s → B 0.623438s, 62.935% 감소. Wall 1.735961 → 0.860040s, 50.457% 감소. 네 Arm의 ordered CDR/state digest 동일. 중간 harness 장애 후 복구한 ABBA이며 uninterrupted가 아니다. 실제 제품 전체 CPU/RTF의 개선을 뜻하지 않는다.
- Paced 검수: 동일 원본 수신 간격 4.613795089s, A 4096/4096, B native callback/committed 3993/3993. 기대 4096 대비 103건(2.51465%) 부족, child wait timeout, QoS events 0. B의 publisher 실제 sent count, consumer 부분 hash/timing 미보존. DDS/RMW loss, scheduling, bridge, publisher 중 원인 미확정. committed는 socket write이지 consumer ACK가 아니다.
- 기존 14 parser negative tests PASS, duplicate/epoch 검수 PASS, IPC_BACKPRESSURE 및 IPC_DISCONNECTED의 실제 fixture fault 확인. 이는 제품 FaultLatch/STOP 실증이 아니다. full Pose/TF/CM/lifecycle/registration/heartbeat/snapshot 및 실제 QoS error event parity 미검수.
- [실제 Native contract result](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/result.json), [A paced receipt](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/A_paced/receipt.json), [실패 B native.json](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/B_paced/native.json), [B 로그](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/B_paced/native.log), [fixture Python](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/contract_screen.py), [초기 fixture](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/contract_screen_first.py), [C++ fixture](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/native_ingress.cpp), [CMakeLists](https://github.com/silverbjin/samsung_AXI/blob/ea77157130423fc9a9cf8d671e6001f35a826890/docs/reports/smartdish/e/performance/evidence/p4_native_contract/CMakeLists.txt).
- 위 기존 실패 및 성공 증거는 불변. 새 실험 코드/출력은 새로운 승인 경로와 run으로 작성하며 원본 evidence 폴더의 역사적 소스/영수증을 덮어쓰지 않는다.

### 보존할 후보
P4-01 Contact adapter는 절대 CPU 절감 0.233944s로 미승격. P4-02 MPPI batch1500은 단일 유효 비교 및 반복 물리 HOLD로 PARK, 추가 자동 재검수 금지. P4-03 ECM TSV는 wall 절감 0.258091s로 PARK. Owner Persistent Executor는 spin CPU 1.732% 및 공유 node ownership 위험으로 PARK. GUI viewport는 GUI CPU 7.02% 절감이나 제품 RTF 증거 없음, PARK. 위 후보를 Native Ingress 기준선에 무단 합산하지 않는다. 기존 QW04/05 등 개발 자산 재개발 금지.

## 4. TO-BE: 하나의 개발 사이클, 두 개의 판정

```mermaid
flowchart TD
  A[최신 제품 원장과 승인된 PA 실행 계약] --> B[공통 Orchestrator: fresh HEAD CAS 및 exclusive claim]
  B --> C[필요한 Native CI]
  C --> D[승인 SentinelX 무주행 원본 CDR 진단]
  D --> E[Terminal spool 및 독립 QA]
  E --> F{실제 결과와 목표 기여}
  F -->|원인 확정 및 최소 수정 필요| G[결정론적 수정 또는 승인 Copilot 후보]
  G --> C
  F -->|PASS 또는 PARK| H[Reconciler: MD와 원장 커밋]
  F -->|안전 권한 증거 차단| I[범위 한정 HOLD]
  I --> H
  H --> J[제품 판정과 자동화 판정 분리 기록]
  J --> K[다음 승인 개발 또는 최종 검수]
  K --> A
```

순수 상태 결정과 실제 dispatch 권한을 분리한다. 제품 task의 정상 경로에는 AI가 필요하지 않다. 기존 터미널과 신뢰 증거를 검증한 뒤에만 다음 실행 요청을 만들고, 기존 제품 owner/launcher가 허용한 경로에서 exclusive claim 및 lock을 실제 획득해야 한다. 실행 가능한 지속 경로가 없다면 임의 우회하지 말고 미검수로 기록한다. 실제 자동화 개발이 차단되어도 제품 진단/결정론적 개발 자체가 승인 범위 안에서 가능하면 진행한다. 직접 호출은 직접 호출로 기록하고 U08에 산입하지 않는다.

## 5. 통합 개발 단위 (PA00~PA06)

이 단위는 기존 P4 및 U00~U09를 대체하지 않는다. PA 단위별 제품 목적과 자동화 검수를 한 번의 실제 작업에 결합한다.

| 단위 | 제품 개발 및 결과 | 함께 검증할 자동화 | 다음 조건 |
|---|---|---|---|
| PA00 | 최신 P4·MPPI terminal JOIN 상태 확인 및 기존 후보 동결 | U04/U06 stale claim 해제, 최신 동기화 | 정확한 현재 next 및 실행 소유권 |
| PA01 | P4-04 무주행 진단 계약 확정, 기존 fixture에 필요한 최소 계측 준비 | 기존 Dispatcher·Spool·Relay 연결 | 실제 승인된 실행 계약/lock/receiver |
| PA02 | Publisher→DDS→Native→IPC→Consumer 부족 경계 진단 | 실제 Local terminal→독립 원본 QA→MD/원장→NEXT | attributable first fault 또는 PARK |
| PA03 | 원인 확정된 최소 수정 및 독립 시험 | U05/U07 실제 승인 Repair가 필요한 경우만 | 신뢰 테스트/고정 PIN/격리 출고 |
| PA04 | 필요한 최소 B 재검수, Native 계약 및 효과 판정 | CI→Local→QA→Reconciler→다음 worker | 완전성 및 기존 안전 계약, 비용 근거 |
| PA05 | 효과 입증 시 제품 후보 승격 검토 및 실제 matched QA, 아니면 PARK 후 다음 승인 병목 | U04/U06/U08 실제 후속 운영 | 제품 실험 목표와 개별 안전/증거 gate |
| PA06 | P4 통합 비교 준비와 실제 연속 운영 증거 정리 | U07/U08 완료 시 U09 통합/롤백 감사 | 사용자 최종 승인 준비 또는 범위 한정 HOLD |

PA00~PA04는 다음 세부 절의 정책에 따른다. PA05/PA06의 제품 motion은 별도의 정확한 Runtime release 및 기존 제품 검수 권한과 안전 계약을 확인해야 한다. 무주행 진단 승인만으로 실제 주행을 시작하지 않는다.

### PA00 — 최신 원장 및 기존 MPPI 결과 인계

1. 양쪽 HEAD와 실제 제품 원장, 자동화 원장 및 기존 CI/Local terminal 확인. 이전 자동화 next가 기다리는 MPPI 300012와 이후 300013의 상태를 실제 제품 원장, terminal_join 및 reviewer/비교/실패 증거로 검증한다. 이전 성공과 실패를 보존하며 실험을 반복하지 않는다.
2. 제품 latest next의 claim/job 및 mppi_release.active_claim, 다른 실행, 호스트 lock/idle 확인. 현재 원장은 P4-04, claim/job null이다. 실제 검증 후에만 obsolete automation WAIT 상태를 종결한다. stale ACK가 이전 MPPI나 P3 상태를 복원하지 않게 한다.
3. 최신 제품 변경을 자동화 브랜치에 안전하게 동기화. 정확한 파일/모드 및 보호 파일 비교. 본 문서 커밋 이전 비교는 behind10, 직접 수정 경로 중복0이었으나 재개 시 다시 확인한다. 제품/자동화 원장 혼합·과거 값 덮어쓰기 금지.
4. 현재 목표를 기준으로 승인된 다음 실행 계약을 등록할 최소 코드 변경만 결정. U04가 과거 MPPI factor를 하드코딩하고, U05 기존 P3_REVIEWER_SCHEMA_ONLY 및 sticky P3 freeze에 의존하는 사실을 보존하고 별도 P4 no-motion 범위를 검증한다. global freeze 해제나 Registry 무조건 활성화 금지.

### PA01 — P4 작업 계약 기반 최소 Dispatcher 연결

기존 자산을 재사용한다. Level5, scripts/smartdish_qw_product_admission.py, smartdish_qw_local_dispatch.py, smartdish_qw_local_relay.py, smartdish_qw_local_spool.py, smartdish_qw_local_receipt.py, smartdish_qw_local_recover.py, smartdish_qw_copilot_reconcile.py, smartdish_qw_ci_collect.py, smartdish_qw_terminal.py, 기존 승인 SentinelX Launcher 및 smartdish-qw-terminal-relay.yml. 신규 상주 서비스, inbound port, PAT, 권한 확대 또는 도구 우회 금지.

실행 계약에 stage_id, scope_id, task/factor, baseline/runtime/reviewer/controller/product HEAD, original evidence digest, 승인된 runner path/argv digest, host/domain, no-motion, source/target allowlist, trusted test PIN, required terminal+QA schema, retry budget, predecessor event, next decision, 실제 claim_id 및 run_id/job_id를 결합한다. 아직 실행 전 식별자는 null 또는 발급 예정으로 명시하고 가짜 값을 만들지 않는다. 제품 owner가 실제 승인한 claim·launcher와 exact HEAD CAS, 기존 delegated-d.lock 또는 해당 격리 작업에 적용되는 승인 잠금 계약을 확인한다. 현재 old P4 gate는 read-only이며 dispatch/motion 권한이 없다는 점을 유지한다.

기존 Terminal envelope v1과 canonical event_id/digest를 유지한다. 같은 event_id+digest는 DUPLICATE_NOOP, 충돌은 HOLD. Local raw spool과 receipt가 실제 독립 증거로 검증되기 전 ACK나 다음 작업을 출고하지 않는다. timeout/crash에도 실제 부분 자료, 종료·cleanup 상태를 원자적으로 남긴다. ACK는 raw QA나 제품 PASS와 동의어가 아니다.

### PA02 — 첫 실제 작업: paced DDS 부족 경계 진단

제품 원장의 next_action을 그대로 계승한다. A 및 실패 B의 원본과 기존 14 negative 검사 결과를 보존한다. 동일 실제 CDR 선택·pacing·36 topics·SensorDataQoS·domain 격리·동일 콜백 상태 계약을 유지한다. 제품 motion, Nav2 goal, Gazebo 전체 재실험, full port, queue/QoS 완화 금지. 첫 단계는 기존 원본/로그로 확인 가능한 부분을 읽기 전용으로 분석하고, 필요한 최소 계측 추가만 수행한다.

각 topic 및 source record에 대해 다음 경계를 별도로 기록한다. Publisher의 publish API 반환 건수를 실제 DDS 전달 보장으로 해석하지 않는다.
- source expected seq/count/CDR SHA256 및 원래 pacing 시간.
- publisher 실제 시도/반환/예외 건수·per-topic 순서·monotonic 발행 시각.
- native callback 수신 건수·per-topic 순서 및 CDR digest·monotonic receipt 시각.
- IPC frame write 시도/완료/실패, committed per-topic hash, bridge age, backpressure/disconnect.
- Python consumer 검증/accepted/거부·부분 처리 hash·monotonic 시각, 기존 normalized state digest.
- 실제 QoS events, child exit, timeout 지점, 최초 부족/불일치 경계, cleanup, postrun idle.

실행 오류 시에도 receipt를 저장한다. B의 새 실험은 계측 근거를 갖춘 승인된 제한 진단으로만 수행하며, 동일 실패를 근거 없이 반복하지 않는다. 실제 발행과 수신을 구분할 수 있도록 동일 토픽의 순서·내용 매핑을 검증한다. 기존 CDR에 publisher seq가 내장되어 있다고 가정하거나 CDR payload를 바꾸어 동등성 검수를 오염시키지 않는다. 중복 동일 payload는 per-topic 순서/발행 로그를 포함해 독립적으로 대조하고 구분 불가 시 UNKNOWN으로 남긴다. 진단 계측 자체의 오버헤드도 분리하고 성능 결과로 혼동하지 않는다.

결과는 expected/sent/native/committed/accepted count 및 per-topic digest, 최초 차이, 실제 fault, 측정 한계, archive/receipt SHA256으로 독립 QA한다. 어느 경계까지 확인되었는지와 원인이 확정되지 않은 부분을 구분한다. DDS QoS event 0, native callback seq 또는 socket write만으로 DDS 무손실 및 소비 완료를 주장하지 않는다. 첫 실제 cycle의 종료 이벤트→QA→report/ledger→NEXT를 기존 승인된 경로로 연결한다. 실제 주체를 기록한다.

### PA03 — 결정론적 수정 또는 실제 승인 Copilot Repair

기존 U05의 gate/reserve/model/validate/publish/remote-test 및 독립 candidate test/Writer를 재사용한다. 현 등록 P3_REVIEWER_SCHEMA_ONLY는 P4 DDS 부족과 불일치한다. 새로운 제안 scope P4_NATIVE_INGRESS_DIAGNOSTIC_ONLY는 실제 첫 장애 경계, source/target SHA, exact path/AST 또는 diff 계약, 독립 trusted tests, 제품/자동화 HEAD, 승인자 및 retry 근거를 확정한 뒤 등록한다. 이 문서는 새 Copilot scope 실행을 포괄 승인하지 않는다. 최초 수정은 원인이 확인된 진단 fixture 또는 별도 격리 수신 후보로 한정한다. 보호 파일, 안전 평가, 테스트/validator, 제품 런타임, 원본 증거, 권한/Workflow를 AI가 직접 수정하지 못하게 한다.

기존 worker는 CI-only reviewer schema path에 한정되어 있다. 실제 Local 실패라면 기존 CI-only gate를 위조/우회하지 말고 검증된 Local terminal/first fault/원본 digest의 별도 최소 입장 계약 및 독립 검수를 구현한다. 정상 계측 추가 또는 명확한 결정론적 수정에는 AI 호출 0. 실제 Copilot이 필요하고 독립 수정 권한이 확인된 경우에만 최초 1회, 변경 근거가 있는 재시도 최대 1회. 기존 first-slot-only 제한을 실제 근거 없이 해제하지 않는다. CLI 1.0.117, 240초, 30 AI Credits soft cap, Additional Usage $0, Free만 사용. soft cap은 과금 상한이 아니다. 기존 owner cost attestation 유효 범위 유지, 독립 billing telemetry 미검증 명시. 기존 GITHUB_TOKEN/job별 권한 사용, paid API/fallback 금지.

후보는 별도 read-only model, trusted validator, isolated writer, exact parent/HEAD CAS, 격리 ref, 독립 테스트 및 해당 Qualification을 통과한다. AI output/log는 비신뢰 데이터다. 실제 장애가 없어지지 않거나 원인/수정 범위가 확정되지 않으면 PARK/HOLD하며 Copilot 성공 횟수를 만들지 않는다.

### PA04 — 동일 조건 계약 검수 및 다음 작업

PA02에서 확인한 부족 경계에 최소 수정이 타당한 경우 한 차례 제한 B qualification을 수행한다. A/B 비교의 source/fixture/계측/pacing/환경 동등성 및 변경 영향이 성립할 때만 기존 A를 재사용한다. 동등성이 깨지면 필요한 최소 기준 재계측만 정당화하며 임의로 이전 receipt와 합치지 않는다. 예상 4096 → 실제 sent/native/committed/accepted 4096, 36 topic별 순서/내용/hash 및 normalized state parity를 독립 확인한다. 중복/누락/잘못된 freshness 갱신, silent resume 금지. 기존 14 negative/duplicate epoch/backpressure/disconnect 검수의 변경 영향만 재검수하고, 미검수 Pose/TF/CM/lifecycle/registration/heartbeat/snapshot/error event 및 FaultLatch 전달은 제품 승격에 필요한 만큼 검증한다.

Paced fixture completeness PASS는 제품 motion이나 제품 안전 PASS가 아니다. 기존 one-outstanding 성능 효과를 paced 결과와 혼합하지 않는다. 동일 비용 범위의 CPU/wall 및 반복 편차를 실제 비교하고, >=3%p critical-path RTF 개선 가능성은 근거 있는 선별 gate이지 실측 RTF가 아니다. 전체 RTF80 달성의 보증이나 CPU 비율의 직접 환산 금지. 가치 미입증 또는 신뢰성 개선 불가이면 PARK. 안전/권한/증거 차단이면 해당 범위 HOLD. 그 다음 승인된 병목으로 진행한다. PA04만으로 정식 P3 BAAB 또는 제품 인수를 승격하지 않는다.

## 6. 실제 자동화 검수 및 운영 기록

다음 예시는 실제 개발에 따른 조건부 cycle이지 실행 성공을 보장하는 계획이 아니다.

| Cycle | 실제 제품 작업 | 자동화 관측 |
|---|---|---|
| 1 | PA02 실제 무주행 장애 경계 진단 | Local terminal→독립 QA→atomic report/ledger→실제 next worker |
| 2 | PA03 실제 귀속된 장애 수정 및 CI | 실제 승인 Repair가 필요한 경우 U05/U07, 아니면 결정론적 수정으로 기록 |
| 3 | PA04 또는 다음 승인 후보의 실제 CI 및 Local 검수 | CI terminal→Local→독립 QA→ACK→report→NEXT |

계획된 cycle과 실제 적격 cycle을 구분한다. 대화 중 직접 도구 호출, 수동 실행, 예약 Task, 독립 event-driven 실행, inert transport, historical replay, 실제 제품 Local을 각각 구분한다. PA02 격리 fixture는 실제 Local diagnostic이지만 기존 L3의 실제 제품 Local terminal/독립 QA 조건으로 자동 승격하지 않는다. 필요한 실제 제품 실행은 PA05 또는 이후 승인 개발의 결과로 확보한다. 제품 목적상 필요하지 않으면 추가 주행하지 않고 U08 HOLD를 보존한다. 실제 신규 AI Repair가 필요 없다면 0회가 정상 운영이지만 U07/U08 인수는 미완료다.

실제 독립 실행 경로: existing approved dispatcher/launcher/CI relay가 실제 이벤트를 소비하고 다음 worker를 시작할 수 있는지 검증한다. 별도 도구 호출이나 대화 재개만 가능하다면 그 한계를 기록한다. 예약 Task 활성 여부를 L3 증거로 사용하지 않는다. 실제 등록 workflow 또는 승인 실행 경로 없이 대화 종료 후의 작업을 약속하지 않는다. 네트워크/권한 장애로 특정 경로가 막히면 승인된 다른 작업을 진행하고 차단 범위를 기록한다.

기존 MVP 정량 목표: 3연속 실제 cycle, 실제 Copilot Repair >=1, 실제 제품 Local terminal 및 독립 QA >=1, 정상 eligible worker 시작 <=60s, CI terminal 감지 <=30s, Local terminal 감지 <=5s, 이벤트 유실 복구 <=60s, report+ledger commit 100%, duplicate event/model0, concurrent Local<=1, unauthorized writes/paid fallback0. 수치가 실제 결과가 아니라 기존 목표임을 명시한다.

각 cycle마다 terminal_time, detected_at, eligible_at, worker_started_at, QA_start/end, ACK, report_commit, next_worker_start, actor/origin, claim/run/job IDs, source/reviewer SHA, artifact/receipt SHA, prior_event_id, queue/network/cost 상태 및 사용자 개입을 기록한다. 실제 값이 없으면 NOT_CAPTURED로 보존한다. 동일 event replay/no-op은 새 cycle이 아니다. 원본 변경이나 stale HEAD 사용은 금지한다. 실제 종료→다음 start와 eligible→start를 구분한다.

## 7. 보호 정책 및 종료 조건

정식 P3 BAAB HOLD_INCOMPLETE(3 strict JOIN, 2 B2 failed attempts) 유지. B2 추가 자동 재검수, 부분 receipt 결합, 비교 예외 확장 금지. MPPI 1500 PARK 및 기존 후보 동결 유지. 640×480, 전체 제품 센서, GUI 기본, AI OFF 진단, RTF80, 안전·STOP·UUID·물리 증거·독립 QA, exact PIN, 단일 Claim/실행·lock을 유지한다. WSL2 시간 예외는 기존 승인 범위만. 진단 종료 RED와 제품 정상 종료를 구분하며 ECM shutdown 추가 개발은 동결한다. 원본 archive와 비밀은 Local 보존. AI ON/private 모델, 새 권한, paid API, 자동 main/PR95 병합, 안전 완화는 별도 승인 없이는 금지.

작업이 실제 차단되면 필요한 최소 승인 또는 환경 조치만 요청한다. 사용자 개입이 필요할 때에는 GitHub 관리 원샷 고정 SHA 및 무결성 검증 명령을 제공한다. 기존 승인 범위 내 작업은 실제 디버깅–검수 사이클로 계속하며 새 인프라 개발 때문에 제품 개발을 지연시키지 않는다.

종료 산출물:
- PA 단위별 제품 코드/diagnostic source 및 교육용 MD, 독립 QA receipt, 원본 해시, 실제 제품 원장 갱신(제품 owner).
- PA 단위별 자동화 연결 코드 및 교육용 MD, event/claim/ACK/next worker 증거와 PLAN(자동화 owner).
- 기존 U07/U08 실제 조건 충족 후 QW_COPILOT_U07_ROUNDTRIP_EDU_KO.md, QW_COPILOT_U08_MVP_ACCEPTANCE_EDU_KO.md 및 U09 merge readiness/rollback report. 충족 전에도 범위 한정 보고서를 남길 수 있으나 PASS 금지.
- 최신 제품 및 자동화 HEAD, 보호 파일 diff, 실제 CI/Local 증거 및 정확한 재개 지점. U09 승인 전 Draft 유지 및 main 별도 승인.

## 8. 재개 회신 계약

각 의미 있는 개발 단위 종료 시 아래 내용을 실제 값으로 회신하고 원장에 기록한다. 성공 여부와 무관하게 다음 승인 작업을 결정한다.

```text
PRODUCT_HEAD / AUTOMATION_HEAD
PA_UNIT / PRODUCT_TASK / PRODUCT_NEXT / AUTOMATION_NEXT
P3_FORMAL_BAAB=HOLD_INCOMPLETE
CLAIM_ID / RUN_ID / JOB_ID / SOURCE_SHA / REVIEWER_SHA
FIRST_FAULT / FAULT_BOUNDARY / ATTRIBUTION_CONFIDENCE
EXPECTED / PUBLISHED / CALLBACK / COMMITTED / CONSUMER_ACCEPTED
EVIDENCE_PATHS / ARCHIVE_SHA256 / RECEIPT_SHA256
PRODUCT_DECISION / AUTOMATION_DECISION / EXECUTION_ORIGIN
ACTUAL_EVENT_DRIVEN_CYCLES / ACTUAL_AI_REPAIRS / ACTUAL_PRODUCT_LOCAL_QA
DUPLICATE_COUNT / USER_INTERVENTION / COST_STATUS
REPORT_PATHS / COMMITS / NEXT_ELIGIBLE_WORK / BLOCKERS
PRODUCT_ACCEPTANCE=FALSE (별도 최종 인수 전)
OWNER_ACCEPTANCE=HOLD (별도 최종 인수 전)
```

정확한 최초 재개 지점: PA00 최신 상태 감사 및 MPPI stale WAIT 정리 → PA01 최소 실행 계약 → PA02 P4-04 실제 paced DDS 부족 경계 진단. 이후 제품과 자동화의 승인된 다음 작업을 하나의 실제 개발 흐름에서 수행한다. 이미 완료된 항목이 있으면 최신 실제 증거를 사용하고 반복하지 않는다. 이 문서가 작성되었다는 이유로 자동화 기능이 완성되었거나 실제 작업이 실행되었다고 주장하지 않는다.
