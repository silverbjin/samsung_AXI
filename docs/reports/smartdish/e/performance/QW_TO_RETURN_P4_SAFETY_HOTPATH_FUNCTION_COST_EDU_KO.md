# P4-04 Safety Shadow 함수별 비용 분석 — 교육용

## 원본 및 방법
B1 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6 / 20261203T065106Z-300006. WSL2 actual historical source, native spool 7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063, history 8fd997748e54b3acf53f8eddce7b1c040155502f36969cb1864ea0d71806d5e3, all input manifest SHA checked. 9177 history rows, 4220 loaded snapshots. Evaluate checks (3 additive live checks excluded), state snapshot and logical writer output all 4220 exact matches; registration 4220 exact matches, 3798 EXACT_CURRENT /422 RECENT_ORIGINAL_TF_PENDING. Original recorder 479327 records verified by existing parser with per-CDR SHA. Selected actual CDR replay separate from original live subscription; no motion. Analysis script initial name profile.py clashed with Python stdlib, renamed, successful. No product code change.

## Function costs
| Function | Calls | CPU s | Mean us |
|---|---:|---:|---:|
| Projection.decode | 132508 | 1.727312 | 13.036 |
| evaluate | 4220 | 0.683060 | 161.863 |
| deserialize:/clock | 66254 | 0.672307 | 10.147 |
| writer.json_encode | 4220 | 0.495686 | 117.461 |
| SafetyInputState.on_contact | 132508 | 0.391664 | 2.956 |
| SafetyInputState.on_clock | 66254 | 0.282495 | 4.264 |
| RegistrationWindow.observe | 4220 | 0.194082 | 45.991 |
| deserialize:/odom | 3313 | 0.177719 | 53.643 |
| writer.gzip_write | 4220 | 0.166859 | 39.540 |
| deserialize:/tf | 5300 | 0.164081 | 30.959 |
| SafetyInputState.snapshot | 4220 | 0.071371 | 16.913 |
| SafetyInputState.on_odom | 3313 | 0.059241 | 17.881 |
| deserialize:/smartdish/product/gz_pose/smartdish_product_dish_02 | 1325 | 0.037293 | 28.146 |
| deserialize:/smartdish/product/gz_pose/smartdish_product_dish_00 | 1325 | 0.036719 | 27.713 |
| LatestPoseTf.on_pose | 5300 | 0.036322 | 6.853 |
| deserialize:/smartdish/product/gz_pose/smartdish_product_dish_01 | 1325 | 0.035843 | 27.051 |
| deserialize:/smartdish/product/gz_pose/waffle_pi | 1325 | 0.035245 | 26.600 |
| writer.digest_update | 4220 | 0.032258 | 7.644 |
| LatestPoseTf.on_tf | 5300 | 0.018696 | 3.528 |
| deserialize:/scan | 662 | 0.017426 | 26.324 |
| SafetyInputState.on_scan | 662 | 0.015031 | 22.705 |
| FaultLatch.observe | 4220 | 0.005576 | 1.321 |
| FaultLatch.fields | 4220 | 0.004217 | 0.999 |
| writer.gzip_flush | 1 | 0.000230 | 229.691 |

Selected sequential offline aggregate 5.3607 CPU s (not complete live time; no subtractive accounting across different schedules). Actual thread counter B1 main 206.69/225.37 CPU s, MPPI main 187.17/203.12 CPU s. 100 ticks/s, no truncated thread samples verified. cProfile evaluator hierarchy overhead changes timing; inclusive times not additive. Actual ROS graph empty localhost isolated 4220 graph() per arm, 31 publisher queries per call, mean 0.5453 CPU s. Original recorder TF CDR replay using local tf2 Buffer, 4220 probes 0.2690 CPU s; 3796 both complete, 401 both incomplete, 23 differences due to distinct receiver timing/buffer, not original TF equivalence. No live product graph or waitset trace.

## Actual DDS component cost
Domain 231 localhost, /p4_cost_isolated namespace, 36 subscriptions/publishers, 4096 real CDR records per arm, 4096 spins, exact per-topic count, 3/3 arms. One outstanding at a time; actual ROS 2 Jazzy DDS, persistent existing executor, same input callbacks (no live CM/TF listener duplication/timer, no product schedule), no motion. Unprofiled repeat average spin 1.663168 CPU s; callback 0.077795 CPU s; difference 1.585373 CPU s (95.32% of spin), includes framework, message take/deserialization and instrumentation, not pure waitset time. Profiled third arm separately: waitable.__add__ 303104 calls, contextlib._push_cm_exit 495616, getattr 3641344, can_execute 479232. Profile costs not used as baseline; 11.009 CPU s vs ~1.71s due profiling overhead. No live attribution or RTF extrapolation. Source scripts and exact receipts retained. 

## Decision
P4-04 function screening COMPLETE. DDS executor dispatch is most credible next candidate from actual isolated evidence, not proven live causality. Existing QW04 persistent node registration remains; no safety graph/check/queue/QoS event removal. Next isolated same-input native rclcpp ingress cost contrast before any product port; validate callback order/identity/freshness/fault semantics, source and native CI only if candidate justified. If no absolute effect or semantics cannot be preserved, park. Existing P3 frozen, P4-01/02/03 parked, product shutdown RED and Owner HOLD. No new physical simulation, paid API, PR merge or live product change. Native full archives remain on owner host; committed files are exact analysis receipts and three diagnostic scripts.
