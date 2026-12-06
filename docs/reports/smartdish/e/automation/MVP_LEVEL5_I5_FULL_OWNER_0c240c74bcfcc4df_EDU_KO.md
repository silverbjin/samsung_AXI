# I5 full Owner terminal

{
  "event_id": "0c240c74bcfcc4dfc37ba45e77815c5ab02c1dbc91b18799d8f5ac5a1b911f62",
  "kind": "i5_full_owner_terminal",
  "job": "job_ac0ed84206c9",
  "claim_id": "MVP_I5_P03_20261205T232828Z-430",
  "run_id": "20261205T232828Z-430",
  "product_commit": "1c21027b89605830745f184dc14155fad6e27362",
  "source_sha": "c42f2a2d2ba0bb70bfe123b56bad491f876a1641",
  "review_sha256": "c284d2f6fd457ab77bd685c04f40ddc7c3bd81d9c36fd75feeae3cee82f894a4",
  "evidence_sha256": "df56233742eee855bc7d73c5ce5742452ada5c15e23fdae1eaec9db409e0441b",
  "review": "HOLD_TERMINAL_REVIEW_INCOMPLETE",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",
    "first_error": "E_LAUNCH_WRITERS_NOT_QUIESCENT",
    "review_error": "Traceback (most recent call last):\n  File \"/tmp/smartdish-p03-event-7in38v1h/scripts/smartdish_mvp_p01_contact_review.py\", line 116, in <module>\n    if __name__==\"__main__\":main()\n                            ^^^^^^\n  File \"/tmp/smartdish-p03-event-7in38v1h/scripts/smartdish_mvp_p01_contact_review.py\", line 29, in main\n    need(term[\"source_sha\"]==a.source and term[\"run_id\"]==a.run and term[\"exit_code\"]==0 and e[\"first_error\"] is None,\"P00 exact successful terminal\")\n  File \"/tmp/smartdish-p03-event-7in38v1h/scripts/smartdish_mvp_i5_full_owner_review.py\", line 9, in need\n    if not ok:raise ValueError(why)\n              ^^^^^^^^^^^^^^^^^^^^^\nValueError: P00 exact successful terminal\n",
    "next_detail": "I5_P03_TERMINAL_RED_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}
