# I5 full Owner terminal

{
  "event_id": "0d549be8c511e4d2e7ba06e791d2534209766135fde206bde42bfcb49336569d",
  "kind": "i5_full_owner_terminal",
  "job": "job_15eb43b53a24",
  "claim_id": "MVP_I5_P00_20261205T140200Z-425",
  "run_id": "20261205T140200Z-425",
  "product_commit": "6d533db4459b46baf06e84f8727889342d7c1c9e",
  "source_sha": "5a77f4e121097db14944fa4bdc1b3ebafd9a5e20",
  "review_sha256": "3065773c481da0ddc55a2f3289258043c55d2f3c81a5d817bee4a8663f673527",
  "evidence_sha256": "7d6d1b645bcce47fcbaee826caa9acbb60f22c881f6b9d3d1566b60a03667077",
  "review": "HOLD_TERMINAL_REVIEW_INCOMPLETE",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",
    "first_error": "RuntimeError('PHYS_CALLBACK:MVP_STOP_ODOM_DDS_LOSS')",
    "review_error": "Traceback (most recent call last):\n  File \"/tmp/smartdish-p00-event-k1gve24f/scripts/smartdish_mvp_p00_native_product_review.py\", line 54, in <module>\n    if __name__==\"__main__\":main()\n                            ^^^^^^\n  File \"/tmp/smartdish-p00-event-k1gve24f/scripts/smartdish_mvp_p00_native_product_review.py\", line 29, in main\n    need(term[\"source_sha\"]==a.source and term[\"run_id\"]==a.run and term[\"exit_code\"]==0 and e[\"first_error\"] is None,\"P00 exact successful terminal\")\n  File \"/tmp/smartdish-p00-event-k1gve24f/scripts/smartdish_mvp_i5_full_owner_review.py\", line 9, in need\n    if not ok:raise ValueError(why)\n              ^^^^^^^^^^^^^^^^^^^^^\nValueError: P00 exact successful terminal\n",
    "next_detail": "I5_P00_TERMINAL_RED_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}
