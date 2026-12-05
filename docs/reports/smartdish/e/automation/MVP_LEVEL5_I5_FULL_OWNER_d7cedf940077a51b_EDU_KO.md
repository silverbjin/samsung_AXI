# I5 full Owner terminal

{
  "event_id": "d7cedf940077a51b34f5713b19a21ae048a912cec4ef53beff02f1d2eb32c08b",
  "kind": "i5_full_owner_terminal",
  "job": "job_6c598fd7bd9b",
  "claim_id": "MVP_I5_P00_D05_20261205T140839Z-426",
  "run_id": "20261205T140839Z-426",
  "product_commit": "4b4a8c1265a783af6088e3ddacf76927785081b3",
  "source_sha": "be9e2cb56dc955e7b4690f5582d57dc9021285fd",
  "review_sha256": "028e518ab981d58d7b37d217f0c6b217e3cc8b130f4de09abd5c3b71636d1a71",
  "evidence_sha256": "39771af5fccd22a90a2077442eae458a5cfde8ee2930e23380d1fc18a7b25604",
  "review": "HOLD_TERMINAL_REVIEW_INCOMPLETE",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",
    "first_error": null,
    "review_error": "Traceback (most recent call last):\n  File \"/tmp/smartdish-p00-event-lt1tmypc/scripts/smartdish_mvp_p00_native_product_review.py\", line 62, in <module>\n    if __name__==\"__main__\":main()\n                            ^^^^^^\n  File \"/tmp/smartdish-p00-event-lt1tmypc/scripts/smartdish_mvp_p00_native_product_review.py\", line 55, in main\n    need(q[\"requested_history_depth\"]==depth and len(sub)==1 and sub[0][\"qos\"][\"depth\"]==depth,\"P00 effective reader depth\")\n  File \"/tmp/smartdish-p00-event-lt1tmypc/scripts/smartdish_mvp_i5_full_owner_review.py\", line 9, in need\n    if not ok:raise ValueError(why)\n              ^^^^^^^^^^^^^^^^^^^^^\nValueError: P00 effective reader depth\n",
    "next_detail": "I5_P00_TERMINAL_RED_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}
