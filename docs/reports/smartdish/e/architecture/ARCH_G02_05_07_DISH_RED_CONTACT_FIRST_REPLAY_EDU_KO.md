# G02-05-07 — dish negative RED original artifact forensic replay (v2)
## WHAT / WHY
Original actual Run [46418573879](https://github.com/silverbjin/samsung_AXI/actions/runs/46418573879), source e56715ba08077737344f69ba1e1e09f18da6d1d3. actual job141847503459 SUCCESS (expected-failure job wrapper only), independent QA141850859512 FAIL DISH_NEGATIVE_FIRST_FAULT. Do not rerun a full mission blindly. Direct original ZIP download and local analysis:
- Artifact15377214635 ZIP SHA256 59ecb05a53e7188219fa0edacc982cd76ff7e4c9be3a3852473b2e1c5cafa58d; TAR 4f1808f1dad826fd3a76d91c96460ea506885a4a96e45bbbb7b4958bbe8a4767 and exact 141 indexed files verified (142 files incl index).
- QA Artifact15376969905 ZIP SHA256 98108020e30aa185d31bc76105e35c458f18eb8834b43ebb68c7ac66701668cb. Original failure verdict retained.
## HOW / causality (steady ns unless sim explicitly)
| Event | Value |
|---|---:|
| Actual accepted TO_RETURN | 336388562077 |
| Injection request | 380154295732 |
| Gazebo service ACK received | 380669750385 |
| Raw contact DDS first receipt seq191096 | 380670189900 |
| Existing first fault CONTACT_UNEXPECTED | 380678348181 |
| Candidate contact detection seq3294 | 380718514554 |
| Exact goal terminal CANCELED | 380719283461 |
| Candidate dish relative metric FAIL seq3295 | 380768614175 |
| Stop verified | 382479634488 |
Actual mast–dish_02 collision first sim_ns 95123000000; collision IDs143/173, dish entity169 (distinct collision and model IDs), 46 unexpected old contact rows. ECM pair and actual exact first tick corroborate. Physical perturbation lifted top dish near mast; contact-first is the observed mechanism, not a proof of isolated dish-relative-only hazard. Old Witness last paired measurement remained nominal; shadow relative z_error .14556769058246466m only after CANCELED. No first-fault relabel or shadow causal cancellation claim. Existing guard canceled correct UUID 3233e8767b3f4121adbaa91b33881a7e in 40.93528ms; raw postterminal zero dwell 1.323921061s/27 samples; D ABORTED; no extra Goal/transfer/capture/AI request after fault; all3 lifecycle ACK, child exits, clean cleanup. Raw 193908 records logical SHA d0b0c4204f26d6b36be6ef58cdf5321a09c3e20850f20adccfea61d728953092; history3334 logical SHA b12359d629e8b409ce3542ef9ccee4cfac984ec9b216de6cffeb8b0b1a9aa4d9. Local verifier checked whole logical hashes, CDR content hashes for matching contact topic in injection-to-fault interval and scoped names (not full ROS CDR deserialization), ECM corroboration, exact identity/cancel/stop.
## Impact Card (v2)
| Item | Impact | Evidence/result |
|---|---|---|
| R3 actual moving unexpected contact | CHANGED_RUNTIME observation, original guard authority unchanged | NEW_PASS scoped existing guard cancel + candidate detection; not independent authority |
| R3 actual isolated dish pose-only hazard | UNKNOWN / original FAIL | original dish gate remains FAIL; no old pose violation prior to cancel; do not repeat blindly |
| R5 QA entity ID comparison | CHANGED_LOCAL | wire IDs strings 159/164/169 vs actual model ints; exact canonical conversion only, rejects mismatch/duplicate/noncanonical. No physical code change |
| R4/R8 recorder/QA | CHANGED_LOCAL offline reviewer only | reuse original bytes; no controller/runtime change; no nominal B PASS |
## TEST / RESULT / LIMITATION
Local offline audit on exact extracted archive completed ACTUAL_CONTACT_FIRST_OLD_CANCEL_AND_SHADOW_DETECTION_PASS. Six focused checks of canonical ID boundary and wrong first fault executed locally. New reusable offline CLI uses existing strict intake; local run used independently extracted/hashed archive then audit() directly, not CLI wrapper. The new unit test file and original dish reviewer one-line correction still require remote focused syntax/test confirmation; no new full mission. Source code changes QA only. Original dish gate remains RED and release HOLD. Do not claim new Safety authority proven, nominal mission PASS, G02 complete, or B nominal strict PASS. Next: v2 per-predicate impact cards; keep unchanged old guard, decide whether any changed live predicate requires further actual evidence; G02-06 independent evidence isolation without bypass, then G02-07 mode-aware E composition. No user action or main merge.
