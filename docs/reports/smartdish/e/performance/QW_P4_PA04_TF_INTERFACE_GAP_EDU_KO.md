# P4-04 — 실제 Jazzy TF 인터페이스 격차 확인

기존 LatestPoseTf를 Owner WSL2 ROS 2 Jazzy에서 직접 생성하고, 격리 Domain231 LOCALHOST에서 subscription endpoint QoS를 조회했다. /tf는 RELIABLE VOLATILE TransformListener 및 BEST_EFFORT VOLATILE raw observer의 두 경로이며 /tf_static은 RELIABLE TRANSIENT_LOCAL 한 경로다. 4개 pose topic은 BEST_EFFORT VOLATILE이다. 기존 36-topic Native fixture는 SensorDataQoS(depth5, BEST_EFFORT VOLATILE), /tf 한 경로이며 /tf_static이 없다. endpoint graph에서 history/depth UNKNOWN/0이 반환되어 그 값은 실제 depth로 해석하지 않는다.

따라서 초기 Native 적용 후보는 SafetyInputState sensor/Contact 수신으로 한정하고 Python LatestPoseTf/TransformListener, CM lifecycle, identity/registration 및 heartbeat, guard 권위를 그대로 보존한다. 전체 36-topic 대체를 성능 측정치만으로 승인하지 않는다. Native raw frame freshness, per-topic completeness, fail-closed fault propagation의 최소 신규 격리 검수가 다음 개발이다. 실제 장애 미재현과 제품 RTF 미측정은 별도 HOLD 유지. 이 실험은 subscription introspection만 수행했으며 메시지 발행·제품 주행·AI 호출 없음. 직접 SentinelX 실행으로 독립 이벤트 cycle 미산입.

{
  "scope": "ACTUAL_JAZZY_SUBSCRIPTION_QOS_INTERFACE_GAP_NO_MOTION",
  "source_pin": "0cef79546c1aaa4531dc5c8a47dd706b98799f47",
  "receipt_sha256": "9ddda3ec3438a0f4e8598b7ac0aca5a133b5ec2fe31de7f08a7738d8dbc6ab71",
  "native_fixture_topics": 36,
  "tf_dynamic_subscriptions": 2,
  "tf_static_subscriptions": 1,
  "native_missing_tf_static": true,
  "decision": "PRESERVE_PYTHON_TRANSFORM_LISTENER_AND_STATIC_TF_INITIAL_NATIVE_SCOPE_SENSOR_CONTACT_ONLY",
  "product_acceptance": false,
  "execution_origin": "CHAT_TOOL_SENTINELX",
  "sentinelx_script_job": "script_job_00eef4ef120a4149a29f244b8de6dbc8",
  "report": "docs/reports/smartdish/e/performance/QW_P4_PA04_TF_INTERFACE_GAP_EDU_KO.md"
}
