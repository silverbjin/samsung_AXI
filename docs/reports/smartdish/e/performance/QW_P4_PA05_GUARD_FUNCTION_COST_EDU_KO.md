# P4 후속 — Owner Guard 함수별 비용 및 Native Ingress 판정 재정리

최신 제품 CI 4개 및 자동화 MVP CI 1개 성공 확인. 실제 B1 TO_RETURN Guard 152426행 원본 SHA 검증 후 기존 guard_inputs를 전체 replay했다. 실제 ROS2 Jazzy graph 3-query는 격리 namespace에서 10000회씩 3회, CmLease.snapshot은 실제 historical state 한 건 고정 반복, TF health check는 실제 idle thread에서 측정했다. Graph query의 기존 호출 수 환산은 약 10.39초(실제 제품 live 절감량 아님). Guard 검사, CM, TF check 자체는 subsecond. 실제 step 및 sync_scan 비용은 미측정. Graph cache/안전 검사 주기 감소는 승인하지 않는다.

Native Ingress는 one-outstanding A/B CPU 62.935% 절감, wall 50.457% 절감 및 신규 paced 4096/4096, 36-topic hash/state parity를 보유한다. 이전 103건 원인 미확정, 실제 제품 안전 인터페이스 전체 및 RTF 검수 미완료이므로 제품 승격 HOLD 유지. 다만 기존 PARK는 제품 개발 후보의 우선순위와 제품 인수 gate를 혼동할 수 있으므로 개발 후보 ACTIVE_PRIORITY로 재분류한다. 기존 실패 보존, 동일 시험 무근거 반복 금지, Python guard 권위 유지. 다음은 실제 제품 인터페이스 gap 및 fail-closed 전달 계약에 필요한 최소 격리 검수 설계/구현. Owner step/sync_scan 비용 분석은 별도 후속 후보로 유지. 자동화 direct invocation을 event-driven 실적으로 계산하지 않는다.

{
  "scope": "ISOLATED_GRAPH_AND_HISTORICAL_GUARD_COMPONENT_COST_NOT_LIVE",
  "result_sha256": "1f4cd43d32aa9824103c4d87cf539cec73e6b7e510480e2747249556106d0068",
  "source_pin": "2f6f09354f626cd7e2d2b58772b4b99f217ab2e2",
  "baseline_pin": "7ad6a887ebcc5717909bbda1ab20af732fc7d6c6",
  "source_run": "20261203T065106Z-300006",
  "source_guard_sha256": "2ba9620f249e597856c285794dad663f3d2c1359f1eb2245ec9c35ca3f39ba42",
  "graph_mean_wall_us": 68.13932513333334,
  "graph_call_count_projection_wall_s": 10.386204772773468,
  "graph_projection_is_not_live_cost": true,
  "guard_wall_s": 0.172567152,
  "cm_wall_s": 0.104959266,
  "tf_wall_s": 0.084947811,
  "step_sync_scan": "NOT_MEASURED",
  "decision": "NATIVE_INGRESS_RETAIN_PRIORITY_PRODUCT_ADMISSION_HOLD",
  "ci": [
    {
      "run": 47226146455,
      "conclusion": "success",
      "headSha": "2f6f09354f626cd7e2d2b58772b4b99f217ab2e2",
      "status": "completed"
    },
    {
      "run": 47226146359,
      "conclusion": "success",
      "headSha": "2f6f09354f626cd7e2d2b58772b4b99f217ab2e2",
      "status": "completed"
    },
    {
      "run": 47226146335,
      "conclusion": "success",
      "headSha": "2f6f09354f626cd7e2d2b58772b4b99f217ab2e2",
      "status": "completed"
    },
    {
      "run": 47226146130,
      "conclusion": "success",
      "headSha": "2f6f09354f626cd7e2d2b58772b4b99f217ab2e2",
      "status": "completed"
    },
    {
      "run": 47226240514,
      "conclusion": "success",
      "headSha": "cff43c5d05742b4ed3744964760642bfa3521fff",
      "status": "completed"
    }
  ],
  "execution_origin": "CHAT_TOOL_SENTINELX",
  "sentinelx_script_job": "script_job_185855bf9f194999a2d3ab3044b4123e",
  "product_acceptance": false,
  "report": "docs/reports/smartdish/e/performance/QW_P4_PA05_GUARD_FUNCTION_COST_EDU_KO.md"
}
