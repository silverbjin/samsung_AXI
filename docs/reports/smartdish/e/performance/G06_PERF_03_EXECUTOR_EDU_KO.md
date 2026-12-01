# PERF-03 — Executor A/B (교육용 Cycle 3)
## WHY
Recorder main thread93.4% CPU; writer10.4%. Existing installed Jazzy rclpy.spin_once adds/removes node each iteration, triggers guard. Need controlled actual DDS before altering product.
## HOW
Archive exact SHA/CDR/seq/logical hash, 5s contiguous loaded interval from original; all 51 subscriptions (actual count derived), same QoS/depth, topic names remapped to /perf_executor_fixture/tN, no product command topics, domain223 LOCALHOST preflight empty, separate child receiver per run, same optimized writer, ABBA, original receive cadence, actual publish bytes, verify per-topic ordered CDR digests, no assertion that cross-topic order is deterministic. Compare main/process CPU per received row, publisher lateness, queue receipt; failures preserved, no production change yet. Root and wrong domain refusal. L0 syntax only, actual DDS pending.
