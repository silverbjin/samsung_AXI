# P4-04 Native rclcpp 수신 경로 정량 비교 — 교육용

## 질문과 조건
실제 P3 B1 원본 native spool 7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063, source 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6, run 20261203T065106Z-300006, 479327 records parser/hash verified, selected seq 126458..130554, 4096 relevant CDR per arm, 36 subscriptions, ROS_DOMAIN_ID=231 LOCALHOST, per-arm isolated topics, SensorDataQoS, one outstanding message, no motion. A: rclpy raw all topics + same Python decode/state callback; original mixed typed/raw take differs, not exact full live baseline. B: rclcpp generic subscription + Unix stream bridge + same Python callback; no full product port. Native C++ Release build actual WSL2. Receiver main thread CPU and Python consumer/receive counted, sender separately. Both use original CDR and original archival receipt time for deterministic state replay; actual monotonic receipt order and bridge age separately checked. Pose wall receipt times stripped in state hash. No safety timing exception.

## 실제 결과
| Arm | receiver+consumer main CPU s | wall s | records | input/state parity |
|---|---:|---:|---:|---|
| arm1_A | 1.681712 | 1.736075 | 4096 | PASS |
| arm2_B | 0.632320 | 0.878057 | 4096 | PASS |
| arm3_B | 0.614557 | 0.842023 | 4096 | PASS |
| arm4_A | 1.682346 | 1.735846 | 4096 | PASS |

A mean 1.682029s vs B 0.623438s, reduction 62.935%, absolute 1.058591s/4096 records. B breakdown native main 0.338617s, bridge 0.105561s, Python consumer 0.179261s. B native process CPU (includes DDS threads, startup settle inside child timing) 0.486360s; combined with Python bridge/consumer 0.771182s, not symmetric A full process comparison. Publisher separately A 0.043962s B 0.160504s. Driver wall 1.735961s→0.860040s, 50.457% reduction. A/B repeat relative difference 0.038%/2.849%. Receipt-to-consumer native max 0.415244ms, P99 0.248241/0.244814ms; A direct callback timestamp differs in position, neither measures DDS publisher-to-receiver latency or product freshness. Identical ordered CDR digest and normalized callback state digest all 4 arms, no detected faults in selected nominal input. Not negative or full safety-equivalence PASS.

## 실험 오류 및 제한
First topic prefix started with digit; corrected fixture only. First B timeout, child terminate wait timeout; subsequent read-only inspection no residual. Exact cause and failure seq not recorded. One bounded recovery added start handshake after zero-time spin, 250ms settle outside measured driver window, rclcpp::ok check, bounded cleanup, per-seq diagnostic. Preserved valid A1 from actual stdout (derived receipt), did not repeat; B2/B3/A4 completed. ABBA with interruption, not uninterrupted. First native binary/source changed only diagnostic harness. The new driver includes historical A1 receipt and resumed arms; not a standalone pristine four-arm runner without preparation. No concurrent/realistic pacing, no product state snapshot/CM/TF Buffer/timer/heartbeat/QoS error parity. No critical-path attribution or whole-system RTF extrapolation. No native runtime admission or source changes to product, no paid API, no physical sim.

## 결정
COMPONENT_EFFECT_POSITIVE; native ingress worth bounded qualification, not product promotion. Keep Python evaluation and live guard authoritative. Next no-motion realistic mixed-load and full contract checks (original receipt timestamps, identity, per-topic order, bounded bridge saturation/fail closed, QoS events, timer/CM/TF/heartbeat and snapshot behavior). Native CI + WSL2 matched physical QA only after candidate contract established. Preserve P3 frozen, MPPI/P4-01/P4-03 parked, shutdown RED/Owner HOLD. Full original archives and binary on owner host; source and receipts committed.
