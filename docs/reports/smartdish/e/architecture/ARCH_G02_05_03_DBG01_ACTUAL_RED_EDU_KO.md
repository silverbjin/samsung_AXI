# ARCH-G02-05-03 DBG01 — actual common Odom freshness RED
## WHAT / WHY / AS-IS
Source 5d30e4fd7646ee8deb9d3e041dec17eda6b84955; actual run 46375197222 jobs 141700973016, 141705294503 both fail. Existing live safety guard unchanged; independent safety observer read-only. Actual TO_TABLE succeeded, LOAD/actual synthetic PyTorch/staff approval succeeded, TO_RETURN failed.
## PROBLEM / EVIDENCE / ROOT CAUSE
ZIP 15356851694 SHA256 4fb254789a78181f88bf2eb539b56ee17aefd565709cd3fb1f3e3d91ada7f021; TAR 39f0d2fa2cfc6ea8112d52e690f288990f0cd6089255ab404a2355bfe5dac302, exact 136 inner hashes checked. QA ZIP 15356921600 SHA 4cbd6d3b2afcebdb1ec4ad482265a64611ee6bb1f5b150c14fcfa4bb3d4265ff; nominal review rejected ARCH_SAFETY_EVENT_COUNT, expected 9, observed 6 (correct RED).
At first-fault steady 654369562095 ns: graph_ok true, CM active age .045305697s; scan age .019199102s; old odom age .301013543s > .3s. Independent safety at 654366493454 ns: same Odom header 138900000000, age .303065282, ODOM_FRESHNESS FAIL + ACTUAL_VELOCITY_LIMIT MISSING (not speed violation). First new observer fault 3.068641ms before existing fault receipt, all prior active candidate samples clean; one failing snapshot. Raw recorder received adjacent original Odom stamps 138900000000 and 138920000000 at 654063930261 and 654363887819 ns (gap .299957558s). A raw stop callback gap .30167s near same original stamps. Clock original sim advances 20ms across this wall interval; max raw clock receipt gap .069074682s; common simulation/transport delay, not proved CPU or exact Gazebo publisher scheduling. Main loop tail max runtime_step 14.003ms, motion_gate 8.129ms, witness_sample 1.037ms; no single .3s A callback in recorded tail. Do not infer exact clock/publisher root cause or adjust wall freshness.
## ACTUAL FAIL-CLOSED
Actual accepted UUID 90c71f9d3bea41d6b67fce6be105b6d5, same D cancel request/result, real CANCELED at 654402416354 ns (32.854259ms after first-fault receipt); stop_verified 656366597673 ns (1.997035578s), independent raw zero dwell 1.363472567s across 21 samples. D ABORTED, cancel drained, nav quiescent, no third goal. Lifecycle ACK 3/3, all writers exited, supervisor cleanup clean. No nominal pass and no new guard authority.
## TO-BE / HOW
```mermaid
flowchart LR
 G[Gazebo / bridge] --> A[Existing A Odom guard]
 G --> S[Independent safety shadow]
 G --> R[Raw recorder]
 A -->|actual exact UUID cancel| N[Nav2 terminal and stop]
 S --> Q[Failure comparison only]
 R --> Q
 N --> Q
```
New hypothesis: incremental shadow CPU/DDS work may contribute to common resource pressure in CI; red actual wall/sim ratios approx .41 unloaded and .284 loaded, previous green .53/.42; runners differ, not causal proof. Optimize only provably redundant work, preserve all callbacks, all data and all safety thresholds. A contact trace 102351 hits, 5 unique (topic,pair). Local actual raw logical first 64MiB (49843 rows, 67108919 bytes) compression benchmark per-row CPU .4463/.4037s vs 64KiB batch .3931/.3923s, exact logical SHA 8a9b109fceda5bc4943a6c7da4db702dfb0fe25aa574f091fda5697be9c2cbeb and gzip SHA 99ce1aa0f0b14a9e7e860d4147df2cc42389967aaeb5998b1816405cac054c49 identical. This is local microbenchmark, not Gazebo effect.
## TEST / RESULT / LIMITATION / LESSON
Raw received=written=340090 drop0, derived 7011 drop0, heartbeat 3136 sent=received, max receive gap .172685s. Both children exit0. Existing strict nominal B/observation/safety QA fail as intended. Add separate RED-only independent audit; never reuse as nominal PASS. Add bounded contact pair memoization, batched raw writer with original ordered bytes, focused replay/ROS regression, read-only resource diagnostics before targeted actual retry. No environmental/kernel settings, no timeout increase or safety relaxation. No owner run, main merge or G03.
