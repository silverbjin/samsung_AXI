# PA05 — Owner Guard Writer 절대 비용 선별

실제 B1 TO_RETURN Guard 152,426행(96,145,469 bytes)을 기존 JSON 옵션과 line-buffered write로 재생했다. 원본 전체 SHA256을 기존 원장과 대조하고 선택 범위의 재생 결과 SHA256 일치를 검증했다. 인코딩 및 쓰기 wall time 합계 약 1.310초로, 기존 +3%p 선별 기준 약 19.08초에 미달한다. 이는 writer 단독 오프라인 측정이며 실제 제품 critical-path 효과를 보증하지 않는다. Guard 평가·실시간 안전·STOP·증거 flush 정책 변경은 하지 않는다. Writer 단독 후보 PARK. 다음은 Owner Guard의 tf_check, sync_scan, graph/lease snapshot 및 step 호출 경계의 실제 함수 비용을 기존 원본/격리 무주행 자료로 분리하는 읽기 전용 분석이다. 측정 없는 주기 감소나 안전 체크 생략은 금지한다.

실행 주체는 직접 SentinelX 호출이다. 자동화 cycle/AI repair를 산입하지 않는다.

{
  "scope": "ACTUAL_RAW_GUARD_WRITER_COST_SCREEN_NOT_LIVE_CRITICAL_PATH",
  "result_sha256": "76b475e56e2e6a5b245dac7d4e397d20036b20cf1c0eb26dd3656ff9f4f30bbd",
  "source_sha256": "2ba9620f249e597856c285794dad663f3d2c1359f1eb2245ec9c35ca3f39ba42",
  "rows": 152426,
  "bytes": 96145469,
  "exact_bytes": true,
  "wall_s": 1.3101345610000001,
  "decision": "PARK_WRITER_ONLY_SUBTHRESHOLD",
  "execution_origin": "CHAT_TOOL_SENTINELX",
  "sentinelx_script_job": "script_job_e51d6b41f6e14973baa3286a7a8f843d",
  "reproduction_script": "scripts/smartdish_qw_p4_guard_writer_screen.py",
  "script_scope": "PARAMETERIZED_REPRODUCTION_OF_DIRECT_SCREEN_NOT_SEPARATELY_EXECUTED",
  "product_acceptance": false,
  "report": "docs/reports/smartdish/e/performance/QW_P4_PA05_GUARD_WRITER_COST_EDU_KO.md"
}
