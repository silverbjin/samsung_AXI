# ARCH-G02-05-01 — 실제 원본 Pose/TF 안전 정합 분리 (실행 전)
## WHAT / WHY / AS-IS
G02-04 actual pass observed current exact TF temporarily unavailable during motion 128 sampled times, while old historical witness still passed. Existing witness requires original pose age .5s and unresolved sim gap 250ms; current raw geometry must not wait behind historical TF join.
## PROBLEM / EVIDENCE / ROOT CAUSE
Run 46369996646 actual archive and B QA confirmed. Moving missing current edge always odom_to_base (and composed map_to_base); map_to_odom available. At exact raw headers, 623 odom_to_base quaternion signs differ but sign-invariant rotation component residual <=4.72e-16, translation residual 0. This is not registration error. Ten robot raw snapshot origin misses only before mission, none active; independent DDS listener coverage not source-send completeness.
## TO-BE / HOW
```mermaid
flowchart TD
 P[Latest original robot pose] --> G[Current geometry evaluation]
 P --> T[Current exact TF query]
 T -->|exact| C[Check original pair registration]
 T -->|pending| R[Recent original exact pair age and sim lag]
 C --> S[Shadow report only]
 R --> S
 G --> S
 S --> O[Existing live guard unchanged]
```
Candidate RegistrationWindow bound to source/run/request/leg/UUID. Retain original exact pose/TF pair; never restamp, substitute latest transform, or synthesize missing pose. Recent pair status distinct from EXACT_CURRENT; expire at existing .5s / 250ms. Bad current pair is sticky FAIL, no fallback. Actual archive replay uses real accepted/terminal/stop events, actual geometry and load IDs. Missing graph, scan/odom, contact and clock not invented. 
## TEST / RESULT
Focused L0 8 cases and previous safety L0 regression; actual original archive replay queued by CI. Result pending. Current candidate cannot authorize motion. No product safety threshold changed.
## LIMITATION / LESSON
This establishes only sampled actual geometry and temporal registration candidate. Next independent DDS safety inputs, CM lease, explicit health identity, actual negative tests, real runtime equivalence. G02-05 overall remains pending.
