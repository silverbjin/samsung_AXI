# P4 Native Owner GUI 정지구간 RTF 검수

기존 Python A(300014)와 Native B 재검수(300016)의 실제 Gazebo 통계 30초 구간을 비교했다. Native RTF 55.455440436% → 59.286976135%, +3.831535699%p. B 초기(300015)는 IPC_BACKPRESSURE, 수신206/전달205에서 fail-closed 종료. 원인 규명 확장 없이 수신 전용 bounded pump만 수정, A 유지. B는 수신/commit/accept 39252, QoS0, queue 12/128, input health 578 PASS, A health 590 PASS. 아카이브 126/134 내부 파일 검증, 정규화 fingerprint 일치, source diff 허용 Native 경로와 QA/문서만. A/B 모두 기존 P3_SHUTDOWN_RED 보존, 잔류0. 이 결과는 실제 제품 GUI 정지 구간 비교이며 전체 미션 RTF는 미측정이다. 후속은 동일 baseline B1의 3-leg loaded route와 단일 Native factor 비교이며 MPPI2000, 안전 및 P3 formal HOLD 보존. 과거 103건 record-only.

{
  "scope": "MATCHED_OWNER_GUI_STATIONARY_ONLY",
  "receipt_sha256": "93c3967d3fab61cc26ca4729b69ff0557a50b0e37d916c16f83f508d34277cd2",
  "receipt_path": "docs/reports/smartdish/e/performance/evidence/p4_native_owner_pair/retry_pair_review.json",
  "baseline_source": "6f5dabb6ce36f76d571670fc324db3e5c4b04b89",
  "baseline_run": "20261203T235627Z-300014",
  "candidate_source": "15a533742cbd727013dbf08478d9a0b4a23a3af1",
  "candidate_run": "20261204T000224Z-300016",
  "baseline_rtf": 0.55455440436061,
  "candidate_rtf": 0.5928697613487945,
  "delta_pp": 3.8315356988184557,
  "native_received": 39252,
  "decision": "READY_NATIVE_ROUTE_COMPONENT_QUALIFICATION",
  "full_mission_rtf": "NOT_MEASURED",
  "job": "job_b0ea2fa0173a",
  "product_acceptance": false,
  "goal_pass": false,
  "report": "docs/reports/smartdish/e/performance/QW_P4_NATIVE_OWNER_GUI_STATIONARY_RTF_EDU_KO.md"
}
