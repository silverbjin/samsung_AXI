# I5 full Owner terminal

{
  "event_id": "98bf4a82a6a4aec72b3ca85e6f24da809875d3f71674b9f80259dc776ba0ba37",
  "kind": "i5_full_owner_terminal",
  "job": "job_1686bc2c8a1e",
  "claim_id": "MVP_I5_P05_20261206T065100Z-432",
  "run_id": "20261206T065100Z-432",
  "product_commit": "8ba7e6c31e722e423cdbcaf80eeade523826f4ad",
  "source_sha": "3eb3198d1eaa4fa69a9a6d96393ed7de5d2d3e0f",
  "review_sha256": "6feefb4ad05109f321b21ebc982143114b2c11cf75f81b899f2cad1ee2755071",
  "evidence_sha256": "c323cd4337986ef7982e85fd7f4a7bec7960d0cf6f343684551881c29d6d38d3",
  "review": "HOLD_TERMINAL_REVIEW_INCOMPLETE",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",
    "first_error": "RuntimeError('ARCH_STARTUP_DATA_CHILD')",
    "review_error": "Traceback (most recent call last):\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/i5-p05-release-preflight-WZyZ4g/repo/scripts/smartdish_mvp_p01_contact_review.py\", line 142, in <module>\n    if __name__==\"__main__\":main()\n                            ^^^^^^\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/i5-p05-release-preflight-WZyZ4g/repo/scripts/smartdish_mvp_p01_contact_review.py\", line 29, in main\n    need(term[\"source_sha\"]==a.source and term[\"run_id\"]==a.run and term[\"exit_code\"]==0 and e[\"first_error\"] is None,\"P00 exact successful terminal\")\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/i5-p05-release-preflight-WZyZ4g/repo/scripts/smartdish_mvp_i5_full_owner_review.py\", line 9, in need\n    if not ok:raise ValueError(why)\n              ^^^^^^^^^^^^^^^^^^^^^\nValueError: P00 exact successful terminal\n",
    "next_detail": "I5_P05_TERMINAL_RED_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}
