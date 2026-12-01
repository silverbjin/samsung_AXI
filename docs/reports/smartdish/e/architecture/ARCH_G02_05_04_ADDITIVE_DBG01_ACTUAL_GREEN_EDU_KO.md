# G02-05-04 DBG01 — 실제 Gazebo additive observer loss GREEN
## WHAT / WHY / AS-IS
Source f4945c094e022f9db5995ce48cccb3a9942915b6. Run46385551217 actual job141734853140 and independent QA141737228645 SUCCESS. Previous actual negative RED 46384414498 pre-injection Odom common gap retained; redundant graph removal focused GREEN. New run proves isolated observer loss, not causal proof of prior common Odom gap.
## EVIDENCE / RESULT
ZIP15360946556 SHA 4a7787bb33aa2394fc03c3d2a07e365f55f2fc72e5d4c27a238c44b0c0ec7d10; TAR 9c8860c9ae966f8cc93584738f0d64c6535422d85484685620bf1d0170e58b41; exact 126 hashes checked. QA ZIP15361251030 SHA f736be19f4cd54cbffb2fddfa524820e055ef673aad213e38b8309e3dae49c5b checked.
Actual accepted TO_TABLE UUID df4af953535940cc8a33a9d887f1abca at840617108709ns. Actual measured displacement .3500260536m; only safety child PID11445 SIGTERM at853826651784ns. Original old A CM active/graph OK, Scan .169962s and Odom .002182s at injection. Parent actual last heartbeat expiry age301.398526ms, fault at854064540769ns (237.888985ms after signal); old graph/CM still active, Scan .212437s and Odom .021784s at fault. First fault ARCH_ADDITIVE_REQUIRED_SAFETY_OBSERVER_FAULT at854067023964ns. Real terminal CANCELED at854128727173ns, 61.703209ms after first fault. Postterminal stop_verified at856271038268ns; independent raw zero dwell1.454490642s,31 samples. Actual D cancel request/ACK same UUID, ABORTED, no transfer or second goal; lifecycle ACK3/3, clean cleanup. Expected child exit1, original raw recorder exit0, original child identity unclosed by design, parent terminal/stop closure exact. 119 received heartbeats, 506 derived history rows, 21193 raw recorder rows, 89 physical witness samples. Independent result ACTUAL_GAZEBO_ADDITIVE_OBSERVER_LOSS_CANCEL_PASS; nominal product mission FAIL_EXPECTED, no B nominal waiver.
## TO-BE / HOW
```mermaid
sequenceDiagram
 participant A as Existing A guard
 participant S as Independent safety child
 participant H as Online health candidate
 participant D as D FSM
 participant N as Real Nav2
 A->>S: exact accepted identity
 S->>H: healthy heartbeat
 Note over S: CI SIGTERM observer only
 H->>A: required observer heartbeat expiry
 A->>D: fail closed
 D->>A: exact UUID cancel
 A->>N: cancel actual handle
 N-->>A: CANCELED
 A->>D: raw zero dwell verified ACK
```
## LIMITATION / LESSON
Only CI synthetic isolated additive fault mode; old safety remains authoritative. No Owner or private model. Does not prove pre-accept readiness, actual negative geometry/CM/contact/velocity faults, evidence-only failure isolation, or replacing old guard. Same 7 old A/physics/witness/B/CM files exactly unchanged versus nominal source66ef7a8a. Next request-bound pre-accept readiness/late acceptance proof before any authority switch; G03–G06 remain HOLD/NOT_RUN. No main merge.
