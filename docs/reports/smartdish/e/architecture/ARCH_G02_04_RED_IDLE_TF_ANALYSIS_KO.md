# G02-04 RED 원본 정지 상태 TF 분석 (읽기 전용)
## 증거 및 목적
Run 46367038402 / Artifact 15353462071, ZIP and 112 internal hashes verified. No accepted goal, no movement qualification. While fixed physical run 46369996646 executes, analyze original shadow tf/history.jsonl only.
## 결과
- 5583 snapshots; 5569 with current pose; 5252 exact current TF. Initial 21 current-pose snapshots before first complete TF.
- After first exact: 5548 snapshots, longest consecutive incomplete streak 2.
- Current raw robot pose age median 0.048644066s, max 0.228404928s; no sample >0.5s.
- Exact snapshot interarrival median 0.117886255s, max 0.387241948s after initial exact; no gap >0.5s.
- Age of original last exact robot pose at current observation max 0.323737298s; lag between current pose stamp and last exact pose stamp max 200000000 ns; no sample >500ms wall or >250ms sim lag.
- Missing edges: map_to_base 317 (308 extrapolation, 9 lookup), odom_to_base 296 (extrapolation), map_to_odom 21 (12 extrapolation, 9 lookup).
## 시사점 및 한계
At idle a momentary unavailable exact current TF is distinguishable from loss of all recent exact evidence. This does not prove moving safety; snapshots are sampled at ~100ms, no loaded dish or active-goal observation. No change to existing max age, gap, registration, motion or stop criteria. No inference from stationary sample to moving fail-closed policy. Next actual L2 remains the gate.
