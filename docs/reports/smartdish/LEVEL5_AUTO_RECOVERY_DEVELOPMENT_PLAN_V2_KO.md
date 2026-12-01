# Level 5 자동 재개 시스템 후속 개발 계획 v2.0
기준일: 2026-12-02 KST. 계획 전용 브랜치. 본 문서는 실행 승인, 모션 승인 또는 PASS 영수증이 아니다.

## 1. 목표 및 범위
OWNER_OFF_RTF80(실제 Owner OFF 전체 활성 미션과 각 3개 주행 구간 Native RTF >=0.80, 기존 안전/물리/독립 B QA/원본/GUI 계약 유지)을 지원하는 실제 실패 복구와 연속 개발을 구현한다. 이미 완료된 PERF06, PERF07, RTF01~06 범위 한정 구성요소 증거는 반복하지 않는다. 인프라 독립 연구는 본 범위를 넘어 확대하지 않는다. 유료 API/추가 과금 금지, 제품 main 병합 및 사용자 GUI 승인 자동 대행 금지. 목표 달성 전 GOAL_PASS 금지; 증거 부족/권한/무료량 소진/새로운 수리 불가능은 ACTIVE_BLOCKED로 보존, 성공 종료 아님. 무한 동일 후보 재실행 금지.

## 2. 실제 재개 기준판
- main 1b3dff20f38267fc630051d8284d8ce85714fe73 (PR77 인프라 병합)
- controller c912f20a8bcc05a318b3263bb45583593d994313
- product 9b2ed56fa19ff732cd4a146842490d87b458dddd
- 46630446386 성공 → main watchdog 46666478973 성공 → 자동 개발 46666531610 성공 및 product commit → 자동 verify 46666582403 최종 cancelled, attempt 1.
- verify의 실제 job 142710078640: C++ compile/link 성공, rclpy.init 실패: Failed to create log directory '/nonexistent/.ros/log': 13. Artifact 15501182305, SHA256 60dfdf36a8c37433a527f9cf45ef5a1cebf6040feadd5ebebb19ce6238dac815, 현재 미만료. 원본 log 및 artifact 인증 후 최초 recovery 입력으로 채택. Cancel 원인은 확정하지 않는다. 오류 원인과 최종 상태 별도.
- 실제 원장 ACTIVE, next RTF51_ACTUAL_DDS_QUALIFICATION. 최신 main 조회에서 별도 watchdog schedule/workflow_run 미관측. 특정 workflow runs API 조회는 connector HTTP400 제한; branch runs로 확인.
- .github/smartdish/rtf80_watchdog.py: if verify → VERIFY_ALREADY_REQUESTED; 고정 CTRL_PIN/PRODUCT_BASE/PARENT; claim 존재 시 무조건 hold. scripts/smartdish_rtf80_continue.py: attempt==1, 동일 controller SHA 부모 인증, develop→verify 단방향. 현재 단순 정상 successor만 검증됨.
- 기존 claim ci/rtf80-next-46630446386-1 및 원본 로그 보존. main/product/controller 현 실행 PIN에 계획 작성으로 변경을 가하지 않는다.

## 3. TO-BE
Default branch trusted event broker(workflow_run + 독립 schedule + explicit workflow_dispatch terminal relay; 릴레이는 최종 Run 자체를 인증, job 종료를 run 완료로 오인하지 않음) → reconciliation → durable state/lease/CAS → evidence admission → failure classification → trusted recipe or scoped free Copilot proposal → independent patch admission/L0 → immutable candidate commit → separate verify → terminal evidence → next stage or recovery. 제품 런타임 모션/권한은 여기에서 부여하지 않는다. 종료 신호는 at-least-once로 처리, exactly-once 실행을 약속하지 않고 commit/dispatch 결과를 멱등화한다.
상태: ACTIVE / WAIT_TERMINAL / EVIDENCE_READY / REPAIR_REQUIRED / REPAIR_CLAIMED / PATCH_COMMITTED / VERIFY_REQUESTED / VERIFY_RUNNING / STAGE_PASS / ACTIVE_BLOCKED / WAITING_OWNER / GOAL_PASS.
영구 ledger는 별도 ref/append-only receipts; CAS expected head, operation ID, owner epoch/fencing, lease expiry, heartbeat, attempts, request digest, controller SHA, product base/candidate, run/job/artifact IDs/hash, failure signature, recipe id/version, next, reason. 원장과 ref는 보존, 단기 lease만 만료. Git ref claim 자체는 완료 판정 금지. 외부 dispatch 성공 여부 불명확하면 동일 operation ID의 기존 run 검색, 후보/입력 정확 일치 확인 후 재개. 늦은 worker는 stale epoch write 금지. Git push는 fast-forward/CAS, force 금지. Run pagination/queued delay/HTTP429/5xx 처리. 잘못된 repo/fork/ref/path/SHA/attempt/manifest/expired artifact는 fail-closed.
종료 분기: queued/in_progress → 대기/관측; success + strict stage receipt → 다음 task; failure 또는 cancelled + 실제 실패 로그 → 원인 분류; cancelled/no evidence → 제한된 인프라 복구 또는 evidence HOLD; timeout → 원인 분리, 근거 없는 동일 실패 반복 금지; unknown → ACTIVE_BLOCKED. terminal status만으로 PASS/FAIL 원인 확정 금지.

## 4. 개발 단위 및 인수 기준
| ID | 구현 | 검수/완료 |
|---|---|---|
| L5-R00 | 현 상태와 실제 RED 증거 동결, 이전 PASS 유지 | exact run/job/artifact digest/CRC/manifest, 변경 범위 감사 |
| L5-R01 | 종료 상태 분류, broker/terminal relay, 독립 schedule, immutable request registry | 실제 completed event 인증, event 누락 경로, 중복/위조/late event 거부 |
| L5-R02 | durable journal, stage attempt lease/epoch/CAS, dispatch adoption | claim-before-dispatch, accepted-but-response-lost, commit-before-dispatch, canceled worker 복구; 중복 논리 커밋 0 |
| L5-R03 | evidence classifier, trusted repair recipe registry, bounded AI proposal adapter | actual RED 원인 인증, known recipe 자동 선택, unknown HOLD, 허용 diff 및 무료 범위 |
| L5-R04 | 실제 RED의 자동 수정·커밋·재검수 | 46666582403 → automatic repair Run → 새 controller/검수 환경 commit → distinct verify Run. 제품 소스 불필요 변경 금지. 실제 51-topic DDS 153/153 CDR, QoS/receipt/cleanup PASS |
| L5-R05 | 실패/중단 복구 fault-injection | isolated real CI failure, cancellation, kill after claim/commit, dispatch ambiguous response, duplicate/event loss, stale lease/late worker; no product motion; actual new Run/commit evidence |
| L5-R06 | 후속 제품 단계 자동 선정 및 연속 실행 | RTF51 검수 성공 → exact stage seal → RTF04 product spool startup/shutdown integration 또는 명세상 다음 admissible task → 실제 자동 candidate commit + verify; 연속 2개 이상 stage 전환 및 한 번 이상의 실패 복구, 최종 RTF goal 여전히 ACTIVE |
| L5-R07 | default branch 배포 및 독립 인수 | infra-only PR + review/test, main merge, actual independent workflow_run path와 schedule path 각각 proof; 기존 PERF06 및 PR73 보호. 결과 보고/원장/운영 runbook, scoped Level5 final PASS 또는 명시 HOLD |

## 5. 첫 실제 repair
기존 실패 원본 hash 인증, canceled Run에서도 job의 실제 stderr를 확보하여 ROS_LOG_DIRECTORY_PERMISSION으로 분류한다. nobody 사용자 및 비root 도메인 227 격리 조건 유지. Docker root 단계에서 mktemp -d로 전용 디렉터리 생성, 소유권/0700/쓰기 가능 검증; nobody 실행 환경에 HOME 및 ROS_LOG_DIR(또는 검증된 ROS_HOME)을 설정한다. chmod 777, root DDS 실행, 사용자 WSL2 전역 변경 금지. apt 시간 변동을 별도 계측하여 build/fixture timeout 분리, 외부 이미지/패키지 버전 및 실패 원인 기록. 수정 대상은 CI 실행기/환경이며 51-topic 제품 후보 9b2ed56...은 불변. 새로운 controller SHA의 immutable recipe/receipt와 이전 controller의 인증된 lineage를 구분; 신규 repair request가 이전 개발 receipt를 안전하게 채택하도록 한다. 새 Run ID와 attempt/operation ID로 재검수. 같은 오류 재발 시 원인을 재분류; 동일 fix 무한 반복 금지. 다른 원인 발견 시 새로운 승인 recipe/AI proposal 필요. PASS 후 stage seal과 후속 제품 개발을 자동 dispatch.

## 6. 자동 개발 에이전트 경계
Known error: 검증된 결정적 recipe 우선(이번 ROS 로그 오류). Unknown error: 증거 정규화 후 기존 무료 Copilot CLI 연결 재사용 가능하나 무료 인증/추가 과금 0 정책과 실제 quota 확인이 필요; paid fallback 금지. 읽기 전용 진단과 제한된 patch 제안을 분리. Agent가 제안한 명령/코드/로그는 불신 데이터로 처리. Secret/env/home 전체 읽기, arbitrary shell/네트워크, CI/goal/safety/권한 정책 우회, 승인 없는 main merge/Owner motion 금지. 허용 파일·diff 크기·테스트·AST/정책 검수, 독립 검수자가 승인한 후보만 commit. 실제 Copilot runtime patch 범용 능력은 미검증이며 recipe PASS와 별도로 표시. 새 수리가 없으면 명시 ACTIVE_BLOCKED, 사용자의 반복 재개 입력 대신 구체 blocker 및 재개 조건 기록.

## 7. 검수 설계
L0 상태 전이/라우팅/claim CAS/위조 event/invalid attempt/digest; L1 실제 GitHub workflow dispatch, artifact, claim/lease 및 실패/중단 fixture; L2 실제 RTF51 실패 자동 수리 + 후속 제품 단계 개발/검수; L3 default branch의 독립 이벤트 및 예약 실행 실제 복구, chat 없이 실행. 최초 deployment push를 workflow_run 또는 schedule 성공으로 대체하지 않는다. 예약 설정 15분은 목표 주기일 뿐 발동 시간 보장 아님. 정상 상태 중복 이벤트 3회, 실패/취소/이벤트 누락/중간 중단 각각 최소 1회, 동시에 두 worker 경쟁, stale worker write 거부. 실제 Run ID, attempts, source/repair SHA, artifact hashes, ledger transitions, no duplicate commit, no concurrent conflicting worker, safety/no-motion flags, cost policy 기록. fixture가 통과해도 product 실제 RTF PASS와 구분.
진행 중 상태의 SLA 제안: 실제 terminal 이후 explicit relay/event로 신속 재개; 이벤트 누락은 다음 실제 schedule에서 reconcile; queue/API 지연 기록, 시각은 진단 지표. 1회의 알려진 인프라 재시도(동일 SHA 가능하되 transient 증거와 operation attempt 기록), 서로 다른 repair 최대 3회/동일 failure family를 초기 운영 안전 상한으로 제안. 상한 도달 시 새로운 근거/recipe를 기다리는 ACTIVE_BLOCKED이며 목표 포기 또는 PASS가 아니다. 사용자가 지정한 무중단 목표와 달리 무한 무료량 소비/동일 실패 반복은 금지.

## 8. 브랜치 및 결과물
infra plan branch infra/smartdish-level5-recovery-v2-plan (doc-only from exact main). 실제 구현은 별도 infra feature branch 및 versioned recovery controller branch 또는 고정 ref 승격; main broker registry와 controller SHA를 함께 승인/배포. 기존 main watchdog 고정 SHA 및 원본 claim 훼손 금지. PR73 product 별도; 기존 제품 candidate 수정은 RTF51 성공 이후 정당한 영향 범위만. 각 cycle 교육용 MD 및 기계 판독 receipt, exact source/run/artifact digest, 실패 원인/수정/검수/한계 commit. 신규 자동화는 actual default branch receipt까지 검수 전 PASS 금지.
제안 파일: .github/smartdish/rtf80_reconcile_v2.py, .github/smartdish/test_rtf80_reconcile_v2.py, scripts/smartdish_level5_ledger.py, scripts/smartdish_level5_repair.py, versioned recipe registry JSON, .github/workflows/smartdish-rtf80-recovery.yml, L5_RECOVERY_LEDGER.json/append-only receipts, LEVEL5_RECOVERY_FINAL_EDU_KO.md. 실제 파일 구조는 구현 감사 후 결정.

## 9. 현재 판정
계획 수립 완료, 기존 자동 개발 1회 PASS, 실패 자동 복구 미검증, RTF80 ACTIVE/GOAL_PASS FALSE, AI ON HOLD. 본 문서 커밋만으로 개발 재개 또는 무인 실행을 주장하지 않는다. 다음 착수 L5-R00→R01/R02→R03→R04; 이후 실제 failure recovery proof 없이 infra 작업을 완료 처리하지 않는다.
