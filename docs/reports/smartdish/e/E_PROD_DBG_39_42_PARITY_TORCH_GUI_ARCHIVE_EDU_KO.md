# DBG39~42 — 실측 증거 재사용 및 인수 아카이브 경계 개선

## DBG39/40 actual CI L1
PIN 657362b75e0b6e1baf0685fcf2aed7b4943f2b01, L0 Run 46346907266 24+140=164 PASS, historical final-stop RED reproduced. L1 Run 46346907330, artifact 15344835868, ZIP SHA256 58fd127099e3a314b2473d084c79ca695a2cc64489fa9e1974691cc87d274768, complete 16/16 hashes verified. Same Owner installed origin verifier 31 records (including launch/entrypoints), /usr/bin/python3, pinned isolated CPU torch 2.5.1+cpu / vision 0.20.1+cpu / numpy1.26.4 / PIL10.2.0. Actual DDS request/capture/image; RGB SHA 4512e1a128e2745fe66720d0175b0963203e146139e3b484a3569ae66d1b683e, UNSTABLE 0.7500000596046448, exactly one real inference despite duplicates, C child exit0. Synthetic checkpoint SHA 8d9b0eb4933a6c7f186c192e0612a02974dce3f7aeca7b90e33821151e5cbd79. No training, no private weights, no accuracy or actual Gazebo synthetic L2 claim.

## DBG41 reuse actual R4 raw evidence
Run 46341019152, feature e2afd5200e4addf3517e349394570dfd2964b2c3. ZIP API digest, TAR sidecar, complete 120/120 internal indexes per slot independently verified from actual downloaded archives. All three actual UI completed, started, staff_test_click and preview true; threshold set/get confirmed, request, preview_ready, staff_confirm sequence. Each 21 launch children, all expected exits: Gazebo wrapper -2 after SIGINT (documented policy), bridge/others 0. Lifecycle ACK3/3 each, supervisor exit0, no residual or forced kill. 63/63 launch child reviews. CI Xvfb not WSLg user GUI; C was double, actual C process separate L1 verified above. Do not repeat physical cold runs solely to establish this evidence.

|slot|Artifact|TAR SHA256|
|---|---|---|
|1|15342970183|7ffa862277ad061ee85f2c2ccc2614c59e78cfbdb89d9d7877f2c06c40158e21|
|2|15342064226|451de3709f0cf6d7779d32dca2e7ca342b4e53682ba1d12976429dc79391d6b0|
|3|15343180507|efdd8ea9b683e134fcd545d7d8cbe44fe9eabd423b022035895ba9b894809b9b|

## DBG42
Existing diagnostic wrapper default synthetic only. Add explicit private diagnostic mode --run with exact release PIN precheck; share invocation run ID across wrapper, bootstrap, owner. Preserve user consent and checkpoint gate. Mode-specific nested receipts and independent QA verdict required; reject cross-mode artifacts, maintain private payload exclusion, early failure wrapper archive and SHA even without download. A packaged candidate is not L3 approval. Residual live writers never archived as complete; wrapper preserves stable fallback logs, missing nested data explicitly marked. No private model execution during development. L0 pending.
