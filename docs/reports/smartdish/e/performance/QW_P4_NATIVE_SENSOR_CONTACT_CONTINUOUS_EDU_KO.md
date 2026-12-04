# P4 continuous sensor/contact adapter qualification

The finite candidate was extended to continuous streaming with a controlled stop and owning-executor nonblocking drain. C++ Release build PASS. First paced 512-record harness timed out after immediate publication; raw failure retained and not attributed to historical 103. One-outstanding functional 512/512 PASS. A single paced rerun with the previous discovery settling period of 0.25 s passed 512/512 per-topic hash parity and native committed 512, QoS events 0. This is not proof of first-failure root cause. Actual child process termination latched ARCH_NATIVE_INGRESS_CHILD_EXIT in existing SafetyInputState. No product motion, no live product RTF yet. Preserve historical 103 record only. No further replay for this bounded qualification; next is opt-in product interface integration and matched RTF once admitted.

{
  "scope": "CONTINUOUS_NO_MOTION_ISOLATED",
  "source_pin": "79971ac8654af52418ac2ae7e6030d64f00106b9",
  "receipt_sha256": "a5a3da992cd6e3d0f817e821f77ccbd96558f115e1434e6d12c5c43dd5f75ee2",
  "functional_receipt_sha256": "6745e38b07a18211cb5bc641e37e68a00910140fbd480f18a8c5e94713565cea",
  "initial": "PACED_HARNESS_TIMEOUT_RETAINED",
  "paced": "PASS_AFTER_DISCOVERY_SETTLING",
  "records": 512,
  "topics": 31,
  "child_exit_fault": {
    "ARCH_NATIVE_INGRESS_CHILD_EXIT": 1
  },
  "decision": "CONTINUE_PRODUCT_INTERFACE_INTEGRATION",
  "product_acceptance": false,
  "execution_origin": "CHAT_TOOL_SENTINELX",
  "sentinelx_script_job": "script_job_9315a63e4ae64709b068c3478e550be7",
  "report": "docs/reports/smartdish/e/performance/QW_P4_NATIVE_SENSOR_CONTACT_CONTINUOUS_EDU_KO.md"
}
