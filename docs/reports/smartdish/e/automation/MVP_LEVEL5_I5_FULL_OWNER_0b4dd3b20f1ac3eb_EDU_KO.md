# I5 full Owner terminal

{
  "event_id": "0b4dd3b20f1ac3eb2af28845c844795a41ae116e65c7271b15210da037e67f9c",
  "kind": "i5_full_owner_terminal",
  "job": "job_46e00d2cfa3b",
  "claim_id": "MVP_I5_P05_20261206T082000Z-433",
  "run_id": "20261206T082000Z-433",
  "product_commit": "1c740c77c061e31d244b7fc49478b4e8a151259c",
  "source_sha": "3cf3f1973b8e024fc33b1431d1b5111b916e1e4a",
  "review_sha256": "b68d89e3aa21974f9190ec481f0c038bdec770474f1ab10024197d4f6fd1007d",
  "evidence_sha256": "491140ea063a781a34b61ec941c25b8b6934c5353f43bf66f72dd0c3587031d2",
  "review": "HOLD_TERMINAL_REVIEW_INCOMPLETE",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",
    "first_error": "RuntimeError('ARCH_STARTUP_DATA_CHILD')",
    "review_error": "Traceback (most recent call last):\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/rtf80-r02-release-WiAwo2/repo/scripts/smartdish_mvp_p01_contact_review.py\", line 142, in <module>\n    if __name__==\"__main__\":main()\n                            ^^^^^^\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/rtf80-r02-release-WiAwo2/repo/scripts/smartdish_mvp_p01_contact_review.py\", line 29, in main\n    need(term[\"source_sha\"]==a.source and term[\"run_id\"]==a.run and term[\"exit_code\"]==0 and e[\"first_error\"] is None,\"P00 exact successful terminal\")\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/rtf80-r02-release-WiAwo2/repo/scripts/smartdish_mvp_i5_full_owner_review.py\", line 9, in need\n    if not ok:raise ValueError(why)\n              ^^^^^^^^^^^^^^^^^^^^^\nValueError: P00 exact successful terminal\n",
    "next_detail": "I5_P05_TERMINAL_RED_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}
