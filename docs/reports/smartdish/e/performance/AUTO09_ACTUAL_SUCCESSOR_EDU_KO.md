# AUTO09 실제 연속 개발 검수

{
  "controller_run": 46602028789,
  "source_sha": "d860f755a540c4c205165f686473b8043d2a7f2c",
  "code_sha256": "34cb6ad1fa0b779d36406ea3c525ebe4b0580a4e663c105384a44d0e33a5c679",
  "scope": "READ_ONLY_ACTUAL_RED_DIAGNOSTIC_CANDIDATE",
  "motion_authorization": "NONE",
  "owner_acceptance": "HOLD",
  "verified_source": "d476e2e1e6832df43449f750fcdf0dc616f4927e",
  "successor_run": 46602256069,
  "seal_recovery_run": 46602803727,
  "result": "PASS_ACTUAL_RED_READ_ONLY_DIAGNOSTIC",
  "next": "PERF06_SCAN_PATH_DIAGNOSIS_REQUIRED",
  "evidence": {
    "scope": "READ_ONLY_ACTUAL_RED_GATE_INPUT_NOT_CAUSAL_PROOF",
    "source_sha": "eef14ddc7f058710b84b76f21cf70b96edd7eaff",
    "run_id": "46598530813",
    "artifact_id": 15463202120,
    "zip_sha256": "ebaa9bd58f01b24dd81d863b1e8c797925052bc107cc653fdd1508415463ceaa",
    "tar_sha256": "0fc86d2997ad668bcd1e62c6ea13606a019cfadb1633821f1a31d2bcb46195d1",
    "internal_files": 132,
    "first_fault_ns": 551990908181,
    "gate_input": {
      "graph_ok": true,
      "scan_age_s": 0.8007613890000584,
      "odom_age_s": 0.018940954000072452,
      "scan_limit_s": 0.8,
      "odom_limit_s": 0.3
    },
    "leg": "TO_RETURN",
    "goal_uuid": "17462f41a0344789a204a56f333a7af6",
    "accepted_to_fault_ms": 186299.755357,
    "startup_admitted_ns": 210333932447,
    "last_stop_odom_before_fault_ms": 22.762318,
    "next_stop_odom_after_fault_ms": 90.596772,
    "original_first_fault_sha256": "59c80c2b448a81ffc4c2dd38afeb3f10727e728ba969c9a5b5f81e714f12b7f4",
    "motion_authorization": "NONE",
    "owner_acceptance": "HOLD"
  },
  "automatic_runtime_patch_authorized": false
}

두 독립 검수의 원본 입력 및 구현 코드 동일. GitHub 기본 success 조건으로 누락된 seal만 복구. 실제 제품 수락 또는 안전 변경 아님.
