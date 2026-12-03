# P4 Native Sensor·Contact 제품 인터페이스 연결 검수

RTF80을 최우선 목표로 설정하고 과거 103건은 기록만 보존한다. 기존 LiveSafetyInputs에 격리 진단 전용 native_diagnostic 선택 인자를 추가했다. 기본 제품 호출 경로는 기존과 동일하며 실제 제품 활성화는 아직 허용하지 않는다. 실제 Jazzy Domain231 LOCALHOST에서 31개 센서·접촉 토픽의 원본 512건을 전달했다. 기존 SafetyInputState 직접 처리와 정규화 해시 일치, Python Sensor/Contact subscription 0, 기존 Pose/raw TF subscription 5 및 TransformListener/CM 구조 유지. 실제 Native child 종료 후 기존 ARCH_REQUIRED_SENSOR_INPUT_HEALTH PASS→FAIL 확인. 전체 제품 verdict FAULT_OR_MISSING은 격리 환경에 실제 pose/CM/nav graph 등이 없으므로 제품 인수 PASS가 아니다. rcutils typesupport/arguments 경고가 로그에 남았으나 본 시험 exit0 및 명시적 검수 조건 충족; 현 단계에서 별도 분석하지 않는다. 다음은 기존 Owner no-goal/제품 실행기 admission 범위에서 실제 GUI 연동 및 동일 조건 제품 RTF 계측을 위한 최소 launch 연결. 기존 안전/센서/AI OFF 계약 보존. 직접 SentinelX 호출이며 event-driven 자동화 실적으로 산입하지 않는다.

{
  "scope": "ACTUAL_LIVE_SAFETY_INPUT_CLASS_ISOLATED_NO_MOTION",
  "source_pin": "9ef9548c0f2c4377b1433a0b5b1de7911f800923",
  "receipt_sha256": "6ec0caf0cdd8fdd0907697c78fa3427d2285d14a559b279cd7efa9c6d989874c",
  "binary_sha256": "6746bdb814d083cfca2f79f380fd76a1950bf79613bd683cd158deebd52782f8",
  "records": 512,
  "topics": 31,
  "state_equal": true,
  "nominal_sensor_health": "PASS",
  "child_fault_health": "FAIL_AS_REQUIRED",
  "full_product_verdict": "FAULT_OR_MISSING",
  "decision": "READY_MINIMAL_OWNER_GUI_NO_GOAL_LAUNCH_INTEGRATION",
  "product_acceptance": false,
  "execution_origin": "CHAT_TOOL_SENTINELX",
  "sentinelx_script_job": "script_job_8a7133b0ff40450bb93630e50738bdbf",
  "report": "docs/reports/smartdish/e/performance/QW_P4_NATIVE_LIVE_SAFETY_INPUT_EDU_KO.md"
}
