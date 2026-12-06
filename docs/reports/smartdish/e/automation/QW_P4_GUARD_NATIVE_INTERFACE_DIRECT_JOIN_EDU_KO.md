# P4 후속 실제 함수 및 TF interface JOIN

제품 CI 4개와 자동화 CI 1개 terminal success를 실제 GitHub에서 확인했다. Owner Guard 함수별 원본 및 TF interface 실제 진단 receipt SHA256을 Owner와 제품 저장소에서 교차 검증한다. Native Ingress 개발 우선순위를 ACTIVE로 정정하되 product admission HOLD 유지. TF /tf dual 및 /tf_static 계약 보존으로 초기 Sensor/Contact만 Native 적용 대상으로 제한한다. 기존 P3 scope를 사용하지 않고 P4 신규 no-motion scope에서 preissued claim/run 및 독립 terminal relay 계약을 구현할 필요가 있다. 현재 직접 호출 실적은 event-driven cycle로 산입하지 않는다. 자동화 activation false, AI repair 0, 제품 motion 0, P3 BAAB HOLD 및 MPPI PARK 보존.

{
  "scope": "DIRECT_READONLY_PRODUCT_EVIDENCE_JOIN_NOT_EVENT_DRIVEN",
  "product_pin": "a43424891aeffb73d565041804b942e8ef53fd5c",
  "guard_result_sha256": "1f4cd43d32aa9824103c4d87cf539cec73e6b7e510480e2747249556106d0068",
  "tf_receipt_sha256": "9ddda3ec3438a0f4e8598b7ac0aca5a133b5ec2fe31de7f08a7738d8dbc6ab71",
  "native_development_priority": "ACTIVE_PRIORITY",
  "product_admission": "HOLD",
  "next_product": "READY_P4_NATIVE_SENSOR_CONTACT_ONLY_FAULT_CONTRACT",
  "actual_event_driven_cycles": 0,
  "actual_ai_repair_count": 0,
  "actual_product_local_qa": 0,
  "ack": false,
  "dispatch_authorized": false,
  "product_acceptance": false,
  "report": "docs/reports/smartdish/e/automation/QW_P4_GUARD_NATIVE_INTERFACE_DIRECT_JOIN_EDU_KO.md"
}
