# SmartDish QW — Copilot CLI 연속 개발 자동화 MVP 개발 명세

작성일: 2026-12-03 (KST)
저장소: silverbjin/samsung_AXI
독립 개발 브랜치: feat/smartdish-qw-copilot-continuation
Seed: 0a0687e26811aac5f2ba9d8b8961776f66c14beb
통합 대상: feat/smartdish-rtf-qw-recovery (Draft PR #94)

## 1. 목적과 현황

ChatGPT 대화의 수명과 독립적으로 기존 Level 5 Orchestrator, GitHub Actions Copilot CLI, SentinelX를 연결한다. CI → Local → 독립 QA → 교육용 MD+원장 커밋 → 다음 개발을 지속한다. 본 문서는 계획이며 실제 호출·설치·권한 변경·제품 변경을 승인하거나 실행하지 않는다.

| 기존 성과 | 증거 | 재사용 |
|---|---|---|
| Copilot Free 인증 및 실제 patch 생성 | 46438138263, a00800a1988e570b5c08fdfa244c88bde6023434, 4/4 jobs | CLI 1.0.117, GITHUB_TOKEN, JSON schema, read-only tool |
| 독립 patch 출고·remote 검수 | 46438758208, ff5b27f3575ac1c39eb9496748d5ce6f5d3f5781, 2/2 jobs | 검수와 write job 분리, exact candidate |
| AUTO05~09 | 46600219450, 46600976646, 46601165686, 46602028789, 46602803727, 46603114318, 46603145072 | terminal identity, first fault routing, 336 조합 검수, explicit dispatch, duplicate HOLD |
| 기존 PERF controller | feat/smartdish-perf-orchestrator @ c912f20a8bcc05a318b3263bb45583593d994313 | worker/relay/claim/diagnosis |
| PERF | feat/smartdish-e-observation-performance @ f3185b76aeff48799aa8ce24219bb2774b199073 | registry 및 patch validation |
| main | 649178a6580b9fefbffb856eb38acd6cb6d72cd6 | frozen Level5 reconcile/native lifecycle |
| QW | 0a0687e26811aac5f2ba9d8b8961776f66c14beb | Qualification, P3 admission/driver/reviewer, 원장 및 SentinelX launcher |

필수 읽기: docs/plans/product_recovery/architecture/SMARTDISH_PERF_COPILOT_AUTOMATION_KO.md; docs/reports/smartdish/e/architecture/ARCH_CI_AGENT_COPILOT_FREE_GREEN_EDU_KO.md 및 ARCH_CI_AGENT_COPILOT_AUTO_COMMIT_GREEN_EDU_KO.md; docs/reports/smartdish/e/performance/AUTO09_ORCHESTRATOR_SCOPE_PASS_EDU_KO.md, LEVEL5_MVP_FREEZE_RTF04_RESUME_EDU_KO.md; .github/workflows/smartdish-perf-agent-task.yml, smartdish-perf-agent-cycle.yml, smartdish-perf-orchestrator-relay.yml, smartdish-qw-qualification.yml; scripts/smartdish_ci_agent_patch.py, smartdish_qw07_sentinelx_native.py, smartdish_qw_qualification.py; .github/smartdish/rtf51_recovery/level5_reconcile.py; docs/plans/QW_TO_RETURN_PAYLOAD_PHYSICS_BOTTLENECK_KO.md; docs/reports/smartdish/e/performance/QW_STAGE_STATE.json.

현 구조: QW CI는 terminal artifact를 생성하지만 기존 PERF trigger/worker의 branch, mode, producer allowlist에 QW 미등록. PERF worker는 별도 controller branch에 있고 main에는 없음. 기존 explicit dispatch 성공 경로부터 검수. 기존 PASS 재실행 금지, 범위 한정 성공을 임의 runtime repair나 Local round-trip 성공으로 확대 해석 금지.

## 2. 변경 불가 정책

- Copilot Free, 추가 예산 $0, paid fallback/API key 금지. 실제 잔여 credits/청구 텔레메트리 미확인. U00에서 기존 설정 확인 가능한 범위 기록. 비용·권한 확인 실패 또는 quota 소진은 HOLD. 신규 PAT/권한 확대/설치 별도 승인.
- Actions 기존 GITHUB_TOKEN + copilot-requests:write; AI job contents:read, actions:read, view/grep/glob, read-only, 240초 timeout, 30 AI Credits soft cap, 최초 1회·실패 원인에 따른 재시도 최대 1회. 동일 실패 무변경 재호출 금지. soft cap은 실제 청구 상한 아님. 정상 PASS는 deterministic AI 0회.
- AI output/log/artifact는 비신뢰 데이터. AI 직접 push/shell/credentials/network 금지. 독립 validator + 신뢰된 테스트 + 별도 출고. 테스트/validator/권한/workflow/안전 gate/기존 증거/main 자동 변경 차단. 변경이 꼭 필요한 범위는 별도 승인·독립 검수.
- 한 claim, 한 Local simulation, HEAD CAS, source PIN, 기존 delegated-d.lock, GUI/AI OFF, 640×480, 전체 센서·안전·물리·UUID·STOP·원본·clean exit 유지. P3 Admission V2의 종료 RED 예외는 진단 진입에만 적용. ECM 추가 개발 동결, RTF80 목표와 B 독립 QA 유지. 실물, AI ON/private, 제품/ main 인수 금지.
- 기존 명시 승인된 WSL2 timing 정책만 계승. 새로운 안전 임계값 완화 금지.
- 계획 원장 PLAN_STATE.json은 운영 QW_STAGE_STATE.json과 별도. 중간 개발 및 실패-수정-검수마다 교육용 MD+원장 커밋 의무. 보고서 때문에 개발 중단 금지.

## 3. TO-BE

```mermaid
flowchart TD
 A[QW scope and ledger] --> B[Native CI]
 B --> C[Terminal relay and controller]
 C -->|FAIL| D[Copilot read-only candidate]
 D --> E[Independent patch gate and tests]
 E --> F[Isolated publish and CAS]
 F --> B
 C -->|PASS| G[Local fixed PIN mailbox]
 G --> H[Approved Local launcher]
 H --> I[Terminal spool and raw QA]
 I --> J[Local relay]
 J --> K[Controller evidence JOIN]
 K -->|FAIL| D
 K -->|PASS| L[Educational MD and ledger commit]
 L --> A
 L --> M[Owner readiness review]
```

CI→Local과 Local→CI 두 방향 필요. GitHub에서 임의 Local shell을 실행하지 않는다. 승인된 dispatcher가 allowlist mailbox를 검증하고 정확한 source+run+claim+CI digest+host+lock을 대조한다. Local→GitHub는 최소 receipt/정량 결과/해시만 전송, 원본 tar와 비밀은 Local 보존. 기존 gh auth/실행기 capability를 읽기 전용 확인하고 토큰 값은 출력 금지. 불가능하면 동일 PC의 사용자 계정 제한 실행 관리자 설계 및 별도 승인. SentinelX API 우회/세션 토큰 추출/신규 inbound port 금지. Default branch workflow 등록 필요시 최소 별도 PR 제안, main 자동 병합 금지.

## 4. 작업 단위와 파일 계약

경로는 제안이며 U00에서 기존 API/중복 감사 후 확정한다.
| 단위 | 목표 | 구현 대상 | 종료 검수 |
|---|---|---|---|
| U00 | 읽기 전용 감사 | 기존 PERF/Level5/Qualification/SentinelX API 및 소스, 인증 capability | 기존 성공 증거·고정 SHA·권한·$0 정책·Local 인증/dispatcher 가능성 확인. 미확인 권한 HOLD. |
| U01 | Scope Registry |  .github/smartdish/qw_copilot/scope_registry.json; scripts/smartdish_qw_copilot_scope.py; tests/test_smartdish_qw_copilot_scope.py | reviewer 1개 파일부터 등록. wrong ref/SHA/path/stale claim, 보호 파일 수정 차단; 기존 PERF 회귀. |
| U02 | CI Terminal Relay | .github/workflows/smartdish-qw-qualification.yml opt-in finalizer; smartdish-qw-terminal-relay.yml; scripts/smartdish_qw_terminal.py; tests/test_smartdish_qw_terminal.py | 정확한 run/attempt/branch/workflow/terminal artifact hash 대조, explicit dispatch 실증; historical replay 및 duplicate no-op. |
| U03 | Local Terminal Spool | scripts/smartdish_qw_local_spool.py; smartdish_qw07_sentinelx_native.py 최소 확장; tests/test_smartdish_qw_local_spool.py | atomic fsync/rename; exit/timeout/crash receipt, immutable tar+hash, restart/ACK 복구, 동일 event 중복 0. |
| U04 | Local↔GitHub Relay | scripts/smartdish_qw_local_relay.py; scripts/smartdish_qw_local_dispatch.py; tests/test_smartdish_qw_local_relay.py | CI PASS→고정 PIN mailbox→승인 Local launcher→terminal→controller 실증. 인증 범위/lock/idle/claim/host 검증; 임의 shell 금지. |
| U05 | Copilot Worker·출고 | .github/workflows/smartdish-qw-copilot-worker.yml; scripts/smartdish_ci_agent_patch.py 확장 또는 thin adapter; scripts/smartdish_qw_copilot_publish.py; tests/test_smartdish_qw_copilot_publish.py | 기존 CLI+token; read-only 후보 생성, 독립 검사/격리 테스트, 별도 publication exact SHA/CAS 및 remote verify. 실제 AI 1회 이상; quota HOLD. |
| U06 | Reconciler·보고서 | scripts/smartdish_qw_copilot_reconcile.py; tests/test_smartdish_qw_copilot_reconcile.py; 기존 level5_reconcile 재사용 | PASS/FAIL/HOLD routing; receipt idempotency; 보고서+원장 atomic commit→NEXT; restart/rollback, docs commit으로 AI loop 금지. |
| U07 | 실제 장애 복구 | docs/reports/smartdish/e/automation/QW_COPILOT_U07_ROUNDTRIP_EDU_KO.md; 기존 P3 reviewer 및 immutable archive | 실제 승인된 실패→Copilot 후보→CI→Local 원본 재생→독립 JOIN→MD commit. 이미 해결된 장애 억지 재현 금지, 다음 실제 scope 사용. |
| U08 | 연속 3사이클·동결 | docs/reports/smartdish/e/automation/QW_COPILOT_U08_MVP_ACCEPTANCE_EDU_KO.md | 3개 연속 실제 사이클, live Local terminal 최소 1, actual AI repair 최소 1; 네트워크/worker crash/replay/duplicate 검수. 범위 한정 MVP 동결. |
| U09 | 통합 후보 및 승인 | Draft PR, merge readiness report, rollback runbook | 최신 QW와 충돌 감사, CI·Local dry-run, 사용자의 통합 승인 후 QW merge. main 별도 승인. |

의존: U00→U01→U02/U03→U04→U05→U06→U07→U08→U09. U02/U03 독립 구현 가능하나 live claim은 하나. U07 실제 실험은 QW 운영 claim과 충돌하지 않도록 합의 후 실행. 기존 제품 개발은 현재 QW 브랜치에서 유지, 계획 브랜치는 격리 개발/검수.

## 5. 인터페이스·상태 계약

Terminal envelope v1: repo, branch, workflow_path, event_kind, source_sha, ledger_head, stage_id, scope_id, claim_id, run_id, run_attempt, job_id, status, exit_code, first_fault, started_at, finished_at, artifact_sha256, receipt_sha256, reviewer_sha, evidence_summary, product_acceptance=false. event_id = sha256(canonical JSON(repo,kind,source_sha,run_id,attempt,job_id,claim_id)). 전송 시간/재시도 횟수 제외. 동일 ID/동일 digest no-op; 내용 충돌 HOLD. CI API 또는 실제 Local 원본으로 독립 대조, 전달 PASS 문자열만 신뢰 금지. runtime PIN/reviewer PIN 분리. 1MB 이하 축약 receipt 목표, raw tar Local 보존. 인증·무결성·재생 방지 검수 후 활성화.

상태: READY → CLAIMED → RUNNING_CI → CI_TERMINAL_PENDING_JOIN → READY_LOCAL → RUNNING_LOCAL → LOCAL_TERMINAL_PENDING_JOIN → INDEPENDENT_QA → REPORT_COMMIT → NEXT_READY. 실패: FIRST_FAULT → REPAIR_SCOPE_CHECK → CANDIDATE → CI 재검수. 안전/권한/비용/증거 불확실 시 HOLD. 인수는 OWNER_ACCEPTANCE_READY 이후 사용자 승인과 실제 검수로만 PASS. terminal JOIN 전 신규 동일 실험 금지. source/parent HEAD/claim/event/예상 경로 CAS, stale lease 재조회. journal PENDING/ACKED/REJECTED, atomic spool, 원본 수정 금지. Local timeout 600s sync/3600s async 유지. 5~10s local 감지, mailbox 30~60s 목표, 네트워크 backoff 30/60/120/300초. 지속 실행은 별도 승인된 경로 사용, 대화 유지 불필요. 상주 프로세스 설치는 현재 범위 아님.

## 6. 검수 및 정량 목표 (실측 아님)

| Level | 검수 및 인수 |
|---|---|
| L0 | 등록 계약 positive/negative 전부 PASS, 기존 PERF 회귀, unauthorized writes 0 |
| L1 | exact PIN Native CI + 독립 artifact SHA/CRC/source/attempt 검증, relay 및 isolated remote candidate |
| L2 | 동일 PIN Local WSL2 실증, CI→Local→terminal→controller, 실제 raw QA, lock/idle/cleanup/duplicate. 실제 GUI는 기존 QW claim 준수 |
| L3 | 3개 연속 실제 개발·검수 사이클, live Local terminal 최소 1, 실제 AI repair 최소 1, 대화 종료 독립 재개, report commit 100%, 장애 복구 증거 |

정상 연결 환경에서 CI/Local 종료→다음 eligible worker 시작 ≤60s 목표, Local terminal 감지 ≤5s, CI 감지 ≤30s, 유실 복구 ≤60s 목표. 실제 timestamp·max/median 및 큐/네트워크/quota 지연 분리 보고. 중복 호출/dispatch 0, Local 동시 ≤1, unauthorized writes/secret leak/paid fallback 0, 추가 청구 $0 확인 가능한 범위 기록, 사용자 개입 0 목표(승인/비용/환경 장애 예외 기록). Historical replay를 live 수리로 집계 금지. 실제 실패가 없다면 L3 미완료로 표기.

Negative cases: wrong repo/ref/workflow/attempt, expired artifact/hash mismatch, stale HEAD/denied path, 로그 prompt injection, unexpected patch, timeout/quota, CI/Local FAIL, missing terminal, crash before/after ACK, replay conflict, forced cleanup, owner lock, orphan job, report pending, network outage. 기존 안전 FAIL을 PASS로 바꾸지 않음.

## 7. 브랜치·병합·롤백

독립 브랜치 1개에서 U00~U09 관리. 임시 후보 ci/qw-copilot-<run>-<attempt>는 검수용, 원본 커밋/증거 보존 후 정리. 기존 PERF/controller/main 수정 금지. Draft PR base=feat/smartdish-rtf-qw-recovery. PR #94 및 운영 QW 원장 보존. 통합 전에 최신 QW와 동기화, diff/충돌 감사, 최신 실행 원장 우선. 검증된 automation 파일/보고서만 결합. runtime PIN 변경 시 필요한 계약 회귀 검수, 완료 원본 불필요 반복 금지. U09 사용자 승인 전 병합 금지. main 별도 승인. rollback: opt-in OFF, 신규 relay/worker 중지, 기존 hourly watchdog 유지, spool/receipt/MD 보존, last verified SHA 복귀 PR, force push/증거 삭제 금지.

## 8. 교육용 보고 및 재개

각 단위 및 디버깅 사이클 완료 시 docs/reports/smartdish/e/automation/QW_COPILOT_Uxx_<TOPIC>_EDU_KO.md + PLAN_STATE.json 동일 커밋. WHY, AS-IS/TO-BE, diff/sha, 테스트 명령, CI/Local ID/시간, 원본 digest, 정량 결과, PASS/FAIL/HOLD, 제약, NEXT 포함. 보고서 작성 후 바로 다음 안전 작업. 사용자 중간 알림은 생략, 최종 인수 준비/사용자만 해결 가능한 차단만 보고. 운영 단계에서 실제 QW 원장과 연결하되 계획 원장이 실행 PASS를 주장하지 않는다.

현재 U00_READ_ONLY_AUDIT. Seed의 QW next=READY_P3_B1_REVIEWER_SCHEMA_FIX_CI_JOIN, runtime 52f751b10a0435e3540c2b63858a1cda2cc7f68c, reviewer 0a0687e26811aac5f2ba9d8b8961776f66c14beb, CI 47011034000. B1 세 leg/두 transfer 성공, shutdown RED, 독립 QA HOLD. 최신 QW 실제 원장 우선; 계획 작성은 기존 실행 재실행/수정/인수 아님. 자동화 MVP 인수와 SmartDish 제품 인수 분리.
