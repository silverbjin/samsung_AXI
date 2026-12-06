# I5 full Owner terminal

{
  "event_id": "35fe21be016e39022d4c619d9abf521b22db11c73b2549c81058597ae39d72aa",
  "kind": "i5_full_owner_terminal",
  "job": "job_88ebcde4a235",
  "claim_id": "MVP_I5_P01_CONTACT_20261205T144737Z-427",
  "run_id": "20261205T144737Z-427",
  "product_commit": "88c6f94e9965d1f334bb12d75da92802a987655b",
  "source_sha": "9badfef2c8743295f3a41515e47f1d5b272e970f",
  "review_sha256": "a9e029252eb24ecada112a1e72f7c883f36dd39865a1234bbb16dfc54c79a560",
  "evidence_sha256": "63363448b363d66827e647a87a3e862941da2a465388f9690ad0005b32080911",
  "review": "HOLD_TERMINAL_REVIEW_INCOMPLETE",
  "next": "READY_MVP_I5_LOADED_SERVER_PHASE_ATTRIBUTION",
  "next_preparation": {
    "classification": "REVIEW_ACTUAL_TERMINAL_RED_WITHOUT_REPEATING_SUCCESSFUL_PHASES",
    "first_error": "RuntimeError('PHYS_CALLBACK:MVP_STOP_ODOM_DDS_LOSS')",
    "review_error": "Traceback (most recent call last):\n  File \"/tmp/smartdish-p01-event-ihn1_t1v/scripts/smartdish_mvp_p01_contact_review.py\", line 81, in <module>\n    if __name__==\"__main__\":main()\n                            ^^^^^^\n  File \"/tmp/smartdish-p01-event-ihn1_t1v/scripts/smartdish_mvp_p01_contact_review.py\", line 29, in main\n    need(term[\"source_sha\"]==a.source and term[\"run_id\"]==a.run and term[\"exit_code\"]==0 and e[\"first_error\"] is None,\"P00 exact successful terminal\")\n  File \"/tmp/smartdish-p01-event-ihn1_t1v/scripts/smartdish_mvp_i5_full_owner_review.py\", line 9, in need\n    if not ok:raise ValueError(why)\n              ^^^^^^^^^^^^^^^^^^^^^\nValueError: P00 exact successful terminal\n",
    "next_detail": "I5_P01_TERMINAL_RED_REVIEW",
    "local_dispatch": false,
    "product_acceptance": false,
    "physical": "HOLD",
    "ai_calls": 0
  },
  "dispatch_authorized": false,
  "product_acceptance": false
}
