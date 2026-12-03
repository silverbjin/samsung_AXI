# P4 Native Sensor Contact CRC qualification

RTF 80% goal first. Historical 103 records missing is record-only, not a development gate. Scoped 31-topic paced original CDR replay, 4096 records per arm, Python A and C++ IPC B. Both complete, ordered per-topic hashes and normalized SafetyInputState match. Python worker 2.715637673 s; Native worker 0.767420864 s + native process 1.063507302 s = 1.830928166 s; combined reduction 32.5783%. Wall paced ~4.861 s each, no live RTF claim. Baseline thread vs native process+thread CPU accounting is not full system CPU accounting. C++ Release build and five transport tests PASS. CRC32 implemented in C, avoids per-byte Python loop; old diagnostic trace not in candidate hot path. Current binary finite replay only; continuous adapter, live no-motion integration and matched product RTF remain. No additional investigation of historical loss. No motion, AI, paid API, or auto dispatch. Product admission HOLD, candidate ACTIVE.

{
  "scope": "ISOLATED_PACED_SENSOR_CONTACT_NOT_PRODUCT",
  "source_pin": "012e25fdb811f64b2595fabff6d9ca1c4bb9ec20",
  "receipt_sha256": "7fef023e5fc20a63b0ee015dbaf2381f9cd5d6a01fdeffa4345ae2f6c5a7e30b",
  "binary_sha256": "cdb3018904fdbbb66e059bfb62dbff1aa98b79a757cac678d2809896a65b6b09",
  "cpu_reduction_pct": 32.57833384019341,
  "records": 4096,
  "topics": 31,
  "unit_tests": "5/5 PASS",
  "decision": "CONTINUE_MINIMAL_LIVE_ADAPTER",
  "product_acceptance": false,
  "execution_origin": "CHAT_TOOL_SENTINELX",
  "sentinelx_script_job": "script_job_5558e4848ae34a3fa8e5ac9dd4a30a1d",
  "report": "docs/reports/smartdish/e/performance/QW_P4_NATIVE_SENSOR_CONTACT_CRC_EDU_KO.md"
}
