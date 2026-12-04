# PA02 — Native Ingress paced 수신 경계 진단

기존 103건 부족은 재현되지 않았다. 실제 원본 CDR 4096건/36개 토픽의 publisher 시도·반환, native callback, IPC write, consumer accepted 및 토픽별 순서·SHA256이 모두 일치한다. 기존 A의 normalized state hash와도 동일하다. 단일 계측 진단은 PASS이나 기존 부족 원인 귀속 및 제품 적용은 HOLD/PARK. Publisher API 성공은 DDS 전달 보증이 아니다. 계측 자체가 pacing과 스케줄링을 바꿀 수 있고 RMW take 계측은 없으므로 기존 실패의 원인이나 RTF 개선을 확정하지 않는다. 기존 A/B 및 P3 BAAB HOLD, MPPI PARK, 640×480·안전·GUI 계약을 보존한다. 추가 반복이나 Copilot 호출은 하지 않는다. 다음은 승인된 P4 범위의 읽기 전용 병목 후보 선정이며 motion 및 제품 승격은 금지한다.

실제 실행은 대화 직접 SentinelX 경로였고 자동화 연속 cycle에 산입하지 않는다. 별도 reviewer 코드와 고정 source PIN에서 raw trace를 분석했지만 별도 외부 Reviewer PIN 및 독립 이벤트 구동은 미검증이다. CI는 별도 실행 중이며 완료로 주장하지 않는다.

{
  "scope": "ACTUAL_ISOLATED_INSTRUMENTED_NO_MOTION_DIAGNOSTIC_NOT_PRODUCT",
  "source_pin": "e81b94c2416025e311aa57967e20eac3fe9ed3af",
  "reviewer_pin": "e81b94c2416025e311aa57967e20eac3fe9ed3af",
  "reviewer_independence": "SEPARATE_REVIEW_CODE_SAME_COMMIT_NOT_SEPARATE_EXTERNAL_REVIEWER",
  "sentinelx_script_job": "script_job_79c0489cf12241c6b5dba7827c9fbbe4",
  "diagnostic_id": "p4-pa02-boundary-300006",
  "claim_id": null,
  "run_id": null,
  "counts": {
    "accepted": 4096,
    "attempted": 4096,
    "callback": 4096,
    "committed": 4096,
    "expected": 4096,
    "published": 4096
  },
  "ordered_hashes_equal": true,
  "state_parity_with_existing_A": true,
  "old_shortfall": 103,
  "new_shortfall": 0,
  "first_fault": "NOT_REPRODUCED",
  "root_cause": "UNKNOWN",
  "archive_sha256": "669f0b3dabf8a25f4b7da6ff3d84b34aebbc084c2c88eef8236b045db852f2ae",
  "receipt_sha256": "aef784a5509bd0fed48605a228fefac6f0ab3127bd1fca26a901a7a06ec54b26",
  "execution_sha256": "77c1ff22c2d9981acb80165af528430acbdd660829b238190e91f8cb03b44fa7",
  "decision": "PARK_NATIVE_INGRESS_UNATTRIBUTED_INTERMITTENT_COMPLETENESS_AND_NO_PRODUCT_COST_PROOF",
  "actual_event_driven_cycles": 0,
  "ai_calls": 0,
  "product_motion": false,
  "product_acceptance": false,
  "ci_runs": [
    47225152474,
    47225152282,
    47225152242,
    47225152231
  ],
  "ci_status_at_observation": "IN_PROGRESS",
  "report": "docs/reports/smartdish/e/performance/QW_P4_PA02_NATIVE_INGRESS_BOUNDARY_EDU_KO.md"
}
