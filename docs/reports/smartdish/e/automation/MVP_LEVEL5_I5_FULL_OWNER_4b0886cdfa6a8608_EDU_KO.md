# I5 full Owner terminal

{
  "event_id": "4b0886cdfa6a86083a10447def553774901ba21776bdbaaea87c77fbbff6efec",
  "kind": "i5_full_owner_terminal",
  "job": "job_ea38ba678a0e",
  "claim_id": "MVP_I5_STEP2MS_20261206T132702Z-434",
  "run_id": "20261206T132702Z-434",
  "product_commit": "78207f04fa79e4a69a8016cbc3aa488320c76471",
  "source_sha": "b67d5fe3726b37566d1a4faf6f637b686a412f0e",
  "review_sha256": "49f45a7684717aa5bfb84974b5b378177757c4b11a9083a0d62599a9329dcf28",
  "evidence_sha256": "42a5e4b83b40c49389235f7ebf12210514065901742e09acfe0130fedc3af5f6",
  "review": "HOLD_TERMINAL_REVIEW_INCOMPLETE",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",
    "first_error": "RuntimeError('E_MOVING_SENSOR_OR_GRAPH')",
    "review_error": "Traceback (most recent call last):\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/step2ms-release-RBgO1Y/repo/scripts/smartdish_mvp_p01_contact_review.py\", line 146, in <module>\n    if __name__==\"__main__\":main()\n                            ^^^^^^\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/step2ms-release-RBgO1Y/repo/scripts/smartdish_mvp_p01_contact_review.py\", line 29, in main\n    need(term[\"source_sha\"]==a.source and term[\"run_id\"]==a.run and term[\"exit_code\"]==0 and e[\"first_error\"] is None,\"P00 exact successful terminal\")\n  File \"/home/jinho/.local/state/smartdish-rtf-stage-evidence/step2ms-release-RBgO1Y/repo/scripts/smartdish_mvp_i5_full_owner_review.py\", line 9, in need\n    if not ok:raise ValueError(why)\n              ^^^^^^^^^^^^^^^^^^^^^\nValueError: P00 exact successful terminal\n",
    "next_detail": "I5_STEP2MS_TERMINAL_RED_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}
