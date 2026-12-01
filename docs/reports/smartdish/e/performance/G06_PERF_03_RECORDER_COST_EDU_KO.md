# G06-PERF-03 — Recorder 비용 분해 Cycle 1 (주니어 교육용)
## WHY
Actual baseline main Recorder thread 93.424%, secondary thread 10.419%; compression alone not proven root cause. Existing 64KiB batching retained. Need exact input comparison before source format change.
## WHAT/HOW
Actual target Jazzy installed rclpy.spin_once source read through SentinelX: global executor.add_node then spin_once and remove_node in finally; add/remove trigger guard condition. Persistent single-node SingleThreadedExecutor candidate reduces repetitive node registration but must prove actual DDS equivalence; do not change safety observer authority. Offline cost decomposition script verifies full archive SHA and every original CDR/sequence/logical SHA, deterministic stride sample <=20000, 3 repeat CPU/wall, compare current JSON with cached immutable topic/type JSON tokens and exact logical SHA, existing gzip1 batch, binary framing exact roundtrip. Binary is experimental, not production/acceptance format. No live changes. CPU/IO measurements distinguish memory-only component benchmark from actual DDS.
## TEST/RESULT
L0 CI pending, actual Owner offline archive benchmark pending. PERF-03 in progress; no new full mission. RQ MVP unchanged.
