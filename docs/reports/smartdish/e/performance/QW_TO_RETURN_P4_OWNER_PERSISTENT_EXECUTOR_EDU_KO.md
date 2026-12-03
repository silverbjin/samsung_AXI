# P4 Owner Runtime Persistent Executor 적용 가능성 검수 — 교육용

## 소스 및 실제 실험
B1 source 7ad6a887ebcc5717909bbda1ab20af732fc7d6c6, run 20261203T065106Z-300006, raw spool 7c82bf87e909c8b76dd93ddb8cc2cec18342d05c797838b23ab799cb3fee1063; original 479327 rows hash-verified, selected 8192 CDR per arm, 35 subscriptions (28 Contact, 4 Pose, Clock/Odom/Scan). Actual ROS 2 Jazzy DDS isolated domain 231 localhost, one outstanding record, typed subscriptions. Original Witness Contact/Pose callbacks and ProductRuntime on_clock/on_odom/on_scan (partial object) unchanged. A global rclpy.spin_once(node,.05), B existing QW04 PersistentSafetyExecutor .05. No Gazebo, action, transfer, product startup, or full safety loop. No motion. ABBA uninterrupted four valid arms, original source untouched. Existing QW04 helper reused, no new product implementation.

| Arm | Spin CPU s | Callback CPU s | Process CPU s | Wall s |
|---|---:|---:|---:|---:|
| arm1_A | 4.594459 | 0.127485 | 4.709764 | 4.707157 |
| arm2_B | 4.558410 | 0.126363 | 4.678132 | 4.674161 |
| arm3_B | 4.534326 | 0.124885 | 4.651230 | 4.647037 |
| arm4_A | 4.658526 | 0.128711 | 4.780804 | 4.776839 |

Mean spin 4.626492 -> 4.546368 s; saved 0.080125 s / 8192 messages, 1.732% reduction. Mean wall 4.741998 -> 4.660599 s, 1.717% reduction. Process CPU includes common sender and DDS threads; not exclusive receiver. Repeat relative variation A 1.385%, B 0.530%. All four exact topic order/count, 13024 Contact output rows byte-equivalent SHA, normalized callback state equality. No live timing parity; pose receive time stripped. No full product fault/TF/STOP/transfer acceptance. No raw CDR byte verification after typed decode. 

## Ownership hazard
Installed rclpy.spin_once uses global executor, add_node then conditional remove. Actual isolated node registered once with PersistentSafetyExecutor, then one legacy rclpy.spin_once(node,0). Result: persistent membership false, global membership false, node.executor is not persistent. No concurrent threads used. Node can be detached by a legacy call. Product startup helper (a04_no_goal.py:94,329), ProductRuntime.step (.05), PhysicalOperations.spin (.1) use same node. All need common owner/spin adapter if ever integrated, including transfer, startup, cancellation drain, cleanup. Existing TF and CM dedicated threads must remain independent. No global monkeypatch, no nested or concurrent spin. Close idempotent and closed spin rejection passed isolated B arms.

## Decision
PARK_SMALL_COMPONENT_EFFECT_AND_SHARED_NODE_OWNERSHIP_RISK. Relative benefit small, absolute .080s per fixture; cannot extrapolate to live critical path. No additional runtime test or code change justified for this factor alone. Preserve P4-04 Native ingress component effect and pending qualification. Recommended next priority Gazebo GUI display-only cost screen (pin actual gui config, preserve GUI/sensor resolution/physical safety). User asked feasibility review, not runtime integration or explicit priority reordering, so existing next action unchanged. P3 frozen, prior parked factors unchanged, no paid API, no physical simulation, product shutdown RED/Owner HOLD. No full product RTF measured.
