# RTF04 CI 실제 제품 OFF PASS → RTF05 자동 개발 재개

{
  "source_sha": "c64477fe378084a1c8b88101498360eeec51125d",
  "run_id": 46783003988,
  "terminal_artifact": {
    "id": 15558453470,
    "digest": "sha256:fb40f85453673c9deb982b03e3a935eeab0b05e3363ae43b265a3b4123207fed",
    "name": "rtf04-terminal-46783003988"
  },
  "qa_artifact": {
    "id": 15558323665,
    "digest": "sha256:fe0f3410d9ddfcc29772db666823563de829db266ade433924ef3a0bf1694cb3",
    "name": "rtf04-native-off-qa-46783003988"
  },
  "off_artifact": {
    "id": 15558527888,
    "digest": "sha256:d5af763987236f9383452a0b025bad2d12a542b5765ea407f0212bb81c59c9a5",
    "name": "rtf04-native-off-46783003988"
  },
  "proof": {
    "tar_sha256": "9f2b627ca6d00a683eaaed38c8c67ab3cb0fec6512fd617237f251debb584427",
    "internal_files": 146,
    "qa": {
      "e_independent_qa.json": "E_INDEPENDENT_CI_PRODUCT_AI_OFF_PHYSICAL_QA_PASS",
      "arch_shadow_review.json": "OBSERVATION_INTEGRITY_PASS",
      "arch_safety_live_review.json": "NOMINAL_SHADOW_COMPARISON_PASS",
      "mode_gate.json": "G03_OFF_PASS",
      "startup_review.json": "PERF06_OBSERVER_STARTUP_ORIGINAL_PASS",
      "scan_ingress_review.json": "PERF06_ACTUAL_SCAN_INGRESS_PASS",
      "native_archive_review.json": "RTF04_NATIVE_ARCHIVE_PARITY_PASS"
    }
  },
  "goal_pass": false,
  "owner_acceptance": "HOLD",
  "motion_authorization": "NONE",
  "controller_run": 46785287847,
  "controller_sha": "504af2e84e389ef5a09fa762555e7be28fc3466f",
  "historical_replay": {
    "result": "RTF05_OFFLINE_TF_RECONSTRUCTION_PASS",
    "source_sha": "447e5995046f7d9c8de25cee938aadd58861f7aa",
    "run_id": "46430062898",
    "safety_rows": 8489,
    "tf_rows": 4245,
    "logical_sha256": "6c6460798858cf01f04b317e9eea8db322d64835e0f85eccf4fec0595d5ca71f",
    "history_sha256": "59c76824900c62bf3f9168c3ce4658ad97d5d826e984e06dd35025194e1c39b6",
    "snapshot_sha256": "267e218ea11d60731635ad713d276d4670901029f00d337cfaea980d17fd2f30",
    "motion_authorization": "NONE",
    "runtime_activation": false,
    "goal_pass": false,
    "original_artifact": {
      "id": 15385685346,
      "digest": "sha256:603eeb4e088dffa3cb4ef4d2ec9edfc2a4d1b2414722afb632c661fe35ff5d5b",
      "name": "e-arch-g03-off-46430062898"
    }
  },
  "successor": "RTF05_OFFLINE_TF_EVIDENCE_CANDIDATE"
}

RTF05 offline reconstruction code and tests published. No runtime activation, no Owner PASS, no RTF80 measured. Independent exact successor verification required.
