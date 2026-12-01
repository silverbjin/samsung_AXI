# Level 5 Watchdog — 실제 검수 및 배포 경계

- PERF06 기존 물리 OFF/ON, 독립 QA 및 목표 원장 GOAL_PASS. Watchdog가 이미 완료된 goal을 원본 QA Artifact와 대조하여 STOP_GOAL_PASS. 제품 재실행 0.
- 실제 독립 장애 주입: bootstrap 46613282245 → 별도 fixture 46613344207 체크포인트 생성 후 exit17(의도 RED) → Watchdog API 감지 → atomic claim → 별도 recovery 46613430683 PASS → 중복 claim 거부. 실제 refs 확인 완료. 사용자 재시작 입력이나 Copilot 호출 없음.
- 독립 기본 브랜치 트리거 PR75는 제품 코드 없는 4파일. 46613564282 단위 5/5 및 실제 원장 dry-run GOAL_COMPLETE. 즉시 workflow_run + 15분 schedule 보조 경로는 main 배포 전까지 비활성. PR74 이전 이벤트 등록과 분리. main 및 제품 브랜치 변경하지 않음.
- 현재 범위 한정 PASS, Level5 영구 자동 재시작 전체 인수는 HOLD. 실제 물리 controller 장애 복구 실증과 claim/dispatch 불확실 구간은 별도 검증 필요. 자동 재실행으로 안전/근거 정책을 우회하지 않는다.

```json
{
  "schema_version": 1,
  "scope": "PERF06_WATCHDOG_MVP",
  "status": "PASS_SCOPED_ACTUAL_RESTART_AND_DEDUP",
  "production": {
    "goal": "GOAL_PASS",
    "run": 46608279326,
    "source_sha": "813572337147a885886e8c3ed089b9da57d219dd",
    "sealed_head": "3279b40f0d451ac5b6da6884297b9b84b25a82d4",
    "controller_run": 46609610574,
    "watchdog_route": "STOP_GOAL_PASS",
    "product_reruns": 0
  },
  "watchdog": {
    "source_sha": "c742d33d1839aaf117a973da5e263cda3a73c878",
    "registration_run": 46612962800,
    "bootstrap_run": 46613282245,
    "failed_fixture_run": 46613344207,
    "recovery_fixture_run": 46613430683,
    "bootstrap_artifact": {
      "id": 15468398083,
      "digest": "sha256:e68dfebb2498e4ab3aff5e0fb9204650561d6494087f65e4228381b274ffb5ba"
    },
    "checkpoint_ref": "ci/perf-watchdog-fixture-checkpoint-46613282245",
    "restart_claim_ref": "ci/perf-watchdog-fixture-restart-46613344207-1",
    "completion_ref": "ci/perf-watchdog-fixture-complete-46613282245",
    "duplicate_blocked": true,
    "ai_calls": 0
  },
  "independent_trigger": {
    "pr": 75,
    "source_sha": "62a0aaf2f90a3afed2af26abc01871211dcd8ea8",
    "dry_run": 46613564282,
    "dry_run_result": "GOAL_COMPLETE",
    "default_branch_activation": "NOT_MERGED",
    "event": "workflow_run completed",
    "fallback_minutes": 15
  },
  "limitations": [
    "Actual recovery fixture is non-ROS; interrupted live product controller recovery not yet exercised.",
    "Default-branch event/schedule deployment remains pending.",
    "An ambiguous claimed dispatch with no observable child is explicitly held; no blind repeated physical dispatch.",
    "PERF07 recipe not registered."
  ],
  "owner_acceptance": "HOLD",
  "motion_authorization": "NONE"
}
```
