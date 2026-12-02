# Level 5 — RTF51 recovery continuation v2 (2026-12-02)
## Audit
Main 0a6cbb4da1f2174b3806ca846e77ef8a1ea4b014, product 9b2ed56fa19ff732cd4a146842490d87b458dddd, controller 0c97c14e7416c3ea071d2aa24ba9460b13b5b525. Latest real verify 46683570031 failed RECORDER_RECEIPT; artifact 15506676231. Prior repair 46683396467 success; integrate skipped. Existing RTF80 watcher only recognizes the original registered successor. RTF51 recovery has explicit verify/integrate dispatch but no independent recovery reconciliation. Copilot CLI previous diagnosis proved, general autonomous code generation not proven.
## Scope / gates
- L5-01 audit: preserve existing exact evidence chain, goal ACTIVE, no motion, no paid AI.
- L5-02 register latest actual RED against exact source/run/artifact digest; bounded trusted recipe only; no arbitrary agent edits.
- L5-03 fix candidate callback signature (one message argument, bind topic/type by closure), signal once per process; print separate receipts and preserve raw failure diagnostics; hypothesis not claimed causal before actual verification.
- L5-04 add independent event/schedule reconciliation for missing repair/verify/integrate dispatch, fail closed on unknown RED, unique run identity and no identical retry. Avoid concurrent duplicate dispatch with existing chain; require proof before any product write.
- L5-05 independent actual Jazzy DDS fixture, 51 topics x 3 rows, two independent processes, 0 drops, exact wire bytes and original hashes. L0 tests and negative routes. CI-only not owner goal.
- L5-06 after verified PASS only, automatically execute existing product integration successor and verify actual product commit/receipt; no motion or RTF80 acceptance.
## Exit
End-to-end actual recovery PASS plus successor commit required. Unknown failures remain ACTIVE_BLOCKED, not success. No infinite retry, no paid API, no changes to product safety/thresholds. Branch review before main deployment. All failures and limitations recorded.
