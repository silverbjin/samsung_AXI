# DBG38 R4 — 실제 R3 실패 분석과 제한적 복구

## 정책
실패 → 원본 증거 무결성/최초 실패 분석 → 최소 수정 → 교육 보고서·커밋 → 실제 재검수. 한 번 실행으로 끝내지 않는다. 모든 게이트 충족 전 HOLD. 300ms Odom, 1s stop dwell, 물리/UUID/CM, 20s transfer 계약, 종료 코드는 그대로 유지한다.

## R3 종료 결과 (feature 38da496345c08a6acd39ab1738a9ca75afca3327)
| Run | Artifact | 내부 SHA256 | 결과 |
|---|---:|---:|---|
| 46338953111 recover | 15341064715 | 107/107 | E_MOVING_SENSOR_OR_GRAPH; age 303.924ms |
| 46338953111 block | 15341109672 | 81/81 | expected FINAL_STOP_NOT_PROVEN, independent QA PASS |
| 46338953108 cold1 | 15340939193 | 103/103 | E_MOVING_SENSOR_OR_GRAPH; age 307.002ms |
| 46338953108 cold2 | 15341422803 | 119/119 | actual 3 legs and independent QA PASS |
| 46338953108 cold3 | 15342370605 | 119/119 | 2 legs then UNLOAD failure |
All five TAR sidecars and complete internal SHA256 indexes verified. All five pause and individual child exit reviews passed. No new bridge -11 observed. No upstream backport applied.

Cold3 raw transfer receipt: RESTAURANT_SCENE_NOT_OBSERVED. Last physical service sequence: remove ACK for third dish, then scene/info exit 0, stdout empty, stderr Service call timed out. Do not infer entity absence from ACK; do not retry removal. The D UI SAFE_HOLD is correct. R3 recover and cold1 independent DDS/clock show actual receive gaps, not solely product callback delay; CPU oversubscription is a hypothesis, not proven.

## R4 change
- Only explicit exit0 / empty stdout / exact stderr timeout on read-only scene/info, at most two attempts within original transfer deadline. Guard before/after every call. Clamp subprocess/service budget; never replay mutations. Invalid scene, no remaining budget, second timeout fail closed.
- CI-only llvmpipe LP_NUM_THREADS=2 controlled experiment. No owner WSL2 change. Read-only resource sampler logs monotonic timestamps, affinity, CPU pressure, cgroup counters and configured render worker limit. Independent stress QA demands real records. CPU cause not asserted.
- Tests for timeout recovery, exhausted retry, mutation single call, expired budget, invalid scene. Run actual cold3 and stress matrix on same new feature SHA. L0 tests include backend/controller. If failure continues use resource/sensor correlations and exact first fault before further changes. No acceptance on partial PASS.
