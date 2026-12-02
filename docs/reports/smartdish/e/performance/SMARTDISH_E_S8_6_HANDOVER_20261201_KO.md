# SmartDish E — S8_6 개발 인계 및 재개 지침

- 작성일: 2026-12-01 KST
- 이전 대화: SmartDish_E_INTEGRATION_S8_6
- 목적: 기존 성과를 보존하고 다음 사용자 지시에서 정확한 지점부터 재개한다.
- 이번 작업 범위: 인계 문서만 커밋. 구현, workflow 수정/수동 dispatch, Owner 실행, 병합은 하지 않는다.
- 판정 기준: 이전 대화보다 최신 원격 GitHub 소스/원장/증거 우선. 원장에 기록된 과거 FAIL은 삭제하지 않는다.

## 1. 원격 브랜치 및 기준 PIN

| 역할 | 브랜치 | 인계 직전 원격 HEAD | PR |
|---|---|---|---|
| PERF 개발 | feat/smartdish-e-observation-performance | 868b19bc8a74a069c4eba31ffcb67d00b5e0cfe0 | [#73](https://github.com/silverbjin/samsung_AXI/pull/73) |
| 아키텍처 | feat/smartdish-e-architecture-refactor | e171058db9f754c659d026c075f29b93eb436b58 | [#72](https://github.com/silverbjin/samsung_AXI/pull/72) |
| E 제품 통합 | integration/smartdish-product-recovery | ce5c5b2b9cd7f17a8bb5601bce4a531c829b0b8b | [#66](https://github.com/silverbjin/samsung_AXI/pull/66) |
| main | main (PR #66 base) | 1d7bbf244143aeb8a9b6c71f9c2605d53ac38b4b | — |
| Copilot 격리 후보 | ci/perf-agent-46590370745 | 9a2840b117b22d234af79df8d352caa8ef945afd | 후보 보존 |

PR 73/72/66 모두 open draft, 미병합 상태를 조회했다. PERF 공통 Seed는 e171058db9f754c659d026c075f29b93eb436b58. 보고서 커밋 HEAD와 실제 검수 기능 PIN을 혼동하지 않는다. 이 문서 자체 커밋 SHA는 GitHub history에서 확인하며, 이후 재개 시 최신 remote HEAD와 상태 원장을 다시 읽는다. main/부모 브랜치 임의 수정·병합 금지.

## 2. 반드시 읽을 원격 문서와 코드

- [PERF 원장](G06_PERF_LEDGER_KO.md) — 과거 RED 및 개선 사이클 전체
- [Copilot 연결 교육 보고서](G06_PERF_AUTO_CONNECTION_EDU_KO.md)
- [PERF 자동화 영속 상태](PERF_AUTO_STATE.json) — 현재 cursor의 기준
- [Copilot 자동화 명세](../../../../plans/product_recovery/architecture/SMARTDISH_PERF_COPILOT_AUTOMATION_KO.md)
- [Remote QA 명세](../../../../plans/product_recovery/architecture/SMARTDISH_REMOTE_QA_SPEC_KO.md)
- [Owner 성능 baseline](PERFORMANCE_BASELINE_OWNER_20261201_KO.md), [Owner 계측 보고서](G06_PERF_02_OWNER_BASELINE_EDU_KO.md)
- [격리 후보 교육 보고서](AUTO_PERF05_46590370745_EDU_KO.md)
- [기존 E 개발 상태](../E_AUTONOMOUS_DEVELOPMENT_STATE.json) — 11/30 이력 보존용; 최신 PERF cursor를 대체하지 않는다.
- 저장소 루트 scripts/smartdish_e_perf_profile.py, scripts/smartdish_e_perf_auto_gate.py, scripts/smartdish_ci_agent_patch.py, scripts/smartdish_e_perf_recover_response.py
- tests/test_smartdish_e_perf_auto_gate.py, tests/test_smartdish_ci_agent_patch.py 및 해당 profile 계약 테스트 (원격 tree에서 정확 경로 확인)
- .github/workflows/smartdish-perf-agent-cycle.yml, smartdish-perf-agent-task.yml, smartdish-perf-agent-recover.yml, smartdish-perf-candidate-test.yml, smartdish-perf-candidate-publish.yml, smartdish-perf-auto-state-l0.yml
- docs/plans/product_recovery/architecture/ 아래 승인된 PERF 로드맵/impact/ADR 및 공통 안전 계약을 먼저 확인한다.

## 3. 제품 및 성능 개발 인계 상태

| 단계 | 판정과 경계 |
|---|---|
| PERF-01 | PASS (읽기 전용 감사 범위) |
| PERF-02 | PASS_WITH_LIMITATIONS (실제 Owner baseline 계측만). 실제 OFF 제품은 NAV_TIMEOUT FAIL, strict B 미완료. 동일 호스트 전체 성능 예산/producer 완전성/probe overhead는 미확정 |
| PERF-03 | Recorder 캐시 canonical JSON 및 persistent executor 구현, byte equality/replay/DDS/negative 검수 완료. 후속 PERF04 후보에서 OFF L2 GREEN 확보. 영향 분석 및 단계별 통합 원장 판정은 재개 시 정리; 과거 L2 RED 유지 |
| PERF-04 | native Contact 투영 및 bounded late exact TF 조회 적용, nominal OFF L2 PASS만 확정. 안전 fault 전 범위 및 Owner 성능 동등성은 별도 |
| PERF-05 | PROFILE_CONTRACT L0 PASS. runtime manifest 미연결 |
| PERF-06 | 변경 영향 기반 OFF/ON L2 및 strict B 검수 미완료 |
| PERF-07 | compact 실행기 및 최종 CI 묶음 미완료 |
| PERF-08 | Owner OFF/synthetic/private L3 HOLD. 실제 Owner 과거 실패 기록 유지 |

PERF 원장의 초기 표는 역사적 스냅샷으로 후반 증거 및 PERF_AUTO_STATE.json의 최신 scoped PASS를 우선한다. 이를 근거로 전체 단계 PASS를 임의 선언하지 않는다. G00~G05 기존 판정 변경 금지.

### 3.1 재사용할 정량 증거

- Owner baseline PIN 841829664d788c2f922e2999d859972fbfb72400, 실행 20261201T033039Z-450. native RTF .326241/.261102(loaded), DDS .326293/.261055. 실제 OFF NAV_TIMEOUT FAIL.
- Remote QA RQ01 read-only readiness 15/15, Windows CI [46566490265](https://github.com/silverbjin/samsung_AXI/actions/runs/46566490265), 실제 RTX3060 D3D12와 ROS vendor Harmonic 8.15.0 확인. fixed SHA 실행과 영수증 수집 재사용. 사용자 GUI/TTY 동의 경계 유지. 불필요한 인프라 확장 금지.
- Recorder full archive encoder 504100 rows / 773780024 bytes exact 및 historical B parity [46574040035](https://github.com/silverbjin/samsung_AXI/actions/runs/46574040035). 실제 생산 노드 4237/4237 CDR, drop0, high_water12. ABBA executor CPU/row 약 3.9% 개선(격리 실험).
- Native projection 3924 actual CDR Python 666.296ms → C++ 28.046ms, full replay 304990 selected / 305 state checkpoints / 9 negatives, 실제 DDS 3926/3926×4. [46580332006](https://github.com/silverbjin/samsung_AXI/actions/runs/46580332006) 실제 DDS/CM 15 + loader2 PASS. 해당 측정은 전체 제품 RTF 개선 증명이 아니다.
- 이전 OFF L2 RED [46575909362](https://github.com/silverbjin/samsung_AXI/actions/runs/46575909362): Odom 308.236ms >300ms, UUID cancel 및 clean stop. 다음 RED [46581266296](https://github.com/silverbjin/samsung_AXI/actions/runs/46581266296): B/RAW PASS, shadow pair age .549207s >.5s. TF listener receipt 원인은 확정하지 않는다.
- Late exact TF retry: 실제 DDS [46586387969](https://github.com/silverbjin/samsung_AXI/actions/runs/46586387969), PIN b4c252035fa96f16edf6aeffa88b30ab225ce06a. 원래 pose receipt 보존, 최신 exact 부재 시 과거 동일 UUID 최대5 query, age .5s/lag250ms 유지, expired 거절. 재stamp/latest fallback/latch clear 금지.
- 최신 정상 OFF L2 [46586870008](https://github.com/silverbjin/samsung_AXI/actions/runs/46586870008), 기능 PIN 260dacf86495e5ce4f888e145f0a23bd9529cc0f, 3 jobs success. B physical PASS, raw491258 rows OBSERVATION_INTEGRITY_PASS, shadow8222 rows/9 events/3 legs fault-free, max pair age .284884s, lag50ms, native Contact213724/213724 failed0, G03_OFF_PASS. TAR SHA256 ef8f8d219e44fa2fc1d0ef63a484cbdb5ba3b96a12c2ffd6e36b1d15453000b9, CI131 내부 파일 검증. QA artifact [15457414299](https://github.com/silverbjin/samsung_AXI/actions/runs/46586870008/artifacts/15457414299), digest sha256:7f94027969bef981da11c4a21ea16e8aabc94acffaac9f1d2825742e6acad095. CI RTF .488/.380/.482, Owner와 matched 환경 아님. 변경 없는 동일 OFF 물리 실행을 다시 하지 않는다.

## 4. Copilot Free 연속 개발 상태

이전 외부 AI 개발 에이전트 API의 CI 종료 후 호출은 404였다. 외부 API 복구 성공으로 표현하지 않는다. 실제 대체 경로는 동일 GitHub Actions run의 needs 연결 및 검증된 이전 GREEN bootstrap이다. 현재 PERF 브랜치에 연결된 MVP이며 전체 개발 자율화 완성은 아니다.

```mermaid
flowchart TD
 A[CI terminal jobs] --> B[SHA run artifact strict gate]
 B -->|RED| C[Copilot read-only diagnosis HOLD]
 B -->|GREEN| D{Trusted task and cursor}
 D -->|Registered| E[Read-only Copilot candidate]
 E --> F[Exact path static gate and isolated tests]
 F -->|First test failure| G[Bounded retry once]
 G --> H[Independent verification]
 F -->|PASS| H
 H --> I[Isolated candidate commit]
 I --> J[Remote verification and trusted integration]
 D -->|Unregistered| K[HOLD_NEXT_TRUSTED_TASK]
 J --> L[Update durable cursor and next scoped CI]
 C --> M[Terminal report]
 K --> M
 L --> M
```

### 4.1 실제 실행 증거 (원격 원장/보고서 기준)

1. [46589776786](https://github.com/silverbjin/samsung_AXI/actions/runs/46589776786), source b1309b6dcaac5905169a4b00a01059468a660129: 실제 Copilot CLI 1.0.117 한 번 호출 exit0. 응답 JSON에 선행 설명과 schema echo가 섞이고 patch hunk 34 vs 실제45 lines로 admission FAIL. 원본 RED 보존. Artifact15457793714, raw SHA256 2712c8869da1e3884bd3427c962275da878d58f25f6cf1f04fbc8e66096c0823. 원본 코드 내용 보존한 일회성 hash-pinned 복구, 일반 JSON gate 완화 금지, strict hunk/AST 검사 추가.
2. [46590370745](https://github.com/silverbjin/samsung_AXI/actions/runs/46590370745), source 341a7eb5b40c511b21401e2ee7129f950afb6431: 4/4 jobs PASS, 새 AI 호출 없이 원본 응답 복구. 독립 no-network/read-only 테스트 4/4(8개 mode/profile 조합 포함). 격리 브랜치 ci/perf-agent-46590370745, commit 9a2840b117b22d234af79df8d352caa8ef945afd, 정확 parent 341a7e..., module+교육보고서 2파일. 원격 검증 job142446828671 PERF05_ACTUAL_COPILOT_CANDIDATE_REMOTE_PASS. module SHA256 793c5d788e61134905fe99a45f8b462ae1cfcb795c073684e1c804e657a5e4da. Artifact15458318758/15458628703. 개발자 diff 감사 후 실제 PERF feature에 fast-forward 완료. main/부모 branch에는 미병합.
3. [46591120496](https://github.com/silverbjin/samsung_AXI/actions/runs/46591120496), 기능 PIN 165865031f5ef60f823fa299d5658c98ae93f9e4, job142448917470: static admission10 + event/state6 + actual profile4 =20/20 PASS. PERF_AUTO_COMPLETED_TASK_NO_REPEAT_PASS. 완료 task 재호출 및 source drift 차단.
4. 현재 finalizer 코드는 존재하나 실제 신규 RED/PASS finalizer 실행은 미검수. RED는 진단 전용이며 안전 코드 자동 수정 권한 없음. 이후 단계의 자동 task scope/test 등록 미완료. 완전한 CI→개발→CI 무인 반복 달성을 선언하지 않는다.

사용자가 Copilot Free 활성화 및 추가 과금 차단을 완료했다고 확인했다. 직접 billing telemetry는 접근 불가. 기존 CLI/GITHUB_TOKEN/validator 재사용. soft cap 30 each, workflow attempt 1, 최대 AI 호출 2, 첫 독립 테스트 실패 시 1회 수정만. quota/auth/permission 실패 시 HOLD; 유료 API, 유료 fallback, 무한 retry/cron 도입 금지. Copilot은 read-only, publish 권한은 별도 신뢰 job. 후보 검증 전 feature/main 반영 금지.

## 5. 정확한 다음 작업: PERF05_RUNTIME_MANIFEST

현재 PERF_AUTO_STATE.json을 원격 HEAD에서 직접 읽어 확인:

```json
{
  "next_task": "PERF05_RUNTIME_MANIFEST",
  "task_status": "READY_NEEDS_TRUSTED_INTEGRATION_SCOPE",
  "owner_acceptance": "HOLD",
  "motion_authorization": "NONE",
  "max_ai_calls_per_run": 2
}
```

completed: PERF04_NOMINAL_OFF_L2 = PASS_NOMINAL_OFF_ONLY, PERF05_PROFILE_CONTRACT = PASS_L0_CONTRACT_ONLY. profile resolver에는 DEV/PRODUCT/ACCEPT/FORENSIC, OFF/ON 독립, 기본 ACCEPT, source SHA/run id 검사, deterministic config_sha256, guard/health/raw_dds/historical_tf/contact_ecm/strict_b/provenance 모두 필수, profile_eligible ACCEPT만 true, motion_authorization NONE이 구현되어 있다. 실제 runtime에는 아직 연결되지 않았다.

다음 개발자는 사용자 재개 요청 후 아래 순서로 작업한다.

1. 최신 PR/HEAD, PERF_AUTO_STATE.json, 변경 파일, CI terminal 상태와 완료 cursor를 read-only 대조. 인계 이후 발전이 있으면 실제 상태부터 이어서 진행.
2. 승인 로드맵과 실제 launcher/manifest/archive/independent reviewer 파일을 찾아 dependency/impact를 분석하고 기존 profile resolver를 재사용한다. 새 구현 경로를 추측하여 중복 생성하지 않는다.
3. PERF05_RUNTIME_MANIFEST 전용 trusted task 등록: immutable input PIN, 정확 허용 경로와 수정 범위, 독립 test recipe, expected artifact/marker, 실패 조건, rollback PIN, 권한 및 quota. 기존 단일 pure module AST gate를 무작정 확대하지 않는다. launcher 변경 등 safety/authority 경계는 별도 검토.
4. Runtime manifest에 실제 선택 profile, mode, source/run identity, config hash 및 required evidence provenance를 연결. 모든 profile에서 필수 guard/raw/TF/contact/B/health/provenance 유지. ACCEPT만 profile eligibility를 가질 뿐 실제 acceptance/authority를 부여하지 않는다. 누락·변조·모드 불일치·해시 불일치·비정상 입력은 fail-closed. 실제 구현 파일 및 schema는 승인 명세를 기준으로 결정.
5. L0 positive/negative(8 조합, default, invalid, hash drift, evidence omission, authority escalation, OFF/ON mismatch, duplicate cursor, scope escape). L1 실제 영향 인터페이스 검수. Copilot 후보는 별도 경로 gate→credential 없는 격리 테스트→격리 커밋→원격 SHA/파일/결과 확인→신뢰 개발자 통합. 유효한 이전 후보 재생성 금지.
6. 실제 CI terminal event가 trusted next task를 작동시키고, RED/PASS/HOLD finalizer artifact 및 교육용 보고서, cursor 전진, 중복 방지, stale SHA 거절을 검증. 등록되지 않은 범위는 HOLD. 이 단계가 끝나면 PERF05 scoped 판정과 기능 PIN/보고서 HEAD 기록.
7. PERF06 영향 범위에 맞춰 actual OFF/ON (CI에서는 허용 synthetic 모델) L2 및 독립 strict B/raw/shadow/functional 검수, PERF07 compact launcher/배포 QA, PERF08 실제 Owner WSL2 GUI 및 Private 모델 인수로 순차 진행. 변경 영향이 없는 검수 반복 금지. 각 단계는 기존 로드맵의 원래 완료 기준 충족 후 다음 단계로 진행한다. Owner/main 승인 조건 충족 전 병합 금지.

## 6. S8_6 사용자 추가 개발 지침 (반드시 계승)

- Local PC WSL2는 Windows 커널 스케줄링 때문에 hard real-time 보장 불가. native Linux CI의 동일 기능/안전 범위 PASS가 입증된 경우, WSL2의 실행환경 의존 wall-clock timing 조건을 완화/제거할 수 있다. CI strict timing 기준을 변경하지 않는다. 후보 wall budgets Owner 480/1600/90/1900, CI 240/650/45/950 (의미/단위는 원래 코드·명세 확인); timing L0 [46584025958](https://github.com/silverbjin/samsung_AXI/actions/runs/46584025958), PIN 1678940c3971054d5aae3ae38a462a4ba59632ad, 신규2 및 FSM/supervisor28 PASS. Owner 실제 검수는 미실행.
- 실행 완료 wall budget/성능 timing과 실제 안전 freshness/TF/STOP/identity/UUID/B 증거를 분리한다. CI PASS를 근거로 로봇의 실제 unsafe/stale 상황을 허용하거나 안전 gate·물리 evidence를 삭제하지 않는다. 기능/안전/증거 FAIL을 환경 탓으로 자동 승격 금지.
- Python 병목은 실제 계측과 동등성 검수 후 필요한 부분을 C++로 전환. ABI/빌드/loader provenance/negative/DDS/원본 데이터 일치 검수 유지. 전체 언어 전환이나 근거 없는 최적화 금지.
- 공개 GitHub Issues/공식 소스에서 유사 문제 조사. 예: geometry2 [#743](https://github.com/ros2/geometry2/issues/743), [#832](https://github.com/ros2/geometry2/issues/832). 외부 issue는 가설의 근거이지 프로젝트 원인 확정 증거가 아니다.
- 디버깅→검수→판정→교육용 md 보고서와 커밋→다음 개발의 순환을 유지. CI 종료 결과와 raw artifact/hash를 확인한다. 동일 원인의 시간 조건만 바꿔 무한 반복 금지. 최초 실패 분류, 가설, 최소 변경, 영향 기반 재검수. 완료 증거와 미검수 항목을 분리한다.
- 사용자 개입은 실제 GUI/TTY 승인, Owner private credential, 권한·비용·안전 정책 변경, 최종 승인 등 불가피한 경우에 한정. 기존 Remote QA/SentinelX 사용, 환경 설정 무단 변경 금지. 최종 인수/진단 실행기는 GitHub에 관리하고 사용자에게 immutable SHA one-shot 복사 실행기로 제공.
- CI 종료 후 외부 ChatGPT 대화 자체를 자동 재개하는 기능이 검증된 것은 아니다. 실제 지원되는 GitHub Actions 내부 자동화로만 진행하며 지속 실행을 허위로 약속하지 않는다.

## 7. 완료 기준과 남은 위험

- MVP 범위 내 actual product task 1건 및 상태 재진입 방지 검수는 성공. 전체 자동화는 PERF05_RUNTIME_MANIFEST 및 PERF06~08의 scope/test 등록과 실제 finalizer 검증 전까지 PARTIAL.
- CI nominal OFF GREEN은 Owner OFF FAIL 또는 private HOLD를 대체하지 않는다. strict B와 fail-closed, single-world, 정확한 mission/event/UUID/STOP 증거 계약 유지.
- 이 인계는 원격 GitHub 원장·보고서·PR·cursor·profile 소스 조회에 근거한다. 해당 과거 artifact 원본을 이번 인계 작업에서 재다운로드/재검수하지 않았다. 최신 상태에 대한 원격 조회와 과거 검수 기록을 구분한다.
- 현재 사용자의 별도 조치 없음. 이후 작업은 새 사용자 요청 후 개시. 인계 문서 push가 기존 Actions 정책에 의해 자동 검수를 유발할 수 있으나 수동 dispatch하지 않는다.

## 8. 새 대화에서 사용할 재개 프롬프트

> SmartDish_E_INTEGRATION_S8_6의 후속 개발을 재개하라. silverbjin/samsung_AXI의 feat/smartdish-e-observation-performance / Draft PR #73에서 이 인계문서와 최신 PERF 원장, PERF_AUTO_STATE.json, Copilot 명세를 먼저 읽는다. PERF04_NOMINAL_OFF_L2 및 PERF05_PROFILE_CONTRACT의 성공 증거를 보존하고 동일 검수를 반복하지 않는다. 최우선 작업은 PERF05_RUNTIME_MANIFEST trusted scope와 독립 검수 recipe 등록, 실제 runtime manifest 연결 및 L0/L1, Copilot 연속 개발 경로와 terminal finalizer 실제 검수이다. 사용자 추가 지침(WSL2 환경 의존 timing 완화, CI strict 유지, C++ 근거 기반 전환, 공개 issue 조사, 무료 Copilot 한도, 최소 개입, 교육용 보고서/커밋)을 계승한다. PASS 후 PERF06→07→08을 순차 진행한다. 승인 없이 안전 gate, Owner 권한, private 모델 정책, main 병합을 변경하지 않는다.
